"""SQLite FTS5 index over the slides of current, published versions."""

import re
import unicodedata

from django.db import connection

MAX_TERMS = 200  # indexed words added per search word; keeps one-letter searches fast


def remove_talk(talk_id) -> None:
    with connection.cursor() as cursor:
        cursor.execute("DELETE FROM slide_fts WHERE talk_id = %s", [talk_id.hex])


def index_version(version) -> None:
    """Replace the index of the talk. Call inside the publishing transaction."""
    remove_talk(version.talk_id)
    talk = version.talk
    people = " ".join(f"{person.name} {person.acct}" for person in talk.co_speakers)
    # Found on the first slide.
    details = f"\n{talk.subtitle}\n{talk.event}\n{talk.description}\n{talk.tags}\n{people}"
    rows = [
        (
            version.talk_id.hex,
            slide.pk,
            version.title if slide.position == 1 else "",  # a title hit opens the first slide only
            f"{slide.text}\n{slide.alt_text}" + (details if slide.position == 1 else ""),
        )
        for slide in version.slides.all()
    ]
    with connection.cursor() as cursor:
        cursor.executemany(
            "INSERT INTO slide_fts (talk_id, slide_id, title, body) VALUES (%s, %s, %s, %s)", rows
        )


def _fold(word: str) -> str:
    """Fold like the tokenizer of the index: lower case, no diacritics."""
    letters = unicodedata.normalize("NFD", word.lower())
    return unicodedata.normalize("NFC", "".join(c for c in letters if not unicodedata.combining(c)))


def search(query: str, limit: int = 50, talks=None) -> list[int]:
    """Return slide primary keys matching all words, each also as part of a longer word.

    `talks` limits the search to these talk IDs.
    """
    words = re.findall(r"\w+", query)[:10]
    if not words:
        return []
    groups = []
    with connection.cursor() as cursor:
        # The vocabulary is a view on the index, local to this connection; it stores nothing.
        cursor.execute(
            "CREATE VIRTUAL TABLE IF NOT EXISTS temp.slide_terms USING fts5vocab('main', 'slide_fts', 'row')"
        )
        for word in words:
            # FTS5 finds word beginnings itself; look up the words that contain it further in.
            cursor.execute(
                "SELECT term FROM temp.slide_terms WHERE instr(term, %s) > 1 "
                "ORDER BY length(term), term LIMIT %s",
                [_fold(word), MAX_TERMS],
            )
            terms = [f'"{word}"*', *(f'"{term}"' for (term,) in cursor.fetchall())]
            groups.append(f"({' OR '.join(terms)})")
        only, ids = "", []
        if talks is not None:
            ids = [talk_id.hex for talk_id in talks]
            only = f"AND talk_id IN ({', '.join(['%s'] * len(ids))}) "
        cursor.execute(
            f"SELECT slide_id FROM slide_fts WHERE slide_fts MATCH %s {only}ORDER BY rank LIMIT %s",
            [" AND ".join(groups), *ids, limit],
        )
        return [row[0] for row in cursor.fetchall()]

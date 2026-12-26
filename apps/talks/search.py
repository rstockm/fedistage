"""SQLite FTS5 index over the slides of current, published versions."""

import re

from django.db import connection


def remove_talk(talk_id) -> None:
    with connection.cursor() as cursor:
        cursor.execute("DELETE FROM slide_fts WHERE talk_id = %s", [talk_id.hex])


def index_version(version) -> None:
    """Replace the index of the talk. Call inside the publishing transaction."""
    remove_talk(version.talk_id)
    rows = [
        (
            version.talk_id.hex,
            slide.pk,
            version.title if slide.position == 1 else "",  # a title hit opens the first slide only
            f"{slide.text}\n{slide.alt_text}",
        )
        for slide in version.slides.all()
    ]
    with connection.cursor() as cursor:
        cursor.executemany(
            "INSERT INTO slide_fts (talk_id, slide_id, title, body) VALUES (%s, %s, %s, %s)", rows
        )


def search(query: str, limit: int = 50) -> list[int]:
    """Return slide primary keys matching all words (prefix match)."""
    words = re.findall(r"\w+", query)[:10]
    if not words:
        return []
    match = " ".join(f'"{word}"*' for word in words)
    with connection.cursor() as cursor:
        cursor.execute(
            "SELECT slide_id FROM slide_fts WHERE slide_fts MATCH %s ORDER BY rank LIMIT %s",
            [match, limit],
        )
        return [row[0] for row in cursor.fetchall()]

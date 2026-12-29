"""Run the app's own views against real servers with prepared test tokens, then delete all posts.

The browser consent screen is skipped: tokens come from the environment (see docs/proben/gespraech.md).
The presenter is the dedicated test account (…_JO_*), so no follower of a personal account sees a boost.
Run from the project directory: uv run python scripts/live-check.py
"""

import os
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TEMP = tempfile.TemporaryDirectory()
os.environ.update(
    DJANGO_SETTINGS_MODULE="config.settings",
    APP_ENV="test",
    DEBUG="0",
    STATE_DIR=f"{TEMP.name}/state",
    ACTION_TOKEN_DIR=f"{TEMP.name}/tokens",
    PUBLIC_ORIGIN="https://fedistage.example",
    COMMENT_COUNT_CACHE_SECONDS="0",
)

import django  # noqa: E402

django.setup()
from django.test.utils import setup_test_environment  # noqa: E402

setup_test_environment()  # lets the test client expose template contexts

from django.contrib.auth import get_user_model  # noqa: E402
from django.core.files.uploadedfile import SimpleUploadedFile  # noqa: E402
from django.core.management import call_command  # noqa: E402
from django.test import Client  # noqa: E402

from apps.fedi import api, http, oauth, tokens  # noqa: E402
from apps.talks import importer  # noqa: E402
from apps.talks.models import SlidePost, Talk  # noqa: E402

SCOPES = ["profile", "read:search", "write:favourites", "write:statuses", "write:media"]
ROLES = {"lea": "JO", "sam": "SAM", "jo": "LEA"}  # story role -> environment prefix
posted: list[tuple[str, str, str]] = []  # base, token, status id


def account(role):
    prefix = f"FEDISTAGE_PROBE_{ROLES[role]}"
    base, token = os.environ[f"{prefix}_URL"].rstrip("/"), os.environ[f"{prefix}_TOKEN"]
    me = http.get_json(base + "/api/v1/accounts/verify_credentials", token=token)
    domain = base.split("//")[1]
    identity = {"acct": f"{me['username']}@{domain}", "url": me["url"], "base": base, "name": me["username"]}
    return {"base": base, "token": token, "identity": identity, "id": me["id"]}


def client_for(person, user=None):
    client = Client()
    if user:
        client.force_login(user)
    session = client.session
    session["identity"] = person["identity"]
    session["token_key"] = tokens.store(person["token"], SCOPES, person["base"])
    session["token_base"] = person["base"]
    session.save()
    return client


def check(label, ok, detail=""):
    print(f"[{'OK  ' if ok else 'FEHL'}] {label} {detail}".rstrip(), flush=True)
    return ok


def remember_own_posts(people):
    """Collect every post of this run from the accounts themselves, so nothing is left behind."""
    for person in people.values():
        path = f"/api/v1/accounts/{person['id']}/statuses?limit=10"
        for status in http.get_json(person["base"] + path, token=person["token"]):
            if "fedistage.example" in status["content"] or "[FediStage-Test" in status["content"]:
                posted.append((person["base"], person["token"], status["id"]))


def story(people):
    lea, sam, jo = people["lea"], people["sam"], people["jo"]
    for person in people.values():
        handle = person["identity"]["acct"]
        home = oauth.discover(oauth.parse_account(handle))
        url, _pending = oauth.start(home, ["profile"])
        check(f"Kontofeld findet @{handle}, Autorisierungsadresse erzeugt", url.startswith(person["base"]))

    user = get_user_model().objects.create(username=lea["identity"]["acct"])
    lea_web, sam_web, jo_web = client_for(lea, user), client_for(sam), client_for(jo)

    deck = ROOT / "demo" / "licht-ueber-dem-hackspace.pdf"
    upload = SimpleUploadedFile(deck.name, deck.read_bytes(), "application/pdf")
    title = "[FediStage-Test] Licht über dem Hackspace"
    response = lea_web.post("/hochladen/", {"file": upload, "title": title, "language": "de"})
    draft = response.url
    importer.run_pending()
    lea_web.post(draft, {"title": title, "rights": "1", "publish": "1"})
    talk = Talk.objects.get()
    check("Demo-PDF hochgeladen, verarbeitet und veröffentlicht", talk.current is not None)
    slide = f"/p/{talk.pk}/v/1/s/17/"

    lea_web.post(f"/p/{talk.pk}/ankuendigen/", {"text": title})
    talk.refresh_from_db()
    if not check("Ankündigung gesendet", bool(talk.status_uri), talk.status_url):
        return False
    lea_web.post(slide + "als-bild/")
    image = SlidePost.objects.filter(kind="image").first()
    if image is None:
        page = lea_web.get(slide)
        print([str(message) for message in page.context["messages"]])
    if not check("Folie 17 als Bild darunter gepostet", image is not None):
        return False

    def thread(client):
        return client.get(slide + "gespraech/", headers={"x-fragment": "1"})

    def find(needle):
        for _ in range(20):
            for item in thread(lea_web).context["items"]:
                if needle in item["post"].text:
                    return item
            time.sleep(3)
        raise AssertionError(f"Beitrag nicht im Verlauf: {needle}")

    sam_web.post(slide + "antworten/", {"text": "[FediStage-Test] War das mit bloßem Auge sichtbar?"})
    question = find("bloßem Auge")["post"]
    lea_web.post(
        slide + "antworten/",
        {"text": "[FediStage-Test] Ja, aber viel blasser.", "parent": question.uri},
    )
    answer = find("viel blasser")["post"]
    sam_web.post(
        slide + "antworten/",
        {"text": "[FediStage-Test] Jetzt sehe ich den Unterschied.", "parent": answer.uri},
    )
    followup = find("Unterschied")
    ok = check(
        "Frage, Antwort und Rückfrage mit richtigen Vorgängern unter der Ankündigung",
        question.parent_uri == talk.status_uri
        and answer.parent_uri == question.uri
        and followup["post"].parent_uri == answer.uri,
    )

    jo_web.post(f"/p/{talk.pk}/reaktion/", {"action": "like"})
    question_id = api.resolve(jo["base"], jo["token"], question.uri)
    api.favourite(jo["base"], jo["token"], question_id, True)
    for _ in range(20):
        response = thread(lea_web)
        root = response.context["thread"].root
        liked = next(i["post"] for i in response.context["items"] if i["post"].uri == question.uri)
        if root.favourites == 1 and liked.favourites == 1:
            break
        time.sleep(3)
    ok &= check("Like am Vortrag sichtbar", root.favourites == 1, f"({root.favourites})")
    ok &= check(
        "Like an Sams Frage, beim Server der Frage abgefragt", liked.favourites == 1, f"({liked.favourites})"
    )
    ok &= check("Kommentarzahl", response.context["comments"] == 3, f"({response.context['comments']})")
    return ok


def main() -> int:
    call_command("migrate", verbosity=0)
    people = {role: account(role) for role in ROLES}
    ok = False
    try:
        ok = story(people)
    finally:
        remember_own_posts(people)
        for base, token, status_id in posted:
            api_url = f"{base}/api/v1/statuses/{status_id}"
            try:
                delete(api_url, token)
            except Exception as error:  # report and keep deleting the rest
                ok = check("Löschen", False, f"{api_url}: {error}")
        print(f"{len(posted)} Testbeiträge gelöscht.")
    return 0 if ok else 1


def delete(url, token):
    import urllib.request

    request = urllib.request.Request(
        url + "?delete_media=true",
        method="DELETE",
        headers={"Authorization": f"Bearer {token}", "User-Agent": "FediStage-Probe"},
    )
    urllib.request.urlopen(request, timeout=30).close()


if __name__ == "__main__":
    sys.exit(main())

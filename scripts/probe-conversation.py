#!/usr/bin/env python3
"""FediStage MVP probe 1.2: public conversation across independent Fediverse servers.

Creates one synthetic conversation through the Mastodon-compatible API exactly the
way the MVP plan expects FediStage to do it, then checks what the presenter's
origin server returns anonymously from /api/v1/statuses/:id/context.

No third-party dependencies. Credentials are read from environment variables and
never written to the state or report files.
"""

from __future__ import annotations

import argparse
import html
import json
import mimetypes
import os
import re
import secrets
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from datetime import datetime, timezone
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
DEFAULT_IMAGE = SCRIPT_DIR / "probe-slide.png"
DEFAULT_STATE_DIR = Path("/tmp/opencode/fedistage-probe-1.2")

ROLES = ("lea", "sam", "jo")
ENV_KEYS = {
    "lea": ("FEDISTAGE_PROBE_LEA_URL", "FEDISTAGE_PROBE_LEA_TOKEN"),
    "sam": ("FEDISTAGE_PROBE_SAM_URL", "FEDISTAGE_PROBE_SAM_TOKEN"),
    "jo": ("FEDISTAGE_PROBE_JO_URL", "FEDISTAGE_PROBE_JO_TOKEN"),
}
ROLE_LABELS = {"lea": "Lea (Vortragende, Ursprungsserver)", "sam": "Sam (anderer Server)", "jo": "Jo (Publikum, weiterer Server)"}

STEPS = ("main", "slide_reply", "sam_question", "lea_answer", "sam_followup", "jo_answer")
STEP_OWNER = {
    "main": "lea",
    "slide_reply": "lea",
    "sam_question": "sam",
    "lea_answer": "lea",
    "sam_followup": "sam",
    "jo_answer": "jo",
}
PARENT_STEP = {
    "main": None,
    "slide_reply": "main",
    "sam_question": "slide_reply",
    "lea_answer": "sam_question",
    "sam_followup": "lea_answer",
    "jo_answer": "sam_question",
}
STEP_LABELS = {
    "main": "Hauptbeitrag (Vortrag)",
    "slide_reply": "Bildantwort (Folie 17)",
    "sam_question": "Sams Frage",
    "lea_answer": "Leas Antwort",
    "sam_followup": "Sams Rückfrage",
    "jo_answer": "Jos Antwort",
}
# (key, actor, action, target step)
REACTIONS = (
    ("sam_fav_main", "sam", "favourite", "main"),
    ("jo_fav_main", "jo", "favourite", "main"),
    ("sam_boost_main", "sam", "reblog", "main"),
    ("jo_boost_main", "jo", "reblog", "main"),
    ("sam_fav_slide", "sam", "favourite", "slide_reply"),
    ("jo_fav_question", "jo", "favourite", "sam_question"),
    ("sam_fav_lea_answer", "sam", "favourite", "lea_answer"),
)
# Minimum reaction counts that the origin server must show after the test reactions.
EXPECTED_MINIMUMS = {
    "main": {"favourites_count": 2, "reblogs_count": 2},
    "slide_reply": {"favourites_count": 1, "reblogs_count": 0},
    "sam_question": {"favourites_count": 1, "reblogs_count": 0},
    "lea_answer": {"favourites_count": 1, "reblogs_count": 0},
}

SLIDE_LINK = "https://fedistage.example/p/demo/v1/s/17/"
TALK_LINK = "https://fedistage.example/p/demo/v1/"


class ProbeError(RuntimeError):
    pass


class HttpError(ProbeError):
    def __init__(self, message, status=None):
        super().__init__(message)
        self.status = status


def now_iso():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def log(message):
    print(message, flush=True)


def normalize_base(raw, role):
    base = (raw or "").strip().rstrip("/")
    parsed = urllib.parse.urlparse(base)
    if not parsed.scheme or not parsed.netloc:
        raise ProbeError(f"Für {role} fehlt eine gültige Server-URL (https://…).")
    if parsed.scheme == "https":
        pass
    elif parsed.scheme == "http" and parsed.hostname in ("localhost", "127.0.0.1", "::1"):
        pass
    else:
        raise ProbeError(f"Für {role} ist nur HTTPS erlaubt: {base}")
    if parsed.path not in ("", "/"):
        raise ProbeError(f"Für {role} bitte nur die Server-URL ohne Pfad angeben: {base}")
    return base


def load_credentials():
    creds = {}
    missing = []
    for role in ROLES:
        url_key, token_key = ENV_KEYS[role]
        raw_url = os.environ.get(url_key, "").strip()
        token = os.environ.get(token_key, "").strip()
        if not raw_url:
            missing.append(url_key)
        if not token:
            missing.append(token_key)
        if raw_url and token:
            creds[role] = {"base": normalize_base(raw_url, role), "token": token}
    if missing:
        raise ProbeError(
            "Es fehlen Zugangsdaten als Umgebungsvariablen: "
            + ", ".join(missing)
            + ".\nSiehe docs/proben/gespraech.md für benötigte Tokens und Rechte."
        )
    return creds


def encode_multipart(fields, files):
    boundary = "----fedistage" + secrets.token_hex(12)
    chunks = []
    for name, value in fields.items():
        chunks.append(f"--{boundary}\r\n".encode())
        chunks.append(f'Content-Disposition: form-data; name="{name}"\r\n\r\n'.encode())
        chunks.append(str(value).encode("utf-8") + b"\r\n")
    for name, (filename, content_type, content) in files.items():
        chunks.append(f"--{boundary}\r\n".encode())
        chunks.append(
            f'Content-Disposition: form-data; name="{name}"; filename="{filename}"\r\n'.encode()
        )
        chunks.append(f"Content-Type: {content_type}\r\n\r\n".encode())
        chunks.append(content + b"\r\n")
    chunks.append(f"--{boundary}--\r\n".encode())
    return b"".join(chunks), f"multipart/form-data; boundary={boundary}"


def request(
    method,
    url,
    token=None,
    form=None,
    multipart=None,
    headers=None,
    ok=(200,),
    timeout=45,
    retries=3,
):
    data = None
    hdrs = {"Accept": "application/json", "User-Agent": "FediStage-Probe/1.2 (+docs/proben/gespraech.md)"}
    if headers:
        hdrs.update(headers)
    if token:
        hdrs["Authorization"] = f"Bearer {token}"
    if form is not None:
        pairs = []
        for key, value in form.items():
            if value is None:
                continue
            if isinstance(value, (list, tuple)):
                pairs.extend((f"{key}[]", str(item)) for item in value)
            else:
                pairs.append((key, str(value)))
        data = urllib.parse.urlencode(pairs).encode()
        hdrs["Content-Type"] = "application/x-www-form-urlencoded"
    elif multipart is not None:
        fields, files = multipart
        data, ctype = encode_multipart(fields, files)
        hdrs["Content-Type"] = ctype
    elif method in ("POST", "PUT", "PATCH"):
        data = b""

    req = urllib.request.Request(url, data=data, headers=hdrs, method=method)
    for attempt in range(retries + 1):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                status = resp.status
                resp_headers = {k.lower(): v for k, v in resp.headers.items()}
                raw = resp.read()
        except urllib.error.HTTPError as exc:
            status = exc.code
            resp_headers = {k.lower(): v for k, v in exc.headers.items()}
            raw = exc.read()
        except urllib.error.URLError as exc:
            if attempt < retries:
                time.sleep(2 + attempt * 2)
                continue
            raise HttpError(f"{method} {url} nicht erreichbar: {exc.reason}") from exc

        parsed = None
        if raw:
            try:
                parsed = json.loads(raw.decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError):
                parsed = raw.decode("utf-8", "replace")

        if status in ok:
            return status, resp_headers, parsed
        if status == 429 and attempt < retries:
            retry_after = resp_headers.get("retry-after", "5")
            try:
                wait = float(retry_after)
            except ValueError:
                wait = 5.0
            time.sleep(min(max(wait, 1), 60))
            continue
        detail = ""
        if isinstance(parsed, dict) and "error" in parsed:
            detail = f": {parsed['error']}"
        elif isinstance(parsed, str):
            detail = f": {parsed[:200]}"
        raise HttpError(f"{method} {url} → HTTP {status}{detail}", status=status)

    raise HttpError(f"{method} {url}: keine Antwort nach {retries + 1} Versuchen")


def get_json(base, path, token=None, ok=(200,)):
    return request("GET", base + path, token=token, ok=ok)


def instance_info(base):
    for path in ("/api/v2/instance", "/api/v1/instance"):
        try:
            _, _, data = get_json(base, path)
            if isinstance(data, dict):
                return {
                    "title": data.get("title"),
                    "version": data.get("version"),
                    "source_url": data.get("source_url"),
                    "identifier": data.get("identifier"),
                }
        except HttpError:
            continue
    return {"title": None, "version": None}


def verify_account(base, token):
    try:
        _, _, data = get_json(base, "/api/v1/accounts/verify_credentials", token=token)
    except HttpError as exc:
        if exc.status == 401:
            raise ProbeError(
                f"Token für {base} wurde abgelehnt (HTTP 401). Bitte Token und Leserechte prüfen."
            ) from exc
        if exc.status == 403:
            raise ProbeError(
                f"Token für {base} darf die Identität nicht lesen (HTTP 403). Benötigt wird read:accounts bzw. read."
            ) from exc
        raise
    if not isinstance(data, dict) or "id" not in data:
        raise ProbeError(f"Unerwartete Antwort von /api/v1/accounts/verify_credentials auf {base}")
    return {
        "id": str(data["id"]),
        "acct": data.get("acct"),
        "username": data.get("username"),
        "url": (data.get("url") or "").rstrip("/"),
        "uri": data.get("uri"),
    }


def load_state(state_dir):
    state_dir.mkdir(parents=True, exist_ok=True)
    os.chmod(state_dir, 0o700)
    path = state_dir / "state.json"
    if path.exists():
        state = json.loads(path.read_text(encoding="utf-8"))
        if state.get("cleaned_at"):
            archived = state_dir / f"state-{state.get('run_id', 'old')}.json"
            os.replace(path, archived)
            log(f"Letzter Lauf war aufgeräumt; alter Zustand liegt unter {archived}.")
        else:
            return state
    state = {
        "version": 1,
        "run_id": "fs12-" + secrets.token_hex(3),
        "created_at": now_iso(),
        "identity": {},
        "instances": {},
        "steps": {},
        "uploads": {},
        "resolved": {},
        "reactions": {},
        "context_polls": [],
        "notes": [],
    }
    save_state(state_dir, state)
    return state


def save_state(state_dir, state):
    path = state_dir / "state.json"
    tmp = state_dir / "state.json.tmp"
    tmp.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")
    os.chmod(tmp, 0o600)
    os.replace(tmp, path)


def validate_identity(creds, state, state_dir):
    identity = {}
    instances = {}
    for role in ROLES:
        base = creds[role]["base"]
        acct = verify_account(base, creds[role]["token"])
        if not acct.get("url"):
            raise ProbeError(f"Profiladresse für {role} auf {base} fehlt in der API-Antwort.")
        identity[role] = {"base": base, **acct}
        if base not in instances:
            instances[base] = instance_info(base)

    hosts = {role: urllib.parse.urlparse(creds[role]["base"]).netloc.lower() for role in ROLES}
    if hosts["lea"] == hosts["sam"]:
        raise ProbeError("Lea und Sam müssen auf zwei unabhängigen Servern liegen (verschiedene Hostnamen).")
    if hosts["jo"] == hosts["lea"]:
        raise ProbeError("Jo muss auf einem anderen Server als Lea sein, damit die Probe über Servergrenzen geht.")
    profile_urls = [identity[role]["url"] for role in ROLES]
    if len(set(profile_urls)) != len(profile_urls):
        raise ProbeError("Die drei Testkonten müssen verschieden sein.")
    warnings = []
    if hosts["jo"] == hosts["sam"]:
        warnings.append(
            "Jo nutzt denselben Server wie Sam. Die Probe umfasst damit zwei Server; ein dritter Server ist aussagekräftiger."
        )

    previous = state.get("identity") or {}
    if previous:
        for role in ROLES:
            old = previous.get(role, {})
            new = identity[role]
            if old.get("base") != new["base"] or old.get("url") != new["url"]:
                raise ProbeError(
                    f"Der Zustandsordner gehört zu einem anderen Konto für {role} ({old.get('acct')}@{old.get('base')}). "
                    "Bitte einen anderen --state-dir verwenden oder den alten Zustand aufräumen."
                )
    else:
        state["identity"] = identity
        state["instances"] = instances
        state.setdefault("notes", []).extend(warnings)
        save_state(state_dir, state)
    return identity, instances, warnings


def resolve_status(base, token, uri, deadline_seconds=90, what=""):
    """Resolve a remote status URI on the given home server and return the local view."""
    query = urllib.parse.urlencode({"q": uri, "type": "statuses", "resolve": "true", "limit": 5})
    path = "/api/v2/search?" + query
    deadline = time.monotonic() + deadline_seconds
    announced = False
    while True:
        try:
            _, _, data = get_json(base, path, token=token)
        except HttpError as exc:
            if exc.status in (401, 403):
                raise ProbeError(
                    f"Suche auf {base} verweigert ({exc.status}). Benötigt wird read:search bzw. read. "
                    f"Gesucht wurde {uri} ({what})."
                ) from exc
            raise
        statuses = (data or {}).get("statuses", []) if isinstance(data, dict) else []
        for status in statuses:
            if status.get("uri") == uri:
                return status
        if time.monotonic() >= deadline:
            raise ProbeError(
                f"{uri} ({what}) wurde auf {base} nicht gefunden oder konnte nicht geladen werden. "
                "Prüfen: Serverföderation, Sichtbarkeit, Testkonten und Leserechte des Tokens."
            )
        if not announced:
            log(f"  warte, bis {base} {uri} kennt …")
            announced = True
        time.sleep(3)


def resolved_id(creds, state, state_dir, actor, target_step):
    step = state["steps"][target_step]
    uri = step["uri"]
    cache_key = f"{actor}|{uri}"
    if cache_key in state.get("resolved", {}):
        return state["resolved"][cache_key]
    view = resolve_status(
        creds[actor]["base"],
        creds[actor]["token"],
        uri,
        what=f"{target_step} für {actor}",
    )
    local_id = str(view["id"])
    if view.get("uri") != uri:
        raise ProbeError(f"Aufgelöster Beitrag auf {creds[actor]['base']} hat eine andere URI als erwartet.")
    state.setdefault("resolved", {})[cache_key] = local_id
    save_state(state_dir, state)
    return local_id


def upload_slide_image(creds, state, state_dir, run_id, image_path):
    upload = state.setdefault("uploads", {}).get("slide")
    if upload:
        return upload
    if not image_path.is_file():
        raise ProbeError(f"Testbild nicht gefunden: {image_path}")
    content = image_path.read_bytes()
    content_type = mimetypes.guess_type(str(image_path))[0] or "image/png"
    alt_text = (
        f"Testbild zu Folie 17: grüner Bogen über Dächern, Polarlicht (synthetisch, FediStage-Test {run_id})"
    )
    base = creds["lea"]["base"]
    status, _, data = request(
        "POST",
        base + "/api/v2/media",
        token=creds["lea"]["token"],
        multipart=(
            {"description": alt_text},
            {"file": (image_path.name, content_type, content)},
        ),
        ok=(200, 202),
        timeout=90,
    )
    if status == 202 or not (isinstance(data, dict) and data.get("url")):
        media_id = str(data["id"])
        deadline = time.monotonic() + 90
        while True:
            _, _, media = get_json(base, f"/api/v1/media/{media_id}", token=creds["lea"]["token"], ok=(200, 206))
            if isinstance(media, dict) and media.get("url"):
                data = media
                break
            if time.monotonic() >= deadline:
                raise ProbeError("Bildverarbeitung beim Heimdienst hat 90 s nicht abgeschlossen.")
            time.sleep(2)
    if not isinstance(data, dict) or not data.get("id") or not data.get("url"):
        raise ProbeError("Medien-Upload lieferte keine verwertbare Kennung oder URL.")
    if data.get("description") != alt_text:
        raise ProbeError("Der Heimdienst hat den Alternativtext nicht unverändert übernommen.")
    upload = {
        "id": str(data["id"]),
        "url": data.get("url"),
        "description": alt_text,
        "content_type": content_type,
        "bytes": len(content),
        "base": base,
    }
    state["uploads"]["slide"] = upload
    save_state(state_dir, state)
    return upload


def post_status(creds, state, state_dir, step, run_id, image_path):
    existing = state["steps"].get(step)
    if existing and existing.get("uri"):
        return existing
    owner = STEP_OWNER[step]
    base = creds[owner]["base"]
    token = creds[owner]["token"]
    identity = state["identity"][owner]
    parent_step = PARENT_STEP[step]
    parent = state["steps"].get(parent_step) if parent_step else None

    texts = {
        "main": f"[FediStage-Test 1.2 {run_id}] Licht über dem Hackspace – Fassung 1 (synthetisch)\n{TALK_LINK}",
        "slide_reply": f"[FediStage-Test 1.2 {run_id}] Folie 17 von 20 · Fassung 1 – Polarlicht (synthetisch)\n{SLIDE_LINK}",
        "sam_question": f"[FediStage-Test 1.2 {run_id}] War das wirklich mit bloßem Auge sichtbar?",
        "lea_answer": f"[FediStage-Test 1.2 {run_id}] Ja, aber viel blasser. Schau mal ab 12:43.",
        "sam_followup": f"[FediStage-Test 1.2 {run_id}] Jetzt sehe ich den Unterschied.",
        "jo_answer": f"[FediStage-Test 1.2 {run_id}] Vom Hof aus ging es auch!",
    }

    media_ids = None
    if step == "slide_reply":
        if parent is None:
            raise ProbeError("Der Hauptbeitrag muss vor der Bildantwort existieren.")
        upload = upload_slide_image(creds, state, state_dir, run_id, image_path)
        media_ids = [upload["id"]]
    elif parent_step:
        if not parent or not parent.get("uri"):
            raise ProbeError(f"Elternbeitrag {parent_step} fehlt für {step}.")
        if owner == "lea" and parent_step == "main":
            parent_local_id = str(parent["id"])
        else:
            parent_local_id = resolved_id(creds, state, state_dir, owner, parent_step)

    if media_ids:
        parent_local_id = str(parent["id"])

    entry = state["steps"].setdefault(step, {})
    if not entry.get("idempotency_key"):
        entry["idempotency_key"] = str(uuid.uuid4())
        save_state(state_dir, state)

    form = {
        "status": texts[step],
        "visibility": "public",
        "language": "de",
    }
    if parent_step:
        form["in_reply_to_id"] = parent_local_id
    if media_ids:
        form["media_ids"] = media_ids

    log(f"→ {STEP_LABELS[step]} als {identity['acct']}@{urllib.parse.urlparse(base).hostname} …")
    _, _, data = request(
        "POST",
        base + "/api/v1/statuses",
        token=token,
        form=form,
        headers={"Idempotency-Key": entry["idempotency_key"]},
        ok=(200,),
    )
    if not isinstance(data, dict) or not data.get("uri") or not data.get("id"):
        raise ProbeError(f"Beitrag {step} wurde nicht wie erwartet angelegt.")
    if data.get("visibility") != "public":
        raise ProbeError(f"Beitrag {step} ist nicht öffentlich (visibility={data.get('visibility')}).")
    if str(data["account"]["id"]) != str(identity["id"]):
        raise ProbeError(f"Beitrag {step} wurde unter einem anderen Konto angelegt als erwartet.")
    if parent_step and str(data.get("in_reply_to_id")) != str(parent_local_id):
        raise ProbeError(
            f"Beitrag {step} verweist auf einen anderen Elternbeitrag als gesendet "
            f"(erwartet {parent_local_id}, erhalten {data.get('in_reply_to_id')})."
        )
    if step == "slide_reply":
        attachments = data.get("media_attachments") or []
        if len(attachments) != 1 or attachments[0].get("type") != "image":
            raise ProbeError("Die Bildantwort enthält nicht genau ein Bild.")
        if attachments[0].get("description") != state["uploads"]["slide"]["description"]:
            raise ProbeError("Der Alternativtext der Bildantwort stimmt nicht mit dem Upload überein.")
        if SLIDE_LINK not in (data.get("content") or ""):
            raise ProbeError("Der Festlink fehlt in der Bildantwort.")

    record = {
        "step": step,
        "label": STEP_LABELS[step],
        "owner": owner,
        "author_acct": identity["acct"],
        "base": base,
        "id": str(data["id"]),
        "uri": data["uri"],
        "url": data.get("url"),
        "visibility": data.get("visibility"),
        "parent_step": parent_step,
        "parent_uri": parent["uri"] if parent else None,
        "in_reply_to_id": str(data["in_reply_to_id"]) if data.get("in_reply_to_id") else None,
        "idempotency_key": entry["idempotency_key"],
        "created_at": data.get("created_at"),
        "media_description": (
            data["media_attachments"][0].get("description") if data.get("media_attachments") else None
        ),
        "media_type": (
            data["media_attachments"][0].get("type") if data.get("media_attachments") else None
        ),
    }
    state["steps"][step] = record
    save_state(state_dir, state)
    log(f"  angelegt: {record['uri']}")
    return record


def apply_reaction(creds, state, state_dir, key, actor, action, target_step):
    done = state["reactions"].get(key)
    if done and done.get("ok"):
        return done
    target = state["steps"][target_step]
    local_id = resolved_id(creds, state, state_dir, actor, target_step)
    base = creds[actor]["base"]
    endpoint = "favourite" if action == "favourite" else "reblog"
    url = f"{base}/api/v1/statuses/{urllib.parse.quote(local_id)}/{endpoint}"
    log(f"→ {action}: {actor} an {STEP_LABELS[target_step]} …")
    _, _, data = request("POST", url, token=creds[actor]["token"], form={}, ok=(200,))
    ok = False
    if isinstance(data, dict):
        if action == "favourite":
            ok = bool(data.get("favourited"))
        else:
            ok = bool(data.get("reblogged"))
    record = {
        "key": key,
        "actor": actor,
        "action": action,
        "target_step": target_step,
        "target_uri": target["uri"],
        "local_id": local_id,
        "ok": ok,
        "at": now_iso(),
    }
    state["reactions"][key] = record
    save_state(state_dir, state)
    if not ok:
        raise ProbeError(
            f"{action} für {actor} am Zielbeitrag wurde nicht bestätigt (Antwort ohne Bestätigungsfeld)."
        )
    return record


def fetch_status_view(base, status_id, token=None):
    """Fetch a status publicly; fall back to the presenter token if the server requires auth."""
    try:
        _, _, data = get_json(base, f"/api/v1/statuses/{urllib.parse.quote(status_id)}")
        return data, "anonymous"
    except HttpError as exc:
        if exc.status in (401, 403) and token:
            _, _, data = get_json(base, f"/api/v1/statuses/{urllib.parse.quote(status_id)}", token=token)
            return data, "lea_token"
        raise


def fetch_context_view(base, main_id, token=None):
    try:
        _, headers, data = get_json(base, f"/api/v1/statuses/{urllib.parse.quote(main_id)}/context")
        return headers, data, "anonymous"
    except HttpError as exc:
        if exc.status in (401, 403) and token:
            _, headers, data = request(
                "GET",
                f"{base}/api/v1/statuses/{urllib.parse.quote(main_id)}/context",
                token=token,
            )
            return headers, data, "lea_token"
        raise


def parse_async_refresh(header):
    if not header:
        return {}
    result = {}
    for key in ("retry", "result_count"):
        match = re.search(rf"{key}=(\d+)", header)
        if match:
            result[key] = int(match.group(1))
    return result


def summarize_context(context, main_status, steps, origin_base):
    """Reduce API responses to stable, comparable fields."""
    steps_by_uri = {record["uri"]: step for step, record in steps.items()}
    descendants = context.get("descendants") or []
    ancestors = context.get("ancestors") or []
    present = []
    duplicates = {}
    items = {}
    uri_counts = {}
    for item in descendants:
        uri = item.get("uri")
        uri_counts[uri] = uri_counts.get(uri, 0) + 1
        step = steps_by_uri.get(uri)
        if step:
            present.append(step)
            items[step] = {
                "id": str(item.get("id")),
                "uri": uri,
                "in_reply_to_id": str(item["in_reply_to_id"]) if item.get("in_reply_to_id") else None,
                "visibility": item.get("visibility"),
                "account_url": (item.get("account") or {}).get("url"),
                "account_acct": (item.get("account") or {}).get("acct"),
                "favourites_count": item.get("favourites_count"),
                "reblogs_count": item.get("reblogs_count"),
                "content": item.get("content"),
                "media_attachments": item.get("media_attachments") or [],
            }
    for uri, count in uri_counts.items():
        if count > 1:
            duplicates[uri] = count
    main_summary = None
    if isinstance(main_status, dict):
        main_summary = {
            "id": str(main_status.get("id")),
            "uri": main_status.get("uri"),
            "favourites_count": main_status.get("favourites_count"),
            "reblogs_count": main_status.get("reblogs_count"),
            "visibility": main_status.get("visibility"),
            "account_url": (main_status.get("account") or {}).get("url"),
        }
    return {
        "descendants_count": len(descendants),
        "ancestors_count": len(ancestors),
        "present": present,
        "missing": [step for step in STEPS if step != "main" and step not in items],
        "items": items,
        "duplicates": duplicates,
        "main": main_summary,
        "unknown_descendants": len([item for item in descendants if item.get("uri") not in steps_by_uri]),
    }


def conditions_met(snapshot, expected_steps, need_counts=False):
    if not expected_steps.issubset(set(snapshot["present"])):
        return False
    if not need_counts:
        return True
    main = snapshot.get("main") or {}
    if main.get("favourites_count", 0) < 2 or main.get("reblogs_count", 0) < 2:
        return False
    for step, minimums in EXPECTED_MINIMUMS.items():
        if step == "main":
            continue
        item = snapshot["items"].get(step)
        if not item:
            return False
        for field, value in minimums.items():
            if (item.get(field) or 0) < value:
                return False
    return True


def poll_origin(
    creds,
    state,
    state_dir,
    wait_seconds,
    interval,
    expected_steps,
    need_counts=False,
    phase="content",
):
    base = creds["lea"]["base"]
    main = state["steps"]["main"]
    token = creds["lea"]["token"]
    deadline = time.monotonic() + max(wait_seconds, 0)
    last = None
    polls = []
    while True:
        headers, context, mode = fetch_context_view(base, main["id"], token=token)
        main_status, main_mode = fetch_status_view(base, main["id"], token=token)
        snapshot = summarize_context(context, main_status, state["steps"], base)
        header = headers.get("mastodon-async-refresh")
        refresh = parse_async_refresh(header)
        last = {
            "phase": phase,
            "at": now_iso(),
            "auth_mode": mode,
            "main_auth_mode": main_mode,
            "descendants_count": snapshot["descendants_count"],
            "present": snapshot["present"],
            "missing": snapshot["missing"],
            "main_counts": snapshot["main"],
            "async_refresh_header": header,
            "note": None if snapshot["unknown_descendants"] == 0 else f"{snapshot['unknown_descendants']} weitere Beiträge",
        }
        polls.append(last)
        state["context_polls"].append(last)
        if mode != "anonymous" or main_mode != "anonymous":
            state.setdefault("notes", []).append(
                f"{phase}: Öffentlicher Abruf ohne Token nicht möglich ({mode}/{main_mode}); mit Leas Token gelesen."
            )
        log(
            f"  [{phase}] Kontext: {snapshot['descendants_count']} Beiträge, vorhanden: "
            f"{', '.join(snapshot['present']) or '—'}"
            + (f", Async-Refresh: {header}" if header else "")
        )
        if conditions_met(snapshot, expected_steps, need_counts=need_counts):
            break
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            break
        sleep_for = interval
        if "retry" in refresh:
            sleep_for = max(sleep_for, min(refresh["retry"], 30))
        time.sleep(min(sleep_for, remaining))
    save_state(state_dir, state)
    return last, polls


def url_quote_id(value):
    return urllib.parse.quote(str(value))


def fetch_original(creds, step_record):
    owner = step_record["owner"]
    base = creds[owner]["base"]
    _, _, data = get_json(base, f"/api/v1/statuses/{url_quote_id(step_record['id'])}", token=creds[owner]["token"])
    return data


def original_parent_uri(creds, step_record, original):
    parent_id = original.get("in_reply_to_id")
    if not parent_id:
        return None
    owner = step_record["owner"]
    _, _, parent = get_json(
        creds[owner]["base"],
        f"/api/v1/statuses/{url_quote_id(parent_id)}",
        token=creds[owner]["token"],
    )
    return parent.get("uri")


def plain(html_text):
    text = re.sub(r"<[^>]+>", " ", html_text or "")
    return re.sub(r"\s+", " ", html.unescape(text)).strip()


def build_tree_lines(main_id, main_label, descendants, groups):
    """Render an indented tree from local IDs and in_reply_to_id values."""
    nodes = {}
    nodes[str(main_id)] = {"label": main_label, "created_at": "", "id": str(main_id)}
    for item in descendants:
        item_id = str(item.get("id"))
        parent = str(item["in_reply_to_id"]) if item.get("in_reply_to_id") else None
        uri = item.get("uri")
        acct = (item.get("account") or {}).get("acct")
        step = groups.get(uri)
        if step:
            label = f"{STEP_LABELS[step]} · @{acct}"
        else:
            label = f"weiterer Beitrag · @{acct} · {uri}"
        nodes[item_id] = {
            "label": label,
            "parent": parent,
            "created_at": item.get("created_at") or "",
            "id": item_id,
        }
    children = {}
    roots = []
    for node_id, node in nodes.items():
        parent = node.get("parent")
        if parent and parent in nodes:
            children.setdefault(parent, []).append(node_id)
        elif node_id == str(main_id):
            roots.append(node_id)
        else:
            node["label"] += " [Elternbeitrag nicht lokal vorhanden]"
            roots.append(node_id)
    for ids in children.values():
        ids.sort(key=lambda nid: (nodes[nid]["created_at"], nodes[nid]["id"]))
    lines = []
    visited = set()

    def walk(node_id, prefix, is_last, is_root=False):
        if node_id in visited:
            return
        visited.add(node_id)
        node = nodes[node_id]
        connector = "" if is_root else ("└─ " if is_last else "├─ ")
        lines.append(prefix + connector + node["label"])
        kids = children.get(node_id, [])
        next_prefix = prefix if is_root else prefix + ("   " if is_last else "│  ")
        for idx, kid in enumerate(kids):
            walk(kid, next_prefix, idx == len(kids) - 1)

    for idx, root in enumerate(roots):
        walk(root, "", idx == len(roots) - 1, is_root=(str(root) == str(main_id)))
    for node_id, node in nodes.items():
        if node_id not in visited:
            lines.append(f"{node_id}: {node['label']} [Zyklus oder nicht erreichbar]")
    return lines


def perform_checks(creds, state, final_snapshot, context_mode, main_mode, originals, home_parents):
    steps = state["steps"]
    checks = []
    items = final_snapshot["items"]
    origin_base = creds["lea"]["base"]

    def add(name, ok, detail=""):
        checks.append({"name": name, "ok": bool(ok), "detail": detail})

    present = (["main"] if final_snapshot.get("main") else []) + [step for step in STEPS if step != "main" and step in items]
    missing = [STEP_LABELS[step] for step in STEPS if step not in present]
    add(
        "Hauptbeitrag und alle fünf Antworten erscheinen im öffentlichen Verlauf des Ursprungsservers",
        len(present) == len(STEPS),
        "fehlend: " + ", ".join(missing) if missing else "alle vorhanden",
    )
    add(
        "Kein Beitrag erscheint doppelt",
        not final_snapshot["duplicates"],
        json.dumps(final_snapshot["duplicates"], ensure_ascii=False) if final_snapshot["duplicates"] else "keine Dubletten",
    )

    # Parent relations from the origin context, using local IDs.
    local_to_uri = {final_snapshot["main"]["id"]: steps["main"]["uri"]}
    for step, item in items.items():
        local_to_uri[item["id"]] = item["uri"]
    parent_errors = []
    for step in STEPS:
        if step == "main":
            continue
        expected_parent_uri = steps[PARENT_STEP[step]]["uri"]
        if step not in items:
            parent_errors.append(f"{STEP_LABELS[step]}: fehlt")
            continue
        item = items[step]
        observed_parent_uri = local_to_uri.get(item["in_reply_to_id"])
        if observed_parent_uri != expected_parent_uri:
            parent_errors.append(
                f"{STEP_LABELS[step]}: erwartet {PARENT_STEP[step]}, gefunden {observed_parent_uri or 'unbekannt'}"
            )
        if home_parents.get(step) != expected_parent_uri:
            parent_errors.append(
                f"{STEP_LABELS[step]}: Original auf Heimserver verweist auf {home_parents.get(step) or 'unbekannt'}"
            )
    add(
        "Elternbezüge stimmen im Verlauf und in den Originalen überein",
        not parent_errors,
        "; ".join(parent_errors) if parent_errors else "alle direkten Vorgänger stimmen",
    )

    identity_errors = []
    visibility_errors = []
    for step in ("slide_reply", "sam_question", "lea_answer", "sam_followup", "jo_answer"):
        item = items.get(step)
        original = originals.get(step)
        if not item or not original:
            identity_errors.append(f"{STEP_LABELS[step]}: nicht vergleichbar")
            continue
        if (item.get("account_url") or "").rstrip("/") != (original.get("account_url") or "").rstrip("/"):
            identity_errors.append(
                f"{STEP_LABELS[step]}: Urheber {item.get('account_url')} ≠ {original.get('account_url')}"
            )
        if item.get("visibility") != "public" or original.get("visibility") != "public":
            visibility_errors.append(f"{STEP_LABELS[step]}")
    identity_detail = "; ".join(
        identity_errors + ([f"nicht öffentlich: {', '.join(visibility_errors)}"] if visibility_errors else [])
    )
    add(
        "Urheber und öffentliche Sichtbarkeit stimmen mit den Originalen überein",
        not identity_errors and not visibility_errors,
        identity_detail or "alle sichtbaren Beiträge öffentlich und mit passendem Urheber",
    )

    slide_item = items.get("slide_reply")
    slide_ok = bool(
        slide_item
        and slide_item.get("media_attachments")
        and slide_item["media_attachments"][0].get("type") == "image"
        and slide_item["media_attachments"][0].get("description") == state["uploads"]["slide"]["description"]
        and SLIDE_LINK in (slide_item.get("content") or "")
    )
    add(
        "Bildantwort zeigt das Bild mit Alternativtext und Festlink",
        slide_ok,
        "Bild, Beschreibung und Link im Verlauf geprüft" if slide_ok else "Bild, Alternativtext oder Link fehlt im Verlauf",
    )

    anonymous_ok = context_mode == "anonymous" and main_mode == "anonymous"
    add(
        "Ursprungsserver liefert den Kontext ohne Token",
        anonymous_ok,
        "anonym gelesen" if anonymous_ok else f"nur mit Token lesbar (Kontext: {context_mode}, Beitrag: {main_mode})",
    )

    # Reaction counts: origin view versus each original.
    reaction_rows = {}
    count_errors = []
    main_origin = final_snapshot.get("main") or {}
    main_home = originals["main"]
    reaction_rows["main"] = {
        "origin": {
            "favourites_count": main_origin.get("favourites_count"),
            "reblogs_count": main_origin.get("reblogs_count"),
        },
        "home": {
            "favourites_count": main_home.get("favourites_count"),
            "reblogs_count": main_home.get("reblogs_count"),
        },
        "expected_min": EXPECTED_MINIMUMS["main"],
    }
    for field, need in EXPECTED_MINIMUMS["main"].items():
        have = main_origin.get(field) or 0
        if have < need:
            count_errors.append(f"Hauptbeitrag {field}: {have} < erwartet {need}")
    if (
        main_origin.get("favourites_count") != main_home.get("favourites_count")
        or main_origin.get("reblogs_count") != main_home.get("reblogs_count")
    ):
        count_errors.append("Hauptbeitrag: Ursprungssicht und Original weichen voneinander ab")
    for step in ("slide_reply", "sam_question", "lea_answer", "sam_followup", "jo_answer"):
        item = items.get(step)
        original = originals.get(step)
        if not item or not original:
            count_errors.append(f"{STEP_LABELS[step]}: Reaktionen nicht vergleichbar (Beitrag fehlt)")
            reaction_rows[step] = {"origin": None, "home": None, "expected_min": EXPECTED_MINIMUMS.get(step, {})}
            continue
        origin_counts = {
            "favourites_count": item.get("favourites_count"),
            "reblogs_count": item.get("reblogs_count"),
        }
        home_counts = {
            "favourites_count": original.get("favourites_count"),
            "reblogs_count": original.get("reblogs_count"),
        }
        reaction_rows[step] = {
            "origin": origin_counts,
            "home": home_counts,
            "expected_min": EXPECTED_MINIMUMS.get(step, {}),
        }
        if origin_counts != home_counts:
            count_errors.append(
                f"{STEP_LABELS[step]}: Ursprung {origin_counts} ≠ Original {home_counts}"
            )
        for field, need in EXPECTED_MINIMUMS.get(step, {}).items():
            have = origin_counts.get(field) or 0
            if have < need:
                count_errors.append(f"{STEP_LABELS[step]} {field}: {have} < erwartet {need}")
    add(
        "Likes und Boosts am Vortrag stimmen mit den Originalen überein",
        not any(error.startswith("Hauptbeitrag") for error in count_errors),
        "; ".join(error for error in count_errors if error.startswith("Hauptbeitrag"))
        or f"gefunden: {main_origin.get('favourites_count')} Likes, {main_origin.get('reblogs_count')} Boosts",
    )
    comment_errors = [error for error in count_errors if not error.startswith("Hauptbeitrag")]
    add(
        "Kommentarreaktionen stimmen mit den Originalen überein",
        not comment_errors,
        "; ".join(comment_errors) if comment_errors else "alle verfügbaren Zählungen stimmen überein",
    )

    return checks, reaction_rows


def write_report(state_dir, report):
    json_path = state_dir / "report.json"
    json_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    os.chmod(json_path, 0o600)

    lines = []
    lines.append(f"# FediStage-Probe 1.2 – Bericht {report['run_id']}")
    lines.append("")
    lines.append(f"- Zeitpunkt: {report['finished_at']}")
    lines.append(f"- Ergebnis: **{report['result']}**")
    lines.append("")
    lines.append("## Beteiligte")
    lines.append("")
    for role in ROLES:
        info = report["accounts"][role]
        lines.append(f"- {ROLE_LABELS[role]}: `@{info['acct']}` auf `{info['base']}`")
    lines.append("")
    lines.append("## Server")
    lines.append("")
    for base, info in report["servers"].items():
        lines.append(f"- `{base}`: {info.get('title') or '—'} · Version {info.get('version') or 'unbekannt'}")
    lines.append("")
    if report["warnings"]:
        lines.append("## Hinweise")
        lines.append("")
        for warning in report["warnings"]:
            lines.append(f"- {warning}")
        lines.append("")
    lines.append("## Beiträge")
    lines.append("")
    lines.append("| Rolle | verfasst von | Server | Beitrag |")
    lines.append("|---|---|---|---|")
    for step in STEPS:
        post = report["posts"][step]
        lines.append(
            f"| {post['label']} | @{post['author_acct']} | {urllib.parse.urlparse(post['base']).hostname} | {post['url'] or post['uri']} |"
        )
    lines.append("")
    lines.append("## Baum im öffentlichen Verlauf des Ursprungsservers")
    lines.append("")
    lines.append("```text")
    lines.extend(report["tree_lines"])
    lines.append("```")
    lines.append("")
    lines.append("## Prüfungen")
    lines.append("")
    for check in report["checks"]:
        mark = "OK" if check["ok"] else "FEHLER"
        detail = f" – {check['detail']}" if check["detail"] else ""
        lines.append(f"- **{mark}** {check['name']}{detail}")
    lines.append("")
    lines.append("## Reaktionen: Ursprungssicht und Originale")
    lines.append("")
    lines.append("| Rolle | Ursprung (Likes/Boosts) | Original (Likes/Boosts) | erwartet mind. |")
    lines.append("|---|---|---|---|")
    for step in STEPS:
        row = report["reaction_counts"].get(step)
        if not row or not row.get("origin") or not row.get("home"):
            lines.append(f"| {STEP_LABELS[step]} | fehlt | fehlt | {row.get('expected_min', {}) if row else ''} |")
            continue
        origin = row["origin"]
        home = row["home"]
        expected = row.get("expected_min") or {}
        expected_text = ", ".join(f"{k.replace('_count', '')}≥{v}" for k, v in expected.items()) or "—"
        lines.append(
            f"| {STEP_LABELS[step]} | {origin.get('favourites_count')}/{origin.get('reblogs_count')} | "
            f"{home.get('favourites_count')}/{home.get('reblogs_count')} | {expected_text} |"
        )
    lines.append("")
    lines.append("## Abrufe des öffentlichen Kontexts")
    lines.append("")
    lines.append("| Phase | Zeit | ohne Token | Beiträge | vorhanden | Async-Refresh |")
    lines.append("|---|---|---|---|---|---|")
    for poll in report["polls"]:
        lines.append(
            f"| {poll['phase']} | {poll['at']} | {'ja' if poll['auth_mode'] == 'anonymous' else 'nein'} | "
            f"{poll['descendants_count']} | {', '.join(poll['present']) or '—'} | {poll.get('async_refresh_header') or '—'} |"
        )
    lines.append("")
    lines.append("## Grenzen")
    lines.append("")
    lines.append(
        "Der Bericht zeigt den Stand beim Abruf. Öffentliche Zählungen können auf Servern unterschiedlich "
        "aktuell sein; fehlende Beiträge oder abweichende Zählungen sind Befunde, keine Messfehler. "
        "Die Testbeiträge bleiben öffentlich, bis sie mit `--cleanup` entfernt werden."
    )
    lines.append("")
    md_path = state_dir / "report.md"
    md_path.write_text("\n".join(lines), encoding="utf-8")
    os.chmod(md_path, 0o600)
    return json_path, md_path


def run_probe(args):
    state_dir = Path(args.state_dir)
    image_path = Path(args.image)
    creds = load_credentials()
    state = load_state(state_dir)
    identity, instances, warnings = validate_identity(creds, state, state_dir)
    run_id = state["run_id"]
    log(f"Lauf {run_id} · Zustand: {state_dir}")
    for warning in warnings:
        log("Hinweis: " + warning)

    expected_steps = set(STEPS) - {"main"}
    # 1. Create the conversation in the exact order the story describes.
    log("\n1) Gespräch anlegen")
    for step in STEPS:
        post_status(creds, state, state_dir, step, run_id, image_path)

    # 2. Wait until the origin server returns all public contributions.
    log("\n2) Öffentlichen Verlauf am Ursprungsserver beobachten")
    poll_origin(creds, state, state_dir, args.wait, args.poll_interval, expected_steps, need_counts=False, phase="Beiträge")

    # 3. Apply likes and boosts through the actors' home servers.
    log("\n3) Reaktionen setzen")
    for key, actor, action, target_step in REACTIONS:
        apply_reaction(creds, state, state_dir, key, actor, action, target_step)

    # 4. Wait for reaction counts on the origin.
    log("\n4) Reaktionen im öffentlichen Verlauf abwarten")
    poll_origin(creds, state, state_dir, args.wait, args.poll_interval, expected_steps, need_counts=True, phase="Reaktionen")

    # 5. Final comparison of origin view and home originals.
    log("\n5) Endstand mit den Originalen vergleichen")
    headers, context, context_mode = fetch_context_view(creds["lea"]["base"], state["steps"]["main"]["id"], token=creds["lea"]["token"])
    main_status, main_mode = fetch_status_view(creds["lea"]["base"], state["steps"]["main"]["id"], token=creds["lea"]["token"])
    final_snapshot = summarize_context(context, main_status, state["steps"], creds["lea"]["base"])
    final_header = headers.get("mastodon-async-refresh")
    if final_header:
        final_snapshot["async_refresh_header"] = final_header
    final_poll = {
        "phase": "Endstand",
        "at": now_iso(),
        "auth_mode": context_mode,
        "main_auth_mode": main_mode,
        "descendants_count": final_snapshot["descendants_count"],
        "present": final_snapshot["present"],
        "missing": final_snapshot["missing"],
        "main_counts": final_snapshot["main"],
        "async_refresh_header": final_header,
        "note": None if final_snapshot["unknown_descendants"] == 0 else f"{final_snapshot['unknown_descendants']} weitere Beiträge",
    }
    state["context_polls"].append(final_poll)
    save_state(state_dir, state)

    originals = {}
    home_parents = {}
    for step in STEPS:
        original = fetch_original(creds, state["steps"][step])
        originals[step] = {
            "id": str(original.get("id")),
            "uri": original.get("uri"),
            "url": original.get("url"),
            "in_reply_to_id": str(original["in_reply_to_id"]) if original.get("in_reply_to_id") else None,
            "visibility": original.get("visibility"),
            "account_url": (original.get("account") or {}).get("url"),
            "account_acct": (original.get("account") or {}).get("acct"),
            "favourites_count": original.get("favourites_count"),
            "reblogs_count": original.get("reblogs_count"),
            "content_plain": plain(original.get("content")),
            "media_description": (
                (original.get("media_attachments") or [{}])[0].get("description") if original.get("media_attachments") else None
            ),
        }
        if step != "main":
            home_parents[step] = original_parent_uri(creds, state["steps"][step], original)

    checks, reaction_rows = perform_checks(
        creds, state, final_snapshot, context_mode, main_mode, originals, home_parents
    )
    passed = all(check["ok"] for check in checks)

    steps_by_uri = {record["uri"]: step for step, record in state["steps"].items()}
    main_label = f"{STEP_LABELS['main']} · @{state['identity']['lea']['acct']}"
    tree_lines = build_tree_lines(
        state["steps"]["main"]["id"], main_label, context.get("descendants") or [], steps_by_uri
    )

    report = {
        "run_id": run_id,
        "finished_at": now_iso(),
        "result": "PASS" if passed else "FAIL",
        "accounts": {
            role: {
                "acct": state["identity"][role]["acct"],
                "base": state["identity"][role]["base"],
                "profile_url": state["identity"][role]["url"],
            }
            for role in ROLES
        },
        "servers": instances,
        "warnings": [n for n in state.get("notes", []) if n],
        "posts": {step: state["steps"][step] for step in STEPS},
        "origin_context": {
            "context_auth_mode": context_mode,
            "main_auth_mode": main_mode,
            "anonymous_available": context_mode == "anonymous" and main_mode == "anonymous",
            "descendants_count": final_snapshot["descendants_count"],
            "missing": final_snapshot["missing"],
            "duplicates": final_snapshot["duplicates"],
            "unknown_descendants": final_snapshot["unknown_descendants"],
            "async_refresh_header": final_header,
        },
        "tree_lines": tree_lines,
        "checks": checks,
        "reaction_counts": reaction_rows,
        "originals": originals,
        "home_parent_uris": home_parents,
        "polls": state["context_polls"],
    }
    json_path, md_path = write_report(state_dir, report)
    log("")
    log(f"=== FediStage-Probe 1.2 · {run_id} ===")
    for base, info in instances.items():
        log(f"Server {base}: {info.get('title') or '—'} (Version {info.get('version') or 'unbekannt'})")
    log("Verlauf im Ursprungsserver:")
    for line in tree_lines:
        log("  " + line)
    log("Prüfungen:")
    for check in checks:
        mark = "OK  " if check["ok"] else "FEHL"
        log(f"  [{mark}] {check['name']} – {check['detail']}")
    log(f"Ergebnis: {'BESTANDEN' if passed else 'NICHT BESTANDEN'}")
    log(f"Bericht: {md_path} · {json_path}")
    log(
        "Die synthetischen Testbeiträge sind öffentlich und bleiben bis zum Aufräumen bestehen:\n"
        f"  python3 scripts/probe-conversation.py --cleanup --state-dir {state_dir}"
    )
    return 0 if passed else 1


def run_cleanup(args):
    state_dir = Path(args.state_dir)
    state_path = state_dir / "state.json"
    if not state_path.exists():
        raise ProbeError(f"Kein Zustand zum Aufräumen gefunden: {state_path}")
    state = json.loads(state_path.read_text(encoding="utf-8"))
    if state.get("cleaned_at"):
        log(f"Dieser Lauf wurde bereits aufgeräumt ({state['cleaned_at']}).")
        return 0
    steps = state.get("steps", {})
    needed = {STEP_OWNER[step] for step in STEPS if steps.get(step, {}).get("id")}
    missing_env = []
    for role in needed:
        url_key, token_key = ENV_KEYS[role]
        if not os.environ.get(url_key) or not os.environ.get(token_key):
            missing_env.append(token_key)
    if missing_env:
        raise ProbeError("Zum Aufräumen fehlen Umgebungsvariablen: " + ", ".join(missing_env))
    for role in needed:
        creds = {
            "base": normalize_base(os.environ[ENV_KEYS[role][0]], role),
            "token": os.environ[ENV_KEYS[role][1]].strip(),
        }
        expected = state["identity"][role]
        acct = verify_account(creds["base"], creds["token"])
        if acct["url"] != expected["url"] or creds["base"] != expected["base"]:
            raise ProbeError(
                f"Token für {role} gehört nicht zum gespeicherten Testkonto ({expected['acct']}@{expected['base']})."
            )
    results = []
    for step in reversed(STEPS):
        record = steps.get(step)
        if not record or not record.get("id"):
            continue
        role = record["owner"]
        base = normalize_base(os.environ[ENV_KEYS[role][0]], role)
        token = os.environ[ENV_KEYS[role][1]].strip()
        try:
            request(
                "DELETE",
                f"{base}/api/v1/statuses/{url_quote_id(record['id'])}?delete_media=true",
                token=token,
                ok=(200, 404),
            )
            results.append({"step": step, "deleted": True})
            log(f"gelöscht: {STEP_LABELS[step]}")
        except HttpError as exc:
            results.append({"step": step, "deleted": False, "error": str(exc)})
            log(f"nicht gelöscht: {STEP_LABELS[step]} – {exc}")
    state["cleaned_at"] = now_iso()
    state["cleanup_results"] = results
    save_state(state_dir, state)
    failed = [r for r in results if not r["deleted"]]
    if failed:
        log(f"{len(failed)} Beiträge konnten nicht gelöscht werden; Details im Zustand.")
        return 1
    log("Alle Testbeiträge wurden über die Heimserver gelöscht. Kopien auf fremden Servern können kurzzeitig nachhängen.")
    return 0


def parse_args(argv):
    parser = argparse.ArgumentParser(
        description="FediStage MVP-Prüfung 1.2: öffentliches Gespräch über zwei unabhängige Fediverse-Server prüfen.",
    )
    parser.add_argument("--state-dir", default=str(DEFAULT_STATE_DIR), help="Ordner für Zustand und Berichte (Standard: %(default)s)")
    parser.add_argument("--image", default=str(DEFAULT_IMAGE), help="Synthetisches Testbild für die Bildantwort")
    parser.add_argument("--wait", type=int, default=120, help="Maximale Wartezeit je Phase in Sekunden (Standard: 120)")
    parser.add_argument("--poll-interval", type=int, default=5, help="Abstand zwischen Kontextabrufen in Sekunden (Standard: 5)")
    parser.add_argument("--cleanup", action="store_true", help="Die in diesem Zustandsordner vermerkten Testbeiträge löschen")
    return parser.parse_args(argv)


def main(argv=None):
    args = parse_args(sys.argv[1:] if argv is None else argv)
    try:
        if args.cleanup:
            return run_cleanup(args)
        return run_probe(args)
    except ProbeError as exc:
        print(f"Fehler: {exc}", file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        print("\nAbgebrochen. Bereits angelegte Schritte sind im Zustand gespeichert; erneuter Aufruf setzt fort.", file=sys.stderr)
        return 130


if __name__ == "__main__":
    sys.exit(main())

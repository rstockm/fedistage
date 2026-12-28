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
ROLE_LABELS = {"lea": "Lea (speaker, origin server)", "sam": "Sam (other server)", "jo": "Jo (audience, further server)"}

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
    "main": "Main post (talk)",
    "slide_reply": "Image reply (slide 17)",
    "sam_question": "Sam's question",
    "lea_answer": "Lea's reply",
    "sam_followup": "Sam's follow-up",
    "jo_answer": "Jo's reply",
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
        raise ProbeError(f"A valid server URL (https://…) is missing for {role}.")
    if parsed.scheme == "https":
        pass
    elif parsed.scheme == "http" and parsed.hostname in ("localhost", "127.0.0.1", "::1"):
        pass
    else:
        raise ProbeError(f"Only HTTPS is allowed for {role}: {base}")
    if parsed.path not in ("", "/"):
        raise ProbeError(f"For {role}, please give only the server URL without a path: {base}")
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
            "Credentials are missing as environment variables: "
            + ", ".join(missing)
            + ".\nSee docs/proben/gespraech.md for the required tokens and scopes."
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
            raise HttpError(f"{method} {url} unreachable: {exc.reason}") from exc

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

    raise HttpError(f"{method} {url}: no response after {retries + 1} attempts")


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
                f"Token for {base} was rejected (HTTP 401). Please check the token and read scopes."
            ) from exc
        if exc.status == 403:
            raise ProbeError(
                f"Token for {base} may not read the identity (HTTP 403). read:accounts or read is required."
            ) from exc
        raise
    if not isinstance(data, dict) or "id" not in data:
        raise ProbeError(f"Unexpected response from /api/v1/accounts/verify_credentials on {base}")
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
            log(f"The last run had been cleaned up; the old state is at {archived}.")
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
            raise ProbeError(f"Profile address for {role} on {base} is missing from the API response.")
        identity[role] = {"base": base, **acct}
        if base not in instances:
            instances[base] = instance_info(base)

    hosts = {role: urllib.parse.urlparse(creds[role]["base"]).netloc.lower() for role in ROLES}
    if hosts["lea"] == hosts["sam"]:
        raise ProbeError("Lea and Sam must be on two independent servers (different hostnames).")
    if hosts["jo"] == hosts["lea"]:
        raise ProbeError("Jo must be on a different server than Lea so that the probe crosses server boundaries.")
    profile_urls = [identity[role]["url"] for role in ROLES]
    if len(set(profile_urls)) != len(profile_urls):
        raise ProbeError("The three test accounts must be different.")
    warnings = []
    if hosts["jo"] == hosts["sam"]:
        warnings.append(
            "Jo uses the same server as Sam. The probe therefore covers two servers; a third server is more meaningful."
        )

    previous = state.get("identity") or {}
    if previous:
        for role in ROLES:
            old = previous.get(role, {})
            new = identity[role]
            if old.get("base") != new["base"] or old.get("url") != new["url"]:
                raise ProbeError(
                    f"The state folder belongs to a different account for {role} ({old.get('acct')}@{old.get('base')}). "
                    "Please use a different --state-dir or clean up the old state."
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
                    f"Search on {base} refused ({exc.status}). read:search or read is required. "
                    f"Searched for {uri} ({what})."
                ) from exc
            raise
        statuses = (data or {}).get("statuses", []) if isinstance(data, dict) else []
        for status in statuses:
            if status.get("uri") == uri:
                return status
        if time.monotonic() >= deadline:
            raise ProbeError(
                f"{uri} ({what}) was not found on {base} or could not be loaded. "
                "Check: server federation, visibility, test accounts and read scopes of the token."
            )
        if not announced:
            log(f"  waiting until {base} knows {uri} …")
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
        what=f"{target_step} for {actor}",
    )
    local_id = str(view["id"])
    if view.get("uri") != uri:
        raise ProbeError(f"Resolved post on {creds[actor]['base']} has a different URI than expected.")
    state.setdefault("resolved", {})[cache_key] = local_id
    save_state(state_dir, state)
    return local_id


def upload_slide_image(creds, state, state_dir, run_id, image_path):
    upload = state.setdefault("uploads", {}).get("slide")
    if upload:
        return upload
    if not image_path.is_file():
        raise ProbeError(f"Test image not found: {image_path}")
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
                raise ProbeError("Image processing at the home service did not finish within 90 s.")
            time.sleep(2)
    if not isinstance(data, dict) or not data.get("id") or not data.get("url"):
        raise ProbeError("Media upload returned no usable ID or URL.")
    if data.get("description") != alt_text:
        raise ProbeError("The home service did not keep the alt text unchanged.")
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
            raise ProbeError("The main post must exist before the image reply.")
        upload = upload_slide_image(creds, state, state_dir, run_id, image_path)
        media_ids = [upload["id"]]
    elif parent_step:
        if not parent or not parent.get("uri"):
            raise ProbeError(f"Parent post {parent_step} is missing for {step}.")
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

    log(f"→ {STEP_LABELS[step]} as {identity['acct']}@{urllib.parse.urlparse(base).hostname} …")
    _, _, data = request(
        "POST",
        base + "/api/v1/statuses",
        token=token,
        form=form,
        headers={"Idempotency-Key": entry["idempotency_key"]},
        ok=(200,),
    )
    if not isinstance(data, dict) or not data.get("uri") or not data.get("id"):
        raise ProbeError(f"Post {step} was not created as expected.")
    if data.get("visibility") != "public":
        raise ProbeError(f"Post {step} is not public (visibility={data.get('visibility')}).")
    if str(data["account"]["id"]) != str(identity["id"]):
        raise ProbeError(f"Post {step} was created under a different account than expected.")
    if parent_step and str(data.get("in_reply_to_id")) != str(parent_local_id):
        raise ProbeError(
            f"Post {step} refers to a different parent post than sent "
            f"(expected {parent_local_id}, got {data.get('in_reply_to_id')})."
        )
    if step == "slide_reply":
        attachments = data.get("media_attachments") or []
        if len(attachments) != 1 or attachments[0].get("type") != "image":
            raise ProbeError("The image reply does not contain exactly one image.")
        if attachments[0].get("description") != state["uploads"]["slide"]["description"]:
            raise ProbeError("The alt text of the image reply does not match the upload.")
        if SLIDE_LINK not in (data.get("content") or ""):
            raise ProbeError("The permanent link is missing from the image reply.")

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
    log(f"  created: {record['uri']}")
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
    log(f"→ {action}: {actor} on {STEP_LABELS[target_step]} …")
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
            f"{action} for {actor} on the target post was not confirmed (response without confirmation field)."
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
            "note": None if snapshot["unknown_descendants"] == 0 else f"{snapshot['unknown_descendants']} further posts",
        }
        polls.append(last)
        state["context_polls"].append(last)
        if mode != "anonymous" or main_mode != "anonymous":
            state.setdefault("notes", []).append(
                f"{phase}: public fetch without token not possible ({mode}/{main_mode}); read with Lea's token."
            )
        log(
            f"  [{phase}] context: {snapshot['descendants_count']} posts, present: "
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
            label = f"other post · @{acct} · {uri}"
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
            node["label"] += " [parent post not present locally]"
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
            lines.append(f"{node_id}: {node['label']} [cycle or unreachable]")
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
        "Main post and all five replies appear in the public thread of the origin server",
        len(present) == len(STEPS),
        "missing: " + ", ".join(missing) if missing else "all present",
    )
    add(
        "No post appears twice",
        not final_snapshot["duplicates"],
        json.dumps(final_snapshot["duplicates"], ensure_ascii=False) if final_snapshot["duplicates"] else "no duplicates",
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
            parent_errors.append(f"{STEP_LABELS[step]}: missing")
            continue
        item = items[step]
        observed_parent_uri = local_to_uri.get(item["in_reply_to_id"])
        if observed_parent_uri != expected_parent_uri:
            parent_errors.append(
                f"{STEP_LABELS[step]}: expected {PARENT_STEP[step]}, found {observed_parent_uri or 'unknown'}"
            )
        if home_parents.get(step) != expected_parent_uri:
            parent_errors.append(
                f"{STEP_LABELS[step]}: original on home server refers to {home_parents.get(step) or 'unknown'}"
            )
    add(
        "Parent relations match in the thread and in the originals",
        not parent_errors,
        "; ".join(parent_errors) if parent_errors else "all direct predecessors match",
    )

    identity_errors = []
    visibility_errors = []
    for step in ("slide_reply", "sam_question", "lea_answer", "sam_followup", "jo_answer"):
        item = items.get(step)
        original = originals.get(step)
        if not item or not original:
            identity_errors.append(f"{STEP_LABELS[step]}: not comparable")
            continue
        if (item.get("account_url") or "").rstrip("/") != (original.get("account_url") or "").rstrip("/"):
            identity_errors.append(
                f"{STEP_LABELS[step]}: author {item.get('account_url')} ≠ {original.get('account_url')}"
            )
        if item.get("visibility") != "public" or original.get("visibility") != "public":
            visibility_errors.append(f"{STEP_LABELS[step]}")
    identity_detail = "; ".join(
        identity_errors + ([f"not public: {', '.join(visibility_errors)}"] if visibility_errors else [])
    )
    add(
        "Authors and public visibility match the originals",
        not identity_errors and not visibility_errors,
        identity_detail or "all visible posts public and with matching author",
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
        "Image reply shows the image with alt text and permanent link",
        slide_ok,
        "image, description and link checked in the thread" if slide_ok else "image, alt text or link missing in the thread",
    )

    anonymous_ok = context_mode == "anonymous" and main_mode == "anonymous"
    add(
        "Origin server returns the context without a token",
        anonymous_ok,
        "read anonymously" if anonymous_ok else f"readable only with token (context: {context_mode}, post: {main_mode})",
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
            count_errors.append(f"Main post {field}: {have} < expected {need}")
    if (
        main_origin.get("favourites_count") != main_home.get("favourites_count")
        or main_origin.get("reblogs_count") != main_home.get("reblogs_count")
    ):
        count_errors.append("Main post: origin view and original differ")
    for step in ("slide_reply", "sam_question", "lea_answer", "sam_followup", "jo_answer"):
        item = items.get(step)
        original = originals.get(step)
        if not item or not original:
            count_errors.append(f"{STEP_LABELS[step]}: reactions not comparable (post missing)")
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
                f"{STEP_LABELS[step]}: origin {origin_counts} ≠ original {home_counts}"
            )
        for field, need in EXPECTED_MINIMUMS.get(step, {}).items():
            have = origin_counts.get(field) or 0
            if have < need:
                count_errors.append(f"{STEP_LABELS[step]} {field}: {have} < expected {need}")
    add(
        "Likes and boosts on the talk match the originals",
        not any(error.startswith("Main post") for error in count_errors),
        "; ".join(error for error in count_errors if error.startswith("Main post"))
        or f"found: {main_origin.get('favourites_count')} Likes, {main_origin.get('reblogs_count')} Boosts",
    )
    comment_errors = [error for error in count_errors if not error.startswith("Main post")]
    add(
        "Comment reactions match the originals",
        not comment_errors,
        "; ".join(comment_errors) if comment_errors else "all available counts match",
    )

    return checks, reaction_rows


def write_report(state_dir, report):
    json_path = state_dir / "report.json"
    json_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    os.chmod(json_path, 0o600)

    lines = []
    lines.append(f"# FediStage probe 1.2 – report {report['run_id']}")
    lines.append("")
    lines.append(f"- Time: {report['finished_at']}")
    lines.append(f"- Result: **{report['result']}**")
    lines.append("")
    lines.append("## Participants")
    lines.append("")
    for role in ROLES:
        info = report["accounts"][role]
        lines.append(f"- {ROLE_LABELS[role]}: `@{info['acct']}` on `{info['base']}`")
    lines.append("")
    lines.append("## Server")
    lines.append("")
    for base, info in report["servers"].items():
        lines.append(f"- `{base}`: {info.get('title') or '—'} · Version {info.get('version') or 'unknown'}")
    lines.append("")
    if report["warnings"]:
        lines.append("## Notes")
        lines.append("")
        for warning in report["warnings"]:
            lines.append(f"- {warning}")
        lines.append("")
    lines.append("## Posts")
    lines.append("")
    lines.append("| Role | written by | Server | Post |")
    lines.append("|---|---|---|---|")
    for step in STEPS:
        post = report["posts"][step]
        lines.append(
            f"| {post['label']} | @{post['author_acct']} | {urllib.parse.urlparse(post['base']).hostname} | {post['url'] or post['uri']} |"
        )
    lines.append("")
    lines.append("## Tree in the public thread of the origin server")
    lines.append("")
    lines.append("```text")
    lines.extend(report["tree_lines"])
    lines.append("```")
    lines.append("")
    lines.append("## Checks")
    lines.append("")
    for check in report["checks"]:
        mark = "OK" if check["ok"] else "FAILED"
        detail = f" – {check['detail']}" if check["detail"] else ""
        lines.append(f"- **{mark}** {check['name']}{detail}")
    lines.append("")
    lines.append("## Reactions: origin view and originals")
    lines.append("")
    lines.append("| Role | Origin (likes/boosts) | Original (likes/boosts) | expected min. |")
    lines.append("|---|---|---|---|")
    for step in STEPS:
        row = report["reaction_counts"].get(step)
        if not row or not row.get("origin") or not row.get("home"):
            lines.append(f"| {STEP_LABELS[step]} | missing | missing | {row.get('expected_min', {}) if row else ''} |")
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
    lines.append("## Fetches of the public context")
    lines.append("")
    lines.append("| Phase | Time | without token | Posts | present | Async-Refresh |")
    lines.append("|---|---|---|---|---|---|")
    for poll in report["polls"]:
        lines.append(
            f"| {poll['phase']} | {poll['at']} | {'yes' if poll['auth_mode'] == 'anonymous' else 'no'} | "
            f"{poll['descendants_count']} | {', '.join(poll['present']) or '—'} | {poll.get('async_refresh_header') or '—'} |"
        )
    lines.append("")
    lines.append("## Limits")
    lines.append("")
    lines.append(
        "The report shows the state at the time of fetching. Public counts can be differently up to date "
        "across servers; missing posts or differing counts are findings, not measurement errors. "
        "The test posts remain public until they are removed with `--cleanup`."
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
    log(f"Run {run_id} · state: {state_dir}")
    for warning in warnings:
        log("Note: " + warning)

    expected_steps = set(STEPS) - {"main"}
    # 1. Create the conversation in the exact order the story describes.
    log("\n1) Create the conversation")
    for step in STEPS:
        post_status(creds, state, state_dir, step, run_id, image_path)

    # 2. Wait until the origin server returns all public contributions.
    log("\n2) Observe the public thread on the origin server")
    poll_origin(creds, state, state_dir, args.wait, args.poll_interval, expected_steps, need_counts=False, phase="Posts")

    # 3. Apply likes and boosts through the actors' home servers.
    log("\n3) Set reactions")
    for key, actor, action, target_step in REACTIONS:
        apply_reaction(creds, state, state_dir, key, actor, action, target_step)

    # 4. Wait for reaction counts on the origin.
    log("\n4) Wait for reactions in the public thread")
    poll_origin(creds, state, state_dir, args.wait, args.poll_interval, expected_steps, need_counts=True, phase="Reactions")

    # 5. Final comparison of origin view and home originals.
    log("\n5) Compare the final state with the originals")
    headers, context, context_mode = fetch_context_view(creds["lea"]["base"], state["steps"]["main"]["id"], token=creds["lea"]["token"])
    main_status, main_mode = fetch_status_view(creds["lea"]["base"], state["steps"]["main"]["id"], token=creds["lea"]["token"])
    final_snapshot = summarize_context(context, main_status, state["steps"], creds["lea"]["base"])
    final_header = headers.get("mastodon-async-refresh")
    if final_header:
        final_snapshot["async_refresh_header"] = final_header
    final_poll = {
        "phase": "Final state",
        "at": now_iso(),
        "auth_mode": context_mode,
        "main_auth_mode": main_mode,
        "descendants_count": final_snapshot["descendants_count"],
        "present": final_snapshot["present"],
        "missing": final_snapshot["missing"],
        "main_counts": final_snapshot["main"],
        "async_refresh_header": final_header,
        "note": None if final_snapshot["unknown_descendants"] == 0 else f"{final_snapshot['unknown_descendants']} further posts",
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
    log(f"=== FediStage probe 1.2 · {run_id} ===")
    for base, info in instances.items():
        log(f"Server {base}: {info.get('title') or '—'} (version {info.get('version') or 'unknown'})")
    log("Thread on the origin server:")
    for line in tree_lines:
        log("  " + line)
    log("Checks:")
    for check in checks:
        mark = "OK  " if check["ok"] else "FAIL"
        log(f"  [{mark}] {check['name']} – {check['detail']}")
    log(f"Result: {'PASSED' if passed else 'FAILED'}")
    log(f"Report: {md_path} · {json_path}")
    log(
        "The synthetic test posts are public and remain until clean-up:\n"
        f"  python3 scripts/probe-conversation.py --cleanup --state-dir {state_dir}"
    )
    return 0 if passed else 1


def run_cleanup(args):
    state_dir = Path(args.state_dir)
    state_path = state_dir / "state.json"
    if not state_path.exists():
        raise ProbeError(f"No state found to clean up: {state_path}")
    state = json.loads(state_path.read_text(encoding="utf-8"))
    if state.get("cleaned_at"):
        log(f"This run has already been cleaned up ({state['cleaned_at']}).")
        return 0
    steps = state.get("steps", {})
    needed = {STEP_OWNER[step] for step in STEPS if steps.get(step, {}).get("id")}
    missing_env = []
    for role in needed:
        url_key, token_key = ENV_KEYS[role]
        if not os.environ.get(url_key) or not os.environ.get(token_key):
            missing_env.append(token_key)
    if missing_env:
        raise ProbeError("Environment variables missing for clean-up: " + ", ".join(missing_env))
    for role in needed:
        creds = {
            "base": normalize_base(os.environ[ENV_KEYS[role][0]], role),
            "token": os.environ[ENV_KEYS[role][1]].strip(),
        }
        expected = state["identity"][role]
        acct = verify_account(creds["base"], creds["token"])
        if acct["url"] != expected["url"] or creds["base"] != expected["base"]:
            raise ProbeError(
                f"Token for {role} does not belong to the stored test account ({expected['acct']}@{expected['base']})."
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
            log(f"deleted: {STEP_LABELS[step]}")
        except HttpError as exc:
            results.append({"step": step, "deleted": False, "error": str(exc)})
            log(f"not deleted: {STEP_LABELS[step]} – {exc}")
    state["cleaned_at"] = now_iso()
    state["cleanup_results"] = results
    save_state(state_dir, state)
    failed = [r for r in results if not r["deleted"]]
    if failed:
        log(f"{len(failed)} posts could not be deleted; details in the state.")
        return 1
    log("All test posts were deleted via the home servers. Copies on remote servers may linger briefly.")
    return 0


def parse_args(argv):
    parser = argparse.ArgumentParser(
        description="FediStage MVP probe 1.2: check a public conversation across two independent Fediverse servers.",
    )
    parser.add_argument("--state-dir", default=str(DEFAULT_STATE_DIR), help="Folder for state and reports (default: %(default)s)")
    parser.add_argument("--image", default=str(DEFAULT_IMAGE), help="Synthetic test image for the image reply")
    parser.add_argument("--wait", type=int, default=120, help="Maximum wait per phase in seconds (default: 120)")
    parser.add_argument("--poll-interval", type=int, default=5, help="Interval between context fetches in seconds (default: 5)")
    parser.add_argument("--cleanup", action="store_true", help="Delete the test posts recorded in this state folder")
    return parser.parse_args(argv)


def main(argv=None):
    args = parse_args(sys.argv[1:] if argv is None else argv)
    try:
        if args.cleanup:
            return run_cleanup(args)
        return run_probe(args)
    except ProbeError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        print("\nAborted. Steps already created are saved in the state; calling again resumes.", file=sys.stderr)
        return 130


if __name__ == "__main__":
    sys.exit(main())

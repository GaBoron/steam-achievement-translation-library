"""Read-only comparison of a pinned Catalog V2 checkout with public Steam IDs."""
import hashlib
import http.client
import json
import time
import urllib.error
import urllib.request
from datetime import UTC, datetime
from urllib.parse import urlsplit

import catalog_v2
from standalone_translation import decode_translation
from steam_public_achievements import PublicDataError, parse_public_page
from translation_json import expected_translation


def digest(variant):
    return variant.get("sha256") or variant["json"]["sha256"]


def local_ids(root, app, key, variant):
    path = root / catalog_v2.artifact_relative_path(app, key, variant)
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != digest(variant):
        raise ValueError("Artifact hash mismatch")
    if variant.get("format") == "json":
        payload = decode_translation(data, app_id=app, variant_id=key)
    else:
        _, rendered = expected_translation(path, app, key)
        payload = json.loads(rendered)
        if "json" in variant and path.with_suffix(".json").read_bytes() != rendered.encode():
            raise ValueError("Derived JSON mismatch")
    ids = set(payload["achievements"])
    if len(ids) != variant["achievements"] or payload["languages"] != variant["languages"]:
        raise ValueError("Catalog metadata mismatch")
    return ids


def source(app):
    return f"https://steamcommunity.com/achievements/{app}?l=english"


FETCH_ERRORS = (OSError, ValueError, TypeError, KeyError, AttributeError, RecursionError, http.client.HTTPException)


def diagnostic(exc):
    if isinstance(exc, PublicDataError):
        return str(exc)
    if isinstance(exc, urllib.error.HTTPError):
        return f"HTTP {exc.code}"
    return type(exc).__name__


class Steam:
    def __init__(self, interval=1.0):
        self.interval = interval
        self.requests = 0
        self.next_request = 0.0

    def fetch(self, app):
        request = urllib.request.Request(source(app), headers={
            "User-Agent": "steam-achievement-translation-library", "Cache-Control": "no-cache"})
        for attempt in range(3):
            time.sleep(max(0, self.next_request - time.monotonic()))
            self.requests += 1
            self.next_request = time.monotonic() + self.interval
            try:
                with urllib.request.urlopen(request, timeout=12) as response:
                    url = urlsplit(response.url)
                    if response.status != 200 or url.netloc != "steamcommunity.com" or url.scheme != "https":
                        raise ValueError("Unexpected Steam response")
                    if int(response.headers.get("Age", "0")) > 300:
                        raise PublicDataError("Stale cached response")
                    data = response.read(8388609)
                if len(data) > 8388608:
                    raise ValueError("Oversize page")
                return set(parse_public_page(data.decode(), app, "english", audit=True))
            except urllib.error.HTTPError as exc:
                if exc.code != 429 and not 500 <= exc.code < 600:
                    raise
                retry = exc.headers.get("Retry-After", "")
                delay = max(2 ** (attempt + 1), int(retry) if retry.isdigit() else 0)
                self.next_request = time.monotonic() + min(delay, 120)
                if attempt == 2 or delay > 120:
                    raise


def compare(local, public):
    added, missing = sorted(public - local), sorted(local - public)
    return dict(added=added, removal_candidates=missing,
                result="review" if missing else "added" if added else "match")


def inspect_game(root, app, game, steam):
    record = dict(app_id=app, source=source(app), variants={}, original_text="unverified",
                  checked_at=datetime.now(UTC).isoformat(), result="unverified")
    record["status"] = game.get("status", "current")
    record["reason"] = "public data unavailable"
    try:
        public = steam.fetch(app)
    except FETCH_ERRORS as exc:
        public = None
        record["error"] = diagnostic(exc)
    for key, variant in game["variants"].items():
        row = record["variants"][key] = dict(sha256=digest(variant), result="unverified")
        try:
            local = local_ids(root, app, key, variant)
            if public:
                row.update(compare(local, public))
        except (OSError, ValueError, KeyError, TypeError, EOFError, NotImplementedError, RecursionError) as exc:
            row["error"] = type(exc).__name__
    results = {row["result"] for row in record["variants"].values()}
    if public:
        record["reason"] = "unverified artifact" if "unverified" in results else "possible removal or incomplete list"
    if "match" in results:
        record["reason"] = "matching variant"
        record["result"] = "match"
    elif len(game["variants"]) > 1 and public:
        record["reason"] = "ambiguous variant scope"
    elif results == {"added"}:
        variant = game["variants"]["default"]
        if {"label", "description"} & variant.keys():
            record["reason"] = "ambiguous variant scope"
        else:
            record["reason"] = "additions not confirmed"
            try:
                if steam.fetch(app) == public:
                    record.update(result="outdated", confirmed=True, reason="strict superset on two requests")
            except FETCH_ERRORS as exc:
                record["error"] = diagnostic(exc)
    record["eligible"] = record["result"] == "outdated" and game.get("status", "current") == "current"
    if record["result"] == "outdated" and not record["eligible"]:
        record["skip"] = "existing catalog status"
    return record

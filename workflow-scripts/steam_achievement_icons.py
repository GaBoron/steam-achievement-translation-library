"""Extract and refresh Steam achievement icon filenames for the static website."""
from __future__ import annotations

import json
import re
import sys
from collections.abc import Callable, Iterable
from concurrent.futures import ThreadPoolExecutor, as_completed
from http.client import HTTPException
from html.parser import HTMLParser
from typing import Any
from urllib.request import Request, urlopen

from steam_schema import Node, achievement_nodes, first_str, nested


VALID_ICON_RE = re.compile(r"^[A-Za-z0-9_-]{1,128}\.(?:jpg|jpeg|png|webp)$")
PUBLIC_PAGE_LIMIT = 8 * 1024 * 1024
USER_AGENT = "SATLI website build"


class _ValveSSRDataParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.active = False
        self.chunks: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "script" and dict(attrs).get("id") == "valve-ssr-data":
            self.active = True

    def handle_endtag(self, tag: str) -> None:
        if tag == "script":
            self.active = False

    def handle_data(self, data: str) -> None:
        if self.active:
            self.chunks.append(data)


def valid_icon_name(value: object) -> bool:
    return isinstance(value, str) and bool(VALID_ICON_RE.fullmatch(value))


def extract_schema_icons(nodes: list[Node]) -> dict[str, str]:
    """Extract {api_name: icon_filename} pairs from a parsed Steam schema BIN."""
    icons: dict[str, str] = {}
    for achievement in achievement_nodes(nodes):
        api_name = first_str(achievement, "name").strip()
        display = nested(achievement, "display")
        icon = first_str(display, "icon").strip() if display is not None else ""
        if api_name and valid_icon_name(icon):
            icons[api_name] = icon
    return icons


def parse_public_achievement_icons(html: str, app_id: str) -> dict[str, str]:
    """Parse {api_name: icon_achieved} pairs from a Steam public achievements page."""
    parser = _ValveSSRDataParser()
    parser.feed(html)
    if not parser.chunks:
        raise ValueError("Steam public page contains no valve-ssr-data script")
    root = json.loads("".join(parser.chunks))
    if not isinstance(root, dict):
        raise ValueError("Invalid valve-ssr-data payload")

    found: list[dict[str, Any]] = []

    def visit(value: Any) -> None:
        if isinstance(value, dict):
            if str(value.get("appid")) == app_id and isinstance(value.get("groups"), list):
                found.append(value)
                return
            for child in value.values():
                visit(child)
        elif isinstance(value, list):
            for child in value:
                visit(child)

    loader_data = root.get("loaderData", [])
    if isinstance(loader_data, list):
        for loader in loader_data:
            visit(json.loads(loader) if isinstance(loader, str) else loader)
    render_context = root.get("renderContext", {})
    if isinstance(render_context, dict):
        query_data = render_context.get("queryData")
        if query_data is not None:
            visit(json.loads(query_data) if isinstance(query_data, str) else query_data)

    if not found:
        raise ValueError(f"Steam public page has no achievement groups for app {app_id}")

    icons: dict[str, str] = {}
    for group in found[0]["groups"]:
        if not isinstance(group, dict) or not isinstance(group.get("achievements"), list):
            continue
        for achievement in group["achievements"]:
            if not isinstance(achievement, dict):
                continue
            api_name = achievement.get("api_name")
            icon_achieved = achievement.get("icon_achieved")
            if isinstance(api_name, str) and api_name.strip() and valid_icon_name(icon_achieved):
                icons[api_name] = icon_achieved
    return icons


def fetch_public_achievement_icons(app_id: str, *, timeout: float = 15.0) -> dict[str, str]:
    """Fetch public achievement icon filenames for a Steam app ID."""
    if not re.fullmatch(r"\d+", app_id):
        raise ValueError(f"Invalid Steam app ID: {app_id}")
    url = f"https://steamcommunity.com/stats/{app_id}/achievements/?l=english"
    request = Request(url, headers={"User-Agent": USER_AGENT})
    with urlopen(request, timeout=timeout) as response:
        data = response.read(PUBLIC_PAGE_LIMIT + 1)
    if len(data) > PUBLIC_PAGE_LIMIT:
        raise ValueError(f"Steam public page exceeds {PUBLIC_PAGE_LIMIT} bytes")
    return parse_public_achievement_icons(data.decode("utf-8"), app_id)


def parse_icon_cache(payload: object, app_ids: Iterable[str]) -> dict[str, dict[str, str]]:
    """Keep only validated icon mappings belonging to the requested catalog games."""
    if not isinstance(payload, dict):
        raise ValueError("Steam achievement icon cache must be an object")
    allowed = set(app_ids)
    parsed: dict[str, dict[str, str]] = {}
    for app_id, mapping in payload.items():
        if app_id not in allowed or not isinstance(mapping, dict):
            continue
        valid_entries = {
            api_name: icon
            for api_name, icon in mapping.items()
            if isinstance(api_name, str) and api_name.strip() and valid_icon_name(icon)
        }
        if valid_entries:
            parsed[app_id] = valid_entries
    return parsed


def refresh_missing_achievement_icons(
    missing_by_app: dict[str, set[str]],
    existing: dict[str, dict[str, str]],
    *,
    max_workers: int = 6,
    fetcher: Callable[[str], dict[str, str]] | None = None,
) -> dict[str, dict[str, str]]:
    """Fetch public Steam icons for apps with missing achievement icons."""
    result: dict[str, dict[str, str]] = {
        app_id: dict(mapping)
        for app_id, mapping in existing.items()
        if mapping
    }
    targets = sorted((app_id for app_id, missing in missing_by_app.items() if missing), key=int)
    if not targets:
        return result

    fetch_fn = fetcher or fetch_public_achievement_icons
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        futures = {
            executor.submit(fetch_fn, app_id): app_id
            for app_id in targets
        }
        for future in as_completed(futures):
            app_id = futures[future]
            try:
                fetched = future.result()
            except (OSError, HTTPException, ValueError, KeyError, TypeError) as exc:
                print(
                    f"WARNING: Steam achievement icon refresh failed for app {app_id}; "
                    f"keeping cached icon metadata: {exc}",
                    file=sys.stderr,
                )
                continue
            if fetched:
                merged = dict(result.get(app_id, {}))
                missing = missing_by_app[app_id]
                for api_name, icon in fetched.items():
                    if api_name in missing:
                        merged[api_name] = icon
                if merged:
                    result[app_id] = merged
    return result


def render_icon_cache(icons_by_app: dict[str, dict[str, str]]) -> bytes:
    ordered = {
        app_id: dict(sorted(icons_by_app[app_id].items()))
        for app_id in sorted(icons_by_app, key=int)
        if icons_by_app[app_id]
    }
    return (json.dumps(ordered, separators=(",", ":"), ensure_ascii=False) + "\n").encode("utf-8")


def render_game_icons(icons: dict[str, str]) -> bytes:
    ordered = dict(sorted(icons.items()))
    return (json.dumps(ordered, separators=(",", ":"), ensure_ascii=False) + "\n").encode("utf-8")

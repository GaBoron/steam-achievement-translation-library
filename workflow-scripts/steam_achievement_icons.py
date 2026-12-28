"""Extract and refresh Steam achievement icon filenames for the static website."""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections.abc import Callable, Iterable
from concurrent.futures import ThreadPoolExecutor, as_completed
from http.client import HTTPException
from html.parser import HTMLParser
from pathlib import Path
from typing import Any
from urllib.request import Request, urlopen

from steam_schema import Node, achievement_nodes, first_str, load_schema, nested


VALID_ICON_RE = re.compile(r"^[A-Za-z0-9_-]{1,128}\.(?:jpg|jpeg|png|webp)$")
PUBLIC_PAGE_LIMIT = 8 * 1024 * 1024
USER_AGENT = "SATLI website build"
DEFAULT_BASELINE_PATH = Path(__file__).resolve().parent / "assets" / "steam-achievement-icons.json"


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


def parse_bundled_icons(payload: object, app_ids: Iterable[str]) -> dict[str, dict[str, str]]:
    """Keep only validated icon mappings belonging to the requested catalog games."""
    if not isinstance(payload, dict):
        raise ValueError("Steam achievement icon metadata must be an object")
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
                    f"keeping existing icon metadata: {exc}",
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


def render_bundled_icons(icons_by_app: dict[str, dict[str, str]]) -> bytes:
    ordered = {
        app_id: dict(sorted(icons_by_app[app_id].items()))
        for app_id in sorted(icons_by_app, key=int)
        if icons_by_app[app_id]
    }
    return (json.dumps(ordered, indent=2, ensure_ascii=False) + "\n").encode("utf-8")


def render_game_icons(icons: dict[str, str]) -> bytes:
    ordered = dict(sorted(icons.items()))
    return (json.dumps(ordered, separators=(",", ":"), ensure_ascii=False) + "\n").encode("utf-8")


def _collect_missing_by_app(root: Path, catalog: dict[str, Any] | None = None) -> dict[str, set[str]]:
    if catalog is None:
        catalog = json.loads((root / "index-v2.json").read_text(encoding="utf-8"))
    missing_by_app: dict[str, set[str]] = {}
    for app_id, game in catalog["games"].items():
        schema_icons: dict[str, str] = {}
        expected: set[str] = set()
        variant_ids = sorted(game["variants"], key=lambda vid: (vid != "default", vid))
        for variant_id in variant_ids:
            variant = game["variants"][variant_id]
            stem = root / "files" / app_id / variant_id / f"UserGameStatsSchema_{app_id}"
            if variant.get("format") == "json":
                payload = json.loads(stem.with_suffix(".json").read_text(encoding="utf-8"))
                expected.update(payload.get("achievements", {}).keys())
            else:
                _, nodes = load_schema(stem.with_suffix(".bin"))
                extracted = extract_schema_icons(nodes)
                for api_name, icon in extracted.items():
                    schema_icons.setdefault(api_name, icon)
                for achievement in achievement_nodes(nodes):
                    api_name = first_str(achievement, "name").strip()
                    if api_name:
                        expected.add(api_name)
        missing = expected - set(schema_icons)
        if missing:
            missing_by_app[app_id] = missing
    return missing_by_app


def sync_baseline_icons(
    catalog: dict[str, Any],
    *,
    root: Path,
    baseline_path: Path | None = None,
    fetcher: Callable[[str], dict[str, str]] | None = None,
) -> bool:
    """Sync the bundled fallback icon baseline for new/updated achievements and prune stale entries."""
    target = baseline_path or (root / "workflow-scripts" / "assets" / DEFAULT_BASELINE_PATH.name)
    missing_by_app = _collect_missing_by_app(root, catalog)
    existing: dict[str, dict[str, str]] = {}
    if target.is_file():
        raw_existing = parse_bundled_icons(
            json.loads(target.read_text(encoding="utf-8")),
            missing_by_app.keys(),
        )
        for app_id, mapping in raw_existing.items():
            allowed = missing_by_app[app_id]
            pruned = {api_name: icon for api_name, icon in mapping.items() if api_name in allowed}
            if pruned:
                existing[app_id] = pruned

    uncovered_by_app = {
        app_id: uncovered
        for app_id, missing in missing_by_app.items()
        if (uncovered := missing - set(existing.get(app_id, {})))
    }
    updated = (
        refresh_missing_achievement_icons(uncovered_by_app, existing, fetcher=fetcher)
        if uncovered_by_app
        else existing
    )
    new_bytes = render_bundled_icons(updated)
    if target.is_file() and target.read_bytes() == new_bytes:
        return False
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(new_bytes)
    return True


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--write-baseline",
        action="store_true",
        help="Refresh and write the bundled fallback icon baseline for achievements missing BIN icons",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_BASELINE_PATH,
        help="Output JSON path for --write-baseline",
    )
    parser.add_argument(
        "--root",
        type=Path,
        default=Path(__file__).resolve().parent.parent,
        help="Repository root directory",
    )
    args = parser.parse_args()
    if not args.write_baseline:
        parser.error("Specify --write-baseline")

    root = args.root.resolve(strict=True)
    missing_by_app = _collect_missing_by_app(root)
    existing: dict[str, dict[str, str]] = {}
    if args.output.is_file():
        existing = parse_bundled_icons(
            json.loads(args.output.read_text(encoding="utf-8")),
            missing_by_app.keys(),
        )
    refreshed = refresh_missing_achievement_icons(missing_by_app, existing)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_bytes(render_bundled_icons(refreshed))
    total_icons = sum(len(mapping) for mapping in refreshed.values())
    total_missing = sum(len(missing) for missing in missing_by_app.values())
    print(
        f"Targeted {len(missing_by_app)} apps ({total_missing} achievements missing BIN icons); "
        f"wrote {len(refreshed)} apps ({total_icons} icons) to {args.output}"
    )


if __name__ == "__main__":
    main()

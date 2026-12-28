"""Unit tests for Steam achievement icon extraction and website bundling."""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "workflow-scripts"))

from steam_achievement_icons import (
    extract_schema_icons,
    parse_icon_cache,
    parse_public_achievement_icons,
)
from steam_schema import load_schema, sha256
from website_build import build_site


class SteamAchievementIconsTest(unittest.TestCase):
    def _write_standalone_json(self, root: Path, app_id: str, ach_ids: list[str]) -> dict:
        variant_dir = root / "files" / app_id / "default"
        variant_dir.mkdir(parents=True, exist_ok=True)
        payload = {
            "version": 2,
            "app_id": app_id,
            "variant_id": "default",
            "languages": ["english"],
            "achievements": {
                ach_id: {"translations": {"english": {"name": ach_id, "description": ""}}}
                for ach_id in ach_ids
            },
        }
        content = (json.dumps(payload, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
        (variant_dir / f"UserGameStatsSchema_{app_id}.json").write_bytes(content)
        return {
            "name": f"Game {app_id}",
            "status": "current",
            "updated_at": "2026-01-01T00:00:00Z",
            "submitted_at": "2026-01-01T00:00:00Z",
            "contributors": ["tester"],
            "variants": {
                "default": {
                    "format": "json",
                    "languages": ["english"],
                    "achievements": len(ach_ids),
                    "json": {"version": 2, "size": len(content), "sha256": sha256(content)},
                },
            },
        }

    def _init_temp_git_repo(self, repo: Path) -> None:
        subprocess.run(["git", "init"], cwd=repo, check=True, capture_output=True)
        subprocess.run(["git", "config", "user.email", "test@example.com"], cwd=repo, check=True, capture_output=True)
        subprocess.run(["git", "config", "user.name", "Test"], cwd=repo, check=True, capture_output=True)
        subprocess.run(["git", "add", "."], cwd=repo, check=True, capture_output=True)
        subprocess.run(["git", "commit", "-m", "init"], cwd=repo, check=True, capture_output=True)

    def test_extract_schema_icons_from_bin(self) -> None:
        _, nodes = load_schema(ROOT / "files" / "630" / "default" / "UserGameStatsSchema_630.bin")
        icons = extract_schema_icons(nodes)
        self.assertGreater(len(icons), 0)
        self.assertEqual(
            icons["ASW_KILL_WITHOUT_FRIENDLY_FIRE"],
            "22f33e17defbc7b1a4e0900c06fe0797d150f8a2.jpg",
        )

    def test_parse_public_achievement_icons(self) -> None:
        ssr_payload = {
            "loaderData": [
                json.dumps({
                    "appid": 91200,
                    "groups": [
                        {
                            "achievements": [
                                {
                                    "api_name": "VALID_ACH",
                                    "icon_achieved": "74107e9356bb8d2fc98a29b2f8d24004864a9198.jpg",
                                },
                                {
                                    "api_name": "TRAVERSAL_ACH",
                                    "icon_achieved": "../evil.jpg",
                                },
                                {
                                    "api_name": "BAD_EXT",
                                    "icon_achieved": "abc.svg",
                                },
                                {
                                    "api_name": "",
                                    "icon_achieved": "74107e9356bb8d2fc98a29b2f8d24004864a9198.jpg",
                                },
                            ],
                        },
                    ],
                }),
            ],
            "renderContext": {},
        }
        html = f'<html><script id="valve-ssr-data" type="application/json">{json.dumps(ssr_payload)}</script></html>'
        icons = parse_public_achievement_icons(html, "91200")
        self.assertEqual(icons, {"VALID_ACH": "74107e9356bb8d2fc98a29b2f8d24004864a9198.jpg"})

    def test_parse_icon_cache_filters_invalid_entries(self) -> None:
        payload = {
            "91200": {
                "VALID": "74107e9356bb8d2fc98a29b2f8d24004864a9198.png",
                "BAD_PATH": "sub/icon.jpg",
                "BAD_QUERY": "icon.jpg?v=1",
                " ": "icon.jpg",
            },
            "999999": {
                "IGNORED_APP": "icon.jpg",
            },
            "630": "not-a-dict",
        }
        parsed = parse_icon_cache(payload, {"630", "91200"})
        self.assertEqual(
            parsed,
            {"91200": {"VALID": "74107e9356bb8d2fc98a29b2f8d24004864a9198.png"}},
        )

    def test_build_site_offline_emits_bin_icons_without_checked_in_cache(self) -> None:
        self.assertFalse((ROOT / "workflow-scripts" / "assets" / "steam-achievement-icons.json").exists())
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "site"
            target, _, _, _ = build_site(output, root=ROOT, refresh_covers=False, refresh_icons=False)
            bin_game_path = target / "achievement-icons" / "630.json"
            self.assertTrue(bin_game_path.is_file())
            bin_icons = json.loads(bin_game_path.read_text(encoding="utf-8"))
            self.assertEqual(
                bin_icons["ASW_KILL_WITHOUT_FRIENDLY_FIRE"],
                "22f33e17defbc7b1a4e0900c06fe0797d150f8a2.jpg",
            )
            self.assertFalse((target / "achievement-icons" / "91200.json").exists())

    def test_build_site_icon_cache_omits_stale_ids_and_persists_fallback(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "repo"
            (repo / "web").mkdir(parents=True)
            (repo / "web" / "index.html").write_text("<!doctype html><html></html>\n", encoding="utf-8")
            game_entry = self._write_standalone_json(repo, "100", ["CURRENT_ACH"])
            (repo / "index-v2.json").write_text(
                json.dumps({"version": 2, "games": {"100": game_entry}}, indent=2) + "\n",
                encoding="utf-8",
            )
            self._init_temp_git_repo(repo)

            cache_path = Path(tmp) / "cache" / "icons.json"
            cache_path.parent.mkdir(parents=True, exist_ok=True)
            cache_path.write_text(
                json.dumps({"100": {"CURRENT_ACH": "current.jpg", "STALE_ACH": "stale.jpg"}, "999": {"OLD": "old.jpg"}}),
                encoding="utf-8",
            )

            # Offline build uses cache and filters stale achievement IDs.
            target_offline, _, _, _ = build_site(
                Path(tmp) / "site-offline",
                root=repo,
                refresh_covers=False,
                refresh_icons=False,
                icon_cache=cache_path,
            )
            self.assertEqual(
                json.loads((target_offline / "achievement-icons" / "100.json").read_text(encoding="utf-8")),
                {"CURRENT_ACH": "current.jpg"},
            )

            # Refresh build keeps fallback on Steam error and prunes stale cache entries.
            with patch("steam_achievement_icons.fetch_public_achievement_icons", side_effect=OSError("offline")):
                target_refresh, _, _, _ = build_site(
                    Path(tmp) / "site-refresh",
                    root=repo,
                    refresh_covers=False,
                    refresh_icons=True,
                    icon_cache=cache_path,
                )
            self.assertEqual(
                json.loads((target_refresh / "achievement-icons" / "100.json").read_text(encoding="utf-8")),
                {"CURRENT_ACH": "current.jpg"},
            )
            self.assertEqual(
                json.loads(cache_path.read_text(encoding="utf-8")),
                {"100": {"CURRENT_ACH": "current.jpg"}},
            )


if __name__ == "__main__":
    unittest.main()

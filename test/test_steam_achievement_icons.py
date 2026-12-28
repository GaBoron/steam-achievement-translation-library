"""Unit tests for Steam achievement icon extraction and website bundling."""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "workflow-scripts"))

from steam_achievement_icons import (
    extract_schema_icons,
    parse_bundled_icons,
    parse_public_achievement_icons,
)
from steam_schema import load_schema
from website_build import build_site


class SteamAchievementIconsTest(unittest.TestCase):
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

    def test_parse_bundled_icons_filters_invalid_entries(self) -> None:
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
        parsed = parse_bundled_icons(payload, {"630", "91200"})
        self.assertEqual(
            parsed,
            {"91200": {"VALID": "74107e9356bb8d2fc98a29b2f8d24004864a9198.png"}},
        )

    def test_build_site_emits_per_game_icon_maps_offline(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "site"
            target, _, _, _ = build_site(output, root=ROOT, refresh_covers=False, refresh_icons=False)
            self.assertFalse((target / "steam-achievement-icons.json").exists())

            bin_game_path = target / "achievement-icons" / "630.json"
            self.assertTrue(bin_game_path.is_file())
            bin_icons = json.loads(bin_game_path.read_text(encoding="utf-8"))
            self.assertEqual(
                bin_icons["ASW_KILL_WITHOUT_FRIENDLY_FIRE"],
                "22f33e17defbc7b1a4e0900c06fe0797d150f8a2.jpg",
            )

            json_game_path = target / "achievement-icons" / "91200.json"
            self.assertTrue(json_game_path.is_file())
            json_icons = json.loads(json_game_path.read_text(encoding="utf-8"))
            self.assertIn("TowersDestroyed1", json_icons)


if __name__ == "__main__":
    unittest.main()

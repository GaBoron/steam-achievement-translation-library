import hashlib
import json
import subprocess
import tempfile
import urllib.error
import sys
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "workflow-scripts"))
import steam_audit as audit
import steam_audit_publish as publication
import steam_audit_report as reports


def page(*ids):
    rows = [dict(api_name=i, name="Changed", description="", hidden=True) for i in ids]
    data = dict(loaderData=[dict(appid=42, language="english", groups=[dict(achievements=rows)])])
    return '<script id="valve-ssr-data">' + json.dumps(data) + '</script>'


class AuditTests(unittest.TestCase):
    def test_public(self):
        for html in (page(), page(None), page("A", "A"), page("A")[:-15], page("A").replace("42", "43")):
            with self.assertRaises(ValueError):
                audit.parse_public_page(html, "42", "english")
        public = set(audit.parse_public_page(page("B"), "42", "english"))
        self.assertEqual(audit.compare({"A"}, public), dict(added=["B"], removal_candidates=["A"], result="review"))
        self.assertEqual(audit.compare({"B"}, public)["result"], "match")

    @patch("steam_audit.local_ids", return_value={"A"})
    def test_scope(self, local):
        steam = Mock()
        steam.fetch.return_value = {"A", "B"}
        game = dict(variants=dict(default=dict(sha256="abc")))
        self.assertTrue(audit.inspect_game(None, "42", game, steam)["eligible"])
        game["variants"]["old"] = dict(sha256="def")
        self.assertFalse(audit.inspect_game(None, "42", game, steam)["eligible"])
        self.assertEqual(steam.fetch.call_count, 3)

    def test_incomplete_pages(self):
        for field in ('"total_count": 2', '"has_more": true', '"next_cursor": "next"'):
            with self.assertRaises(ValueError):
                audit.parse_public_page(page("A").replace('"groups"', field + ', "groups"'), "42", "english", audit=True)
        for field in ('"archived": true', '"ispublic": false', '"developeronly": true'):
            with self.assertRaises(ValueError):
                html = page("A").replace('"achievements"', field + ', "achievements"')
                audit.parse_public_page(html, "42", "english", audit=True)

    @patch("steam_audit.time.sleep")
    @patch("steam_audit.urllib.request.urlopen")
    def test_backoff(self, urlopen, sleep):
        response = Mock(status=200, url=audit.source("42"), headers={})
        response.read.return_value = page("A").encode()
        handle = Mock()
        handle.__enter__ = Mock(return_value=response)
        handle.__exit__ = Mock(return_value=False)
        urlopen.side_effect = [
            urllib.error.HTTPError("", 429, "", {"Retry-After": "5"}, None),
            urllib.error.HTTPError("", 503, "", {}, None), handle]
        steam = audit.Steam()
        self.assertEqual(steam.fetch("42"), {"A"})
        self.assertEqual(steam.requests, 3)
        self.assertGreater(sleep.call_args_list[1].args[0], 4.9)
        self.assertGreater(sleep.call_args_list[2].args[0], 3.9)
        response.headers["Age"] = "301"
        urlopen.side_effect = [handle]
        with self.assertRaisesRegex(ValueError, "Stale"):
            steam.fetch("42")


class CatalogTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.output = self.root / "audit"
        self.games = {}
        for app in ("42", "43"):
            payload = dict(version=2, app_id=app, variant_id="default", languages=["english"],
                           achievements={"A": dict(translations=dict(english=dict(name="Old", description="Desc")))})
            data = json.dumps(payload).encode()
            path = self.root / audit.catalog_v2.translation_json_relative_path(app, "default")
            path.parent.mkdir(parents=True)
            path.write_bytes(data)
            variant = dict(format="json", languages=["english"], achievements=1,
                           json=dict(version=2, size=len(data), sha256=hashlib.sha256(data).hexdigest()))
            self.games[app] = dict(name="Game", variants=dict(default=variant), contributors=["Test"],
                                   submitted_at="2026-01-01", updated_at="2026-01-01")
        self.catalog = dict(version=2, games=self.games)
        audit.catalog_v2.write_catalog(self.catalog, root=self.root)
        self.steam = Mock(requests=0)
        self.steam.fetch.return_value = {"A", "B"}

    def inspect(self):
        return audit.inspect_game(self.root, "42", self.games["42"], self.steam)

    def test_text_only_and_missing_ids(self):
        for public, expected in [({"A"}, "match"), ({"B"}, "unverified"), ({"A", "B"}, "outdated")]:
            self.steam.fetch.return_value = public
            row = self.inspect()
            self.assertEqual(row["result"], expected)
            self.assertEqual(row["original_text"], "unverified")
        for status in ("possibly_ineffective", "outdated"):
            self.games["42"]["status"] = status
            self.assertFalse(self.inspect()["eligible"])

    def test_binary(self):
        data = (b"\x00bits\0\x000\0\x01name\0A\0\x00display\0\x00name\0\x01english\0Name\0\x08"
                b"\x00desc\0\x01english\0Desc\0" + b"\x08" * 5)
        path = self.root / audit.catalog_v2.schema_relative_path("42", "default")
        path.write_bytes(data)
        variant = dict(sha256=hashlib.sha256(data).hexdigest(), languages=["english"], achievements=1)
        self.assertEqual(audit.local_ids(self.root, "42", "default", variant), {"A"})
        path.write_bytes(b"changed")
        with self.assertRaises(ValueError):
            audit.local_ids(self.root, "42", "default", variant)

    def test_unverified_input(self):
        self.steam.fetch.side_effect = audit.PublicDataError("Public text is incomplete")
        row = self.inspect()
        self.assertFalse(row["eligible"])
        self.assertEqual(row["error"], "Public text is incomplete")
        self.assertNotIn("Old", json.dumps(row))

    def test_confirmation(self):
        for second in (TimeoutError(), {"A"}, {"A", "C"}):
            self.steam.fetch.side_effect = [{"A", "B"}, second]
            self.assertFalse(self.inspect()["eligible"])

    @patch("steam_audit_report.subprocess.check_output")
    def test_resume(self, git):
        git.side_effect = ["a" * 40, "", "a" * 40, "", "b" * 40, ""]
        first = reports.scan(self.root, self.output, self.steam, limit=1)
        self.assertIn("unfinished 1", reports.summary(first))
        self.steam.fetch.side_effect = TimeoutError()
        resumed = reports.scan(self.root, self.output, self.steam, resume=True)
        self.assertTrue(resumed["games"]["42"]["cached"])
        self.assertFalse(resumed["games"]["42"]["eligible"])
        self.assertEqual(resumed["games"]["43"]["result"], "unverified")
        with self.assertRaises(ValueError):
            reports.scan(self.root, self.output, self.steam, resume=True)

    @patch("steam_audit_publish.configure_git_identity")
    @patch("steam_audit_publish.run")
    def test_publish(self, run, identity):
        run.return_value.stdout = json.dumps(self.catalog)
        report = dict(snapshot="a" * 40, games={"42": self.inspect()})
        publication.publish(report, self.root)
        self.assertEqual(report["marked"], ["42"])
        self.games["42"]["status"] = "outdated"
        self.assertEqual(audit.catalog_v2.load_catalog(root=self.root), self.catalog)
        self.assertEqual(run.call_args.args[0], ["git", "push", "origin", "HEAD:main"])
        run.reset_mock()
        publication.publish(report, self.root)
        self.assertFalse(any(c.args[0][1] == "commit" for c in run.call_args_list))

    @patch("steam_audit_publish.run")
    def test_stale(self, run):
        run.return_value.stdout = json.dumps(self.catalog)
        for change in ("status", "hash", "pending", "age"):
            row = self.inspect()
            if change == "age":
                row["checked_at"] = "2020-01-01T00:00:00+00:00"
            if change == "status":
                self.games["42"]["status"] = "possibly_ineffective"
            if change == "hash":
                row["variants"]["default"]["sha256"] = "0" * 64
            pending = self.root / "files/42/submission.json"
            if change == "pending":
                pending.touch()
            audit.catalog_v2.write_catalog(self.catalog, root=self.root)
            report = dict(snapshot="a" * 40, games={"42": row})
            publication.publish(report, self.root)
            self.assertIn("skip", row)
            self.assertNotIn("marked", report)
            self.games["42"].pop("status", None)
            pending.unlink(missing_ok=True)

    @patch("steam_audit_publish.run")
    def test_validator_failure(self, run):
        def command(args):
            if args[1] == "workflow-scripts/check_repository.py":
                raise subprocess.CalledProcessError(1, args)
            return Mock(stdout=json.dumps(self.catalog))

        run.side_effect = command
        report = dict(snapshot="a" * 40, games={"42": self.inspect()})
        with self.assertRaises(subprocess.CalledProcessError):
            publication.publish(report, self.root)
        self.assertFalse(any(c.args[0][1] in {"commit", "push"} for c in run.call_args_list))
        self.assertNotIn("marked", report)

    @patch("steam_audit_publish.configure_git_identity")
    @patch("steam_audit_publish.run")
    def test_push_race(self, run, identity):
        def command(args):
            if args[1] == "push":
                raise subprocess.CalledProcessError(1, args)
            return Mock(stdout=json.dumps(self.catalog))

        run.side_effect = command
        report = dict(snapshot="a" * 40, games={"42": self.inspect()})
        with self.assertRaises(subprocess.CalledProcessError):
            publication.publish(report, self.root)
        self.assertNotIn("marked", report)

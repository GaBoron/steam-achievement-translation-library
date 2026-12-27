"""Scan a clean main checkout. Save one JSON checkpoint per game, never Steam text."""
import argparse
import json
import os
import subprocess
import time
from collections import Counter
from pathlib import Path

import catalog_v2
from steam_audit import Steam, inspect_game


def save(path, value):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    tmp.replace(path)


def summary(report):
    counts = Counter(row["result"] for row in report["games"].values())
    checked = len(report["games"])
    skipped = sum(row["result"] == "outdated" and not row["eligible"] for row in report["games"].values())
    return (f"### Steam audit `{report['snapshot']}`\n\n"
            f"Checked {checked} · matched {counts['match']} · confirmed outdated {counts['outdated']} · "
            f"unverified {counts['unverified']} · skipped {skipped} · unfinished {report['total'] - checked} · "
            f"auto-marked {len(report.get('marked', []))}\n\n"
            f"{report['requests']} requests in {report['seconds']} s. Text changes unverified.\n")


def scan(root, output, steam, app_id="", limit=None, resume=False, budget=3600):
    def git(*args):
        return subprocess.check_output(["git", *args], cwd=root, text=True).strip()

    snapshot = git("rev-parse", "HEAD")
    if git("status", "--porcelain", "--", "files", "index-v2.json"):
        raise ValueError("Use a clean catalog checkout")
    games = catalog_v2.load_catalog(root=root)["games"]
    if app_id and app_id not in games:
        raise ValueError("App ID is not in this catalog")
    if limit is not None and limit <= 0:
        raise ValueError("Batch limit must be positive")
    if app_id:
        games = {app_id: games[app_id]}
    output.mkdir(parents=True, exist_ok=True)
    path = output / "report.json"
    report = dict(snapshot=snapshot, app_id=app_id, total=len(games), games={}, requests=0, seconds=0)
    if resume:
        old = json.loads(path.read_text())
        if (old["snapshot"] != snapshot or old["app_id"] != app_id
                or old["total"] != len(games) or not old["games"].keys() <= games.keys()):
            raise ValueError("Checkpoint scope changed")
        report = old
        for row in report["games"].values():
            row.update(eligible=False, cached=True, skip="resumed checkpoint")
    start = time.monotonic()
    requests, seconds = report["requests"], report["seconds"]
    pending = [app for app in games if app not in report["games"]]
    save(path, report)
    for app in pending[:limit]:
        if time.monotonic() - start >= budget:
            break
        row = inspect_game(root, app, games[app], steam)
        report["games"][app] = row
        report.update(requests=requests + steam.requests, seconds=round(seconds + time.monotonic() - start, 2))
        save(path, report)
        print(app, row["result"], row.get("error", ""), flush=True)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=catalog_v2.REPO_ROOT)
    parser.add_argument("--output", type=Path, default=Path("audit"))
    parser.add_argument("--app-id", default="")
    parser.add_argument("--limit", type=int)
    parser.add_argument("--resume", action="store_true")
    args = parser.parse_args()
    report = scan(args.root, args.output, Steam(), args.app_id, args.limit, args.resume)
    print(summary(report))
    if "GITHUB_STEP_SUMMARY" in os.environ:
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as stream:
            stream.write(summary(report))
    if "GITHUB_OUTPUT" in os.environ:
        with open(os.environ["GITHUB_OUTPUT"], "a") as stream:
            stream.write(f"candidates={int(any(r['eligible'] for r in report['games'].values()))}\n")


if __name__ == "__main__":
    main()

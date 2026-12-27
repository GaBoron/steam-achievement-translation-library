"""Apply only fresh, confirmed additions to an unchanged main checkout in Actions."""
import json
import os
import re
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path

import catalog_v2
from pr_git import configure_git_identity, run
from steam_audit import digest, local_ids, source
from steam_audit_report import save, summary


def applicable(root, app, game, row, now):
    if (not row["eligible"] or row.get("cached") or row["result"] != "outdated"
            or row["app_id"] != app or row["source"] != source(app)
            or game.get("status", "current") != "current" or set(game["variants"]) != {"default"}
            or set(row["variants"]) != {"default"}):
        return False
    age = now - datetime.fromisoformat(row["checked_at"])
    if not timedelta() <= age <= timedelta(hours=2):
        return False
    variant = game["variants"]["default"]
    evidence = row["variants"]["default"]
    if ({"label", "description"} & variant.keys() or evidence["sha256"] != digest(variant)
            or evidence["result"] != "added" or evidence["removal_candidates"] or not evidence["added"]
            or not row.get("confirmed")):
        return False
    return set(evidence["added"]).isdisjoint(local_ids(root, app, "default", variant))


def publish(report, root=catalog_v2.REPO_ROOT):
    sha = report["snapshot"]
    if not re.fullmatch("[0-9a-f]{40}", sha):
        raise ValueError("Invalid audit snapshot")
    run(["git", "fetch", "origin", "main"])
    run(["git", "checkout", "--detach", "origin/main"])
    run(["git", "merge-base", "--is-ancestor", sha, "HEAD"])
    previous = catalog_v2.validate_catalog(json.loads(run(["git", "show", f"{sha}:index-v2.json"]).stdout))
    catalog = catalog_v2.load_catalog(root=root)
    now = datetime.now(UTC)
    marked = []
    pending = any((root / "files").glob("*/submission.json"))
    for app, row in report["games"].items():
        if not row["eligible"]:
            continue
        game = catalog["games"].get(app)
        if pending:
            row["skip"] = "pending publication"
        elif not game or game != previous["games"].get(app):
            row["skip"] = "catalog changed"
        elif not applicable(root, app, game, row, now):
            row["skip"] = "stale or incomplete evidence"
        else:
            game["status"] = "outdated"
            marked.append(app)
        if "skip" in row:
            row["eligible"] = False
    if not marked:
        return
    catalog_v2.write_catalog(catalog, root=root)
    run([sys.executable, "workflow-scripts/check_repository.py"])
    configure_git_identity()
    run(["git", "commit", "-m", "chore: mark confirmed Steam achievement additions outdated", "--", "index-v2.json"])
    # A concurrent push rejects this non-fast-forward update. Never replay stale evidence.
    run(["git", "push", "origin", "HEAD:main"])
    report["marked"] = marked


def main():
    if os.getenv("GITHUB_REF") != "refs/heads/main" or os.getenv("GITHUB_ACTIONS") != "true":
        raise SystemExit("Publication requires main in GitHub Actions")
    path = Path("audit/report.json")
    report = json.loads(path.read_text())
    try:
        publish(report)
    finally:
        save(path, report)
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as stream:
            stream.write(summary(report))


if __name__ == "__main__":
    main()

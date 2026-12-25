"""Reconcile waiting-for-update review labels and close inactive submissions."""
from __future__ import annotations

from datetime import UTC, datetime, timedelta
from urllib.parse import quote, urlencode
from typing import Any

from github_repository import (
    add_issue_label,
    close_pull_request,
    comment_issue,
    github_request,
    remove_issue_label,
)
from pr_metadata import TRUSTED_ASSOCIATIONS, is_bot, is_translation_pr, pr_labels

WAIT_FOR_UPDATE_LABEL = "等待更新"
INACTIVITY_LIMIT = timedelta(days=7)


def paginated(repo: str, token: str, path: str) -> list[dict[str, Any]]:
    result = []
    separator = "&" if "?" in path else "?"
    for page in range(1, 11):
        batch = github_request("GET", repo, token, f"{path}{separator}per_page=100&page={page}")
        if not isinstance(batch, list):
            raise RuntimeError(f"Invalid GitHub list response for {path}")
        result.extend(batch)
        if len(batch) < 100:
            return result
    raise RuntimeError(f"Too many GitHub records for {path}")


def waiting_since(
    pr: dict[str, Any], reviews: list[dict[str, Any]], repo: str,
) -> datetime | None:
    """Only a maintainer's unresolved request on the current head starts the clock."""
    if (
        not is_translation_pr(pr, repo)
        or pr.get("state") != "open"
        or pr.get("draft")
        or pr.get("locked")
        or pr.get("auto_merge")
    ):
        return None
    head = (pr.get("head") or {}).get("sha")
    if not head:
        return None
    latest = {}
    activity = [pr.get("updated_at")]
    for review in sorted(reviews, key=lambda item: int(item.get("id") or 0)):
        actor = str((review.get("user") or {}).get("login") or "")
        state = review.get("state")
        if not actor or is_bot(actor) or review.get("author_association") not in TRUSTED_ASSOCIATIONS:
            continue
        if review.get("submitted_at"):
            activity.append(review["submitted_at"])
        if state in {"APPROVED", "CHANGES_REQUESTED", "DISMISSED"}:
            latest[actor.casefold()] = review
    decisions = {
        item.get("state") for item in latest.values() if item.get("commit_id") == head
    }
    if "CHANGES_REQUESTED" not in decisions or "APPROVED" in decisions:
        return None
    # Missing or malformed dates must never result in a premature closure.
    try:
        dates = [datetime.fromisoformat(str(value).replace("Z", "+00:00")) for value in activity]
        if any(value.tzinfo is None for value in dates):
            return None
        return max(dates)
    except (TypeError, ValueError):
        return None


def current_waiting_state(repo: str, token: str, number: int) -> tuple[dict[str, Any], datetime | None]:
    path = f"/pulls/{number}"
    pr = github_request("GET", repo, token, path)
    if not is_translation_pr(pr, repo) or pr.get("state") != "open":
        return pr, None
    reviews = paginated(repo, token, f"{path}/reviews")
    current = github_request("GET", repo, token, path)
    # An update or review may have arrived while reading the review list. Defer.
    if (
        current.get("updated_at") != pr.get("updated_at")
        or (current.get("head") or {}).get("sha") != (pr.get("head") or {}).get("sha")
    ):
        return {}, None
    return current, waiting_since(current, reviews, repo)


def mark_wait_for_update(repo: str, token: str, event: dict[str, Any]) -> None:
    number = int(event["pull_request"]["number"])
    pr, since = current_waiting_state(repo, token, number)
    if since is not None and WAIT_FOR_UPDATE_LABEL not in pr_labels(pr):
        add_issue_label(repo, token, number, WAIT_FOR_UPDATE_LABEL)


def delete_closed_submission_branch(repo: str, token: str, pr: dict[str, Any]) -> None:
    """Delete only the unchanged, unused branch of the submission just closed."""
    number = int(pr["number"])
    head = pr.get("head") or {}
    branch = str(head.get("ref") or "")
    sha = str(head.get("sha") or "")
    closed = github_request("GET", repo, token, f"/pulls/{number}")
    if (
        not is_translation_pr(closed, repo)
        or closed.get("state") != "closed"
        or closed.get("merged")
        or not is_translation_pr(pr, repo)
        or not sha
        or (closed.get("head") or {}).get("sha") != sha
        or (closed.get("head") or {}).get("ref") != branch
    ):
        return

    query = urlencode({"state": "open", "head": f"{repo.split('/', 1)[0]}:{branch}"})
    if paginated(repo, token, f"/pulls?{query}"):
        return
    encoded = quote(branch, safe="/")
    ref = github_request("GET", repo, token, f"/git/ref/heads/{encoded}", allow_404=True)
    if ref is None:
        return
    if (ref.get("object") or {}).get("sha") != sha:
        print(f"#{number}: branch advanced after the expiry check; preserving it")
        return
    github_request("DELETE", repo, token, f"/git/refs/heads/{encoded}", allow_404=True)


def reconcile_waiting_prs(repo: str, token: str, *, now: datetime | None = None, dry_run: bool = False) -> None:
    now = now or datetime.now(UTC)
    pulls = paginated(repo, token, "/pulls?state=open&base=main")
    for item in pulls:
        if not is_translation_pr(item, repo):
            continue
        number = int(item["number"])
        pr, since = current_waiting_state(repo, token, number)
        if not pr or pr.get("state") != "open":
            continue
        labeled = WAIT_FOR_UPDATE_LABEL in pr_labels(pr)
        if since is None:
            if labeled:
                print(f"#{number}: no longer waiting for a revision")
                if not dry_run:
                    remove_issue_label(repo, token, number, WAIT_FOR_UPDATE_LABEL)
            continue
        if now - since < INACTIVITY_LIMIT:
            print(f"#{number}: waiting since {since.isoformat()}")
            if not labeled and not dry_run:
                add_issue_label(repo, token, number, WAIT_FOR_UPDATE_LABEL)
            continue

        print(f"#{number}: revision inactive for at least seven days")
        if dry_run:
            continue
        # Recheck immediately before closing; never close a newer or approved submission.
        current, current_since = current_waiting_state(repo, token, number)
        if current_since is None or now - current_since < INACTIVITY_LIMIT:
            continue
        close_pull_request(repo, token, number)
        comment_issue(
            repo, token, number,
            "本 PR 收到修改请求后已连续 7 天没有更新，现自动关闭。"
            "机器人将清理未变化且未被其他 PR 使用的投稿分支，讨论记录仍保留。"
            "感谢你的投稿！如果之后完成了修改，可以按[贡献指南](https://github.com/GaBoron/steam-achievement-translation-library/blob/main/docs/CONTRIBUTING.md)重新投稿。\n\n"
            "This PR has been closed automatically after seven days of inactivity following a request for changes. "
            "The unused, unchanged submission branch will be removed. Please submit again once your revision is ready. Thank you for contributing!",
        )
        delete_closed_submission_branch(repo, token, current)

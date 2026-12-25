import sys
import unittest
from datetime import UTC, datetime, timedelta
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "workflow-scripts"))
from pr_waiting import WAIT_FOR_UPDATE_LABEL, delete_closed_submission_branch, mark_wait_for_update, reconcile_waiting_prs, waiting_since


REPO = "owner/library"
NOW = datetime(2026, 12, 25, 12, tzinfo=UTC)
OLD = NOW - timedelta(days=7)


def pull(age=timedelta(days=7), **changes):
    return {
        "number": 42,
        "state": "open",
        "draft": False,
        "auto_merge": None,
        "updated_at": (NOW - age).isoformat(),
        "head": {"sha": "reviewed", "ref": "translation-library/issue-1", "repo": {"full_name": REPO}},
        "base": {"ref": "main"},
        "labels": [{"name": WAIT_FOR_UPDATE_LABEL}],
        **changes,
    }


def review(state="CHANGES_REQUESTED", sha="reviewed", **changes):
    return {
        "id": 1, "state": state, "commit_id": sha,
        "user": {"login": "maintainer"}, "author_association": "OWNER",
        "submitted_at": OLD.isoformat(),
        **changes,
    }


class WaitingReviewTests(unittest.TestCase):
    def test_only_current_head_request_can_expire(self):
        self.assertEqual(waiting_since(pull(), [review()], REPO), OLD)
        for pr, reviews in (
            (pull(), [review(sha="previous")]),
            (pull(), []),
            (pull(draft=True), [review()]),
            (pull(locked=True), [review()]),
            (pull(auto_merge={"enabled_by": {}}), [review()]),
            (pull(state="closed"), [review()]),
            (pull(base={"ref": "other"}), [review()]),
            (pull(), [review(author_association="CONTRIBUTOR")]),
            (pull(), [review(), review("APPROVED", id=2)]),
            (pull(), [review(), review("DISMISSED", id=2)]),
        ):
            with self.subTest(pr=pr, reviews=reviews):
                self.assertIsNone(waiting_since(pr, reviews, REPO))

    def test_recent_activity_delays_closure(self):
        recent = NOW - timedelta(days=2)
        self.assertEqual(waiting_since(pull(age=NOW - recent), [review()], REPO), recent)
        self.assertEqual(waiting_since(pull(), [review(submitted_at=recent.isoformat())], REPO), recent)

    @patch("pr_waiting.add_issue_label")
    @patch("pr_waiting.current_waiting_state")
    def test_rereview_restores_missing_label(self, current, add_label):
        current.return_value = (pull(labels=[]), OLD)
        mark_wait_for_update(REPO, "token", {"pull_request": {"number": 42}})
        add_label.assert_called_once_with(REPO, "token", 42, WAIT_FOR_UPDATE_LABEL)

    @patch("pr_waiting.delete_closed_submission_branch")
    @patch("pr_waiting.comment_issue")
    @patch("pr_waiting.close_pull_request")
    @patch("pr_waiting.current_waiting_state")
    @patch("pr_waiting.paginated")
    def test_close_and_comment_exactly_at_seven_days(self, list_pulls, current, close, comment, delete):
        list_pulls.return_value = [pull()]
        current.return_value = (pull(), OLD)
        reconcile_waiting_prs(REPO, "token", now=NOW)
        close.assert_called_once_with(REPO, "token", 42)
        comment.assert_called_once()
        self.assertEqual(comment.call_args.args[:3], (REPO, "token", 42))
        delete.assert_called_once_with(REPO, "token", pull())

    @patch("pr_waiting.paginated", return_value=[])
    @patch("pr_waiting.github_request")
    def test_branch_deleted_only_when_closed_and_unchanged(self, request, list_open):
        request.side_effect = [pull(state="closed"), {"object": {"sha": "reviewed"}}, None]
        delete_closed_submission_branch(REPO, "token", pull())
        self.assertEqual(request.call_args.args[:4],
                         ("DELETE", REPO, "token", "/git/refs/heads/translation-library/issue-1"))

    @patch("pr_waiting.paginated", return_value=[])
    @patch("pr_waiting.github_request")
    def test_branch_preserved_when_reopened_or_advanced(self, request, list_open):
        for responses in (
            [pull()],
            [pull(state="closed"), {"object": {"sha": "newer"}}],
            [pull(state="closed"), None],
        ):
            with self.subTest(responses=responses):
                request.reset_mock()
                request.side_effect = responses
                delete_closed_submission_branch(REPO, "token", pull())
                self.assertTrue(all(call.args[0] == "GET" for call in request.call_args_list))
        list_open.return_value = [pull()]
        request.reset_mock()
        request.side_effect = [pull(state="closed")]
        delete_closed_submission_branch(REPO, "token", pull())
        request.assert_called_once_with("GET", REPO, "token", "/pulls/42")

    @patch("pr_waiting.comment_issue")
    @patch("pr_waiting.close_pull_request")
    @patch("pr_waiting.current_waiting_state")
    @patch("pr_waiting.paginated")
    def test_new_revision_between_scan_and_close_is_not_closed(self, list_pulls, current, close, comment):
        list_pulls.return_value = [pull()]
        current.side_effect = [(pull(), OLD), (pull(), None)]
        reconcile_waiting_prs(REPO, "token", now=NOW)
        close.assert_not_called()
        comment.assert_not_called()

    @patch("pr_waiting.comment_issue")
    @patch("pr_waiting.close_pull_request")
    @patch("pr_waiting.add_issue_label")
    @patch("pr_waiting.current_waiting_state")
    @patch("pr_waiting.paginated")
    def test_dry_run_and_recent_submission_never_close(self, list_pulls, current, add_label, close, comment):
        list_pulls.return_value = [pull()]
        current.return_value = (pull(labels=[]), OLD)
        reconcile_waiting_prs(REPO, "token", now=NOW, dry_run=True)
        close.assert_not_called()
        comment.assert_not_called()
        add_label.assert_not_called()
        current.return_value = (pull(labels=[]), OLD + timedelta(seconds=1))
        reconcile_waiting_prs(REPO, "token", now=NOW)
        add_label.assert_called_once_with(REPO, "token", 42, WAIT_FOR_UPDATE_LABEL)
        close.assert_not_called()
        comment.assert_not_called()


if __name__ == "__main__":
    unittest.main()

import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "workflow-scripts"))
from pr_comment_workflow import handle_comment


REPO = "owner/library"
TOKEN = "token"
BOT = {"login": "github-actions[bot]", "id": 41898282, "type": "Bot"}


def event(number=42, login="contributor", user_id=123, body="已修改", **changes):
    return {
        "action": "created",
        "issue": {"number": number, "state": "open", "pull_request": {"url": "test"}},
        "comment": {"user": {"login": login, "id": user_id, "type": "User"}, "body": body},
        **changes,
    }


def pull(**changes):
    return {
        "number": 42,
        "state": "open",
        "head": {"ref": "translation-library/issue-1", "repo": {"full_name": REPO}},
        "base": {"ref": "main"},
        "labels": [{"name": "翻译投稿"}],
        **changes,
    }


class UpdateReminderTests(unittest.TestCase):
    def setUp(self):
        self.request = patch("pr_comment_workflow.github_request", return_value=pull()).start()
        self.comments = patch("pr_comment_workflow.issue_comments", return_value=[]).start()
        self.post = patch("pr_comment_workflow.comment_issue").start()
        self.addCleanup(patch.stopall)

    def test_attachment_without_command_gets_help(self):
        handle_comment(REPO, TOKEN, event(body="[UserGameStatsSchema_123.json](https://github.com/user-attachments/files/1/schema.json)\\n已修改"))
        self.post.assert_called_once()
        repo, token, number, text = self.post.call_args.args
        self.assertEqual((repo, token, number), (REPO, TOKEN, 42))
        self.assertIn("<!-- translation-library-update-reminder:123 -->", text)
        self.assertIn("@contributor", text)
        self.assertIn("`/update doc`", text)
        self.assertIn("同一条评论", text)
        self.assertIn("`/update id <App ID>`", text)
        self.assertNotIn("`/update summary", text)
        self.assertIn("如果无需更新 PR，请忽略此提醒。", text)

    def test_dedup_is_by_pr_and_user(self):
        posted = {}
        self.comments.side_effect = lambda repo, token, number: posted.get(number, [])
        self.post.side_effect = lambda repo, token, number, body: posted.setdefault(number, []).append({"user": BOT, "body": body})
        handle_comment(REPO, TOKEN, event())
        handle_comment(REPO, TOKEN, event(body="第二条评论"))
        handle_comment(REPO, TOKEN, event(login="changed-login", user_id=123))
        handle_comment(REPO, TOKEN, event(login="other", user_id=456))
        handle_comment(REPO, TOKEN, event(number=43))
        self.assertEqual(self.post.call_count, 3)
        self.assertEqual([call.args[2] for call in self.post.call_args_list], [42, 42, 43])

    def test_owner_bots_and_edits_are_skipped(self):
        for payload in (
            event(login="OWNER"),
            event(login="github-actions[bot]"),
            event(comment={"user": {"login": "other-app", "id": 42, "type": "Bot"}, "body": "text"}),
            event(action="edited"),
            event(issue={"number": 42, "state": "closed", "pull_request": {"url": "test"}}),
            event(issue={"number": 42, "state": "open", "pull_request": {"url": "test"}, "locked": True}),
            event(issue={"number": 42, "state": "open"}),
        ):
            with self.subTest(payload=payload):
                handle_comment(REPO, TOKEN, payload)
        self.request.assert_not_called()
        self.post.assert_not_called()

    def test_only_open_translation_prs_get_reminders(self):
        for pr in (
            pull(state="closed"),
            pull(locked=True),
            pull(head={"ref": "maintenance", "repo": {"full_name": REPO}}),
            pull(base={"ref": "other"}),
            pull(head={"ref": "translation-library/issue-1", "repo": {"full_name": "other/library"}}),
        ):
            self.request.return_value = pr
            handle_comment(REPO, TOKEN, event())
        self.comments.assert_not_called()
        self.post.assert_not_called()

    def test_user_cannot_spoof_bot_reminder(self):
        self.comments.return_value = [{"user": {"login": "other"}, "body": "<!-- translation-library-update-reminder:123 -->"}]
        handle_comment(REPO, TOKEN, event())
        self.post.assert_called_once()

    def test_commands_keep_existing_routing(self):
        with patch("pr_comment_workflow.apply_pr_update") as update, patch(
            "pr_comment_workflow.force_refresh_pr"
        ) as refresh, patch("pr_comment_workflow.close_comment_is_authorized", return_value=True), patch(
            "pr_comment_workflow.close_request_comment", return_value="close confirmation"
        ):
            handle_comment(REPO, TOKEN, event(body="/update doc\\nattachment"))
            handle_comment(REPO, TOKEN, event(body="/force-refresh"))
            handle_comment(REPO, TOKEN, event(body="/close 已无需投稿"))
            update.assert_called_once()
            refresh.assert_called_once()
        self.comments.assert_not_called()
        self.post.assert_called_once_with(REPO, TOKEN, 42, "close confirmation")

    def test_command_list_matches_pr_kind(self):
        self.request.return_value = pull(labels=[{"name": "更新文件"}])
        handle_comment(REPO, TOKEN, event())
        text = self.post.call_args.args[3]
        self.assertIn("`/update summary <更新说明>`", text)
        self.assertNotIn("`/update id", text)
        self.request.return_value = pull(labels=[{"name": "报告错误"}])
        handle_comment(REPO, TOKEN, event())
        text = self.post.call_args.args[3]
        for command in ("name", "type", "reason", "reference"):
            self.assertIn(f"`/update {command}", text)
        self.assertNotIn("`/update doc", text)


if __name__ == "__main__":
    unittest.main()

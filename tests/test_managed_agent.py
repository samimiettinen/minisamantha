from contextlib import redirect_stdout
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "skills/install-minisamantha/scripts"))
import capability_card  # noqa: E402
import health_report  # noqa: E402
import playbook_release as release  # noqa: E402
from check_whatsapp import Refused, check_policy  # noqa: E402
from scaffold import scaffold  # noqa: E402

OWNER = "+15555550100"
BOOK = "# Playbook\n\n## Input\nx\n\n## Output\n{}\n\n## Quality bar\nx\n\n## Never\nx\n"


class Base(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.home = Path(folder.name).resolve()
        self.root = scaffold(self.home / "profile", OWNER, [])
        self.books = self.root / "workspaces/owner/playbooks"

    def change(self, edit):
        path = self.root / "openclaw.json"
        cfg = json.loads(path.read_text())
        edit(cfg)
        path.write_text(json.dumps(cfg))


class ReleaseTests(Base):
    def setUp(self):
        super().setUp()
        self.repo = self.home / "repo"
        (self.repo / "jobs").mkdir(parents=True)
        self.git("init", "-q")

    def git(self, *args):
        env = dict(os.environ, GIT_AUTHOR_NAME="t", GIT_COMMITTER_NAME="t",
                   GIT_AUTHOR_EMAIL="t@example.com", GIT_COMMITTER_EMAIL="t@example.com")
        return subprocess.run(["git", "-C", str(self.repo), *args], env=env, check=True,
                              capture_output=True, text=True).stdout.strip()

    def commit(self, **books):
        for name, text in books.items():
            (self.repo / "jobs" / (name.replace("_", "-") + ".md")).write_text(text)
        self.git("add", "-A")
        self.git("commit", "-qm", "release")
        return self.git("rev-parse", "HEAD")

    def code(self, commit):
        return release.plan(self.root, self.repo, commit, "jobs")[2]

    def test_install_and_roll_back_two_releases(self):
        original = release.installed(self.books)
        first = self.commit(research_note=BOOK.format("one"), new_job=BOOK.format("new"))
        release.apply(self.root, self.repo, first, self.code(first), "jobs")
        self.assertEqual((self.books / "research-note.md").read_text(), BOOK.format("one"))
        self.assertIn("question-set.md", release.installed(self.books))  # not in the release, kept
        self.assertEqual((self.books / "new-job.md").stat().st_mode & 0o777, 0o600)
        second = self.commit(research_note=BOOK.format("two"))
        release.apply(self.root, self.repo, second, self.code(second), "jobs")
        self.assertEqual(release.state(self.root)["commit"], second)
        self.assertEqual(release.rollback(self.root), first)
        self.assertEqual((self.books / "research-note.md").read_text(), BOOK.format("one"))
        self.assertIsNone(release.rollback(self.root))
        self.assertEqual(release.installed(self.books), original)
        with self.assertRaises(Refused):
            release.rollback(self.root)
        check_policy(self.root, "closed")  # settings were never touched

    def test_approval_covers_commit_and_installed_text(self):
        first = self.commit(research_note=BOOK.format("one"))
        code = self.code(first)
        other = self.commit(research_note=BOOK.format("other"))
        before = release.installed(self.books)
        with self.assertRaises(Refused):
            release.apply(self.root, self.repo, other, code, "jobs")
        self.assertEqual(release.installed(self.books), before)
        (self.books / "question-set.md").write_text("edited after the preview")
        with self.assertRaises(Refused):
            release.apply(self.root, self.repo, first, code, "jobs")
        self.assertFalse((self.root / "releases").exists())

    def test_unsafe_releases_are_refused(self):
        good = self.commit(research_note=BOOK.format("one"))
        for commit in (good[:12], "HEAD", "-x", "0" * 40):
            with self.subTest(commit=commit), self.assertRaises(Refused):
                release.release_books(self.repo, commit, "jobs")
        for folder in ("../jobs", "/jobs", "jobs:x", "missing"):
            with self.subTest(folder=folder), self.assertRaises(Refused):
                release.release_books(self.repo, good, folder)
        for text in ("no sections", BOOK.format("hidden \u202e text"), BOOK.format("x" * 21000)):
            bad = self.commit(research_note=text)
            with self.subTest(text=text[:12]), self.assertRaises(Refused):
                release.release_books(self.repo, bad, "jobs")
        (self.repo / "jobs/research-note.md").unlink()
        (self.repo / "jobs/research-note.md").symlink_to("/etc/hosts")
        with self.assertRaises(Refused):
            release.release_books(self.repo, self.commit(), "jobs")

    def test_shipped_playbooks_are_a_valid_release(self):
        shipped = ROOT / release.BOOKS
        commit = self.commit(**{p.stem.replace("-", "_"): p.read_text() for p in shipped.glob("*.md")})
        self.assertEqual(len(release.release_books(self.repo, commit, "jobs")), 9)


class CardTests(Base):
    def test_card_follows_settings_and_refuses_drift(self):
        text = capability_card.card(self.root)
        self.assertIn("WhatsApp is closed", text)
        self.assertIn("market-note", text)
        self.assertNotIn("Read a copy of your calendar", text)
        self.assertNotIn(OWNER, text)
        self.change(lambda c: c["channels"]["whatsapp"].update(enabled=True, dmPolicy="allowlist"))
        (self.root / "workspaces/owner/sources/calendar.md").write_text("x")
        text = capability_card.card(self.root)
        self.assertIn("Your private WhatsApp messages only.", text)
        self.assertIn("Read a copy of your calendar", text)
        with redirect_stdout(io.StringIO()):
            self.assertEqual(capability_card.main(["--profile-dir", str(self.root), "--write"]), 0)
        self.assertEqual((self.root / "workspaces/owner/CAPABILITIES.md").read_text(), text)
        self.change(lambda c: c["tools"]["allow"].append("exec"))
        with self.assertRaises(Refused):
            capability_card.card(self.root)


class HealthTests(Base):
    def outputs(self, connected=True, job="ok", rpc=True, command="2026.12.26"):
        now = int(time.time() * 1000)
        account = {"accountId": "default", "running": True, "connected": connected}
        replies = {
            "gateway": {"rpc": {"ok": rpc, "version": "2026.12.26"}, "cli": {"version": command}},
            "channels": {"ts": now, "channelDefaultAccountId": {"whatsapp": "default"},
                         "channelAccounts": {"whatsapp": [account]},
                         "channels": {"whatsapp": {**account, "linked": True, "configured": True,
                                                   "self": {"e164": "+15555550199"}}}},
            "automations": {"jobs": [{"name": "Secret client job", "enabled": True,
                                      "state": {"lastRunStatus": job, "lastError": "secret detail"}}]}}
        return lambda *args: json.dumps(replies[args[0]]).encode()

    def setUp(self):
        super().setUp()
        self.change(lambda c: c["channels"]["whatsapp"].update(enabled=True, dmPolicy="allowlist"))
        self.backups = self.home / "backups"
        self.backups.mkdir()
        (self.backups / "client-name.tar.gz").write_text("x")

    def rows(self, **kwargs):
        rows = health_report.report(self.root, self.backups, self.outputs(**kwargs))
        for private in (OWNER, "+15555550199", "Secret", "secret", "client-name", str(self.home)):
            self.assertNotIn(private, repr(rows))
        return {name: status for name, status, _ in rows}

    def test_healthy_and_failing_reports_hold_no_content(self):
        good = self.rows()
        self.assertNotIn("FAIL", [v for k, v in good.items() if k != "Free disk"])
        self.assertEqual(self.rows(connected=False)["WhatsApp"], "FAIL")
        self.assertEqual(self.rows(job="error")["Scheduled jobs"], "FAIL")
        self.assertEqual(self.rows(rpc=False)["Gateway"], "FAIL")
        self.assertEqual(self.rows(command="2026.12.18")["Gateway"], "FAIL")
        self.assertEqual(self.rows(command="secret")["Gateway"], "FAIL")
        (self.root / "workspaces/owner/sources/calendar.md").write_text("# x\n\nUNAVAILABLE: source-unreachable.")
        self.assertEqual(self.rows()["Calendar and market copies"], "FAIL")
        self.change(lambda c: c["tools"]["allow"].append("exec"))
        self.assertEqual(self.rows()["Settings"], "FAIL")
        rows = health_report.report(self.root, None, lambda *_: b"not json secret")
        self.assertNotIn("secret", repr(rows))
        self.assertEqual({n: s for n, s, _ in rows}["Gateway"], "FAIL")


if __name__ == "__main__":
    unittest.main()

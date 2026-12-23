"""Synthetic starter profiles only, no linked phones or real credentials."""
from contextlib import redirect_stdout
import copy
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import time
import unittest
from unittest import mock

SCRIPTS = Path(__file__).resolve().parents[1] / "skills/install-minisamantha/scripts"
sys.path.insert(0, str(SCRIPTS))
import check_whatsapp as wa
import scaffold

OWNER = "+15555550100"
BOT = "+15555550101"
ROOM = {"slug": "pilot", "jid": "111111111111111111@g.us", "tier": "T2"}
NOW = 1_800_000_000_000


def snapshot():
    return {
        "ts": NOW,
        "channelDefaultAccountId": {"whatsapp": "default"},
        "channelAccounts": {"whatsapp": [{"accountId": "default", "enabled": True,
                                           "running": True, "connected": True}]},
        "channels": {"whatsapp": {"configured": True, "linked": True, "running": True,
                                   "connected": True, "self": {"e164": BOT}}},
    }


class WhatsAppTests(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.root = Path(d.name).resolve() / "kit"
        scaffold.scaffold(self.root, OWNER, [ROOM])
        self.cfg = self.root / "openclaw.json"

    def stage(self, stage):
        rules = json.loads(self.cfg.read_text())
        enabled, dm, group = wa.STAGES[stage]
        rules["channels"]["whatsapp"].update(enabled=enabled, dmPolicy=dm, groupPolicy=group)
        self.cfg.write_text(json.dumps(rules))
        return rules

    def cli(self, stage, report=None):
        out = io.StringIO()
        args = ["--profile-dir", str(self.root), "--stage", stage]
        stdin = mock.Mock()
        if report is not None:
            args.append("--status-stdin")
            stdin.buffer = io.BytesIO(report)
        with mock.patch.object(sys, "stdin", stdin), redirect_stdout(out):
            rc = wa.main(args)
        for private in (OWNER, BOT, ROOM["jid"], "sensitive-detail", str(self.root)):
            self.assertNotIn(private, out.getvalue())
        return rc

    def test_exact_stages_and_no_mutation(self):
        for stage in wa.STAGES:
            self.stage(stage)
            before = self.cfg.read_bytes()
            for other in wa.STAGES:
                self.assertEqual(self.cli(other), int(stage != other))
            self.assertEqual(before, self.cfg.read_bytes())

    def test_control_overrides_and_unsafe_activations(self):
        valid = self.stage("pilot")
        for path, replacement in [
            ("channels.whatsapp.accounts", {"default": {"groupPolicy": "open"}}),
            ("channels.whatsapp.groupAllowFrom", ["*"]),
            ("channels.whatsapp.allowFrom", [OWNER, BOT]),
            ("channels.whatsapp.groupPolicy", "open"),
            ("channels.whatsapp.configWrites", True),
            ("channels.whatsapp.selfChatMode", True),
            ("channels.whatsapp.enabled", 1),
            ("channels.whatsapp.groups", {"*": {"requireMention": True}}),
            ("channels.whatsapp.groups", {ROOM["jid"]: {"requireMention": False}}),
            ("agents.entries.group-pilot.tools", {"allow": ["read"]}),
            ("agents.entries.group-pilot.groupChat.mentionPatterns", ["bot"]),
            ("agents.entries.group-pilot.workspace", str(self.root / "workspaces" / "owner")),
            ("session.dmScope", "main"), ("commands.ownerAllowFrom", ["*"]),
            ("bindings", []), ("approvals", {"exec": {"enabled": True}}),
            ("channels.telegram", {"enabled": True}), ("broadcast", {"room": ["owner"]}),
            ("gateway.bind", "lan"), ("tools.exec.security", "full"),
        ]:
            with self.subTest(path=path):
                data = copy.deepcopy(valid)
                item = data
                *parents, field = path.split(".")
                for key in parents:
                    item = item[key]
                item[field] = replacement
                self.cfg.write_text(json.dumps(data))
                self.assertEqual(self.cli("pilot"), 1)

    def test_pilot_rejects_no_group_or_more_than_one(self):
        for i, groups in enumerate(([], [ROOM, dict(ROOM, slug="other", jid="222222222222222222@g.us")])):
            root = self.root.parent / str(i)
            scaffold.scaffold(root, OWNER, groups)
            self.root, self.cfg = root, root / "openclaw.json"
            self.stage("pilot")
            self.assertEqual(self.cli("pilot"), 1)

    def test_owner_requires_approved_room_before_pilot_transition(self):
        self.stage("owner")
        self.assertEqual(wa.check_policy(self.root, "owner", True), OWNER)
        for i, rooms in enumerate(([], [dict(ROOM, tier="T5")],
                                  [ROOM, dict(ROOM, slug="other", jid="222222222222222222@g.us")])):
            root = self.root.parent / str(i)
            scaffold.scaffold(root, OWNER, rooms)
            self.root, self.cfg = root, root / "openclaw.json"
            self.stage("owner")
            self.assertEqual(wa.check_policy(root, "owner"), OWNER)
            with self.assertRaisesRegex(wa.Refused, "exactly-one"):
                wa.check_policy(root, "owner", True)

    def test_memory_index_and_reviews_are_owner_only(self):
        owner = self.root / "workspaces" / "owner"
        for name in ("MEMORY.md", "playbooks/skill-review.md", "playbooks/memory-review.md"):
            path = owner / name
            self.assertEqual(path.stat().st_mode & 0o777, 0o600)
            self.assertEqual(path.read_bytes(), (scaffold.ASSETS / name).read_bytes())
            for agent in ("group-pilot", "unbound"):
                self.assertFalse((owner.parent / agent / name).exists())

    def test_room_registry_change_cannot_admit_t4(self):
        self.stage("pilot")
        (self.root / "groups.local.json").write_text(json.dumps([dict(ROOM, tier="T4")]))
        self.assertEqual(self.cli("pilot"), 1)

    def test_untrusted_or_unreadable_inputs(self):
        self.cfg.chmod(0o644)
        self.assertEqual(self.cli("closed"), 1)
        self.cfg.chmod(0o600)
        self.cfg.write_text('{"sensitive-detail":1,"sensitive-detail":2}')
        self.assertEqual(self.cli("closed"), 1)
        with self.assertRaises(wa.Refused):
            wa.parse(b'{"a":false,"a":true}')
        self.cfg.unlink()
        self.cfg.symlink_to(self.root / "groups.local.json")
        self.assertEqual(self.cli("closed"), 1)

    def test_rejects_stale_unlinked_offline_and_wrong_identity(self):
        wa.check_status(snapshot(), OWNER, NOW, "owner")
        for field, value in [("connected", False), ("running", False), ("linked", False),
                             ("configured", False), ("lastError", "sensitive-detail"),
                             ("restartPending", True), ("healthState", "logged-out"),
                             ("probe", {"ok": False}), ("statusState", "unstable"),
                             ("self", {"e164": OWNER})]:
            with self.subTest(field=field):
                obj = snapshot()
                obj["channels"]["whatsapp"][field] = value
                with self.assertRaises(wa.Refused):
                    wa.check_status(obj, OWNER, NOW, "owner")
        for delta in (-7000, 90001):
            with self.assertRaises(wa.Refused):
                wa.check_status(snapshot(), OWNER, NOW + delta, "owner")
        obj = snapshot()
        obj["channelAccounts"]["whatsapp"] *= 2
        with self.assertRaises(wa.Refused):
            wa.check_status(obj, OWNER, NOW, "owner")

    def test_live_snapshot_cannot_override_the_local_policy(self):
        for key in ("partial", "statusIssues", "warnings"):
            report = snapshot()
            report[key] = True
            with self.assertRaises(wa.Refused):
                wa.check_status(report, OWNER, NOW, "link")
        for field, value in (("allowFrom", ["*"]), ("dmPolicy", "open"), ("groupPolicy", "allowlist")):
            report = snapshot()
            report["channelAccounts"]["whatsapp"][0][field] = value
            with self.assertRaises(wa.Refused):
                wa.check_status(report, OWNER, NOW, "owner")
        with self.assertRaises(wa.Refused):
            wa.parse(b'{"ts":NaN}')

    def test_stdin_does_not_disclose_identifiers_or_errors(self):
        self.stage("owner")
        payload = snapshot()
        payload["ts"] = int(time.time() * 1000)
        self.assertEqual(self.cli("owner", json.dumps(payload).encode()), 0)
        payload["channelAccounts"]["whatsapp"][0]["lastError"] = "sensitive-detail"
        for bad in (json.dumps(payload).encode(), b'{"status":"starting"}', b'{}', b'', b'sensitive-detail'):
            self.assertEqual(self.cli("owner", bad), 1)

    def test_windows_uses_linux_home(self):
        with mock.patch.object(os, "uname", return_value=mock.Mock(release="microsoft-standard-WSL2")):
            with self.assertRaisesRegex(ValueError, "Linux home"):
                scaffold.scaffold("/mnt/c/agent-data/minisamantha", OWNER, [])

    def test_real_number_is_never_required_on_command_line(self):
        target = self.root.parent / "private"
        out = io.StringIO()
        with mock.patch.object(sys, "argv", ["scaffold.py", "--output", str(target)]), \
                mock.patch.object(os, "isatty", return_value=True), \
                mock.patch.object(scaffold.getpass, "getpass", return_value=OWNER), redirect_stdout(out):
            scaffold.main()
        self.assertNotIn(OWNER, out.getvalue())
        self.assertEqual(wa.check_policy(target, "closed"), OWNER)

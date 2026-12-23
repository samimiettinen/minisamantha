from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

SKILL = Path(__file__).resolve().parents[1] / "skills/install-minisamantha"
with patch.object(sys, "path", [str(SKILL / "scripts"), *sys.path]):
    from t2a import Room, Step, Event, Gate
    from scaffold import scaffold
    from check_whatsapp import check_policy, Refused


class T2ATests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.now = 1000
        self.gate = Gate(self.root, lambda: self.now)
        self.room = Room("default", "example-room", "reviewer", "owner", frozenset({"lead", "editor"}))
        self.start = Event("default", "example-room", "start", "owner", "human", ("reviewer",), 1000, True)
        self.next = replace(self.start, message="followup", sender_kind="peer", sender="lead")
        self.step = Step("lead", "coordinator", "review", "draft-1")

    def launch(self):
        self.assertTrue(self.gate.launch(self.room, self.start, self.step))

    def claim(self, **edits):
        return self.gate.claim(self.room, replace(self.next, **edits), "start", self.step)

    def test_scaffold_closed_one_binding_no_peer_admission(self):
        path = self.root / "profile"
        groups = json.loads((SKILL / "assets/t2a.example.json").read_text())
        groups.append({"slug": "other", "jid": "222222222222222222@g.us", "tier": "T2"})
        owner = "+15555550100"
        scaffold(path, owner, groups)
        self.assertEqual(check_policy(path, "closed"), owner)
        cfg = json.loads((path / "openclaw.json").read_text())
        wa = cfg["channels"]["whatsapp"]
        self.assertEqual(wa["groupAllowFrom"], [owner])
        self.assertTrue(wa["groups"][groups[0]["jid"]]["requireMention"])
        self.assertEqual(cfg["agents"]["entries"]["group-review-table"]["tools"], {"deny": ["*"]})
        self.assertEqual(len([b for b in cfg["bindings"] if b["agentId"] == "group-review-table"]), 1)
        for agent in ("group-review-table", "group-other", "owner", "unbound"):
            text = (path / "workspaces" / agent / "AGENTS.md").read_text()
            self.assertEqual("T2A collaboration" in text, agent == "group-review-table")
        wa["groupAllowFrom"].append("+15555550101")
        (path / "openclaw.json").write_text(json.dumps(cfg))
        with self.assertRaises(Refused):
            check_policy(path, "closed")

    def test_rejects_self_launch_and_conflicting_identity(self):
        for event in (self.next, replace(self.next, sender_kind="human"),
                      replace(self.start, verified_current=False), replace(self.start, native_mentions=())):
            self.assertFalse(self.gate.launch(self.room, event, self.step))
        for peer in ("owner", "reviewer", "*"):
            with self.assertRaises(ValueError):
                replace(self.room, peers=frozenset({peer}))
        self.assertFalse(self.claim())

    def test_native_target_exact_account_and_verified_peer(self):
        self.launch()
        for change in (dict(sender="editor"), dict(sender_kind="human"), dict(sender="unknown"),
                       dict(account="second"), dict(room="elsewhere"), dict(native_mentions=()),
                       dict(native_mentions=("reviewer", "lead")), dict(native_mentions=("other",)),
                       dict(verified_current=False), dict(sent_at=901), dict(sent_at=1001)):
            self.assertFalse(self.claim(**change), change)
        self.assertTrue(self.claim())

    def test_wrong_role_subject_action_and_no_replay(self):
        self.launch()
        self.assertFalse(self.gate.launch(self.room, self.start, self.step))
        for n, change in enumerate((dict(action="publish"), dict(action="compare"),
                                    dict(subject="draft-2"), dict(role="writer"))):
            self.assertFalse(self.gate.claim(self.room, replace(self.next, message=f"try{n}"),
                                             "start", replace(self.step, **change)))
        self.assertFalse(self.claim(message="try1"))
        self.assertTrue(self.claim())
        self.assertFalse(self.claim())
        self.assertFalse(self.claim(message="echo"))

    def test_concurrent_claim_and_reopen(self):
        self.launch()
        with ThreadPoolExecutor(max_workers=4) as pool:
            wins = list(pool.map(lambda i: self.claim(message=f"attempt{i}"), range(8)))
        self.assertEqual(sum(wins), 1)
        other = Gate(self.root, lambda: self.now)
        self.assertFalse(other.claim(self.room, self.next, "start", self.step))
        claim = f"attempt{wins.index(True)}"
        self.assertFalse(other.finish(self.room, "start", self.step, "wrong"))
        self.assertTrue(other.finish(self.room, "start", self.step, claim))
        self.assertFalse(self.gate.finish(self.room, "start", self.step, claim))

    def test_cancel_during_work(self):
        self.launch()
        self.assertTrue(self.claim())
        self.assertFalse(self.gate.cancel(self.room, replace(self.next, message="cancel"), "start"))
        self.assertTrue(self.gate.cancel(self.room, replace(self.start, message="cancel"), "start"))
        self.assertFalse(self.gate.finish(self.room, "start", self.step, "followup"))
        self.assertFalse(self.claim(message="retry"))

    def test_expiry_and_roster_rechecked_before_reply(self):
        self.assertFalse(self.gate.launch(self.room, self.start, self.step, 3601))
        self.launch()
        self.assertTrue(self.claim())
        for room in (replace(self.room, peers=frozenset({"editor"})), replace(self.room, room="other"),
                     replace(self.room, owner="other"), replace(self.room, receiver="other")):
            self.assertFalse(self.gate.finish(room, "start", self.step, "followup"))
        self.now += 900
        self.assertFalse(self.gate.finish(self.room, "start", self.step, "followup"))

    def test_expired_before_request_and_out_of_order(self):
        self.launch()
        self.assertFalse(self.claim(sent_at=999))
        self.now += 900
        self.assertFalse(self.claim(message="late", sent_at=self.now))

    def test_private_ledger(self):
        self.assertEqual(self.gate.path.stat().st_mode & 0o777, 0o600)
        self.gate.path.chmod(0o644)
        with self.assertRaises(ValueError):
            Gate(self.root)

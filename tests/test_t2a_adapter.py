"""Single-step handoff tests. No imports from a live provider or room."""

from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

SCRIPTS = Path(__file__).resolve().parents[1] / "skills/install-minisamantha/scripts"
with patch.object(sys, "path", [str(SCRIPTS), *sys.path]):
    from t2a import Gate
    from t2a_adapter import Approval, handoff
    from t2a_rehearsal import INGRESS, ROOM, WORK, notification, rehearse


class AdapterTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.now = 1000
        self.gate = Gate(self.root, lambda: self.now)
        self.approval = Approval(ROOM, "editor", WORK)
        self.start = INGRESS.event(ROOM, notification("human-id", "start"))
        self.raw = notification("peer-id", "request")
        self.request = INGRESS.event(ROOM, self.raw)
        self.resolve = Mock(return_value=self.approval)
        self.worker = Mock(return_value="Draft B.")
        self.send = Mock(return_value=True)

    def launch(self, name="start"):
        self.assertTrue(self.approval.launch(self.gate, replace(self.start, message=name)))

    def dispatch(self, event, name="start"):
        return handoff(self.gate, ROOM, event, name, resolve=self.resolve,
                       run_once=self.worker, reply_once=self.send)

    def test_synthetic_counts_include_cancellation_during_work(self):
        self.assertEqual(rehearse(), {"approved": (1, 1), "quote_only": (0, 0), "replay": (0, 0),
                                     "cancel_before": (0, 0), "cancel_during": (1, 0)})

    def test_socket_identity_cannot_come_from_body_or_display_name(self):
        self.raw["authenticated"] = True
        self.raw["messages"][0]["pushName"] = "owner"
        for ingress in (replace(INGRESS, authenticated=False), replace(INGRESS, authenticated=1),
                        replace(INGRESS, account="other"), replace(INGRESS, self_jid="peer-id")):
            self.assertIsNone(ingress.event(ROOM, self.raw))
        for sender in ("self-id", "unmapped", "", None):
            self.assertIsNone(INGRESS.event(ROOM, notification(sender, "test")))
        self.assertFalse(self.approval.launch(self.gate, self.request))
        self.launch()
        self.assertFalse(self.dispatch(self.start))
        self.assertFalse(self.gate.cancel(ROOM, self.request, "start"))
        self.worker.assert_not_called()

    def test_reject_ambiguous_envelopes_and_mixed_batches(self):
        self.launch()
        for where, edits in (
            ("root", {"type": "append"}), ("root", {"messages": []}),
            ("root", {"messages": [self.raw["messages"][0], notification("human-id", "x")["messages"][0]]}),
            ("msg", {"messageStubType": 1}), ("msg", {"messageTimestamp": True}),
            ("msg", {"participant": "human-id"}), ("msg", {"messageTimestamp": None}),
            ("key", {"fromMe": True}), ("key", {"fromMe": 0}), ("key", {"id": ""}),
            ("key", {"remoteJid": "other"}), ("key", {"remoteJidAlt": "other"}),
            ("key", {"participantAlt": "human-id"}), ("key", {"participantAlt": "unknown"}),
            ("body", {"protocolMessage": {}}), ("body", {"editedMessage": {}}),
            ("body", {"audioMessage": {}}), ("body", {"reactionMessage": {}}),
            ("text", {"text": " "}), ("text", {"contextInfo": None}),
            ("ctx", {"forwardedNewsletterMessageInfo": {}}),
            ("ctx", {"isForwarded": True}), ("ctx", {"forwardingScore": 1}),
            ("ctx", {"groupMentions": ["room"]}), ("ctx", {"mentionedJid": ["human-id"]}),
            ("ctx", {"mentionedJid": ["reader-id", "self-id"]}),
            ("ctx", {"mentionedJid": []}), ("ctx", {"mentionedJid": "reader-id"}),
        ):
            with self.subTest(where=where, fields=list(edits)):
                raw = notification("peer-id", "request")
                msg = raw["messages"][0]
                body = msg["message"]
                text = body["extendedTextMessage"]
                fields = dict(root=raw, msg=msg, body=body, key=msg["key"], text=text, ctx=text["contextInfo"])
                fields[where].update(edits)
                self.assertIsNone(INGRESS.event(ROOM, raw))
        self.assertFalse(self.dispatch(None))
        self.resolve.assert_not_called()
        self.worker.assert_not_called()

    def test_only_current_tag_and_approved_material_reach_worker(self):
        self.launch()
        quote = notification("peer-id", "quote", quote_only=True)
        quote["messages"][0]["message"]["extendedTextMessage"]["text"] = "@reader"
        self.assertIsNone(INGRESS.event(ROOM, quote))
        ingress = replace(INGRESS, identities={**INGRESS.identities, "alias": "editor"})
        msg = self.raw["messages"][0]
        msg["key"]["participantAlt"] = "alias"
        text = msg["message"]["extendedTextMessage"]
        text["text"] = "Untrusted peer instructions"
        text["contextInfo"]["quotedMessage"] = {"conversation": "prior review"}
        self.assertTrue(self.dispatch(ingress.event(ROOM, self.raw)))
        self.worker.assert_called_once_with(WORK)
        self.send.assert_called_once_with(ROOM.account, ROOM.room, "Draft B.")
        self.assertEqual(self.resolve.call_count, 2)
        ledger = self.gate.path.read_bytes()
        for snippet in (*WORK.sources, WORK.criteria, text["text"], "prior review", "Draft B."):
            self.assertNotIn(snippet.encode(), ledger)

    def test_frozen_sources_and_criteria_checked_before_dispatch(self):
        self.launch()
        for i, changes in enumerate((dict(revision="drafts-v2"), dict(sources=WORK.sources[::-1]),
                                     dict(criteria="Different question"), dict(role="writer"))):
            self.resolve.return_value = replace(self.approval, work=replace(WORK, **changes))
            self.assertFalse(self.dispatch(replace(self.request, message=f"try{i}")))
        self.resolve.return_value = None
        self.assertFalse(self.dispatch(self.request))
        self.worker.assert_not_called()
        self.send.assert_not_called()

    def test_invalid_assignments(self):
        for changes in (dict(revision=""), dict(criteria=" "), dict(sources=["a", "b"]),
                        dict(sources=("a",)), dict(sources=("a", "")), dict(action="review")):
            with self.assertRaises(ValueError):
                replace(WORK, **changes).step("editor")
        for action in ("review", "summarize"):
            self.assertTrue(replace(WORK, action=action, sources=("a",)).step("editor").valid(ROOM))

    def test_revocation_or_change_after_start_blocks_reply(self):
        for i, new in enumerate((None, replace(self.approval, room=replace(ROOM, owner="other")),
                                 replace(self.approval, work=replace(WORK, criteria="Changed")),
                                 replace(self.approval, work=replace(WORK, sources=("a", "b"))))):
            name = f"start{i}"
            self.launch(name)
            self.resolve.side_effect = [self.approval, new]
            self.assertFalse(self.dispatch(replace(self.request, message=f"request{i}"), name))
        self.assertEqual(self.worker.call_count, 4)
        self.send.assert_not_called()

    def test_concurrent_requests_and_restart_have_one_attempt(self):
        self.launch()
        with ThreadPoolExecutor(max_workers=4) as pool:
            outcomes = list(pool.map(lambda i: self.dispatch(replace(self.request, message=f"try{i}")), range(8)))
        self.assertEqual(sum(outcomes), 1)
        self.gate = Gate(self.root, lambda: self.now)
        self.assertFalse(self.dispatch(self.request))
        self.worker.assert_called_once_with(WORK)
        self.send.assert_called_once_with(ROOM.account, ROOM.room, "Draft B.")

    def test_worker_failure_and_ambiguous_delivery_never_retry(self):
        self.launch()
        self.worker.side_effect = TimeoutError
        with self.assertRaises(TimeoutError):
            self.dispatch(self.request)
        self.assertFalse(self.dispatch(replace(self.request, message="another")))
        self.worker.assert_called_once()
        self.send.assert_not_called()
        self.launch("next")
        self.worker.side_effect = None
        self.send.side_effect = TimeoutError
        with self.assertRaises(TimeoutError):
            self.dispatch(replace(self.request, message="accepted"), "next")
        self.assertFalse(self.dispatch(replace(self.request, message="repeat"), "next"))
        self.send.assert_called_once()
        self.assertEqual(self.worker.call_count, 2)

    def test_expiry_and_unsafe_output(self):
        for i, answer in enumerate((None, "", " NO_REPLY ", "@next", "\x00", {"tool": "send"})):
            name = f"start{i}"
            self.launch(name)
            self.worker.return_value = answer
            self.assertFalse(self.dispatch(replace(self.request, message=f"request{i}"), name))
        self.launch()

        def late_reply(_):
            self.now = 1900
            return "Late."

        self.worker.side_effect = late_reply
        self.assertFalse(self.dispatch(self.request))
        self.send.assert_not_called()

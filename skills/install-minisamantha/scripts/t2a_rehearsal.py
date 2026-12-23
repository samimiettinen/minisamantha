"""Count synthetic dispatches and replies. No phone, model or credentials."""

from pathlib import Path
from tempfile import TemporaryDirectory

from t2a import Gate, Room
from t2a_adapter import Approval, WhatsAppIngress, Work, handoff

ROOM = Room("example", "111111111111111111@g.us", "reader", "owner", frozenset({"editor"}))
INGRESS = WhatsAppIngress("example", "self-id", {
    "self-id": "reader", "reader-id": "reader", "human-id": "owner", "peer-id": "editor",
}, authenticated=True)
WORK = Work("reviewer", "compare", "drafts-v1", "Which draft specifies a deadline?",
            ("Please reply soon.", "Please reply by Friday."))


def notification(sender, message, *, quote_only=False):
    context = {"mentionedJid": ["reader-id"]}
    if quote_only:
        context = {"quotedMessage": {"extendedTextMessage": {"contextInfo": context}}}
    return {"type": "notify", "messages": [{
        "messageTimestamp": 1000,
        "key": {"fromMe": False, "remoteJid": ROOM.room, "participant": sender, "id": message},
        "message": {"extendedTextMessage": {"text": "Synthetic request", "contextInfo": context}},
    }]}


def rehearse():
    approval = Approval(ROOM, "editor", WORK)
    with TemporaryDirectory() as directory:
        gate = Gate(Path(directory).resolve(), clock=lambda: 1000)
        cases = {}
        for case in ("approved", "quote_only", "replay", "cancel_before", "cancel_during"):
            launch = "approved" if case == "replay" else case
            start = INGRESS.event(ROOM, notification("human-id", launch))
            if case != "replay" and not approval.launch(gate, start):
                raise RuntimeError("Synthetic launch failed")
            request = notification("peer-id", "request-" + launch, quote_only=case == "quote_only")
            event = INGRESS.event(ROOM, request)
            stop = INGRESS.event(ROOM, notification("human-id", "stop-" + launch))
            if case == "cancel_before" and not gate.cancel(ROOM, stop, launch):
                raise RuntimeError("Synthetic cancellation failed")

            calls = replies = 0

            def worker(brief):
                nonlocal calls
                calls += 1
                if case == "cancel_during" and not gate.cancel(ROOM, stop, launch):
                    raise RuntimeError("Synthetic cancellation failed")
                return "Draft B specifies Friday."

            def send(account, target, text):
                nonlocal replies
                replies += 1
                return (account, target) == (ROOM.account, ROOM.room)

            sent = handoff(gate, ROOM, event, launch, resolve=lambda *_: approval,
                           run_once=worker, reply_once=send)
            if sent != (case == "approved"):
                raise RuntimeError("Unexpected delivery decision")
            cases[case] = (calls, replies)
        return cases


if __name__ == "__main__":
    print("OFFLINE | synthetic callbacks only | model starts | replies")
    results = rehearse()
    for name, (calls, replies) in results.items():
        print(f"{name:34} {calls:13} {replies:9}")
    if results != {"approved": (1, 1), "quote_only": (0, 0), "replay": (0, 0),
                   "cancel_before": (0, 0), "cancel_during": (1, 0)}:
        raise SystemExit("STOP unexpected callback counts")

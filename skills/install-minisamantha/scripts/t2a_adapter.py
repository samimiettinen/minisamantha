"""Reference adapter for one authorised step. No listener, SDK or network.

The host supplies verified delivery facts, fresh approvals and single-attempt
callbacks. Never construct these objects from chat text or model output.
"""

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from hashlib import sha256
import json
import re

from t2a import Event, Gate, Room, Step, identifier


@dataclass(frozen=True)
class WhatsAppIngress:
    """Host facts from the authenticated listener, never from a message."""

    account: str
    self_jid: str
    identities: Mapping[str, str]
    authenticated: bool = False

    def identity(self, jid):
        return self.identities.get(jid) if identifier(jid) else None

    def event(self, room: Room, upsert: dict) -> Event | None:
        """Project one messages.upsert notification. Gate checks time and replay."""
        if not (self.authenticated is True and self.account == room.account
                and self.identity(self.self_jid) == room.receiver
                and re.fullmatch(r"[0-9]{5,30}(?:-[0-9]{5,30})?@g\.us", room.room)
                and isinstance(upsert, dict) and upsert.get("type") == "notify"):
            return None
        messages = upsert.get("messages")
        if not (type(messages) is list and len(messages) == 1 and isinstance(messages[0], dict)):
            return None
        msg = messages[0]
        key, body, sent = msg.get("key"), msg.get("message"), msg.get("messageTimestamp")
        if not (isinstance(key, dict) and key.get("fromMe") is False
                and key.get("remoteJid") == room.room
                and key.get("remoteJidAlt", room.room) == room.room
                and identifier(key.get("id")) and type(sent) is int
                and "messageStubType" not in msg and isinstance(body, dict)
                and set(body) <= {"extendedTextMessage", "messageContextInfo"}):
            return None
        sender = self.identity(key.get("participant"))
        if sender == room.owner:
            kind = "human"
        elif sender in room.peers:
            kind = "peer"
        else:
            return None
        for record, field in ((key, "participantAlt"), (msg, "participant")):
            if field in record and self.identity(record[field]) != sender:
                return None

        # Do not search nested quotedMessage, text, display names or reply metadata.
        text = body.get("extendedTextMessage")
        if not (isinstance(text, dict) and isinstance(text.get("text"), str) and text["text"].strip()):
            return None
        ctx = text.get("contextInfo")
        if not isinstance(ctx, dict):
            return None
        score = ctx.get("forwardingScore", 0)
        if (ctx.get("isForwarded", False) is not False or type(score) is not int
                or score != 0 or ctx.get("groupMentions") or "forwardedNewsletterMessageInfo" in ctx):
            return None
        tags = ctx.get("mentionedJid")
        if not (type(tags) is list and len(tags) == 1 and self.identity(tags[0]) == room.receiver):
            return None
        return Event(room.account, room.room, key["id"], sender, kind, (room.receiver,),
                     sent, verified_current=True)


@dataclass(frozen=True)
class Work:
    """The entire input to a fresh, tool-free worker. No room or peer history."""

    role: str
    action: str
    revision: str
    criteria: str
    sources: tuple[str, ...]

    def step(self, peer: str) -> Step:
        if not (identifier(self.revision) and type(self.sources) is tuple
                and len(self.sources) == (2 if self.action == "compare" else 1)
                and all(type(s) is str and s.strip() for s in (self.criteria, *self.sources))):
            raise ValueError("Expected a revision, criteria and fixed source text")
        # Use the gate's existing subject field. No source text enters SQLite.
        data = json.dumps([self.revision, self.criteria, self.sources], separators=(",", ":"))
        return Step(peer, self.role, self.action, sha256(data.encode("utf-8")).hexdigest())


@dataclass(frozen=True)
class Approval:
    room: Room
    peer: str
    work: Work

    def launch(self, gate: Gate, event: Event | None, ttl: int = 900) -> bool:
        """Only after the operator has confirmed this exact work and peer."""
        return bool(event and gate.launch(self.room, event, self.work.step(self.peer), ttl))


def handoff(gate: Gate, room: Room, event: Event | None, launch: str, *,
            resolve: Callable[[Room, str], Approval | None],
            run_once: Callable[[Work], str],
            reply_once: Callable[[str, str, str], bool]) -> bool:
    """Resolve the current host grant twice. False or exception means stop.

    resolve(room, launch) returns the current Approval or None, including checks
    of the audience, membership, source and host policy. Neither callback may
    retry. A failed delivery still spends the permit.
    """
    if not (event and event.verified_current is True and event.sender_kind == "peer"
            and (event.account, event.room) == (room.account, room.room)
            and event.native_mentions == (room.receiver,) and event.sender in room.peers
            and identifier(launch)):
        return False

    approval = resolve(room, launch)
    if not (isinstance(approval, Approval) and approval.room == room
            and approval.peer == event.sender):
        return False
    step = approval.work.step(approval.peer)
    if not gate.claim(room, event, launch, step):
        return False
    answer = run_once(approval.work)
    if (type(answer) is not str or not answer.strip() or answer.strip() == "NO_REPLY"
            or "@" in answer or "\x00" in answer):
        return False

    current = resolve(room, launch)
    if not isinstance(current, Approval) or current != approval:
        return False
    if not gate.finish(current.room, launch, step, event.message):
        return False
    return reply_once(room.account, room.room, answer) is True

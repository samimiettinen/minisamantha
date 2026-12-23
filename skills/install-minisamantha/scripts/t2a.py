"""One human-authorised continuation in one room. No chat, model or network API.

Only a trusted ingress adapter may construct these objects. Never parse events
or approvals directly from chat text. An exception or a false result means stop.
"""

from contextlib import contextmanager
from dataclasses import dataclass
import json
import os
from pathlib import Path
import re
import sqlite3
import stat
import time


def identifier(value):
    return isinstance(value, str) and re.fullmatch(r"[a-zA-Z0-9_+@.:-]{1,128}", value) is not None


@dataclass(frozen=True)
class Room:
    account: str
    room: str
    receiver: str
    owner: str
    peers: frozenset[str]

    def __post_init__(self):
        if (not isinstance(self.peers, frozenset) or not self.peers
                or self.receiver == self.owner or {self.owner, self.receiver} & self.peers
                or not all(map(identifier, [self.account, self.room, self.receiver, self.owner, *self.peers]))):
            raise ValueError("Invalid or overlapping identities")

    @property
    def scope(self):
        return json.dumps([self.account, self.room, self.receiver, self.owner], separators=(",", ":"))


@dataclass(frozen=True)
class Event:
    account: str
    room: str
    message: str
    sender: str
    sender_kind: str
    native_mentions: tuple[str, ...]
    sent_at: int
    # True only for authenticated, unambiguous original messages in this delivery.
    verified_current: bool = False


@dataclass(frozen=True)
class Step:
    peer: str
    role: str
    action: str
    subject: str

    def valid(self, room):
        return (self.peer in room.peers and all(map(identifier, (self.role, self.subject)))
                and self.action in ("review", "compare", "summarize"))

    def key(self):
        return json.dumps([self.peer, self.role, self.action, self.subject], separators=(",", ":"))


class Gate:
    """One local SQLite database per service. Use a protected, unsynced directory."""

    def __init__(self, directory, clock=time.time):
        root = Path(directory)
        info = root.stat()
        if (not root.is_absolute() or root.resolve() != root or not stat.S_ISDIR(info.st_mode)
                or info.st_uid != os.getuid() or info.st_mode & 0o077):
            raise ValueError("Private directory required")
        self.path = root / "t2a.sqlite"
        fd = os.open(self.path, os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW | os.O_NONBLOCK, 0o600)
        try:
            meta = os.fstat(fd)
            if (not stat.S_ISREG(meta.st_mode) or meta.st_uid != os.getuid()
                    or meta.st_nlink != 1 or meta.st_mode & 0o077):
                raise ValueError("Unsafe ledger")
        finally:
            os.close(fd)
        self.clock = clock
        with self.transaction() as db:
            db.execute("""CREATE TABLE IF NOT EXISTS tasks (
                scope TEXT, launch TEXT, step TEXT, opened INTEGER, expires INTEGER,
                state TEXT, claim TEXT, PRIMARY KEY(scope, launch))""")
            db.execute("""CREATE TABLE IF NOT EXISTS events (
                scope TEXT, message TEXT, PRIMARY KEY(scope, message))""")

    @contextmanager
    def transaction(self):
        db = sqlite3.connect(self.path, isolation_level=None, timeout=2)
        try:
            db.execute("BEGIN IMMEDIATE")
            yield db
            db.commit()
        finally:
            db.close()  # Rolls back an interrupted transaction.

    @staticmethod
    def accept(db, room, event, kind, now):
        expected = event.sender == room.owner if kind == "human" else event.sender in room.peers
        if not (event.verified_current is True and event.sender_kind == kind and expected
                and (event.account, event.room) == (room.account, room.room)
                and event.native_mentions == (room.receiver,) and identifier(event.message)
                and type(event.sent_at) is int and 0 <= now - event.sent_at <= 90):
            return False
        return db.execute("INSERT OR IGNORE INTO events VALUES (?, ?)",
                          (room.scope, event.message)).rowcount == 1

    def launch(self, room, event, step, ttl=900):
        """One reviewed step per human message. Its message ID identifies the task."""
        if not step.valid(room) or type(ttl) is not int or not 1 <= ttl <= 3600:
            return False
        with self.transaction() as db:
            now = int(self.clock())
            if not self.accept(db, room, event, "human", now) or event.sent_at + ttl <= now:
                return False
            db.execute("INSERT INTO tasks VALUES (?, ?, ?, ?, ?, 'open', NULL)",
                       (room.scope, event.message, step.key(), event.sent_at, event.sent_at + ttl))
            return True

    def claim(self, room, event, launch, step):
        """Reserve once before model dispatch. A peer can never add to the scope."""
        if not identifier(launch) or not step.valid(room) or event.sender != step.peer:
            return False
        with self.transaction() as db:
            now = int(self.clock())
            if not self.accept(db, room, event, "peer", now):
                return False
            return db.execute("""UPDATE tasks SET state='claimed', claim=?
                WHERE scope=? AND launch=? AND step=? AND state='open'
                AND opened<=? AND expires>?""",
                (event.message, room.scope, launch, step.key(), event.sent_at, now)).rowcount == 1

    def cancel(self, room, event, launch):
        with self.transaction() as db:
            if not identifier(launch) or not self.accept(db, room, event, "human", int(self.clock())):
                return False
            return db.execute("""UPDATE tasks SET state='cancelled'
                WHERE scope=? AND launch=? AND state IN ('open','claimed') AND opened<=?""",
                (room.scope, launch, event.sent_at)).rowcount == 1

    def finish(self, room, launch, step, claim):
        """Recheck the current roster and spend the claim before a same-room reply."""
        if not identifier(launch) or not identifier(claim) or not step.valid(room):
            return False
        with self.transaction() as db:
            now = int(self.clock())
            return db.execute("""UPDATE tasks SET state='spent'
                WHERE scope=? AND launch=? AND step=? AND claim=? AND state='claimed'
                AND opened<=? AND expires>?""",
                (room.scope, launch, step.key(), claim, now, now)).rowcount == 1


def demo():
    from tempfile import TemporaryDirectory
    room = Room("default", "example-room", "reviewer", "operator", frozenset({"coordinator"}))
    step = Step("coordinator", "editor", "compare", "draft-a")
    now = int(time.time())
    def message(mid, sender, kind):
        return Event("default", room.room, mid, sender, kind, (room.receiver,), now, True)
    with TemporaryDirectory() as directory:
        gate = Gate(Path(directory).resolve())
        checks = [
            gate.launch(room, message("start", "operator", "human"), step),
            gate.claim(room, message("request", "coordinator", "peer"), "start", step),
            not gate.claim(room, message("echo", "coordinator", "peer"), "start", step),
            gate.finish(room, "start", step, "request"),
            not gate.finish(room, "start", step, "request"),
        ]
        if not all(checks):
            raise SystemExit("STOP unexpected decision")
        print("PASS human launch, peer step, blocked echo, one reply permit, blocked retry. Offline only.")


if __name__ == "__main__":
    demo()

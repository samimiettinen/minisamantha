#!/usr/bin/env python3
"""Read-only, redacted WhatsApp checks for the single-account MiniSamantha starter."""

import argparse
import json
import os
from pathlib import Path
import re
import stat
import sys
import time

from scaffold import MODEL, build_config
from starter_options import PLANS, PREFS, enable_voice, select_model

STAGES = {
    # Channel enabled, direct messages, group messages
    "closed": (False, "disabled", "disabled"),
    "link": (True, "disabled", "disabled"),
    "owner": (True, "allowlist", "disabled"),
    "pilot": (True, "allowlist", "allowlist"),
}
MAX_BYTES = 2 * 1024 * 1024


class Refused(ValueError):
    """Only raise with a constant reason, never an input value."""


def require(condition, reason):
    if not condition:
        raise Refused(reason)


def parse(raw):
    def unique(pairs):
        values = {}
        for key, value in pairs:
            require(key not in values, "duplicate-json-key")
            values[key] = value
        return values

    require(len(raw) <= MAX_BYTES, "input-too-large")
    def reject_constant(_):
        raise Refused("non-standard-json-number")

    return json.loads(raw, object_pairs_hook=unique, parse_constant=reject_constant)


def local_json(path):
    flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK
    with os.fdopen(os.open(path, flags), "rb") as stream:
        info = os.fstat(stream.fileno())
        require(stat.S_ISREG(info.st_mode) and info.st_uid == os.getuid()
                and info.st_nlink == 1 and not info.st_mode & 0o077, "unsafe-input-file")
        return parse(stream.read(MAX_BYTES + 1))


def equal(left, right):
    # Python otherwise equates False with 0 and True with 1.
    return json.dumps(left, sort_keys=True) == json.dumps(right, sort_keys=True)


def check_policy(root, stage, require_pilot_room=False):
    root = Path(root).expanduser()
    require(os.name == "posix" and root.is_absolute() and root.resolve() == root,
            "non-local-or-indirect-profile")
    info = root.stat()
    require(stat.S_ISDIR(info.st_mode) and info.st_uid == os.getuid()
            and not info.st_mode & 0o077, "unsafe-profile")
    cfg = local_json(root / "openclaw.json")
    groups = local_json(root / "groups.local.json")
    wa = cfg["channels"]["whatsapp"]
    require(isinstance(wa["allowFrom"], list), "invalid-owner-list")
    owner, = wa["allowFrom"]
    expected = build_config(root, owner, groups, cfg["gateway"]["port"])
    primary = cfg["agents"]["defaults"]["model"]["primary"]
    if primary != MODEL:
        require(primary in PLANS.values(), "unexpected-plan-model")
        provider = primary.split("/")[0]
        order = cfg.get("auth", {}).get("order", {}).get(provider)
        require(isinstance(order, list) and len(order) == 1 and isinstance(order[0], str)
                and order[0].startswith(provider + ":") and not cfg.get("models")
                and not cfg.get("env"), "plan-auth-order-or-provider-drift")
        select_model(expected, primary)
        # Older closed profiles had no effort key. Do not silently rewrite them.
        if primary in (PLANS["sol"], PLANS["opus"]) and "thinkingDefault" not in cfg["agents"]["defaults"]:
            del expected["agents"]["defaults"]["thinkingDefault"]
    # Profiles created before 2027 lack this list until their gateway first starts.
    if "modelPolicy" not in cfg["agents"]["defaults"]:
        del expected["agents"]["defaults"]["modelPolicy"]
    if "tts" in cfg or "media" in cfg["tools"]:
        enable_voice(expected, root)
        require(equal(local_json(root / "voice/tts.json"), PREFS), "voice-preferences-drift")
        require(equal(cfg.get("tts"), expected["tts"]), "voice-policy-drift")
        require(equal(cfg["plugins"]["entries"]["tts-local-cli"], {"enabled": True}),
                "local-speech-plugin-drift")
    enabled, dm_policy, group_policy = STAGES[stage]
    expected_wa = expected["channels"]["whatsapp"]
    expected_wa.update(enabled=enabled, dmPolicy=dm_policy, groupPolicy=group_policy)
    if stage == "pilot" or require_pilot_room:
        require(len(expected_wa["groups"]) == 1, "pilot-requires-exactly-one-admitted-room")
    require("accounts" not in wa, "unexpected-account-override")
    require(equal(wa, expected_wa), "whatsapp-policy-drift")
    for section in ("bindings", "session", "commands", "tools", "agents", "gateway", "browser", "secrets"):
        require(equal(cfg.get(section), expected[section]), "starter-" + section + "-drift")
    require(set(cfg["channels"]) == {"whatsapp"}, "additional-channel")
    require(not any(k in cfg for k in ("broadcast", "approvals", "messages", "$include", "hooks")),
            "unexpected-routing-or-approval-override")
    # Local configuration cannot prove who owns a number, runtime precedence or delivery.
    return owner


def check_status(report, owner, now_ms, stage):
    require(type(report.get("ts")) is int and -5000 <= now_ms - report["ts"] <= 90000,
            "stale-or-unavailable-gateway")
    require(not any(report.get(k) for k in ("partial", "statusWarnings", "statusIssues", "warnings")),
            "partial-or-ambiguous-status")
    require(report["channelDefaultAccountId"]["whatsapp"] == "default", "wrong-default-account")
    rows = report["channelAccounts"]["whatsapp"]
    require(isinstance(rows, list) and len(rows) == 1 and rows[0]["accountId"] == "default",
            "expected-single-default-account")
    account = rows[0]
    # Some runtime-only snapshots omit policy fields. Never ignore a contradiction.
    if "dmPolicy" in account:
        require(account["dmPolicy"] == STAGES[stage][1], "live-dm-policy-drift")
    if "allowFrom" in account:
        require(equal(account["allowFrom"], [owner]), "live-owner-list-drift")
    if "groupPolicy" in account:
        require(account["groupPolicy"] == STAGES[stage][2], "live-group-policy-drift")
    summary = report["channels"]["whatsapp"]
    require(summary.get("linked") is True and summary.get("configured") is True,
            "not-linked")
    bot = summary["self"]["e164"]
    require(isinstance(bot, str) and re.fullmatch(r"\+[1-9][0-9]{7,14}", bot)
            and bot != owner, "separate-bot-number-required")
    require(summary.get("statusState", "linked") == "linked", "unstable-link")
    for entry in (account, summary):
        require(entry.get("accountId", "default") == "default", "account-mismatch")
        require(entry.get("running") is True and entry.get("connected") is True,
                "listener-offline")
        require(entry.get("enabled", True) is True and entry.get("linked", True) is True
                and entry.get("configured", True) is True, "account-disabled-or-unlinked")
        require(not entry.get("lastError") and not entry.get("terminalDisconnect")
                and not entry.get("restartPending"), "listener-error")
        require(entry.get("healthState") not in {"logged-out", "disconnected", "not-running",
                                               "stuck", "disabled", "unconfigured"},
                "unhealthy-listener")
        require("probe" not in entry or entry["probe"] is None
                or entry["probe"].get("ok") is True, "failed-probe")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile-dir", type=Path, default=Path.home() / ".openclaw-minisamantha")
    parser.add_argument("--stage", choices=STAGES, required=True)
    parser.add_argument("--require-pilot-room", action="store_true", help="Require a single admitted room before activation")
    parser.add_argument("--status-stdin", action="store_true", help="Require a fresh CLI status JSON on stdin")
    args = parser.parse_args(argv)
    try:
        owner = check_policy(args.profile_dir, args.stage, args.require_pilot_room)
        if args.status_stdin:
            require(args.stage != "closed", "closed-stage-has-no-listener")
            check_status(parse(sys.stdin.buffer.read(MAX_BYTES + 1)), owner, int(time.time() * 1000), args.stage)
    except Refused as exc:
        print("STOP", exc)
        return 1
    except (OSError, ValueError, KeyError, TypeError, IndexError, AttributeError, RecursionError, RuntimeError):
        print("STOP missing, unreadable or unsupported input. Inspect privately.")
        return 1
    print("PASS", args.stage, "policy and listener snapshot" if args.status_stdin else "local policy only")
    print("Still verify the owner, linked phone, approved room, current activation and delivery on-device.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

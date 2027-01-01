#!/usr/bin/env python3
"""Report whether the agent is healthy, without any message, name, number or file text."""
import argparse
from datetime import datetime, timezone
import os
from pathlib import Path
import re
import shutil
import subprocess
import time

from capability_card import find_stage
from check_whatsapp import Refused, check_policy, check_status, local_json, parse
from playbook_release import state

PARSE_ERRORS = (OSError, ValueError, KeyError, TypeError, IndexError, AttributeError, subprocess.SubprocessError)


def cli(*args):
    result = subprocess.run(["openclaw", "--profile", "minisamantha", *args], stdin=subprocess.DEVNULL,
                            capture_output=True, timeout=45)
    return result.stdout


def guarded(check):
    """PASS, or FAIL with a fixed reason. Never pass on command output."""
    try:
        return check()
    except Refused as exc:
        return "FAIL", str(exc)
    except PARSE_ERRORS:
        return "FAIL", "unavailable"


def report(root, backups=None, run=cli, now=None):
    root = Path(root).expanduser()
    now = now or time.time()
    found = {}

    def settings():
        found["stage"] = find_stage(local_json(root / "openclaw.json"))
        found["owner"] = check_policy(root, found["stage"])
        return "PASS", found["stage"]

    def gateway():
        data = parse(run("gateway", "status", "--require-rpc", "--json"))
        running, command = (str(data[k].get("version", "")) for k in ("rpc", "cli"))
        if not all(re.fullmatch(r"[0-9.]{1,20}", v) for v in (running, command)):
            return "FAIL", "version unknown"
        if running != command:
            # An older command can be refused when it has to stop or restart a newer gateway.
            return "FAIL", f"running {running}, command line {command}"
        return "PASS" if data["rpc"]["ok"] is True else "FAIL", running

    def whatsapp():
        if found.get("stage") == "closed":
            return "OFF", "channel closed"
        if "owner" not in found:
            return "FAIL", "settings-check-failed-first"
        check_status(parse(run("channels", "status", "--channel", "whatsapp", "--probe", "--json")),
                     found["owner"], int(now * 1000), found["stage"])
        return "PASS", "linked and connected"

    def jobs():
        rows = parse(run("automations", "list", "--all", "--json"))["jobs"]
        active = [row for row in rows if row.get("enabled") is True]
        failed = sum(row.get("state", {}).get("lastRunStatus") == "error" for row in active)
        return "FAIL" if failed else "PASS", f"{len(active)} active, {failed} failed last time"

    def disk():
        free = shutil.disk_usage(root)
        return "PASS" if free.free >= 10 * 1024 ** 3 else "FAIL", f"{free.free // 1024 ** 3} GB free"

    def age(paths, limit_hours):
        newest = max((p.stat().st_mtime for p in paths if p.is_file()), default=None)
        if newest is None:
            return "FAIL", "none found"
        hours = max(0, int((now - newest) // 3600))
        return "PASS" if hours <= limit_hours else "FAIL", f"{hours} hours old"

    def sources():
        paths = [root / "workspaces/owner/sources" / name for name in ("calendar.md", "market.md")]
        paths = [p for p in paths if p.is_file()]
        if not paths:
            return "OFF", "not in use"
        if any("\nUNAVAILABLE: " in p.read_text(encoding="utf-8") for p in paths):
            return "FAIL", "a source could not be read"
        return max((age([p], 26) for p in paths), key=lambda r: (r[0] == "FAIL", r[1]))

    def release():
        commit = state(root)["commit"]
        return "INFO", commit[:12] if commit and re.fullmatch(r"[0-9a-f]{40}", commit) else "original job descriptions"

    checks = {"Settings": settings, "Gateway": gateway, "WhatsApp": whatsapp, "Scheduled jobs": jobs,
              "Free disk": disk, "Calendar and market copies": sources, "Job descriptions": release}
    if backups:
        checks["Newest backup"] = lambda: age(list(Path(backups).expanduser().iterdir()), 24 * 8)
    results = [(name, *guarded(check)) for name, check in checks.items()]
    if not backups:
        results.append(("Newest backup", "NOT RUN", "give --backup-dir"))
    return results


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile-dir", type=Path, default=Path.home() / ".openclaw-minisamantha")
    parser.add_argument("--backup-dir", type=Path)
    args = parser.parse_args(argv)
    os.umask(0o077)
    results = report(args.profile_dir, args.backup_dir)
    print("MiniSamantha health", datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"))
    for name, status, detail in results:
        print(f"{status:8}{name}: {detail}")
    print("This shows the service only. A reply to a fresh message from the owner's phone is the real test.")
    return 1 if any(status == "FAIL" for _, status, _ in results) else 0


if __name__ == "__main__":
    raise SystemExit(main())

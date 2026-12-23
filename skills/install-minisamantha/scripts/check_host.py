#!/usr/bin/env python3
"""Read-only preflight for a NEW dedicated profile. No subprocesses or network calls."""
import os
from pathlib import Path
import shutil
import sys


def platform_label(system, release):
    if system == "darwin":
        return "macOS"
    if system != "linux":
        return "unsupported"
    name = release.lower()
    if "microsoft" not in name:
        return "Linux"
    return "WSL2" if "wsl2" in name else "unverified WSL"


def checks(label, uid, home, groups, env, which=shutil.which):
    yield "supported platform (Windows requires WSL2)", label in {"macOS", "Linux", "WSL2"}
    yield "Python 3.10 or later", sys.version_info >= (3, 10)
    yield "non-root service login", uid > 0
    yield "no common admin or Docker groups", groups.isdisjoint({"admin", "sudo", "wheel", "docker"})
    direct = home.is_absolute() and home.is_dir() and home.resolve() == home
    yield "direct, user-owned home", direct and home.stat().st_uid == uid
    if label == "WSL2":
        yield "Linux-side home", home.is_relative_to("/home")
    yield "new default profile name", not os.path.lexists(home / ".openclaw-minisamantha")
    yield "no inherited OpenClaw overrides", not any(k.startswith("OPENCLAW_") for k in env)
    for tool in ("git", "node", "npm", "docker"):
        yield tool + " on PATH", bool(which(tool))


def main():
    if os.name != "posix":
        print("STOP Use the Linux shell inside WSL2, Linux or macOS.")
        return 1
    import grp
    try:
        label = platform_label(sys.platform, os.uname().release)
        groups = {grp.getgrgid(gid).gr_name for gid in set(os.getgroups()) | {os.getegid()}}
        results = list(checks(label, os.geteuid(), Path.home(), groups, os.environ))
    except (OSError, KeyError, RuntimeError, ValueError):
        print("STOP Unable to confirm the service account and home. Inspect locally.")
        return 1
    print("New-profile preflight on", label)
    for description, passed in results:
        print("PASS" if passed else "REVIEW", description)
    print("Check physical separation, privileges, versions, storage, encryption, sandbox and recovery manually.")
    return 0 if all(passed for _, passed in results) else 1


if __name__ == "__main__":
    raise SystemExit(main())

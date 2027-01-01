#!/usr/bin/env python3
"""Install job descriptions from one exact Git commit, with approval and rollback.

It changes only workspaces/owner/playbooks/*.md. It never changes settings,
tools, memory or channels, and never contacts a network.
"""
import argparse
import difflib
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import time

from check_whatsapp import Refused, local_json, require
from fetch_sources import save
from scaffold import private_write

NAME = re.compile(r"[a-z][a-z0-9-]{0,39}\.md")
HEADINGS = ("## Input", "## Output", "## Quality bar", "## Never")
MAX_BYTES, MAX_BOOKS = 20_000, 40
BOOKS = "skills/install-minisamantha/assets/playbooks"


def git(repo, *args):
    # Ignore user and system Git settings. Read objects only, never check out files.
    env = {"PATH": os.environ.get("PATH", os.defpath), "HOME": os.devnull, "LC_ALL": "C",
           "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": os.devnull, "GIT_NO_LAZY_FETCH": "1",
           "GIT_TERMINAL_PROMPT": "0"}
    result = subprocess.run(["git", "--no-replace-objects", "-C", str(repo), *args], env=env,
                            stdin=subprocess.DEVNULL, capture_output=True, timeout=30)
    require(result.returncode == 0, "git-object-unavailable")
    return result.stdout


def release_books(repo, commit, folder):
    require(re.fullmatch(r"[0-9a-f]{40}", commit), "use-the-full-40-character-commit")
    require(not folder.startswith(("/", "-")) and ".." not in folder.split("/") and ":" not in folder, "unsafe-folder")
    require(git(repo, "cat-file", "-t", commit).strip() == b"commit", "not-a-commit")
    books = {}
    for row in git(repo, "ls-tree", "-z", f"{commit}:{folder}").split(b"\0"):
        if not row:
            continue
        details, name = row.split(b"\t", 1)
        mode, kind, blob = details.decode().split()
        name = name.decode("utf-8")
        require(mode == "100644" and kind == "blob" and NAME.fullmatch(name), "unexpected-file-in-release")
        data = git(repo, "cat-file", "blob", blob)
        require(len(data) <= MAX_BYTES, "playbook-too-large")
        text = data.decode("utf-8")
        require(all(line in text.splitlines() for line in HEADINGS), "playbook-missing-required-section")
        require(not re.search(r"[\x00-\x08\x0b-\x1f\x7f-\x9f\u200b-\u200f\u202a-\u202e\u2060-\u2069\ufeff]", text),
                "hidden-characters-in-playbook")
        books[name] = text
    require(1 <= len(books) <= MAX_BOOKS, "no-playbooks-or-too-many")
    return books


def safe_root(root):
    root = Path(root).expanduser()
    folder = root / "workspaces/owner/playbooks"
    require(root.is_absolute() and folder.is_dir() and folder.resolve() == folder
            and folder.stat().st_uid == os.getuid(), "unsafe-profile")
    return root, folder


def installed(folder):
    books = {}
    for path in sorted(folder.iterdir()):
        require(path.is_file() and not path.is_symlink() and path.stat().st_nlink == 1
                and NAME.fullmatch(path.name) and path.stat().st_size <= MAX_BYTES, "unexpected-installed-file")
        books[path.name] = path.read_text(encoding="utf-8")
    return books


def state(root):
    path = root / "releases/current.json"
    return local_json(path) if path.exists() else {"commit": None, "backup": None}


def approval(commit, before, after):
    """Binds an approval to the commit, the files now installed and the new text."""
    value = json.dumps([commit, before, after], sort_keys=True).encode()
    return hashlib.sha256(value).hexdigest()[:12]


def plan(root, repo, commit, folder=BOOKS):
    root, target = safe_root(root)
    before, new = installed(target), release_books(repo, commit, folder)
    after = {**before, **new}  # Keep local books that the release does not contain.
    lines = []
    for name in sorted(after):
        lines += difflib.unified_diff(before.get(name, "").splitlines(), after[name].splitlines(),
                                      "installed/" + name, "release/" + name, lineterm="")
    kept = sorted(set(before) - set(new))
    return before, after, approval(commit, before, after), lines, kept


def replace_books(target, before, after):
    for name, text in after.items():
        if before.get(name) != text:
            save(target / name, text)
    for name in set(before) - set(after):
        (target / name).unlink()


def apply(root, repo, commit, code, folder=BOOKS):
    before, after, expected, _, _ = plan(root, repo, commit, folder)
    require(code == expected, "approval-does-not-match-this-change")
    require(before != after, "already-installed")
    root, target = safe_root(root)
    previous = state(root)
    releases = root / "releases"
    releases.mkdir(mode=0o700, exist_ok=True)
    backup = f"before-{time.time_ns()}.json"
    private_write(releases / backup, json.dumps({"state": previous, "books": before}, indent=2) + "\n")
    try:
        replace_books(target, before, after)
        save(releases / "current.json", json.dumps({"commit": commit, "backup": backup}, indent=2) + "\n")
    except BaseException:
        replace_books(target, installed(target), before)
        raise
    return backup


def rollback(root):
    root, target = safe_root(root)
    name = state(root)["backup"]
    require(isinstance(name, str) and re.fullmatch(r"before-[0-9]+\.json", name), "nothing-to-roll-back")
    saved = local_json(root / "releases" / name)
    books = saved["books"]
    require(all(NAME.fullmatch(key) and isinstance(text, str) for key, text in books.items()), "invalid-backup")
    # Keep the replaced text too, in case the owner edited a book after the release.
    now = installed(target)
    private_write(root / "releases" / f"rolled-back-{time.time_ns()}.json", json.dumps({"books": now}, indent=2) + "\n")
    replace_books(target, now, books)
    save(root / "releases/current.json", json.dumps(saved["state"], indent=2) + "\n")
    return saved["state"]["commit"]


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile-dir", type=Path, default=Path.home() / ".openclaw-minisamantha")
    commands = parser.add_subparsers(dest="command", required=True)
    for name, text in (("preview", "Show every changed line and the approval code"),
                       ("apply", "Install the previewed change")):
        sub = commands.add_parser(name, help=text)
        sub.add_argument("--repo", type=Path, required=True, help="Local Git clone that holds the release")
        sub.add_argument("--commit", required=True, help="Full 40-character commit")
        sub.add_argument("--folder", default=BOOKS)
        if name == "apply":
            sub.add_argument("--approve", required=True, metavar="CODE", help="Code the owner read in the preview")
    commands.add_parser("rollback", help="Restore the job descriptions from before the last release")
    args = parser.parse_args(argv)
    try:
        if args.command == "preview":
            _, _, code, lines, kept = plan(args.profile_dir, args.repo, args.commit, args.folder)
            print("\n".join(lines) if lines else "No changes.")
            if kept:
                print("\nKept, not in this release:", ", ".join(kept))
            if lines:
                print("\nApproval code:", code)
        elif args.command == "apply":
            apply(args.profile_dir, args.repo, args.commit, args.approve, args.folder)
            print("Installed", args.commit[:12], "- undo with: rollback")
        else:
            commit = rollback(args.profile_dir)
            print("Restored", commit[:12] if commit else "the original job descriptions")
    except Refused as exc:
        print("STOP", exc)
        return 1
    except (OSError, ValueError, KeyError, TypeError, AttributeError, subprocess.SubprocessError):
        print("STOP unreadable release, profile or backup. Inspect privately.")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

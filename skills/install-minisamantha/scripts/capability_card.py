#!/usr/bin/env python3
"""Describe what this profile can do, from its actual settings. No private values."""
import argparse
from pathlib import Path

from check_whatsapp import STAGES, Refused, check_policy, local_json, require
from fetch_sources import save
from scaffold import MODEL


def find_stage(cfg):
    wa = cfg["channels"]["whatsapp"]
    current = (wa["enabled"], wa["dmPolicy"], wa["groupPolicy"])
    stage = next((name for name, value in STAGES.items() if value == current), None)
    require(stage is not None, "unknown-channel-stage")
    return stage


def card(root):
    root = Path(root).expanduser()
    cfg = local_json(root / "openclaw.json")
    stage = find_stage(cfg)
    # Refuse to describe a changed profile with the starter's promises.
    check_policy(root, stage)
    owner = root / "workspaces" / "owner"
    books = sorted(p.stem for p in (owner / "playbooks").glob("*.md"))
    model = cfg["agents"]["defaults"]["model"]["primary"]
    can = ["Answer, summarise and draft from what you send me.",
           "Read the approved files in my own workspace."]
    if books:
        can.append("Follow these job descriptions: " + ", ".join(books) + ".")
    for name, label in (("calendar.md", "Read a copy of your calendar. I see its fetch time, not live changes."),
                        ("market.md", "Read a copy of the market feeds you chose.")):
        if (owner / "sources" / name).is_file():
            can.append(label)
    if "tts" in cfg:
        can.append("Listen to your private voice messages and answer them aloud, using this computer.")
    where = {"closed": "Nowhere yet. WhatsApp is closed.", "link": "Nowhere yet. WhatsApp is linked but closed.",
             "owner": "Your private WhatsApp messages only.",
             "pilot": "Your private WhatsApp messages, and your tagged messages in one test group."}[stage]
    return "\n".join([
        "# What I can do", "", "Made from this computer's settings. Ask the operator to refresh it after a change.", "",
        "## Where I answer", "", where, "", "## I can", "", *("- " + line for line in can), "",
        "## I cannot", "",
        "- Send a message to anyone else, post, publish, buy, book or trade.",
        "- Change files, remember something permanently or change my own settings.",
        "- Browse the web, open your email or use your accounts.",
        "- Show private material in a group, even when you ask there.", "",
        "## What needs you", "",
        "- You send, publish or file every draft yourself.",
        "- The operator saves approved memory changes and adds new abilities.", "",
        "## Model", "", "Not chosen yet." if model == MODEL else f"{model}. What you send me goes to that provider.", ""])


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile-dir", type=Path, default=Path.home() / ".openclaw-minisamantha")
    parser.add_argument("--write", action="store_true", help="Save as CAPABILITIES.md in the owner workspace")
    args = parser.parse_args(argv)
    try:
        text = card(args.profile_dir)
        if args.write:
            save(args.profile_dir.expanduser() / "workspaces/owner/CAPABILITIES.md", text)
    except Refused as exc:
        print("STOP", exc)
        return 1
    except (OSError, ValueError, KeyError, TypeError, IndexError, AttributeError):
        print("STOP missing or unsupported profile. Inspect privately.")
        return 1
    print("Saved CAPABILITIES.md" if args.write else text, end="\n" if args.write else "")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

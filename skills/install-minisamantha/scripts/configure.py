#!/usr/bin/env python3
"""Commission a stopped, closed MiniSamantha starter. Dry run unless explicitly applied."""
import argparse
from copy import deepcopy
import json
import os
from pathlib import Path
import subprocess
import tempfile
import time

from check_whatsapp import Refused, check_policy, equal, local_json, parse, require
from scaffold import private_write
from starter_options import DEFAULT_PLAN, PLANS, PREFS, enable_voice, select_model, voice_command

ROOT = Path.home() / ".openclaw-minisamantha"
SPEECH = Path(__file__).resolve().parents[2] / "whisper-medium-fi"
BILLING_ENV = ("OPENAI_API_KEY", "OPENAI_BASE_URL", "OPENAI_API_BASE", "OPENAI_API_KEYS",
               "ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN", "ANTHROPIC_BASE_URL",
               "ANTHROPIC_API_KEYS", "OPENROUTER_API_KEY", "OPENCLAW_AGENT_DIR",
               "OPENCLAW_CONFIG_PATH", "OPENCLAW_STATE_DIR", "OPENCLAW_HOME", "OPENCLAW_PROFILE")


def cli(candidate, *args):
    env = dict(os.environ, OPENCLAW_CONFIG_PATH=str(candidate))
    result = subprocess.run(["openclaw", "--profile", "minisamantha", *args, "--json"],
                            env=env, stdin=subprocess.DEVNULL, capture_output=True,
                            timeout=120, check=True)
    return parse(result.stdout)


def verify_auth(status, provider, setup_token):
    auth = status["auth"]
    shell = auth["shellEnvFallback"]
    require(shell["enabled"] is False and not shell["appliedKeys"], "shell-auth")
    require(not auth["unusableProfiles"] and not auth["modelRouteIssues"]
            and not auth["missingProvidersInUse"], "unhealthy-route")
    require(all(r.get("status") != "unavailable" for r in auth["runtimeAuthRoutes"]),
            "unavailable-route")
    # Inspect CLI metadata only. Never open the auth store, parse a label or print raw JSON.
    rows = [r for r in auth["providers"] if r["provider"] == provider]
    require(len(rows) == 1, "missing-or-ambiguous-provider")
    row = rows[0]
    counts = row["profiles"]
    require(row["effective"]["kind"] == "profiles" and not row.get("env")
            and not row.get("modelsJson") and counts["count"] == 1 and counts["apiKey"] == 0,
            "non-subscription-or-mixed-auth")
    profiles = [p for p in auth["oauth"]["profiles"] if p["provider"] == provider]
    require(len(profiles) == 1, "need-one-plan-profile")
    p = profiles[0]
    if setup_token:
        # OpenClaw reports Claude Code OAuth setup tokens as token, never infer their origin.
        require(provider == "anthropic" and p["type"] == "token" and counts["token"] == 1
                and counts["oauth"] == 0 and p["status"] in ("ok", "static"), "not-claude-setup")
    else:
        require(p["type"] == "oauth" and counts["oauth"] == 1 and counts["token"] == 0
                and p["status"] == "ok", "need-healthy-oauth")
    if p.get("expiresAt") is not None:
        require(p["expiresAt"] > time.time() * 1000, "expired-login")
    require(p["profileId"].startswith(provider + ":"), "wrong-auth-profile")
    return p["profileId"]


def verify_catalog(catalog, model, profile_id):
    provider, bare = model.split("/", 1)
    rows = [r for r in catalog["models"] if r["key"] == model]
    require(len(rows) == 1 and rows[0]["available"] is True
            and not rows[0].get("missing") and "missing" not in rows[0].get("tags", []),
            "exact-model-unavailable")
    outcomes = [r for r in catalog.get("providerOutcomes", []) if r["provider"] == provider]
    require(bool(outcomes) and all(
        r["status"] == "ready" and r.get("profileId", profile_id) == profile_id
        and not {bare, model}.intersection(r.get("unlistedConfiguredModelIds", []))
        for r in outcomes), "no-fresh-plan-inventory")


def check_route(candidate, agent, model, setup_token):
    provider = model.split("/")[0]
    status = cli(candidate, "models", "status", "--agent", agent)
    require(status["agentId"] == agent and Path(status["configPath"]).expanduser().resolve() == candidate
            and status["resolvedDefault"] == model and status["utilityModel"]["ref"] == model
            and status["fallbacks"] == [] and status["utilityFallbacks"] == [],
            "unexpected-model-or-profile")
    profile_id = verify_auth(status, provider, setup_token)
    catalog = cli(candidate, "models", "list", "--agent", agent, "--all", "--refresh",
                  "--provider", provider)
    verify_catalog(catalog, model, profile_id)
    return profile_id


def check_voice(root):
    base = root / "voice"
    require(base.resolve() == base and base.stat().st_uid == os.getuid()
            and not base.stat().st_mode & 0o077, "unsafe-voice-directory")
    require(equal(local_json(base / "tts.json"), PREFS), "invalid-voice-preferences")
    for installed, source in (
        (base / "voice.py", SPEECH / "scripts/voice.py"),
        (base / "name_review.py", SPEECH / "scripts/name_review.py"),
        (root / "workspaces/owner/skills/whisper-medium-fi/SKILL.md", SPEECH / "SKILL.md"),
    ):
        require(installed.resolve() == installed and installed.read_bytes() == source.read_bytes(),
                "unexpected-installed-voice-file")
    subprocess.run([*voice_command(root), "selftest"], stdin=subprocess.DEVNULL,
                   capture_output=True, timeout=300, check=True)


def commission(root, model=None, voice=False, apply=False, confirmed=False, setup_token=False):
    require(model in PLANS.values() or (voice and model is None), "select-an-option")
    require(not setup_token or model == PLANS["opus"], "claude-only")
    require(not apply or not model or confirmed, "confirm-included-plan-and-no-overage")
    require(not any(os.environ.get(k) for k in BILLING_ENV), "use-a-clean-service-environment")
    require(not (root / ".env").exists() and not Path(".env").exists(), "review-service-environment")
    path = root / "openclaw.json"
    original = local_json(path)
    check_policy(root, "closed")
    cfg = deepcopy(original)
    if model:
        # Never shadow another endpoint, external runtime or API-key auth order.
        require(not cfg.get("models") and not cfg.get("env"), "provider-overrides")
        provider = model.split("/")[0]
        auth = cfg.get("auth", {})
        require(all(p.get("mode") in ("oauth", "token")
                    for p in auth.get("profiles", {}).values() if p.get("provider") == provider),
                "mixed-auth-profile-settings")
        select_model(cfg, model)
    if voice:
        require(not os.environ.get("OPENCLAW_TTS_PREFS"), "external-tts-preferences")
        require("tts" not in cfg and "media" not in cfg["tools"]
                and "tts-local-cli" not in cfg.get("plugins", {}).get("entries", {}),
                "existing-voice-settings")
        check_voice(root)
        enable_voice(cfg, root)
    with tempfile.TemporaryDirectory(dir=root, prefix=".review-") as directory:
        candidate = Path(directory) / "openclaw.json"

        def validate():
            private_write(candidate, json.dumps(cfg, indent=2) + "\n")
            result = cli(candidate, "config", "validate")
            require(result.get("valid") is True and Path(result["path"]).expanduser().resolve() == candidate,
                    "invalid-candidate")

        validate()
        if model:
            agents = sorted({binding["agentId"] for binding in cfg["bindings"]})
            profiles = {check_route(candidate, a, model, setup_token) for a in agents}
            require(len(profiles) == 1, "different-plan-profiles")
            selected = sorted(profiles)
            order = cfg.setdefault("auth", {}).setdefault("order", {})
            require(order.get(provider, selected) == selected, "conflicting-auth-order")
            if provider not in order:
                order[provider] = selected
                candidate.unlink()
                validate()
                for agent in agents:
                    require(check_route(candidate, agent, model, setup_token) in profiles,
                            "pinned-profile-changed")
        require(equal(local_json(candidate), cfg) and equal(local_json(path), original),
                "profile-changed-during-check")
        check_policy(root, "closed")
        if not apply:
            return
        backup = root / ("before-options-" + str(time.time_ns()) + ".json")
        private_write(backup, json.dumps(original, indent=2) + "\n")
        require(equal(local_json(path), original), "profile-changed-before-save")
        os.replace(candidate, path)
        try:
            require(equal(local_json(path), cfg), "write-conflict")
            check_policy(root, "closed")
        except Exception:
            if equal(local_json(path), cfg):
                private_write(candidate, backup.read_text())
                os.replace(candidate, path)
            raise
        print("Private rollback copy", backup.name)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", choices=PLANS, help="Medium effort. Default sol61 unless only --voice is given. sol retains GPT-6.2 Sol.")
    parser.add_argument("--voice", action="store_true")
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--confirm-monthly-only", action="store_true",
                        help="Operator verified model and runtime coverage, extra usage and credit purchases off")
    parser.add_argument("--confirm-claude-setup-token", action="store_true",
                        help="Only for an OAuth token obtained directly with claude setup-token")
    args = parser.parse_args()
    # Only the choice has a default. Login, catalogue and billing checks stay the same.
    if args.model is None and not args.voice:
        args.model = DEFAULT_PLAN
    try:
        commission(ROOT, PLANS.get(args.model), args.voice, args.apply,
                   args.confirm_monthly_only, args.confirm_claude_setup_token)
    except Refused as reason:
        print("STOP", reason)
        return 1
    except (OSError, ValueError, TypeError, KeyError, AttributeError, RuntimeError,
            subprocess.SubprocessError):
        print("STOP verify local voice, closed profile and OpenClaw CLI metadata privately.")
        return 1
    print("Applied to closed profile." if args.apply else "Dry run passed. No config applied.")
    if args.model:
        print(PLANS[args.model], "medium requires separate plan confirmation. Metadata cannot prove pricing.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

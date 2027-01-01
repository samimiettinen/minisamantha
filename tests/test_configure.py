"""Exercise subscription policy and protected writes against synthetic OpenClaw metadata."""
from contextlib import redirect_stdout
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills/install-minisamantha/scripts"))
import configure as setup
from check_whatsapp import check_policy, Refused, local_json
from scaffold import scaffold

ROOM = {"slug": "demo", "jid": "111111111111111111@g.us", "tier": "T2A"}
OWNER = "+15555550100"
SOL, OPUS = setup.PLANS["sol"], setup.PLANS["opus"]


def status(agent, model, path, kind="oauth"):
    provider = model.split("/")[0]
    return {
        "agentId": agent, "configPath": str(path), "resolvedDefault": model,
        "utilityModel": {"ref": model}, "fallbacks": [], "utilityFallbacks": [],
        "auth": {
            "missingProvidersInUse": [], "modelRouteIssues": [], "runtimeAuthRoutes": [],
            "unusableProfiles": [], "shellEnvFallback": {"enabled": False, "appliedKeys": []},
            "providers": [{"provider": provider, "effective": {"kind": "profiles"},
                           "profiles": {"count": 1, "apiKey": int(kind == "api_key"),
                                        "oauth": int(kind == "oauth"), "token": int(kind == "token")}}],
            "oauth": {"profiles": [{"provider": provider, "profileId": provider + ":default",
                                    "type": kind, "status": "static" if kind == "token" else "ok"}]},
        },
    }


def catalog(model):
    return {"models": [{"key": model, "available": True}],
            "providerOutcomes": [{"provider": model.split("/")[0], "status": "ready"}]}


class ConfigTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve() / "kit"
        scaffold(self.root, OWNER, [ROOM])
        self.path = self.root / "openclaw.json"
        self.original = self.path.read_bytes()
        self.kind = "oauth"
        self.called = set()
        env = patch.dict(os.environ, {k: "" for k in setup.BILLING_ENV})
        env.start()
        self.addCleanup(env.stop)
        cli = patch.object(setup, "cli", side_effect=self.cli)
        self.command = cli.start()
        self.addCleanup(cli.stop)

    def cli(self, path, *args):
        self.assertNotIn("--probe", args)
        if args == ("config", "validate"):
            return {"valid": True, "path": str(path)}
        cfg = local_json(path)
        agent = args[args.index("--agent") + 1]
        model = cfg["agents"]["entries"][agent]["model"]["primary"]
        self.called.add(agent)
        if args[:2] == ("models", "list"):
            self.assertIn("--refresh", args)
            return catalog(model)
        self.assertEqual(args[:2], ("models", "status"))
        return status(agent, model, path, self.kind)

    def test_preview_and_no_inferred_billing_consent(self):
        setup.commission(self.root, SOL)
        self.assertEqual(self.called, {"owner", "group-demo"})
        with self.assertRaises(Refused):
            setup.commission(self.root, SOL, apply=True)
        self.assertEqual(self.path.read_bytes(), self.original)
        self.assertFalse(list(self.root.glob("before-options-*")))

    def test_pin_all_routes_and_private_backup(self):
        setup.commission(self.root, SOL, apply=True, confirmed=True)
        cfg = local_json(self.path)
        self.assertEqual(cfg["auth"]["order"], {"openai": ["openai:default"]})
        self.assertEqual(cfg["agents"]["defaults"]["models"], {SOL: {"agentRuntime": {"id": "openclaw"}}})
        for entry in [cfg["agents"]["defaults"], *cfg["agents"]["entries"].values()]:
            self.assertEqual(entry["model"], {"primary": SOL, "fallbacks": []})
            self.assertEqual(entry["utilityModel"], SOL)
        self.assertEqual(check_policy(self.root, "closed"), OWNER)
        backup, = self.root.glob("before-options-*.json")
        self.assertEqual(local_json(backup), json.loads(self.original))
        self.assertEqual(backup.stat().st_mode & 0o777, 0o600)
        cfg["agents"]["entries"]["group-demo"]["model"]["primary"] = OPUS
        self.path.write_text(json.dumps(cfg))
        with self.assertRaises(Refused):
            check_policy(self.root, "closed")

    def run_main(self, *argv):
        with patch.object(setup, "ROOT", self.root), patch.object(setup, "commission") as run, \
                patch.object(sys, "argv", ["configure.py", *argv]), redirect_stdout(io.StringIO()):
            self.assertEqual(setup.main(), 0)
        return run.call_args.args

    def test_sol61_is_the_default_choice_but_consent_is_not(self):
        sol61 = "openai/gpt-6.1-sol"
        self.assertEqual(self.run_main()[1:], (sol61, False, False, False, False))
        self.assertEqual(self.run_main("--apply")[1:], (sol61, False, True, False, False))
        self.assertEqual(self.run_main("--voice")[1:3], (None, True))
        self.assertEqual(self.run_main("--model", "opus")[1], OPUS)
        with patch.object(setup, "ROOT", self.root), patch.object(sys, "argv", ["configure.py", "--apply"]), \
                redirect_stdout(io.StringIO()) as out:
            self.assertEqual(setup.main(), 1)
        self.assertIn("confirm-included-plan", out.getvalue())
        self.assertEqual(self.path.read_bytes(), self.original)

    def test_medium_routes_and_effort_drift(self):
        self.assertEqual(setup.PLANS["sol"], "openai/gpt-6.2-sol")
        self.assertEqual(setup.PLANS["sol61"], "openai/gpt-6.1-sol")
        self.assertEqual(OPUS, "anthropic/claude-opus-5-5")
        for model in (setup.PLANS["sol61"], OPUS, SOL):
            with self.subTest(model=model):
                self.path.write_bytes(self.original)
                setup.commission(self.root, model, apply=True, confirmed=True)
                cfg = local_json(self.path)
                defaults = cfg["agents"]["defaults"]
                self.assertEqual(defaults["thinkingDefault"], "medium")
                for agent in [defaults, *cfg["agents"]["entries"].values()]:
                    self.assertEqual(agent["model"], {"primary": model, "fallbacks": []})
                    self.assertEqual(agent["utilityModel"], model)
                defaults["thinkingDefault"] = "high"
                self.path.write_text(json.dumps(cfg))
                with self.assertRaises(Refused):
                    check_policy(self.root, "closed")
                del defaults["thinkingDefault"]
                self.path.write_text(json.dumps(cfg))
                if model == setup.PLANS["sol61"]:
                    with self.assertRaises(Refused):
                        check_policy(self.root, "closed")
                else:
                    self.assertEqual(check_policy(self.root, "closed"), OWNER)

    def test_unpinned_auth_order_is_drift(self):
        setup.commission(self.root, SOL, apply=True, confirmed=True)
        cfg = local_json(self.path)
        cfg["auth"]["order"]["openai"].append("openai:other")
        self.path.write_text(json.dumps(cfg))
        with self.assertRaises(Refused):
            check_policy(self.root, "closed")

    def test_setup_token_needs_explicit_origin_and_exact_provider(self):
        self.kind = "token"
        with self.assertRaises(Refused):
            setup.commission(self.root, OPUS)
        with self.assertRaises(Refused):
            setup.commission(self.root, SOL, setup_token=True)
        setup.commission(self.root, OPUS, setup_token=True, apply=True, confirmed=True)
        self.assertEqual(local_json(self.path)["agents"]["defaults"]["model"]["primary"], OPUS)

    def test_no_keys_credentials_or_unverified_routes(self):
        self.kind = "api_key"
        with self.assertRaises(Refused):
            setup.commission(self.root, SOL, confirmed=True, apply=True)
        with patch.dict(os.environ, {"OPENAI_API_KEY": "test"}), self.assertRaises(Refused):
            setup.commission(self.root, SOL)
        for modify in (
            lambda a: a["providers"][0]["profiles"].update(count=2),
            lambda a: a["providers"][0].update(modelsJson={"present": True}),
            lambda a: a["providers"][0]["effective"].update(kind="env"),
            lambda a: a["oauth"]["profiles"][0].update(status="expired"),
            lambda a: a["oauth"]["profiles"][0].update(expiresAt=1),
            lambda a: a["shellEnvFallback"].update(enabled=True),
            lambda a: a["unusableProfiles"].append("blocked"),
        ):
            s = status("owner", SOL, self.path)
            modify(s["auth"])
            with self.assertRaises(Refused):
                setup.verify_auth(s, "openai", False)
        self.assertEqual(self.path.read_bytes(), self.original)

    def test_missing_stale_or_unlisted_is_not_plan_approval(self):
        for modify in (
            lambda c: c.update(providerOutcomes=[]),
            lambda c: c["providerOutcomes"][0].update(status="auth-rejected"),
            lambda c: c["providerOutcomes"][0].update(unlistedConfiguredModelIds=["gpt-6.2-sol"]),
            lambda c: c["providerOutcomes"][0].update(profileId="openai:other"),
            lambda c: c["models"][0].update(available=False),
            lambda c: c["models"][0].update(key="openai/other"),
        ):
            c = catalog(SOL)
            modify(c)
            with self.assertRaises(Refused):
                setup.verify_catalog(c, SOL, "openai:default")

    def test_voice_does_not_open_rooms_or_grant_tools(self):
        setup.private_write(self.root / "voice/tts.json", json.dumps(setup.PREFS))
        with patch.object(setup, "check_voice") as check:
            setup.commission(self.root, SOL, voice=True, apply=True, confirmed=True)
            check.assert_called_once_with(self.root)
        cfg = local_json(self.path)
        old = json.loads(self.original)
        self.assertEqual(cfg["bindings"], old["bindings"])
        self.assertEqual(cfg["channels"], old["channels"])
        self.assertEqual(cfg["tools"]["deny"], old["tools"]["deny"])
        self.assertEqual(cfg["agents"]["entries"]["owner"]["tts"]["auto"], "inbound")
        self.assertNotIn("tts", cfg["agents"]["entries"]["group-demo"])
        self.assertEqual(cfg["tts"]["auto"], "off")
        self.assertEqual(cfg["tts"]["personas"]["local-fi"]["fallbackPolicy"], "fail")
        self.assertNotIn("{{Text}}", str(cfg["tts"]))
        media = cfg["tools"]["media"]
        self.assertEqual(media["audio"]["scope"]["default"], "deny")
        self.assertEqual(media["audio"]["scope"]["rules"][0]["match"]["chatType"], "direct")
        self.assertEqual(media["models"][0]["args"][-1], "{{AttachmentPath}}")
        cfg["tts"]["auto"] = "always"
        self.path.write_text(json.dumps(cfg))
        with self.assertRaises(Refused):
            check_policy(self.root, "closed")

    def test_invalid_candidate_or_missing_voice_never_overwrites(self):
        self.command.side_effect = lambda *a: {"valid": False}
        with self.assertRaises(Refused):
            setup.commission(self.root, SOL, apply=True, confirmed=True)
        with self.assertRaises((OSError, Refused)):
            setup.commission(self.root, voice=True, apply=True)
        self.assertEqual(self.path.read_bytes(), self.original)

    def test_linked_or_drifted_profile_refused_before_cli(self):
        cfg = local_json(self.path)
        cfg["channels"]["whatsapp"]["enabled"] = True
        self.path.write_text(json.dumps(cfg))
        with self.assertRaises(Refused):
            setup.commission(self.root, SOL)
        self.command.assert_not_called()

"""Exact optional overlays shared by the installer and the read-only policy check."""
from pathlib import Path

PREFS = {"tts": {"summarize": False, "maxLength": 4000}}
PLANS = {
    "sol61": "openai/gpt-6.1-sol",
    "opus": "anthropic/claude-opus-5-5",
    "sol": "openai/gpt-6.2-sol",  # Existing automation must keep the original model ID.
}
DEFAULT_PLAN = "sol61"


def select_model(cfg, model):
    if model not in PLANS.values():
        raise ValueError("Unsupported plan model")
    defaults = cfg["agents"]["defaults"]
    defaults["thinkingDefault"] = "medium"
    defaults["models"] = {model: {"agentRuntime": {"id": "openclaw"}}}
    defaults["modelPolicy"] = {"allow": [model]}
    for agent in (defaults, *cfg["agents"]["entries"].values()):
        agent["model"] = {"primary": model, "fallbacks": []}
        agent["utilityModel"] = model


def voice_command(root):
    base = Path(root) / "voice"
    return [str(base / ".venv/bin/python"), "-I", "-B", str(base / "voice.py")]


def enable_voice(cfg, root):
    """Only the existing private WhatsApp binding. No extra agent tools."""
    command, *args = voice_command(root)
    cfg["tools"]["media"] = {
        "concurrency": 1,
        "image": {"enabled": False}, "video": {"enabled": False},
        "models": [{
            "type": "cli", "capabilities": ["audio"], "command": command,
            "args": [*args, "listen", "--root", str(Path(root) / "media/inbound"), "{{AttachmentPath}}"],
            "timeoutSeconds": 300,
        }],
        "audio": {
            "enabled": True, "language": "fi", "echoTranscript": False,
            "maxBytes": 12 * 1024 * 1024, "maxChars": 32000,
            "attachments": {"mode": "first", "maxAttachments": 1, "prefer": "path"},
            "scope": {"default": "deny", "rules": [
                {"action": "allow", "match": {"channel": "whatsapp", "chatType": "direct"}},
            ]},
        },
    }
    provider = "tts-local-cli"
    cfg.setdefault("plugins", {}).setdefault("entries", {})[provider] = {"enabled": True}
    cfg["tts"] = {
        "auto": "off", "mode": "final", "provider": provider,
        "modelOverrides": {"enabled": False}, "persona": "local-fi",
        "personas": {"local-fi": {"provider": provider, "fallbackPolicy": "fail",
                                  "providers": {provider: {}}}},
        "providers": {provider: {"command": command, "args": [*args, "speak"],
                                 "outputFormat": "opus", "timeoutMs": 30000}},
    }
    owner = cfg["agents"]["entries"]["owner"]
    owner["tts"] = {"auto": "inbound", "prefsPath": str(Path(root) / "voice/tts.json")}
    owner["skills"] = ["whisper-medium-fi"]

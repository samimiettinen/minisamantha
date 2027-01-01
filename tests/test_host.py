"""Simulated platforms exercise the decision logic without contacting any hosts."""
from contextlib import redirect_stdout
import io
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock

SCRIPTS = Path(__file__).resolve().parents[1] / "skills/install-minisamantha/scripts"
sys.path.insert(0, str(SCRIPTS))
import check_host


class HostTests(unittest.TestCase):
    def test_platforms(self):
        for system, release, expected in (
            ("linux", "6.14-generic", "Linux"), ("darwin", "25", "macOS"),
            ("linux", "6.6.1-microsoft-standard-WSL2", "WSL2"),
            ("linux", "4.4.0-Microsoft", "unverified WSL"), ("win32", "11", "unsupported")
        ):
            self.assertEqual(check_host.platform_label(system, release), expected)

    def test_preflight_guards_and_no_changes(self):
        with tempfile.TemporaryDirectory() as d:
            home = Path(d).resolve()
            def ok(**kwargs):
                args = dict(label="Linux", uid=os.geteuid(), home=home, groups=set(),
                            env={}, which=lambda name: "/bin/" + name)
                return all(result for _, result in check_host.checks(**dict(args, **kwargs)))

            self.assertEqual(ok(), os.geteuid() > 0 and sys.version_info >= (3, 10))
            for params in ({"uid": 0}, {"label": "unsupported"}, {"groups": {"docker"}},
                           {"groups": {"admin"}}, {"env": {"OPENCLAW_CONFIG_PATH": "other"}},
                           {"which": lambda _: None}, {"home": home / "missing"}):
                self.assertFalse(ok(**params))
            self.assertEqual(list(home.iterdir()), [])
            (home / ".openclaw-minisamantha").symlink_to(home / "missing")
            self.assertFalse(ok())

    def test_redacted_output(self):
        out = io.StringIO()
        with mock.patch.dict(os.environ, {"OPENCLAW_CONFIG_PATH": "private-value"}), redirect_stdout(out):
            self.assertEqual(check_host.main(), 1)
        self.assertNotIn("private-value", out.getvalue())
        self.assertNotIn(str(Path.home()) + "/", out.getvalue())

    def test_dated_instructions_and_staged_activation(self):
        ref = SCRIPTS.parent / "references"
        runbook = (ref / "install.md").read_text()
        self.assertIn("npm install --global openclaw@2026.12.18", runbook)
        self.assertNotIn("scaffold.py --owner", runbook)
        self.assertNotIn("openclaw@latest", runbook)
        self.assertIn("check_whatsapp.py --stage owner --require-pilot-room --status-stdin &&", runbook)
        self.assertIn("check_whatsapp.py --stage link --status-stdin &&", runbook)
        # An unlinked account never passes the status check, so it cannot guard the QR login.
        login = runbook.index("channels login --channel whatsapp")
        self.assertNotIn("--status-stdin", runbook[runbook.index("## 6."):login])
        self.assertIn("config set channels.whatsapp.groupPolicy disabled", (ref / "whatsapp.md").read_text())

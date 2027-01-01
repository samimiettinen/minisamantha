"""Manual or CI check with a real OpenClaw: python tests/real_gateway_check.py PATH/openclaw.mjs

Starts the closed starter on loopback in a temporary home, with no channel, model
call or credential. The first start rewrites parts of openclaw.json, so check that
the kit's own policy check still accepts the profile afterwards.
"""
import json
import os
from pathlib import Path
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "skills/install-minisamantha/scripts"
sys.path.insert(0, str(SCRIPTS))
from check_whatsapp import check_policy  # noqa: E402
from scaffold import scaffold  # noqa: E402


def main(openclaw):
    node = shutil.which("node")
    with tempfile.TemporaryDirectory() as folder:
        home = Path(folder).resolve()
        with socket.socket() as probe:
            probe.bind(("127.0.0.1", 0))
            port = probe.getsockname()[1]
        root = scaffold(home / ".openclaw-minisamantha", "+15555550100", [], port)
        env = {"HOME": str(home), "PATH": str(Path(node).parent) + os.pathsep + os.defpath,
               "NO_COLOR": "1", "OPENCLAW_NO_AUTO_UPDATE": "1", "DO_NOT_TRACK": "1"}
        base = [node, str(Path(openclaw).resolve()), "--profile", "minisamantha"]

        def cli(*args):
            result = subprocess.run([*base, *args], env=env, stdin=subprocess.DEVNULL,
                                    capture_output=True, text=True, timeout=60)
            return result.returncode, result.stdout

        with open(home / "gateway.log", "w") as log:
            gateway = subprocess.Popen([*base, "gateway", "run"], env=env, stdin=subprocess.DEVNULL,
                                       stdout=log, stderr=log, start_new_session=True)
        try:
            deadline = time.monotonic() + 120
            while time.monotonic() < deadline and gateway.poll() is None:
                try:
                    socket.create_connection(("127.0.0.1", port), 1).close()
                    break
                except OSError:
                    time.sleep(1)
            for _ in range(5):
                code, _ = cli("gateway", "status", "--require-rpc", "--json")
                if code == 0:
                    break
                time.sleep(3)
            assert code == 0, "gateway did not answer\n" + (home / "gateway.log").read_text()[-3000:]
            check_policy(root, "closed")
            # The schedule in references/calendar-and-market.md, with a harmless command.
            code, out = cli("automations", "add", "--name", "Fetch sources",
                            "--declaration-key", "minisamantha-fetch-sources", "--cron", "7 * * * *",
                            "--tz", "Europe/Helsinki", "--agent", "owner", "--session", "isolated",
                            "--command-argv", json.dumps([node, "--version"]),
                            "--timeout-seconds", "180", "--no-deliver")
            job = json.loads(out).get("job", {})
            assert code == 0 and job["payload"]["kind"] == "command" and job["delivery"]["mode"] == "none", out
            code, out = cli("automations", "run", job["id"], "--wait")
            assert code == 0, out
            code, out = cli("automations", "list", "--all", "--json")
            assert json.loads(out)["jobs"][0]["state"]["lastRunStatus"] == "ok", out
        finally:
            if gateway.poll() is None:
                os.killpg(gateway.pid, signal.SIGTERM)
                try:
                    gateway.wait(20)
                except subprocess.TimeoutExpired:
                    os.killpg(gateway.pid, signal.SIGKILL)
                    gateway.wait()
    print("PASS real gateway start, unchanged policy and one scheduled command")


if __name__ == "__main__":
    main(sys.argv[1])

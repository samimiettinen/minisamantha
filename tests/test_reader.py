"""Include offline reader tests in the existing Python CI matrix."""

from pathlib import Path
import os
import shutil
import subprocess
import unittest


class ReaderTests(unittest.TestCase):
    def test_node_suite(self):
        node = shutil.which("node")
        if not node:
            if os.environ.get("GITHUB_ACTIONS"):
                self.fail("Node is required in CI")
            self.skipTest("Install Node to exercise the optional video reader")
        root = Path(__file__).resolve().parents[1] / "extensions/youtube-reader"
        subprocess.run([node, "--test", "test.mjs"], cwd=root, check=True, timeout=60)

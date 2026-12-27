import subprocess
import sys
import unittest
from pathlib import Path


class CssBundleTests(unittest.TestCase):
    def test_static_bundles_match_their_source_stylesheets(self):
        script = Path(__file__).resolve().parents[1] / "scripts" / "bundle_css.py"
        result = subprocess.run([sys.executable, str(script), "--check"], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)

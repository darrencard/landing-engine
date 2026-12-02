"""Puts the repository root on the import path for the tests, and names the fixtures."""

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FIXTURES = Path(__file__).resolve().parent / "fixtures"
FIXTURE = FIXTURES / "acme" / "bundle.json"
sys.path.insert(0, str(ROOT))


def cli(*args: str) -> subprocess.CompletedProcess:
    """Run python3 -m landing_engine with fixed arguments from the repository root."""
    return subprocess.run([sys.executable, "-m", "landing_engine", *args], cwd=ROOT, capture_output=True, text=True, check=False)

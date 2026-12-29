"""Two phones sharing one week through a stand-in database (tests/fake_db.js)."""
import pathlib, shutil, subprocess, sys
import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
NODE = shutil.which("node")


def _has_playwright():
    return NODE is not None and subprocess.run([NODE, "-e", "require('playwright')"], capture_output=True).returncode == 0


@pytest.mark.skipif(not _has_playwright(), reason="node with playwright is not installed on this machine")
def test_two_phones_share_one_week():
    sys.path.insert(0, str(ROOT))
    from fitclub.render import build
    build()
    res = subprocess.run([NODE, str(ROOT / "tests/sync_check.js")], capture_output=True, text=True, timeout=300)
    assert res.returncode == 0, res.stdout + res.stderr

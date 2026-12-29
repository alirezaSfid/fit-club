"""The built page at phone widths (360–430 px): no script error, nothing wider than the screen, tap targets ≥ 40 px."""
import pathlib, shutil, subprocess, sys
import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
NODE = shutil.which("node")


def _has_playwright():
    return NODE is not None and subprocess.run([NODE, "-e", "require('playwright')"], capture_output=True).returncode == 0


@pytest.mark.skipif(not _has_playwright(), reason="node with playwright is not installed on this machine")
def test_every_screen_fits_a_phone():
    sys.path.insert(0, str(ROOT))
    from fitclub.render import build
    build()
    res = subprocess.run([NODE, str(ROOT / "tests/render_check.js")], capture_output=True, text=True, timeout=300)
    assert res.returncode == 0, res.stdout + res.stderr

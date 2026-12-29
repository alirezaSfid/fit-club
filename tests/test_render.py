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


def test_no_class_is_styled_as_its_own_rule_in_two_sections():
    """The stylesheet is one file in sections. A class that is a plain selector in two of them is two things with one name."""
    import re
    css = re.sub(r"@media[^{]*\{", "", (ROOT / "templates/app.css").read_text())
    parts = re.split(r"/\* ---- (.+?) ---- \*/", css)
    seen, clash = {}, []
    for i in range(1, len(parts), 2):
        body = re.sub(r"/\*.*?\*/", "", parts[i + 1], flags=re.S)
        for selector in re.findall(r"(?:^|\})\s*([^{}]+)\{", body):
            for one in selector.split(","):
                m = re.fullmatch(r"\.([a-zA-Z][\w-]*)", one.strip())
                if m and seen.setdefault(m.group(1), parts[i]) != parts[i]:
                    clash.append((m.group(1), seen[m.group(1)], parts[i]))
    assert not clash, clash

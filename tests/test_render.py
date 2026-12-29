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


def test_the_home_screen_gets_a_name_and_an_icon():
    import json, re, struct
    sys.path.insert(0, str(ROOT))
    from fitclub.render import build, APP_NAME
    html = build()
    assert f'<meta name="apple-mobile-web-app-title" content="{APP_NAME}">' in html and f"<title>{APP_NAME}</title>" in html
    assert len(APP_NAME) <= 12, "an iPhone cuts a longer name off under the icon"
    links = re.findall(r'<link rel="(apple-touch-icon|icon|manifest)"[^>]*href="([^"]+)"', html)
    assert {"apple-touch-icon", "icon", "manifest"} <= {rel for rel, _ in links}
    assert all((ROOT / href).exists() for _, href in links), links
    m = json.loads((ROOT / "manifest.webmanifest").read_text())
    assert m["name"] == APP_NAME and m["display"] == "standalone"
    for src, size in [("icon-180.png", 180)] + [(i["src"], int(i["sizes"].split("x")[0])) for i in m["icons"]]:
        head = (ROOT / src).read_bytes()[:24]
        assert head[:8] == b"\x89PNG\r\n\x1a\n" and struct.unpack(">II", head[16:24]) == (size, size), src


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

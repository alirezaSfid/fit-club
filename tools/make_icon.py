"""python tools/make_icon.py  →  icon.svg, icon-180.png, icon-192.png, icon-512.png (the home-screen icon)

The icon is a porcelain plate seen from above on lapis, with a saffron rosette and a barberry at its heart.
The PNGs are rendered from the SVG with node and playwright; without them only icon.svg is written.
A phone keeps the icon it got when the app was added to the home screen: to see a new one, remove the app there and add it again.
"""
import math, pathlib, shutil, subprocess

ROOT = pathlib.Path(__file__).resolve().parents[1]
SIZES = (180, 192, 512)          # 180 = iPhone home screen, 192 and 512 = the web manifest


def icon_svg(size=1024):
    c = 512
    dashes = []
    n = 40
    for i in range(n):                       # the plate's rim: fine lapis strokes, like the plates in the app
        a = 2 * math.pi * i / n
        r1, r2 = 292, 334
        x1, y1, x2, y2 = c + r1 * math.sin(a), c - r1 * math.cos(a), c + r2 * math.sin(a), c - r2 * math.cos(a)
        dashes.append(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}"/>')
    def petal(length, half, start):          # a pointed petal, drawn upwards from the centre
        return (f'M {c} {c - start} C {c + half} {c - start - length * .30}, {c + half * .92} {c - start - length * .74}, {c} {c - start - length} '
                f'C {c - half * .92} {c - start - length * .74}, {c - half} {c - start - length * .30}, {c} {c - start} Z')
    back = ''.join(f'<path d="{petal(136, 44, 30)}" transform="rotate({i * 45 + 22.5} {c} {c})"/>' for i in range(8))
    front = ''.join(f'<path d="{petal(160, 47, 30)}" transform="rotate({i * 45} {c} {c})"/>' for i in range(8))
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1024 1024" width="{size}" height="{size}">
<defs>
  <linearGradient id="bg" x1="0.15" y1="0" x2="0.85" y2="1"><stop offset="0" stop-color="#2D66CC"/><stop offset="1" stop-color="#12306E"/></linearGradient>
  <radialGradient id="glow" cx="0.5" cy="0.34" r="0.7"><stop offset="0" stop-color="#6A9AF0" stop-opacity=".5"/><stop offset="1" stop-color="#6A9AF0" stop-opacity="0"/></radialGradient>
  <radialGradient id="plate" cx="0.5" cy="0.42" r="0.6"><stop offset="0" stop-color="#FFFFFF"/><stop offset="0.82" stop-color="#FAFCFF"/><stop offset="1" stop-color="#E4ECF8"/></radialGradient>
  <radialGradient id="well" cx="0.5" cy="0.45" r="0.6"><stop offset="0" stop-color="#FFFFFF"/><stop offset="1" stop-color="#F0F4FB"/></radialGradient>
  <filter id="sh" x="-20%" y="-20%" width="140%" height="150%"><feDropShadow dx="0" dy="24" stdDeviation="28" flood-color="#071537" flood-opacity=".5"/></filter>
</defs>
<rect width="1024" height="1024" fill="url(#bg)"/>
<rect width="1024" height="1024" fill="url(#glow)"/>
<circle cx="{c}" cy="{c}" r="384" fill="url(#plate)" filter="url(#sh)"/>
<circle cx="{c}" cy="{c}" r="364" fill="none" stroke="#1D4AA0" stroke-width="8"/>
<g stroke="#1D4AA0" stroke-width="13" stroke-linecap="round">{''.join(dashes)}</g>
<circle cx="{c}" cy="{c}" r="258" fill="url(#well)" stroke="#1D4AA0" stroke-width="7" stroke-opacity=".6"/>
<g fill="#F9D27A">{back}</g>
<g fill="#F4B11B">{front}</g>
<circle cx="{c}" cy="{c}" r="50" fill="#B4233F"/>
<circle cx="{c - 14}" cy="{c - 16}" r="13" fill="#FFFFFF" opacity=".35"/>
</svg>'''


RENDER = r"""
const { chromium } = require('playwright');
const fs = require('fs'), path = require('path');
const [root, sizes] = [process.argv[1], process.argv[2].split(',').map(Number)];
(async () => {
  const svg = fs.readFileSync(path.join(root, 'icon.svg'), 'utf8');
  const browser = await chromium.launch();
  for (const s of sizes) {
    const page = await browser.newPage({ viewport: { width: s, height: s }, deviceScaleFactor: 1 });
    await page.setContent('<style>html,body{margin:0}svg{display:block;width:' + s + 'px;height:' + s + 'px}</style>' + svg);
    await page.screenshot({ path: path.join(root, 'icon-' + s + '.png') });
    await page.close();
  }
  await browser.close();
})();
"""

if __name__ == "__main__":
    (ROOT / "icon.svg").write_text(icon_svg() + "\n")
    node = shutil.which("node")
    if node and subprocess.run([node, "-e", "require('playwright')"], capture_output=True).returncode == 0:
        subprocess.run([node, "-e", RENDER, str(ROOT), ",".join(map(str, SIZES))], check=True)
        print("wrote icon.svg and " + ", ".join(f"icon-{s}.png" for s in SIZES))
    else:
        print("wrote icon.svg; node with playwright is needed for the PNGs")

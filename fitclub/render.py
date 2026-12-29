"""Build the page: one self-contained index.html (data, fonts, CSS and JS inline) for GitHub Pages."""
import base64, datetime, json, pathlib, re
import markdown
from jinja2 import Environment, FileSystemLoader

from data.dishes import DISHES, MOMENTS, DAYS, COUNTERS, TRIPS, SOCIAL_DAY, LEFTOVER_LUNCHES, FOOD_TAGS, STATUS, PLANNED, START
from data.recipes import recipe_for
from data.products import P, PANTRY, HINTS, PERSIAN, SPICES, AISLES, SHOPS, SHOP_LABELS, SHOP_TRIP, STOP_ROTA, STOP_START, KEEPS
from data.sync import SYNC_URL
from fitclub.calc import tags, tag_grams, band_ok, report, PEOPLE

ROOT = pathlib.Path(__file__).resolve().parents[1]
VERSION = "5.0"
APP_NAME = "Our table"      # under the icon on the phone, and the page title
EGG = 55
FONTS = [  # family, file, weight, style, unicode-range (None = the font's own)
    ("Philosopher", "philosopher-700.woff2", "700", "normal", None),
    ("Philosopher", "philosopher-700i.woff2", "700", "italic", None),
    ("Figtree", "figtree-var.woff2", "300 900", "normal", None),
    ("Vazirmatn", "vazirmatn-arabic-var.woff2", "100 900", "normal", "U+0600-06FF, U+200C-200E, U+FB50-FDFF, U+FE70-FEFC"),
    ("Lalezar", "lalezar-arabic.woff2", "400", "normal", "U+0600-06FF, U+200C-200E, U+FB50-FDFF, U+FE70-FEFC"),
]


def md(text):
    """Markdown as HTML; a link to another site opens outside the app."""
    return markdown.markdown(text, extensions=["tables"]).replace('<a href="http', '<a target="_blank" rel="noopener" href="http')


def steps(text):
    """A recipe paragraph as short steps: one sentence each, tiny sentences joined to the one before."""
    out = []
    for s in re.split(r"(?<=[.!?])\s+(?=[A-Z0-9½])", text.strip()):
        if out and len(s) < 12:
            out[-1] += " " + s
        elif s:
            out.append(s)
    return out


def fonts_css():
    css = []
    for family, file, weight, style, urange in FONTS:
        b64 = base64.b64encode((ROOT / "templates/fonts" / file).read_bytes()).decode()
        css.append(f"@font-face{{font-family:'{family}';font-style:{style};font-weight:{weight};font-display:swap;"
                   f"src:url(data:font/woff2;base64,{b64}) format('woff2');" + (f"unicode-range:{urange};" if urange else "") + "}")
    return "\n".join(css)


def sections(path):
    """A markdown file as [(title, body)] split on its ## headings."""
    out, title, body = [], None, []
    for line in (ROOT / path).read_text().splitlines():
        if line.startswith("## "):
            if title is not None:
                out.append((title, "\n".join(body).strip()))
            title, body = line[3:].strip(), []
        else:
            body.append(line)
    if title is not None:
        out.append((title, "\n".join(body).strip()))
    return out


def front(path):
    """The settings at the top of a markdown file: `key: value` lines between two --- lines."""
    m = re.match(r"---\n(.*?)\n---\n", (ROOT / path).read_text(), re.S)
    return {k.strip(): v.strip() for k, _, v in (line.partition(":") for line in (m.group(1).splitlines() if m else [])) if v}


def training():
    """data/training.md → the Move tab.
    Under "## Workout", every "### Name — one line" block with a table (step | how much | note) is one kind of day.
    The first is the workout that `week:` counts; the others are the lighter days. Each day the phone ticks one of them.
    Text before the first block is the line under the title; text after a table is shown under it.
    "## Every day" (optional) is a card, any other "##" section a fold. Top of the file: week, ribbon, footnote."""
    meta, secs = front("data/training.md"), sections("data/training.md")
    by = dict(secs)
    blocks = re.split(r"(?m)^### ", by.get("Workout", ""))
    days = []
    for block in blocks[1:]:
        head, _, rest = block.partition("\n")
        name, _, line = head.partition(" — ")
        lines = rest.splitlines()
        rows = [[c.strip() for c in l.strip().strip("|").split("|")] for l in lines if l.startswith("|") and not set(l) <= set("|-: ")][1:]
        after = "\n".join(l for l in lines if not l.startswith("|")).strip()
        days.append(dict(id=name.strip(), title=line.strip(), rows=[(r + ["", ""])[:3] for r in rows], after=md(after) if after else ""))
    lo, _, hi = meta.get("week", "").partition("-")
    week = [int(lo), int(hi or lo)] if lo.strip().isdigit() and (hi or lo).strip().isdigit() else [0, 0]
    if not days or len({d["id"] for d in days}) != len(days) or not all(d["rows"] for d in days) or not 1 <= week[0] <= week[1] <= 7:
        raise SystemExit("data/training.md needs a 'week: 2-3' line and at least one '### Name' block with a table under '## Workout'")
    return dict(ribbon=meta.get("ribbon", ""), footnote=meta.get("footnote", ""), week=week, intro=md(blocks[0].strip()) if blocks[0].strip() else "",
                daily=md(by["Every day"]) if "Every day" in by else "", days=days,
                more=[dict(title=t, html=md(b)) for t, b in secs if t not in ("Every day", "Workout")])


def app_data():
    foods = {}
    used = {r[0] for d in DISHES for r in d["rows"]}
    for f in sorted(used):
        aisle, pack, label, shop, piece = P.get(f, ("", None, "", "", None))
        foods[f] = dict(shop=shop, aisle=aisle, pack=pack, label=label, piece=piece, pantry=f in PANTRY, hint=HINTS.get(f, ""), keeps=KEEPS.get(f))
    foods["Ei"]["unit"] = ["egg", "eggs"]
    foods["Ei"]["piece"] = EGG
    dishes = []
    for d in DISHES:
        t = tags(d)
        dishes.append(dict(
            id=d["id"], m=d["moment"], name=d["name"], fa=d.get("fa", ""), icon=d.get("icon", ""), about=d.get("about", ""),
            tip=d.get("tip", ""), tags=t, rows=[list(r) for r in d["rows"]],
            budget=[d["budget"][0][0], d["budget"][1][0]] if d.get("budget") else None, guide=d.get("guide", []),
            steps=steps(recipe_for(d["id"])), suits=d.get("suits", ""), cook=d.get("cook", ""), ahead=d.get("ahead", ""),
            family=d.get("family", ""), leftover=bool(d.get("leftover")), goesWith=d.get("goes_with", ""),
            days=[DAYS.index(x) for x in d["days"]] if d.get("days") else None,
            grams={tag: tag_grams(d, tag) for tag in FOOD_TAGS if tag in t}))
    counters = [dict(tag=c["tag"], label=c["label"], maxWeek=c.get("max_week"), minWeek=c.get("min_week"), maxDay=c.get("max_day"),
                     maxGrams=list(c["max_grams"]) if c.get("max_grams") else None, planDinners=c.get("plan_dinners"), planMax=c.get("plan_max"), show=c["show"]) for c in COUNTERS]
    trips = [dict(id=t["id"], day=DAYS.index(t["day"]), label=t["label"], covers=t["covers"],
                  first=[DAYS.index(t["first"][0]), t["first"][1]], last=[DAYS.index(t["last"][0]), t["last"][1]]) for t in TRIPS]
    return dict(
        version=VERSION, built=datetime.date.today().isoformat(), sample=STATUS != "final", people=list(PEOPLE),
        moments=[dict(id=i, label=l, time=t, weekend=w) for i, l, t, w in MOMENTS], days=DAYS,
        dishes=dishes, counters=counters, trips=trips, socialDay=DAYS.index(SOCIAL_DAY), leftoverLunches=LEFTOVER_LUNCHES,
        foods=foods, shops=[dict(id=s, label=SHOP_LABELS.get(s, s), trip=SHOP_TRIP.get(s)) for s in SHOPS], stops=dict(rota=list(STOP_ROTA), start=STOP_START),
        start=START or "", planned={wk: [dict(zip([m[0] for m in MOMENTS], day)) if day else None for day in days] for wk, days in PLANNED.items()}, aisles=AISLES,
        pantry=[dict(name=f, pack=lab) for f, (_g, lab) in PANTRY.items() if f in used and f != "Berberis (zereshk)"],
        persian=[dict(name=a, use=b, buy=c) for a, b, c in PERSIAN], spices=SPICES,
        move=training(), guide=[dict(title=t, html=md(b)) for t, b in sections("data/guide.md")], sync=dict(url=SYNC_URL))


def build():
    if STATUS == "final" and not (band_ok(0) and band_ok(1)):
        raise SystemExit("The library is marked final but a free combination leaves the day band:\n" + report())
    env = Environment(loader=FileSystemLoader(str(ROOT / "templates")), autoescape=False, keep_trailing_newline=True)
    data = app_data()
    html = env.get_template("index.html.j2").render(
        css=fonts_css() + "\n" + (ROOT / "templates/app.css").read_text(),
        data=json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/"),
        engine=(ROOT / "templates/engine.js").read_text(), sync=(ROOT / "templates/sync.js").read_text(), js=(ROOT / "templates/app.js").read_text(), version=VERSION, name=APP_NAME)
    (ROOT / "index.html").write_text(html)
    (ROOT / "manifest.webmanifest").write_text(json.dumps(manifest(), indent=2) + "\n")
    return html


def manifest():
    """What a phone needs to put the app on its home screen: the name and the icon (drawn by tools/make_icon.py)."""
    return dict(name=APP_NAME, short_name=APP_NAME, start_url="./", scope="./", display="standalone",
                background_color="#F3F6FA", theme_color="#F3F6FA",
                icons=[dict(src=f"icon-{s}.png", sizes=f"{s}x{s}", type="image/png", purpose="any maskable") for s in (192, 512)])

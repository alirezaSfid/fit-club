"""Totals per dish and the day band of the dish library, computed from data/foods.py and data/dishes.py.

The library promise: one dish per moment, any dish, and the day still lands inside the band.
So the check is on the extremes: the lightest dish of every moment summed, and the heaviest.
"""
from data.foods import F
from data.dishes import DISHES, MOMENTS, FOOD_TAGS, COUNTERS, DAYS

PEOPLE = ("Alireza", "Ana")

# Daily kcal band, protein floor, fibre floor (weekly average) per client.
TARGETS = {
    0: dict(lo=2130, hi=2250, p=165, f=30),
    1: dict(lo=1370, hi=1480, p=100, f=25),
}
ANA_FLOOR = 1300
MOMENT_IDS = [m[0] for m in MOMENTS]


def dish_tot(d, who):
    """(kcal, protein g, fibre g) of one dish for one client."""
    if d.get("budget"):
        return tuple(float(x) for x in d["budget"][who])
    k = p = f = 0.0
    for food, a, n in d["rows"]:
        g = a if who == 0 else n
        v = F[food]
        k += v[0] * g / 100; p += v[1] * g / 100; f += v[2] * g / 100
    return k, p, f


def tags(d):
    """Typed tags plus the ones the foods imply (red meat, fish, legumes)."""
    t = set(d.get("tags", []))
    foods = {r[0] for r in d["rows"]}
    for tag, members in FOOD_TAGS.items():
        if foods & members:
            t.add(tag)
    return sorted(t)


def tag_grams(d, tag):
    """Raw grams of a counted food group in a dish, per client."""
    members = FOOD_TAGS.get(tag, set())
    return [sum(r[1 + who] for r in d["rows"] if r[0] in members) for who in (0, 1)]


def by_moment(moment):
    return [d for d in DISHES if d["moment"] == moment]


def everyday(moment):
    """Dishes a client can pick on any day. Budget meals and day-bound dishes are judged apart."""
    return [d for d in by_moment(moment) if not d.get("budget") and not d.get("days")]


def moment_range(moment, who, i=0):
    """(lowest, highest) kcal (i=0) or protein (i=1) among the everyday dishes of a moment."""
    v = [dish_tot(d, who)[i] for d in everyday(moment)]
    return min(v), max(v)


def day_range(who):
    """The lightest and the heaviest day a client can put together, and the lowest protein."""
    lo = sum(moment_range(m, who)[0] for m in MOMENT_IDS)
    hi = sum(moment_range(m, who)[1] for m in MOMENT_IDS)
    p = sum(moment_range(m, who, 1)[0] for m in MOMENT_IDS)
    return lo, hi, p


def band_ok(who):
    lo, hi, p = day_range(who)
    t = TARGETS[who]
    return t["lo"] <= lo and hi <= t["hi"] and p >= t["p"]


def report():
    """The assurance table, printed by build.py."""
    L = []
    for who, name in enumerate(PEOPLE):
        t = TARGETS[who]
        lo, hi, p = day_range(who)
        L.append(f"{name}: any day lands between {lo:,.0f} and {hi:,.0f} kcal (band {t['lo']:,}–{t['hi']:,}), "
                 f"protein at least {p:.0f} g (floor {t['p']}) — {'PASS' if band_ok(who) else 'OUTSIDE THE BAND'}")
        for m in MOMENT_IDS:
            a, b = moment_range(m, who)
            L.append(f"    {m:<10} {a:>5.0f}–{b:<5.0f} kcal")
    return "\n".join(L)

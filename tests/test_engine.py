"""The week logic (templates/engine.js), run under node against the real page data."""
import json, pathlib, shutil, subprocess, sys
import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
NODE = shutil.which("node")
pytestmark = pytest.mark.skipif(NODE is None, reason="node is not installed on this machine")

SCRIPT = r"""
const { makeEngine } = require(process.argv[process.argv.length - 1]);
const DATA = JSON.parse(require('fs').readFileSync(0, 'utf8'));
const E = makeEngine(DATA);
const out = { weeks: [] };
let wk = '2027-01-02';
for (let i = 0; i < 26; i++) {
  const plan = E.propose(wk), again = E.propose(wk);
  const perDay = [];
  for (let d = 0; d < 7; d++) perDay.push(DATA.counters.map(c => E.countDay(plan, d, c.tag)));
  const blocked = [];
  for (let d = 0; d < 7; d++) for (const m of E.MOMS) { const x = E.dishAt(plan, d, m); if (x && E.blocked(plan, d, m, x)) blocked.push([d, m, x.id]); }
  const need = {}, listed = {};
  for (let d = 0; d < 7; d++) for (const m of E.MOMS) { const x = E.dishAt(plan, d, m); if (x) for (const r of x.rows) if (!DATA.foods[r[0]].pantry) need[r[0]] = (need[r[0]] || 0) + r[1] + r[2]; }
  for (const t of DATA.trips) for (const g of E.shopping(plan, t.id)) for (const it of g.items) listed[it.food] = (listed[it.food] || 0) + it.g;
  out.weeks.push({ wk, same: JSON.stringify(plan) === JSON.stringify(again), holes: plan.reduce((n, p) => n + E.MOMS.filter(m => !p[m]).length, 0),
    week: DATA.counters.map(c => E.countWeek(plan, c.tag)), grams: DATA.counters.map(c => c.maxGrams ? [E.gramsWeek(plan, c.tag, 0), E.gramsWeek(plan, c.tag, 1)] : null),
    perDay, blocked, need, listed, sundayPots: plan.map((p, d) => E.MOMS.filter(m => (E.DISH[p[m]] || {}).cook === 'sunday').length ? d : -1).filter(d => d >= 0) });
  wk = E.addDays(wk, 7);
}
// moving the social dinner, and swapping two days
const p = E.propose('2027-01-02'), social = DATA.dishes.find(d => d.tags.includes('social'));
const moved = E.place(p, 4, 'dinner', social.id, '2027-01-02');
out.moved = { count: E.countWeek(moved, 'social'), on: moved[4].dinner, old: moved[DATA.socialDay].dinner };
const sw = E.swap(p, 2, 5, 'dinner');
out.swap = sw ? { a: sw[2].dinner === p[5].dinner, b: sw[5].dinner === p[2].dinner } : null;
out.repair = E.repair([{ dinner: 'no-such-dish' }], '2027-01-02').every(d => E.MOMS.every(m => E.DISH[d[m]]));
out.dates = [E.weekOf('2026-12-29'), E.dayIndex('2026-12-26'), E.dayIndex('2027-01-01'), E.addDays('2026-12-31', 1)];
console.log(JSON.stringify(out));
"""


@pytest.fixture(scope="module")
def run():
    sys.path.insert(0, str(ROOT))
    from fitclub.render import app_data
    data = app_data()
    res = subprocess.run([NODE, "-e", SCRIPT, str(ROOT / "templates/engine.js")], input=json.dumps(data), capture_output=True, text=True, timeout=120)
    assert res.returncode == 0, res.stderr
    return data, json.loads(res.stdout)


def test_the_week_starts_on_saturday(run):
    assert run[1]["dates"] == ["2026-12-26", 0, 6, "2027-01-01"]


def test_both_phones_propose_the_same_week(run):
    assert all(w["same"] for w in run[1]["weeks"])


def test_every_moment_of_every_day_has_a_dish(run):
    assert all(w["holes"] == 0 for w in run[1]["weeks"])


def test_proposed_weeks_respect_every_counter(run):
    data, out = run
    for w in out["weeks"]:
        assert not w["blocked"], (w["wk"], w["blocked"])
        for i, c in enumerate(data["counters"]):
            n = w["week"][i]
            if c["maxWeek"]:
                assert n <= c["maxWeek"], (w["wk"], c["tag"], n)
            if c["minWeek"]:
                assert n >= c["minWeek"], (w["wk"], c["tag"], n)
            if c["maxDay"]:
                assert all(day[i] <= c["maxDay"] for day in w["perDay"]), (w["wk"], c["tag"])
            if c["maxGrams"]:
                assert w["grams"][i][0] <= c["maxGrams"][0] and w["grams"][i][1] <= c["maxGrams"][1], (w["wk"], c["tag"], w["grams"][i])


def test_sunday_pots_are_eaten_from_sunday_on(run):
    assert all(d >= 1 for w in run[1]["weeks"] for d in w["sundayPots"])


def test_the_two_lists_buy_exactly_what_the_week_needs(run):
    for w in run[1]["weeks"]:
        assert w["need"].keys() == w["listed"].keys(), w["wk"]
        assert all(abs(w["need"][f] - w["listed"][f]) < 1e-6 for f in w["need"]), w["wk"]


def test_the_social_dinner_moves_instead_of_doubling(run):
    data, out = run
    social = next(d["id"] for d in data["dishes"] if "social" in d["tags"])
    assert out["moved"]["count"] == 1 and out["moved"]["on"] == social and out["moved"]["old"] not in (None, social)


def test_swapping_two_days_keeps_both_dishes(run):
    assert run[1]["swap"] in (None, {"a": True, "b": True})


def test_a_dropped_dish_is_replaced(run):
    assert run[1]["repair"] is True

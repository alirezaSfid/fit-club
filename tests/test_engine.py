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
  const bought = {}, carryBad = [];
  for (const t of DATA.trips) for (const g of E.shopping(plan, t.id)) for (const it of g.items) {
    listed[it.food] = (listed[it.food] || 0) + it.g - it.carry;
    const u = DATA.foods[it.food]; if (u.pack) bought[it.food] = (bought[it.food] || 0) + Math.ceil((it.g - it.carry) / u.pack - 1e-9) * u.pack;
  }
  DATA.trips.forEach((t, i) => Object.keys(need).forEach(f => {            // what an open pack from an earlier trip covers
    const c = E.carried(plan, t.id, f);
    if (c) { listed[f] = (listed[f] || 0) + c; if (i === 0 || DATA.foods[f].keeps == null || c < 0) carryBad.push(f); }
  }));
  const shortPacks = Object.keys(bought).filter(f => bought[f] < need[f] - 1e-6);
  const wrongTrip = [], shopTrip = {}; DATA.shops.forEach(sh => { if (sh.trip) shopTrip[sh.id] = sh.trip; });
  for (const t of DATA.trips) for (const g of E.shopping(plan, t.id)) for (const it of g.items) { const want = shopTrip[DATA.foods[it.food].shop]; if (want && want !== t.id) wrongTrip.push(it.food); }
  const dinners = plan.map(p => E.DISH[p.dinner]).filter(Boolean), live = d => !E.off(wk, d);
  const stopsUsed = [...new Set(plan.flatMap(p => E.MOMS.flatMap(m => (E.DISH[p[m]] || { rows: [] }).rows.map(r => DATA.foods[r[0]].shop).filter(sh => shopTrip[sh]))))];
  const planned = DATA.counters.map(c => dinners.filter(x => x.tags.includes(c.tag)).length);
  const unsuited = plan.map((p, d) => E.MOMS.filter(m => { const x = E.DISH[p[m]] || {}; return m !== 'lunch' && ((x.suits === 'weekend' && d > 1) || (x.suits === 'workday' && d < 2)); }).map(m => d + ':' + p[m])).flat();
  out.weeks.push({ wk, byHand: !!(DATA.planned || {})[wk], asWritten: !(DATA.planned || {})[wk] || JSON.stringify(plan) === JSON.stringify(DATA.planned[wk].map(p => p || {})), same: JSON.stringify(plan) === JSON.stringify(again), holes: plan.reduce((n, p, d) => n + (live(d) ? E.MOMS.filter(m => !p[m]).length : 0), 0), early: plan.reduce((n, p, d) => n + (live(d) ? 0 : Object.keys(p).length), 0), short: [0, 1, 2, 3, 4, 5, 6].some(d => !live(d)),
    week: DATA.counters.map(c => E.countWeek(plan, c.tag)), grams: DATA.counters.map(c => c.maxGrams ? [E.gramsWeek(plan, c.tag, 0), E.gramsWeek(plan, c.tag, 1)] : null),
    perDay, blocked, need, listed, carryBad, shortPacks, wrongTrip, planned, unsuited, stopsUsed, stop: E.stopOf(wk), sundayPots: plan.map((p, d) => E.MOMS.filter(m => (E.DISH[p[m]] || {}).cook === 'sunday').length ? d : -1).filter(d => d >= 0) });
  wk = E.addDays(wk, 7);
}
// moving the social dinner, and swapping two days
const own = out.weeks.find(w => !w.byHand).wk;      // a week the app proposes itself
const p = E.propose(own), social = DATA.dishes.find(d => d.tags.includes('social'));
const moved = E.place(p, 4, 'dinner', social.id, own);
out.moved = { count: E.countWeek(moved, 'social'), on: moved[4].dinner, old: moved[DATA.socialDay].dinner };
const withIt = DATA.dishes.filter(d => d.goesWith === social.id);
out.follow = withIt.map(f => ({ proposed: p[DATA.socialDay][f.m] === f.id, onlyThere: p.filter(x => x[f.m] === f.id).length === 1,
  movedTo: moved[4][f.m] === f.id, leftOld: !!E.DISH[moved[DATA.socialDay][f.m]] && moved[DATA.socialDay][f.m] !== f.id,
  refused: !!E.blocked(p, DATA.socialDay, f.m, DATA.dishes.find(d => d.m === f.m && !d.goesWith && !d.budget)) }));
const back = E.swap(moved, 4, DATA.socialDay, 'dinner', own);
out.followSwap = withIt.map(f => !!back && back[DATA.socialDay][f.m] === f.id && back[4][f.m] !== f.id && !!E.DISH[back[4][f.m]]);
const sw = E.swap(p, 2, 5, 'dinner');
out.swap = sw ? { a: sw[2].dinner === p[5].dinner, b: sw[5].dinner === p[2].dinner } : null;
out.repair = E.repair([{ dinner: 'no-such-dish' }], own).every(d => E.MOMS.every(m => E.DISH[d[m]]));
// before the menu starts: no dishes, whatever a phone remembered
if (E.START) {
  const first = E.weekOf(E.START), before = E.addDays(first, -7), full = E.propose(own);
  out.start = { day: E.dayIndex(E.START), weekBefore: E.propose(before).every(p => !Object.keys(p).length),
    kept: E.repair(full, first).every((p, d) => E.off(first, d) ? !Object.keys(p).length : E.MOMS.every(m => p[m] === full[d][m])),
    emptyLists: DATA.trips.every(t => !E.shopping(E.propose(before), t.id).length) };
}
out.dates = [E.weekOf('2026-12-29'), E.dayIndex('2026-12-26'), E.dayIndex('2027-01-01'), E.addDays('2026-12-31', 1)];
// an open pack carries from the first list to the second while it keeps: a tub of 500 g that keeps 2 days, 100 g a breakfast
const tub = keeps => makeEngine(Object.assign({}, DATA, { planned: {}, start: '', dishes: [{ id: 'tub', m: 'breakfast', name: 'Tub', tags: [], rows: [['Tub', 60, 40]], grams: {}, budget: null }],
  foods: { Tub: { shop: DATA.shops.find(s => !s.trip).id, aisle: DATA.aisles[0], pack: 500, label: 'tub', keeps: keeps } } }));
const on = days => Array.from({ length: 7 }, (_, d) => days.includes(d) ? { breakfast: 'tub' } : {});
const lists = (e, plan) => DATA.trips.map(t => { const it = e.shopping(plan, t.id).flatMap(g => g.items)[0]; return it ? it.buy : 'none'; });
out.carry = { fresh: lists(tub(2), on([3, 5])), stale: lists(tub(2), on([3, 6])), never: lists(tub(null), on([3, 5])), part: tub(2).carried(on([3, 4, 5, 6]), DATA.trips[1].id, 'Tub') };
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
    for w in run[1]["weeks"]:                              # bought, or covered by what is left of an open pack
        assert w["need"].keys() == w["listed"].keys(), w["wk"]
        assert all(abs(w["need"][f] - w["listed"][f]) < 1e-6 for f in w["need"]), w["wk"]
        assert not w["shortPacks"], (w["wk"], w["shortPacks"])
        assert not w["carryBad"], (w["wk"], w["carryBad"])


def test_an_open_pack_counts_for_the_next_list_while_it_keeps(run):
    c = run[1]["carry"]
    assert c["fresh"] == ["1 × tub", "none"]               # opened Tuesday, eaten Thursday: nothing to buy
    assert c["stale"] == ["1 × tub", "1 × tub"]            # eaten Friday, three days after opening: a new one
    assert c["never"] == ["1 × tub", "1 × tub"]            # a food with no keeping time never carries
    assert c["part"] == 200                                # Wednesday and Thursday from the open tub, Friday from a new one


def test_the_social_dinner_moves_instead_of_doubling(run):
    data, out = run
    social = next(d["id"] for d in data["dishes"] if "social" in d["tags"])
    assert out["moved"]["count"] == 1 and out["moved"]["on"] == social and out["moved"]["old"] not in (None, social)


def test_swapping_two_days_keeps_both_dishes(run):
    assert run[1]["swap"] in (None, {"a": True, "b": True})


def test_a_dropped_dish_is_replaced(run):
    assert run[1]["repair"] is True


def test_one_trip_shops_are_on_their_trip_only(run):
    assert all(not w["wrongTrip"] for w in run[1]["weeks"])


def test_the_proposal_keeps_evenings_for_the_favourites(run):
    data, out = run
    for w in (w for w in out["weeks"] if not w["byHand"]):
        for i, c in enumerate(data["counters"]):
            if c.get("planDinners") is not None:
                assert w["planned"][i] <= c["planDinners"], (w["wk"], c["tag"], w["planned"][i])


def test_the_proposal_follows_weekend_and_workday(run):
    assert all(not w["unsuited"] for w in run[1]["weeks"] if not w["byHand"]), [w["unsuited"] for w in run[1]["weeks"] if w["unsuited"]]


def test_what_goes_with_the_social_dinner_follows_it(run):
    out = run[1]
    for f in out["follow"]:
        assert f == {"proposed": True, "onlyThere": True, "movedTo": True, "leftOld": True, "refused": True}, f
    assert all(out["followSwap"])


def test_the_proposal_does_not_pass_a_planned_maximum(run):
    data, out = run
    for w in (w for w in out["weeks"] if not w["byHand"]):
        for i, c in enumerate(data["counters"]):
            if c.get("planMax") is not None:
                assert w["week"][i] <= c["planMax"], (w["wk"], c["tag"], w["week"][i])


def test_a_proposed_week_makes_one_extra_stop_and_uses_it(run):
    data, out = run
    if not data["stops"]["rota"]:
        pytest.skip("no extra stops in this library")
    assert {w["stop"] for w in out["weeks"]} == set(data["stops"]["rota"])
    for w in (w for w in out["weeks"] if not w["byHand"]):
        assert w["stopsUsed"] == [w["stop"]], (w["wk"], w["stop"], w["stopsUsed"])


def test_a_week_planned_by_hand_is_proposed_as_written(run):
    assert all(w["asWritten"] for w in run[1]["weeks"])


def test_nothing_is_on_the_menu_before_it_starts(run):
    data, out = run
    assert all(w["early"] == 0 for w in out["weeks"])
    if data["start"]:
        assert out["start"]["weekBefore"] and out["start"]["emptyLists"]
        assert out["start"]["kept"]                       # a remembered week loses its early days and keeps the rest
        short = [w for w in out["weeks"] if w["short"]]
        assert all(w["byHand"] for w in short), "a week the menu starts in the middle of is planned by hand"

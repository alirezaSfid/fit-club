"""The dish library: the data is whole, and a final library keeps every free combination inside the day band."""
import pytest
from data.dishes import DISHES, MOMENTS, DAYS, COUNTERS, TRIPS, FOOD_TAGS, STATUS, SOCIAL_DAY, PLANNED, START
from data.foods import F
from data.products import P, PANTRY, SHOPS, AISLES, SHOP_TRIP, STOP_ROTA, STOP_START, KEEPS
from data.recipes import RECIPES, SAME_AS
from fitclub.calc import dish_tot, tags, day_range, moment_range, everyday, by_moment, TARGETS, ANA_FLOOR, MOMENT_IDS, PEOPLE

FINAL = STATUS == "final"
WHO = [(0, "Alireza"), (1, "Ana")]


def test_ids_are_unique_and_moments_exist():
    ids = [d["id"] for d in DISHES]
    assert len(ids) == len(set(ids))
    assert all(d["moment"] in MOMENT_IDS for d in DISHES)


def test_every_moment_offers_a_choice():
    for m in MOMENT_IDS:
        assert len(everyday(m)) >= 2, m


def test_every_food_has_values_and_a_source():
    used = {r[0] for d in DISHES for r in d["rows"]}
    assert not used - set(F), used - set(F)
    assert all(len(F[f]) == 4 and F[f][3] for f in used)


def test_every_food_can_be_bought():
    for f in {r[0] for d in DISHES for r in d["rows"]}:
        assert f in P or f in PANTRY, f
        if f in P and f not in PANTRY:
            assert P[f][3] in SHOPS and P[f][0] in AISLES, f


def test_eggs_are_whole():
    for d in DISHES:
        for food, a, n in d["rows"]:
            if food == "Ei":
                assert a % 55 == 0 and n % 55 == 0, d["id"]


def test_tins_are_used_whole_by_the_two_of_them():
    for d in DISHES:
        for food, a, n in d["rows"]:
            if food in P and P[food][0] == "Voorraad — tins" and food not in PANTRY:
                assert (a + n) % P[food][1] == 0, (d["id"], food, a + n)


def test_a_dish_is_rows_or_a_budget_never_both():
    for d in DISHES:
        assert bool(d["rows"]) != bool(d.get("budget")), d["id"]
        if d.get("budget"):
            assert d.get("guide"), d["id"]


def test_tags_days_and_trips_are_spelled_right():
    known = {c["tag"] for c in COUNTERS} | {"treat"}
    for d in DISHES:
        assert set(tags(d)) <= known, (d["id"], tags(d))
        assert set(d.get("days", ())) <= set(DAYS), d["id"]
        assert d.get("suits", "weekend") in ("weekend", "workday"), d["id"]
        assert d.get("cook", "sunday") == "sunday", d["id"]
    assert SOCIAL_DAY in DAYS
    for t in TRIPS:
        assert t["day"] in DAYS and t["first"][0] in DAYS and t["last"][0] in DAYS
        assert t["first"][1] in MOMENT_IDS and t["last"][1] in MOMENT_IDS
    assert set(FOOD_TAGS) <= {c["tag"] for c in COUNTERS}
    assert set(SHOP_TRIP) <= set(SHOPS) and set(SHOP_TRIP.values()) <= {t["id"] for t in TRIPS}
    assert set(STOP_ROTA) <= set(SHOP_TRIP) and __import__("datetime").date.fromisoformat(STOP_START).weekday() == 5


def test_one_red_meat_dish_fits_the_weekly_grams():
    cap = next(c for c in COUNTERS if c["tag"] == "red_meat")["max_grams"]
    for d in DISHES:
        if "red_meat" in tags(d):
            g = [sum(r[1 + w] for r in d["rows"] if r[0] in FOOD_TAGS["red_meat"]) for w in (0, 1)]
            assert g[0] <= cap[0] and g[1] <= cap[1], d["id"]


def test_the_week_can_reach_its_minimums():
    for c in COUNTERS:
        if c.get("min_week"):
            assert sum(1 for d in DISHES if c["tag"] in tags(d)) >= c["min_week"], c["tag"]


def test_no_legumes_at_lunch():
    assert not [d["id"] for d in by_moment("lunch") if "legumes" in tags(d)]


def test_leftover_lunches_have_their_dinner():
    for d in DISHES:
        if d.get("leftover"):
            assert any(x["moment"] == "dinner" and x.get("family") == d["family"] for x in DISHES), d["id"]


def test_what_goes_with_a_dish_names_a_dish_of_another_moment():
    by_id = {d["id"]: d for d in DISHES}
    for d in DISHES:
        if d.get("goes_with"):
            assert d["goes_with"] in by_id and by_id[d["goes_with"]]["moment"] != d["moment"], d["id"]


def test_a_week_planned_by_hand_is_whole():
    import datetime
    moment_of = {d["id"]: d["moment"] for d in DISHES}
    for wk, days in PLANNED.items():
        assert datetime.date.fromisoformat(wk).weekday() == 5, wk          # a Saturday
        assert len(days) == 7, wk
        for i, day in enumerate(days):
            date = (datetime.date.fromisoformat(wk) + datetime.timedelta(days=i)).isoformat()
            if START and date < START:
                assert day is None, (wk, date, "before the start")
            else:
                assert day is not None and [moment_of.get(x) for x in day] == list(MOMENT_IDS), (wk, day)


def test_the_start_week_is_planned_by_hand():
    import datetime
    if not START:
        return
    first = datetime.date.fromisoformat(START)
    saturday = first - datetime.timedelta(days=(first.weekday() + 2) % 7)
    assert first == saturday or saturday.isoformat() in PLANNED, "a menu that starts mid-week needs its first days in PLANNED"


def test_only_packed_foods_carry_over():
    for f, days in KEEPS.items():
        assert f in P and P[f][1], f                       # sold in a pack
        assert isinstance(days, int) and 0 < days < 7, f
        assert P[f][3] not in SHOP_TRIP, f


def test_recipes_point_at_real_dishes():
    ids = {d["id"] for d in DISHES}
    assert set(RECIPES) | set(SAME_AS) <= ids
    assert set(SAME_AS.values()) <= set(RECIPES)


# ---- the calorie assurance of a free-choice menu ----
needs_final = pytest.mark.skipif(not FINAL, reason="sample library: the v4 grams were sized for one fixed week, not for free choice. "
                                                    "The dietitian sets STATUS = 'final' and these checks then guard the build.")


@needs_final
@pytest.mark.parametrize("who,name", WHO)
def test_any_combination_lands_in_the_day_band(who, name):
    lo, hi, _p = day_range(who)
    t = TARGETS[who]
    assert t["lo"] <= lo and hi <= t["hi"], f"{name}: a free day ranges {lo:.0f}–{hi:.0f} kcal, band {t['lo']}–{t['hi']}"


@needs_final
@pytest.mark.parametrize("who,name", WHO)
def test_any_combination_reaches_the_protein_floor(who, name):
    assert day_range(who)[2] >= TARGETS[who]["p"], name


@needs_final
@pytest.mark.parametrize("who,name", WHO)
def test_a_budget_meal_keeps_its_day_in_the_band(who, name):
    """A day with a budget meal, and what goes with it, in place of the everyday dishes of those moments."""
    t = TARGETS[who]
    for b in DISHES:
        if not b.get("budget") or b.get("goes_with"):
            continue
        fixed = {b["moment"]: b["budget"][who][0]}
        for f in DISHES:
            if f.get("goes_with") == b["id"]:
                fixed[f["moment"]] = f["budget"][who][0] if f.get("budget") else dish_tot(f, who)[0]
        lo = sum(fixed.get(m, moment_range(m, who)[0]) for m in MOMENT_IDS)
        hi = sum(fixed.get(m, moment_range(m, who)[1]) for m in MOMENT_IDS)
        assert t["lo"] <= lo and hi <= t["hi"], f"{name}: a day with {b['id']} ranges {lo:.0f}–{hi:.0f} kcal, band {t['lo']}–{t['hi']}"


@needs_final
def test_ana_never_below_her_floor():
    assert day_range(1)[0] >= ANA_FLOOR


@needs_final
def test_a_final_library_is_big_enough_to_stay_interesting():
    need = dict(breakfast=6, lunch=10, dinner=12, tea=6, tv=6)
    for m, n in need.items():
        assert len(by_moment(m)) >= n, m


def test_the_sample_is_labelled_as_a_sample():
    """While the library is a sample, the page must say so."""
    from fitclub.render import app_data
    assert app_data()["sample"] == (not FINAL)


def test_the_move_tab_has_a_workout_and_a_week_target():
    from fitclub.render import training
    t = training()
    assert t["days"] and all(d["id"] and d["rows"] for d in t["days"])
    assert 1 <= t["week"][0] <= t["week"][1] <= 7

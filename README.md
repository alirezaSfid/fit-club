# fit-club — "Our table"

The phone app for two people who share their meals, served by GitHub Pages from `index.html`.
`index.html` is **generated**: do not edit it by hand.

## What it does

- **Today.** The five moments of the day. The next one is the blue tile, with your own grams. One tap says "had it"; another opens the dish (portions for two, a tip for the cook, the full method) or swaps it.
- **The week is proposed, never imposed.** The app fills the week from the dish library and keeps the balance (red meat, fish, legumes, one social dinner). Change any dish; picking one that is planned on another day swaps the two days, so the shopping stays the same.
- **Shop.** The next two trips, shop by shop, computed from the dishes that are on the menu. Plus the cupboard and the monthly Iranian shop.
- **Gym.** The next session of A → B → C, the daily walking, and the rest folded away.
- **Guide.** The six rules and the life rules (social dinner, parties, travel, office day).

No calories on screen: the arithmetic lives in the data and the tests.

## How it is built

```
data/foods.py      kcal, protein, fibre per 100 g (source: L = label, N = NEVO, E = estimate)
data/dishes.py     the dish library: moments, dishes, week counters, shopping trips   ← the menu lives here
data/recipes.py    the full method per dish
data/products.py   packs, aisles, shops, cupboard, Iranian shop
data/guide.md      the Guide tab            data/training.md   the Gym tab
fitclub/calc.py    totals per dish and the day band of a free-choice menu
fitclub/render.py  data → index.html (data, fonts, CSS and JS inline; nothing loads from outside)
templates/         index.html.j2 · app.css · engine.js (the week logic, no screen code) · app.js (the screens)
tests/             the library, the week logic (under node) and the page at phone widths
build.py           → index.html
```

## Change the menu

```
pip install -r requirements.txt
# edit data/dishes.py (a dish is one D(...) block; the file's header explains every field)
pytest -q
python build.py
```

`data/dishes.py` has a `STATUS`:

- `"sample"` (now): the November dishes, re-filed by moment so the app could be designed. Their grams were sized for one fixed week, so a free combination is **not** guaranteed to land in the day band. The app shows a "sample menu" line.
- `"final"`: the real library. The tests then require that **any** one-dish-per-moment combination lands inside each person's day band and above the protein floor, and `build.py` refuses to build if it does not. `python build.py` prints the range per moment.

Rules for whoever edits the data:

- A dish keeps its `id` for ever: the phones remember picks by id.
- Meat and fish raw, grains dry, tins drained, eggs as whole eggs (n × 55 g). Tins are used whole by the two together.
- Red meat, fish and legumes are counted from the foods; never type those tags.
- Shops are generic labels (butcher, baker, fish shop, AH, Iranian shop). This repository is public: no shop names, addresses or health details.
- `data/training.md` and `data/guide.md` are the app's own short copies. Update them when the plan changes.

## On the phones

Each phone asks once whose it is. Picks, ticks and the gym log are stored on the phone (`localStorage`, key `fc5`) and weeks older than six weeks are dropped.

Tests need Python; two of them also need `node` (the week logic) and `playwright` (the phone-width check), and skip themselves where those are missing.

Fonts: Philosopher, Figtree, Vazirmatn and Lalezar, all under the SIL Open Font License, embedded from `templates/fonts/`.

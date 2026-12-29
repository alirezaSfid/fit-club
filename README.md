# fit-club — "Our table"

The phone app for two people who share their meals, served by GitHub Pages from `index.html`.
`index.html` is **generated**: do not edit it by hand.

## What it does

- **Today.** The five moments of the day. The next one is the blue tile, with your own grams. One tap says "had it"; another opens the dish (portions for two, a tip for the cook, the full method) or swaps it.
- **The week is proposed, never imposed.** The app fills the week from the dish library and keeps the balance (red meat, fish, legumes, one social dinner). Change any dish; picking one that is planned on another day swaps the two days, so the shopping stays the same.
- **Shop.** The next two trips, shop by shop, computed from the dishes that are on the menu. Plus the cupboard and the monthly Iranian shop.
- **Move.** Every day one move: a circuit day or a walk day. One tap says which it was, and a strip shows the week.
- **Guide.** The six rules and the life rules (social dinner, parties, travel, office day).

No calories on screen: the arithmetic lives in the data and the tests.

## How it is built

```
data/foods.py      kcal, protein, fibre per 100 g (source: L = label, N = NEVO, E = estimate)
data/dishes.py     the dish library: moments, dishes, week counters, shopping trips   ← the menu lives here
data/recipes.py    the full method per dish
data/products.py   packs, aisles, shops, cupboard, Iranian shop
data/guide.md      the Guide tab            data/training.md   the Move tab
data/sync.py       the address of the shared database (empty = each phone on its own)
fitclub/calc.py    totals per dish and the day band of a free-choice menu
fitclub/render.py  data → index.html (data, fonts, CSS and JS inline; nothing loads from outside)
templates/         index.html.j2 · app.css · engine.js (the week logic, no screen code) · app.js (the screens)
                   sync.js (keeps both phones the same)
tests/             the library, the week logic (under node), the page at phone widths, two phones sharing one week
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

- `"final"` (now): the real library. Every dish of a moment has the same size, so **any** one-dish-per-moment combination lands inside each person's day band and above the protein floor. The tests require it, and `build.py` refuses to build if it does not. `python build.py` prints the range per moment.
- `"sample"`: a stand-in library for design work. The band checks are skipped and the app shows a "sample menu" line.

How the proposed week follows the menu:

- A counter with `plan_dinners` (legumes: 2) gets at most that many dinners in a proposed week, so the favourites keep their evenings. The rest of the week's minimum comes from the other moments, on days spread over the week.
- A counter with `plan_max` (fish: 2) gets at most that many dishes in a proposed week.
- One extra stop a week: `STOP_ROTA` in `data/products.py` says which one-trip shop the proposal plans for, week by week (butcher, butcher, fish shop). That week uses the shop for at least one dinner and nothing from the others. Picking by hand is free, and the list then shows both shops.
- `suits="weekend"` on a dinner (fresh fish) puts it on Saturday or Sunday. The picker still offers it on any day.
- A dish with `days` is proposed on its day, whichever moment it belongs to.
- The name under the icon is `APP_NAME` in `fitclub/render.py`; the build writes it into the page and `manifest.webmanifest`. The icon is drawn by `python tools/make_icon.py` (`icon.svg` and three PNGs). A phone keeps the name and icon it got when the app was added to the home screen, so a change shows only after removing it there and adding it again.
- `KEEPS` in `data/products.py` says how many days an opened pack keeps. What is left of Saturday's pack counts toward Tuesday's list when the dish that uses it is eaten within that time, so an open tub is not bought twice. A food that is not listed never carries over.
- `START` in `data/dishes.py` is the day the menu starts. Before it the app shows nothing to follow or tick: only a look at the first week and the first shopping list. A day before it has no dishes and counts for nothing. Set it to `None` when the menu simply runs.
- `PLANNED` in `data/dishes.py` holds a week that was planned by hand. For that week the app proposes exactly that, and swapping stays free. A day before `START` is `None`. Remove a week when it is over.
- A dish with `goes_with` fills its moment on the day its dish is on the menu and follows it when that dish moves. It cannot be picked. The social dinner is dinner and the TV snack in one, so its day has no TV snack of its own.
- `SHOP_TRIP` in `data/products.py` names the shops that are visited on one trip only (butcher and fish shop: Saturday). Everything from them is on that list whatever day it is eaten, and what is eaten after that trip's days says "freeze" on the list.

Rules for whoever edits the data:

- A dish keeps its `id` for ever: the phones remember picks by id.
- Meat and fish raw, grains dry, tins drained, eggs as whole eggs (n × 55 g). Tins are used whole by the two together.
- Red meat, fish and legumes are counted from the foods; never type those tags.
- No legume dish at lunch.
- Shops are generic labels (butcher, fish shop, AH, Iranian shop). This repository is public: no shop names, addresses or health details.
- `data/training.md` and `data/guide.md` are the app's own short copies. Update them when the plan changes.

## Change the workout

`data/training.md` is the Move tab. At the top, between two `---` lines:

- `week: 2-3`: how many workouts make a week (the second number is the bonus).
- `ribbon:` a line shown at the top while the routine is not final. Remove it when it is.
- `footnote:` one quiet line under the cards.

Under `## Workout`, the text before the first block is the line under the title. Each `### Name — one line about it` followed by a table (step | how much | note) is one kind of day. The first is the workout that `week` counts; the others are the lighter days, such as a walk. Text after a table is shown under it. Every day the phone ticks one of them, and the week strip shows which.

`## Every day` (optional) is a card, and any other `##` section becomes a closed fold at the bottom. No gym name in this file.

## On the phones

Each phone asks once whose it is. Picks, ticks and the moves are stored on the phone (`localStorage`, key `fc5`) and weeks older than six weeks are dropped.

### Both phones, one menu

With `SYNC_URL` set in `data/sync.py`, the Guide tab gets a "Both phones" block. One phone starts sharing and shows a household code (five words and a number); the other phone types it in once. From then on the dishes picked, the shopping ticks, the "had it" ticks and the moves are the same on both.

- The store is a Firebase Realtime Database, reached with plain REST and its event stream. No SDK, nothing else loads from outside.
- Local first: a change shows at once and waits in a queue (`fc5q`) until there is a connection, so the list works in a shop with no signal.
- The database address is not a secret and may be committed. The household code is the key: it stays on the phones and **never** goes into this repository, an issue or a commit message.
- Stored there: dish ids, ticks and the kind of day moved, under the two numbers 0 and 1. No names, weights or anything else.
- The database rules are in the header of `data/sync.py`. They give one household document to whoever knows its code. They do not stop a stranger who knows the address from writing junk under a made-up code, so keep the database on the free plan with no payment method.

Tests need Python; some also need `node` (the week logic) and `playwright` (the phone-width check and the two-phone check, which runs against a stand-in database in `tests/fake_db.js`), and skip themselves where those are missing.

Fonts: Philosopher, Figtree, Vazirmatn and Lalezar, all under the SIL Open Font License, embedded from `templates/fonts/`.

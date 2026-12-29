/* app.js — the screens. All week logic is in engine.js; this file only draws and remembers.
   What a phone remembers (localStorage "fc5"):
     who    0 = Alireza, 1 = Ana (whose phone this is)
     view   portions shown on a dish: "both", 0 or 1
     weeks  { "<Saturday date>": { plan: [7 × {moment: dishId}], done: {who: {"day:moment": "y" | "x"}}, shop: {tripId: {food: true}} } }
     gym    { who: { next: "<workout name>", log: ["YYYY-MM-DD", …] } }   the workouts done (the Move tab)
     home   the household code, once the two phones share (see sync.js). weeks and gym are the shared part. */
'use strict';
const E = makeEngine(DATA);
const $ = (s, el) => (el || document).querySelector(s);
const MAIN = $('#main'), SHEET = $('#sheet'), VEIL = $('#veil');
const MOM = {}; DATA.moments.forEach(m => { MOM[m.id] = m; });
const esc = s => String(s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const CHECK = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="m5 12.5 4.5 4.5L19 7.5"/></svg>';

/* ---------- memory ---------- */
const KEY = 'fc5';
let S = {};
try { S = JSON.parse(localStorage.getItem(KEY)) || {}; } catch (e) { S = {}; }
if (S.who !== 0 && S.who !== 1) S.who = null;
if (S.view !== 0 && S.view !== 1) S.view = 'both';
S.weeks = S.weeks || {};
S.gym = S.gym || {};
function gym() {
  const g = S.gym[me()] || (S.gym[me()] = {});
  if (!DATA.gym.days.some(d => d.id === g.next)) g.next = DATA.gym.days[0].id;
  g.log = g.log || []; return g;
}
function save() {
  const keep = E.addDays(todayStr(), -42);
  Object.keys(S.weeks).forEach(k => { if (k < keep) delete S.weeks[k]; });
  try { localStorage.setItem(KEY, JSON.stringify(S)); } catch (e) { /* private mode: the app still works, it just forgets */ }
}
let checked = {};
function week(wk) {
  const w = S.weeks[wk] || (S.weeks[wk] = {});
  if (!checked[wk]) { w.plan = E.repair(w.plan, wk); checked[wk] = true; }
  w.done = w.done || {}; w.shop = w.shop || {};
  return w;
}

/* ---------- time ---------- */
function now() { return new Date(); }
function todayStr() { return E.ymd(now()); }
const DAY3 = DATA.days.map(d => d.slice(0, 3));
const MONTHS = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'];
function longDate(s) { const d = E.parse(s); return DATA.days[E.dayIndex(s)] + ' ' + d.getDate() + ' ' + MONTHS[d.getMonth()]; }
function shortDate(s) { const d = E.parse(s); return d.getDate() + ' ' + MONTHS[d.getMonth()].slice(0, 3); }
function timeOf(m, day) { return day < 2 ? MOM[m].weekend : MOM[m].time; }
function minutes(t) { const p = t.split(':'); return +p[0] * 60 + +p[1]; }

/* ---------- where we are ---------- */
let tab = 'today';
let sel = todayStr();                 // the day shown on Today
let shopSel = 0;                      // which of the upcoming trips is open
let gymPeek = null;                   // a session being looked at without making it "next"
const POS = {};
let sheet = null;                     // {kind: "dish" | "pick" | "who", date, m}

function me() { return S.who === null ? 0 : S.who; }
function doneOf(date, m, who) { const w = week(E.weekOf(date)); return ((w.done[who === undefined ? me() : who] || {})[E.dayIndex(date) + ':' + m]) || ''; }
function setDone(date, m, v) {
  const wk = E.weekOf(date), w = week(wk), k = E.dayIndex(date) + ':' + m, mine = w.done[me()] || (w.done[me()] = {});
  if (v && mine[k] !== v) mine[k] = v; else delete mine[k];
  save(); share(['weeks', wk, 'done', me()], k, mine[k] || null);
}
function setPlan(wk, next) {          // remember a changed week, and tell the other phone which moments changed
  const w = week(wk), prev = w.plan;
  w.plan = next; save();
  for (let d = 0; d < 7; d++) for (const m of E.MOMS) if ((prev[d] || {})[m] !== (next[d] || {})[m]) share(['weeks', wk, 'plan', d], m, next[d][m] || null);
}
function dishOn(date, m) { return E.dishAt(week(E.weekOf(date)).plan, E.dayIndex(date), m); }
function nextMoment() {               // the first moment of today that is neither ticked nor long past
  const t = todayStr(), day = E.dayIndex(t), mins = now().getHours() * 60 + now().getMinutes();
  for (const m of E.MOMS) if (!doneOf(t, m) && minutes(timeOf(m, day)) + 150 >= mins) return m;
  return null;
}

/* ---------- small pieces ---------- */
function plate(dish, cls) { return '<span class="plate ' + (cls || '') + '" aria-hidden="true"><i>' + (dish ? dish.icon : '') + '</i></span>'; }
function foodName(f) { return f.replace(/ \((dry|tin, drained|diepvries)\)/, (_, x) => x === 'diepvries' ? ' (diepvries)' : ''); }
function stateNote(f) { const m = /\((dry|tin, drained)\)/.exec(f); return m ? (m[1] === 'dry' ? 'dry' : 'drained') : ''; }
function mine(dish, who, max) {       // "30 g dadels · 12 g walnoten"
  const parts = dish.rows.filter(r => r[1 + who] > 0).map(r => E.amount(r[0], r[1 + who]) + ' ' + foodName(r[0]).toLowerCase());
  if (parts.length <= max) return parts.join(' · ');
  return parts.slice(0, max - 1).join(' · ') + ' · and ' + (parts.length - max + 1) + ' more';
}
function chips(dish) {
  const out = [];
  if (dish.cook === 'sunday') out.push('Sunday cook-up');
  if (dish.leftover) out.push('Second portion');
  if (dish.suits === 'weekend') out.push('Weekend');
  DATA.counters.forEach(c => { if (c.show && c.tag !== 'social' && E.has(dish, c.tag)) out.push(c.label); });
  return out.map(x => '<span class="chip">' + esc(x) + '</span>').join('');
}
function greeting() { const h = now().getHours(); return h < 5 ? 'Good night' : h < 12 ? 'Good morning' : h < 18 ? 'Good afternoon' : 'Good evening'; }

/* ---------- Today ---------- */
function headsUp(date) {
  const out = [], day = E.dayIndex(date), wk = E.weekOf(date), plan = week(wk).plan;
  DATA.trips.forEach((t, i) => { if (t.day === day) out.push({ text: t.label + ' today. The list is ready.', act: 'goshop', i: i }); });
  if (day === 1) {
    const pots = [];
    for (let d = 1; d < 7; d++) for (const m of E.MOMS) { const x = E.dishAt(plan, d, m); if (x && x.cook === 'sunday') pots.push(x.name + (d === 1 ? '' : ' (for ' + DATA.days[d] + ')')); }
    if (pots.length) out.push({ text: 'Sunday cook-up: ' + pots.join(', ') + '.' });
    out.push({ text: 'Sunday check-in: send your 7-day average weight from Apple Health.' });
  }
  const tomorrow = E.addDays(date, 1), ahead = [];
  for (const m of E.MOMS) { const x = dishOn(tomorrow, m); if (x && x.ahead) ahead.push(x.ahead); }
  if (ahead.length) out.push({ text: 'Tonight: ' + ahead.join('; ') + '.' });
  return out;
}

function viewToday() {
  const t = todayStr(), isToday = sel === t, wk = E.weekOf(sel), w = week(wk), day = E.dayIndex(sel);
  const nxt = isToday ? nextMoment() : null;
  let h = '<header class="top"><div><p class="eyebrow">' + esc(isToday ? longDate(sel) : (sel < t ? 'Earlier' : 'Coming up')) + '</p>' +
    '<h1>' + esc(isToday ? greeting() + ', ' + DATA.people[me()] : longDate(sel)) + '</h1></div>' +
    '<button class="me p' + me() + '" data-act="who" aria-label="This is ' + esc(DATA.people[me()]) + '\'s phone. Change">' + esc(DATA.people[me()][0]) + '</button></header>';

  h += '<div class="week" role="group" aria-label="Days of the week">';
  if (wk !== E.weekOf(t)) h += '<button class="wk" data-act="day" data-d="' + t + '" aria-label="Back to today">‹</button>';
  for (let i = 0; i < 7; i++) {
    const d = E.addDays(wk, i);
    h += '<button class="day' + (d === sel ? ' sel' : '') + (d === t ? ' now' : '') + (d < t ? ' past' : '') + '" data-act="day" data-d="' + d + '"' +
      (d === sel ? ' aria-current="date"' : '') + '><span>' + DAY3[i] + '</span><b>' + E.parse(d).getDate() + '</b></button>';
  }
  if (wk === E.weekOf(t)) h += '<button class="wk" data-act="day" data-d="' + E.addDays(wk, 7) + '" aria-label="Next week">›</button>';
  h += '</div>';

  if (DATA.sample) h += '<p class="ribbon">Sample menu. The dishes and grams are stand-ins until your new menu is in.</p>';
  if (isToday) headsUp(sel).forEach(n => {
    h += n.act ? '<button class="note" data-act="' + n.act + '" data-i="' + n.i + '">' + esc(n.text) + '<span aria-hidden="true">›</span></button>' : '<p class="note">' + esc(n.text) + '</p>';
  });

  h += '<ol class="moments">';
  for (const m of E.MOMS) {
    const dish = E.dishAt(w.plan, day, m), st = doneOf(sel, m), label = MOM[m].label + ' · ' + timeOf(m, day);
    if (m === nxt && dish) {
      h += '<li class="next"><button class="next-main" data-act="open" data-m="' + m + '"><span class="next-txt"><span class="eyebrow">Next · ' + esc(label) + '</span>' +
        '<strong>' + esc(dish.name) + '</strong>' + (dish.fa ? '<span class="fa" lang="fa" dir="rtl">' + esc(dish.fa) + '</span>' : '') + '</span>' + plate(dish, 'big') + '</button>' +
        '<p class="mine">' + esc(dish.budget ? dish.about : mine(dish, me(), 6)) + '</p>' +
        '<div class="next-acts"><button class="btn gold" data-act="tick" data-m="' + m + '">' + CHECK + 'Had it</button>' +
        '<button class="btn glass" data-act="open" data-m="' + m + '">' + (dish.budget ? 'How it works' : 'For two') + '</button>' +
        '<button class="btn glass" data-act="change" data-m="' + m + '">Change</button></div></li>';
      continue;
    }
    h += '<li class="mo' + (st === 'y' ? ' had' : st === 'x' ? ' other' : '') + '"><button class="mo-main" data-act="' + (dish ? 'open' : 'change') + '" data-m="' + m + '">' + plate(dish) +
      '<span class="mo-txt"><span class="eyebrow">' + esc(label) + '</span><strong>' + esc(st === 'x' ? 'Something else' : dish ? dish.name : 'Choose a dish') + '</strong></span></button>';
    if (sel <= t) h += '<button class="tick" data-act="tick" data-m="' + m + '" aria-pressed="' + (st === 'y') + '" aria-label="' + esc(MOM[m].label) + ': had it">' + CHECK + '</button>';
    else h += '<button class="swap" data-act="change" data-m="' + m + '" aria-label="Change ' + esc(MOM[m].label) + '">Change</button>';
    h += '</li>';
  }
  h += '</ol>';
  if (isToday && !nxt) h += '<p class="quiet">That was today. Sleep well.</p>';

  h += '<section class="tally"><h2>This week\'s balance</h2><ul>';
  E.counters(w.plan).forEach(c => {
    const goal = c.max || c.min || 1, dots = [];
    for (let i = 0; i < Math.max(goal, c.max ? c.n : 0); i++) dots.push('<i class="' + (i < c.n ? 'on' : '') + '"></i>');
    const days = c.places.map(p => DAY3[p[0]]).join(' · ');
    h += '<li><span class="t-name">' + esc(c.label) + '</span><span class="dots' + (c.ok ? ' ok' : '') + '" aria-label="' + c.n + ' of ' + goal + '">' + dots.join('') + '</span>' +
      '<span class="t-days">' + esc(days || (c.min ? 'not yet this week' : 'none yet')) + '</span></li>';
  });
  h += '</ul></section>';
  return h;
}

/* ---------- Shop ---------- */
function upcomingTrips() {            // the next two trips from today, in the order they happen
  const t = todayStr(), wk = E.weekOf(t), out = [];
  [wk, E.addDays(wk, 7)].forEach(k => DATA.trips.forEach(tr => { const date = E.addDays(k, tr.day); if (date >= t) out.push({ wk: k, trip: tr, date: date }); }));
  return out.slice(0, 2);
}
function viewShop() {
  const trips = upcomingTrips(), pantry = shopSel >= trips.length;
  let h = '<header class="top"><div><p class="eyebrow">' + (pantry ? 'Only when it runs out' : esc(longDate(trips[shopSel].date))) + '</p><h1>' + (pantry ? 'Pantry' : 'Shopping') + '</h1></div></header>';
  h += '<div class="seg" role="group" aria-label="Which shop">' + trips.map((x, i) => '<button data-act="trip" data-i="' + i + '" class="' + (i === shopSel ? 'on' : '') + '">' +
    DAY3[x.trip.day] + ' ' + shortDate(x.date) + '</button>').join('') + '<button data-act="trip" data-i="' + trips.length + '" class="' + (pantry ? 'on' : '') + '">Pantry</button></div>';
  if (pantry) {
    h += '<section class="aisle"><h2>Cupboard <span>buy when it runs out</span></h2><ul>' + DATA.pantry.map(p => '<li class="it plain"><span class="it-txt"><b>' + esc(foodName(p.name)) + '</b><small>' + esc(p.pack) + '</small></span></li>').join('') +
      '<li class="it plain"><span class="it-txt"><b>Spices</b><small>' + esc(DATA.spices) + '</small></span></li></ul></section>';
    h += '<section class="aisle"><h2>Iranian shop <span>once a month</span></h2><ul>' + DATA.persian.map(p => '<li class="it plain"><span class="it-txt"><b>' + esc(p.name) + '</b><small>' + esc(p.use) + ' · ' + esc(p.buy) + '</small></span></li>').join('') + '</ul></section>';
    return h;
  }
  const x = trips[shopSel], w = week(x.wk), ticks = w.shop[x.trip.id] || {};
  const groups = E.shopping(w.plan, x.trip.id), meals = E.tripMeals(w.plan, x.trip.id, ['lunch', 'dinner']);
  const all = groups.reduce((n, g) => n + g.items.length, 0), got = groups.reduce((n, g) => n + g.items.filter(i => ticks[i.food]).length, 0);
  if (DATA.sample) h += '<p class="ribbon">Sample menu. The shops are the ones proposed in your food guide.</p>';
  h += '<p class="lede">For ' + esc(x.trip.covers) + '. ' + (got ? got + ' of ' + all + ' in the basket.' : all + ' things.') + '</p>';
  h += '<details class="meals"' + (got ? '' : ' open') + '><summary>Cooking from this shop <span>' + meals.length + ' meals</span></summary><ul>' +
    meals.map(k => '<li><button data-act="open" data-d="' + E.addDays(x.wk, k.day) + '" data-m="' + k.m + '"><span class="eyebrow">' + DAY3[k.day] + ' · ' + MOM[k.m].label + '</span><b>' + esc(k.dish.name) + '</b></button></li>').join('') + '</ul></details>';
  let lastShop = '';
  groups.forEach(g => {
    h += '<section class="aisle"><h2>' + (g.shop !== lastShop ? esc(g.shop) : '') + (g.shop === 'Albert Heijn' ? ' <span>' + esc(g.aisle) + '</span>' : '') + '</h2><ul>';
    lastShop = g.shop;
    g.items.forEach(it => {
      h += '<li><button class="it' + (ticks[it.food] ? ' got' : '') + '" data-act="buy" data-f="' + esc(it.food) + '" aria-pressed="' + !!ticks[it.food] + '"><span class="box">' + CHECK + '</span>' +
        '<span class="it-txt"><b>' + esc(foodName(it.food)) + '</b><em>' + esc(it.buy) + '</em><small>' + esc(it.hint || it.dishes.join(', ')) + '</small></span></button></li>';
    });
    h += '</ul></section>';
  });
  h += '<p class="quiet">The list follows the dishes you picked. Change a dish and it changes with it.</p>';
  return h;
}

/* ---------- Move ---------- */
function viewMove() {
  const G = DATA.gym, my = gym(), t = todayStr(), wk = E.weekOf(t), doneToday = my.log.indexOf(t) >= 0, many = G.days.length > 1;
  const shown = many && gymPeek || my.next, ses = G.days.find(d => d.id === shown) || G.days[0];
  const n = my.log.filter(d => d >= wk).length, lo = G.week[0], hi = G.week[1];
  let h = '<header class="top"><div><p class="eyebrow">' + (lo === hi ? hi : lo + ' or ' + hi) + ' times a week</p><h1>' + (doneToday && shown === my.next ? 'Done for today' : esc(ses.id)) + '</h1></div></header>';
  if (G.sample) h += '<p class="ribbon">Stand-in: what you do now. Your new routine is on its way.</p>';
  if (many) h += '<div class="seg" role="group" aria-label="Workout">' + G.days.map(d => '<button data-act="peek" data-id="' + esc(d.id) + '" class="' + (d.id === shown ? 'on' : '') + '">' + esc(d.id) + (d.id === my.next ? ' · next' : '') + '</button>').join('') + '</div>';
  h += '<section class="session">' + (ses.title ? '<p class="lede">' + esc(ses.title) + '</p>' : '') + '<ol>' + ses.rows.map(r =>
    '<li><span class="ex">' + esc(r[0]) + '</span><span class="sets">' + esc(r[1] === '—' ? '' : r[1]) + '</span>' + (r[2] && r[2] !== '—' ? '<small>' + esc(r[2]) + '</small>' : '') + '</li>').join('') + '</ol>' +
    (ses.after ? '<div class="finisher">' + ses.after + '</div>' : '') + '</section>';
  if (shown === my.next) h += doneToday ? '<button class="btn line wide" data-act="gymundo">Trained today · undo</button>'
    : '<button class="btn solid wide" data-act="gymdone">' + CHECK + (many ? 'Done. Next time is ' + esc(nextGym(ses.id)) : 'Trained today') + '</button>';
  let dots = ''; for (let i = 0; i < Math.max(hi, n); i++) dots += '<i class="' + (i < n ? 'on' : '') + '"></i>';
  const word = ['No', 'One', 'Two', 'Three', 'Four', 'Five', 'Six', 'Seven'];
  h += '<p class="sofar"><span class="dots' + (n >= lo ? ' ok' : '') + '">' + dots + '</span>This week: ' + n + (n === 1 ? ' workout' : ' workouts') + '.' +
    (lo < hi ? ' ' + word[lo] + ' is good, ' + word[hi].toLowerCase() + ' is great.' : '') + '</p>';
  h += '<section class="prose card"><h2>Every day</h2>' + G.daily + '</section>';
  const folds = (G.intro ? [{ title: 'How a workout runs', html: G.intro }] : []).concat(G.more);
  if (folds.length) h += '<section class="folds">' + folds.map(s => '<details><summary>' + esc(s.title) + '</summary><div class="prose">' + s.html + '</div></details>').join('') + '</section>';
  return h;
}
function nextGym(id) { const ids = DATA.gym.days.map(d => d.id); return ids[(ids.indexOf(id) + 1) % ids.length]; }

/* ---------- Guide ---------- */
function viewGuide() {
  let h = '<header class="top"><div><p class="eyebrow">Short on purpose</p><h1>How we do it</h1></div></header>';
  h += '<section class="prose card six"><h2>' + esc(DATA.guide[0].title) + '</h2>' + DATA.guide[0].html + '</section>';
  h += '<section class="folds">' + DATA.guide.slice(1).map(s => '<details><summary>' + esc(s.title) + '</summary><div class="prose">' + s.html + '</div></details>').join('') + '</section>';
  h += '<section class="set"><h2>This phone</h2><div class="seg">' + DATA.people.map((p, i) => '<button data-act="iam" data-i="' + i + '" class="' + (me() === i ? 'on' : '') + '">' + esc(p) + '</button>').join('') + '</div>' +
    '<p class="quiet">Ticks are yours. Menu v' + esc(DATA.version) + ', built ' + esc(DATA.built) + '.</p></section>';
  if (DATA.sync.url) {
    h += '<section class="set"><h2>Both phones</h2>';
    if (!S.home) h += '<p class="lede">Share the menu, the shopping ticks and the week between your two phones.</p>' +
      '<button class="btn solid wide" data-act="share-new">Start on this phone</button><button class="btn line wide" data-act="share-ask">I have the code from the other phone</button>';
    else h += '<p class="lede" id="syncline">' + esc(syncLine()) + '</p><p class="code">' + esc(S.home) + '</p>' +
      '<button class="btn line wide" data-act="share-copy">Copy the code for the other phone</button><button class="link" data-act="share-stop">Stop sharing on this phone</button>';
    h += '</section>';
  }
  return h;
}

/* ---------- sheets ---------- */
function qty(row) {
  if (S.view === 'both') return '<b>' + esc(E.amount(row[0], row[1] + row[2])) + '</b><small><i class="p0">' + esc(E.amount(row[0], row[1]).replace(/ (g|eggs?)$/, '')) + '</i> + <i class="p1">' + esc(E.amount(row[0], row[2]).replace(/ (g|eggs?)$/, '')) + '</i></small>';
  return '<b class="p' + S.view + '">' + esc(E.amount(row[0], row[1 + S.view])) + '</b>';
}
function sheetDish() {
  const dish = dishOn(sheet.date, sheet.m), st = doneOf(sheet.date, sheet.m), t = todayStr();
  let h = '<header class="bar"><button class="x" data-act="close" aria-label="Close">Close</button><span>' + esc(MOM[sheet.m].label + ' · ' + (sheet.date === t ? 'today' : DATA.days[E.dayIndex(sheet.date)])) + '</span></header><div class="body">';
  h += '<div class="hero">' + plate(dish, 'huge') + '<h2>' + esc(dish.name) + '</h2>' + (dish.fa ? '<p class="fa" lang="fa" dir="rtl">' + esc(dish.fa) + '</p>' : '') +
    '<p class="about">' + esc(dish.about) + '</p><p class="chips">' + chips(dish) + '</p></div>';
  if (dish.budget) {
    h += '<ul class="steps">' + dish.guide.map(g => '<li>' + esc(g) + '</li>').join('') + '</ul>' +
      '<p class="budget">A budget, not a recipe: ' + DATA.people.map((p, i) => '<b class="p' + i + '">' + esc(p) + ' up to ' + dish.budget[i] + ' kcal</b>').join(' · ') + '</p>';
  } else {
    h += '<div class="seg" role="group" aria-label="Portions for"><button data-act="view" data-v="both" class="' + (S.view === 'both' ? 'on' : '') + '">For two</button>' +
      DATA.people.map((p, i) => '<button data-act="view" data-v="' + i + '" class="' + (S.view === i ? 'on' : '') + '">' + esc(p) + '</button>').join('') + '</div>';
    if (S.view === 'both') h += '<p class="key"><i class="p0">' + esc(DATA.people[0]) + '</i> + <i class="p1">' + esc(DATA.people[1]) + '</i></p>';
    h += '<ul class="rows">' + dish.rows.map(r => '<li><span class="food">' + esc(foodName(r[0])) + (stateNote(r[0]) ? ' <small>' + stateNote(r[0]) + '</small>' : '') + '</span><span class="q">' + qty(r) + '</span></li>').join('') + '</ul>';
    if (dish.rows.some(r => stateNote(r[0]) || /^(Vlees|Vis)/.test((DATA.foods[r[0]] || {}).aisle || ''))) h += '<p class="weigh">Meat and fish raw, grains dry, tins drained.</p>';
    if (dish.tip) h += '<p class="tip"><b>For the cook</b>' + esc(dish.tip) + '</p>';
    if (dish.steps.length) h += '<details class="method"><summary>Full method</summary><ol>' + dish.steps.map(s => '<li>' + esc(s) + '</li>').join('') + '</ol></details>';
  }
  h += '</div><footer class="acts">';
  if (sheet.date <= t) h += '<button class="btn ' + (st === 'y' ? 'line' : 'solid') + '" data-act="tick" data-m="' + sheet.m + '">' + CHECK + (st === 'y' ? 'Had it · undo' : 'Had it') + '</button>';
  h += '<button class="btn line" data-act="change" data-m="' + sheet.m + '">Change dish</button>';
  if (sheet.date <= t) h += '<button class="link" data-act="else" data-m="' + sheet.m + '">' + (st === 'x' ? 'It was this after all' : 'I had something else') + '</button>';
  return h + '</footer>';
}
function sheetPick() {
  const wk = E.weekOf(sheet.date), w = week(wk), day = E.dayIndex(sheet.date), cur = (w.plan[day] || {})[sheet.m], t = todayStr();
  let h = '<header class="bar"><button class="x" data-act="close" aria-label="Close">Close</button><span>' + esc(MOM[sheet.m].label + ' · ' + (sheet.date === t ? 'today' : DATA.days[day])) + '</span></header><div class="body">' +
    '<h2 class="ask">What do you feel like?</h2><ul class="opts">';
  const rows = E.IN[sheet.m].map(d => {
    const why = d.id === cur ? null : E.blocked(w.plan, day, sheet.m, d);
    const other = d.id === cur ? -1 : E.plannedOn(w.plan, sheet.m, d.id, day);
    const canSwap = other >= 0 && E.addDays(wk, other) >= t && !doneOf(E.addDays(wk, other), sheet.m) && !!E.swap(w.plan, day, other, sheet.m);
    return { d: d, why: other >= 0 && canSwap ? null : why, other: other, canSwap: canSwap };
  });
  rows.sort((a, b) => (a.why ? 1 : 0) - (b.why ? 1 : 0));
  rows.forEach(r => {
    const d = r.d, note = r.why ? r.why : r.canSwap ? 'Planned for ' + DATA.days[r.other] + '. Picking it swaps the two days.' : (DATA.counters.some(c => c.maxWeek === 1 && E.has(d, c.tag) && E.countWeek(w.plan, c.tag) && d.id !== cur) ? 'Moves it from ' + DATA.days[E.counters(w.plan).find(c => E.has(d, c.tag)).places[0][0]] + '.' : '');
    h += '<li><button class="opt' + (d.id === cur ? ' cur' : '') + '" data-act="pick" data-id="' + d.id + '"' + (r.canSwap ? ' data-swap="' + r.other + '"' : '') + (r.why ? ' disabled' : '') + '>' + plate(d) +
      '<span class="opt-txt"><strong>' + esc(d.name) + '</strong>' + (d.fa ? '<span class="fa" lang="fa" dir="rtl">' + esc(d.fa) + '</span>' : '') + '<span class="about">' + esc(d.about) + '</span>' +
      (note ? '<span class="why">' + esc(note) + '</span>' : '') + '<span class="chips">' + chips(d) + '</span></span>' + (d.id === cur ? '<span class="now">' + CHECK + '</span>' : '') + '</button></li>';
  });
  return h + '</ul></div>';
}
function sheetJoin() {
  return '<header class="bar"><button class="x" data-act="close" aria-label="Close">Close</button><span>Both phones</span></header><div class="body who">' +
    '<h2>The code from the other phone</h2><p class="about" id="joinhelp">Five words and a number. On the other phone it is under Guide, Both phones.</p>' +
    '<input id="joincode" class="field" type="text" autocapitalize="none" autocomplete="off" autocorrect="off" spellcheck="false" placeholder="mint-walnut-river-tulip-amber-381" aria-label="Code">' +
    '<button class="btn solid wide" data-act="share-join">Join</button></div>';
}
function sheetWho() {
  return '<div class="body who"><h2>Whose phone is this?</h2><p class="about">So the ticks are yours and your portions come first. You can change it under Guide.</p>' +
    DATA.people.map((p, i) => '<button class="btn solid wide p' + i + '" data-act="iam" data-i="' + i + '">' + esc(p) + '</button>').join('') + '</div>';
}

/* ---------- drawing ---------- */
function draw(keepScroll) {
  const y = MAIN.scrollTop;
  MAIN.className = tab;
  MAIN.innerHTML = '<div class="page">' + (tab === 'today' ? viewToday() : tab === 'shop' ? viewShop() : tab === 'move' ? viewMove() : viewGuide()) + '</div>';
  MAIN.scrollTop = keepScroll ? y : (POS[tab] || 0);
  document.querySelectorAll('.tabs button').forEach(b => { const on = b.dataset.tab === tab; b.classList.toggle('on', on); if (on) b.setAttribute('aria-current', 'page'); else b.removeAttribute('aria-current'); });
}
function drawSheet() {
  if (!sheet) { SHEET.hidden = true; VEIL.hidden = true; SHEET.innerHTML = ''; return; }
  const y = $('.body', SHEET) ? $('.body', SHEET).scrollTop : 0, same = SHEET.dataset.kind === sheet.kind;
  SHEET.dataset.kind = sheet.kind;
  if (sheet.kind === 'join' && same) return;            // do not wipe a code that is being typed
  SHEET.innerHTML = sheet.kind === 'dish' ? sheetDish() : sheet.kind === 'pick' ? sheetPick() : sheet.kind === 'join' ? sheetJoin() : sheetWho();
  SHEET.hidden = false; VEIL.hidden = false;
  if (same && $('.body', SHEET)) $('.body', SHEET).scrollTop = y;
}
function open(kind, date, m) { sheet = { kind: kind, date: date, m: m }; drawSheet(); }
function close() { sheet = null; drawSheet(); }

/* ---------- taps ---------- */
document.addEventListener('click', ev => {
  const tabBtn = ev.target.closest('.tabs button');
  if (tabBtn) {
    if (tabBtn.dataset.tab === tab) { MAIN.scrollTop = 0; if (tab === 'today') { sel = todayStr(); draw(); } return; }
    POS[tab] = MAIN.scrollTop; tab = tabBtn.dataset.tab; gymPeek = null; draw(); return;
  }
  if (ev.target === VEIL && sheet && sheet.kind !== 'who') { close(); return; }
  const b = ev.target.closest('[data-act]');
  if (!b || b.disabled) return;
  const a = b.dataset.act, date = b.dataset.d || (sheet && sheet.date) || sel, m = b.dataset.m;
  if (a === 'day') { sel = b.dataset.d; draw(); MAIN.scrollTop = 0; }
  else if (a === 'open') { open('dish', date, m); }
  else if (a === 'change') { open('pick', date, m); }
  else if (a === 'close') { close(); }
  else if (a === 'tick') { setDone(date, m, 'y'); draw(true); if (sheet) close(); }
  else if (a === 'else') { setDone(date, m, 'x'); draw(true); close(); }
  else if (a === 'view') { S.view = b.dataset.v === 'both' ? 'both' : +b.dataset.v; save(); drawSheet(); }
  else if (a === 'pick') {
    const wk = E.weekOf(sheet.date), w = week(wk), day = E.dayIndex(sheet.date);
    setPlan(wk, b.dataset.swap !== undefined ? (E.swap(w.plan, day, +b.dataset.swap, sheet.m) || w.plan) : E.place(w.plan, day, sheet.m, b.dataset.id, wk));
    draw(true); open('dish', sheet.date, sheet.m);
  }
  else if (a === 'who') { open('who'); }
  else if (a === 'iam') { S.who = +b.dataset.i; save(); close(); draw(true); }
  else if (a === 'trip') { shopSel = +b.dataset.i; draw(); MAIN.scrollTop = 0; }
  else if (a === 'goshop') { POS[tab] = MAIN.scrollTop; tab = 'shop'; shopSel = Math.max(0, upcomingTrips().findIndex(x => x.date === todayStr())); draw(); }
  else if (a === 'buy') {
    const x = upcomingTrips()[shopSel], w = week(x.wk), ticks = w.shop[x.trip.id] || (w.shop[x.trip.id] = {});
    if (ticks[b.dataset.f]) delete ticks[b.dataset.f]; else ticks[b.dataset.f] = true;
    b.classList.toggle('got', !!ticks[b.dataset.f]); b.setAttribute('aria-pressed', !!ticks[b.dataset.f]); save();
    share(['weeks', x.wk, 'shop', x.trip.id], syncKeys.encodeKey(b.dataset.f), ticks[b.dataset.f] || null);
  }
  else if (a === 'peek') { gymPeek = b.dataset.id === gym().next ? null : b.dataset.id; draw(true); }
  else if (a === 'gymdone' || a === 'gymundo') {
    const my = gym(), ids = DATA.gym.days.map(d => d.id), keep = E.addDays(todayStr(), -42);
    my.log = my.log.filter(d => d !== todayStr() && d >= keep);
    if (a === 'gymdone') { my.log.push(todayStr()); my.next = nextGym(my.next); } else my.next = ids[(ids.indexOf(my.next) + ids.length - 1) % ids.length];
    save(); share(['gym'], me(), my); draw(true);
  }
  else if (a === 'share-new') { S.home = syncKeys.newCode(() => crypto.getRandomValues(new Uint32Array(1))[0] / 4294967296); save(); startSync(); draw(true); }
  else if (a === 'share-ask') { open('join'); }
  else if (a === 'share-join') {
    const code = syncKeys.tidyCode($('#joincode').value);
    if (code.length < 24) { $('#joinhelp').textContent = 'That code is too short. It is five words and a number, like the one on the other phone.'; return; }
    S.home = code; save(); close(); startSync(); draw(true);
  }
  else if (a === 'share-copy') {
    const done = () => { b.textContent = 'Copied. Paste it on the other phone.'; };
    try { navigator.clipboard.writeText(S.home).then(done, () => {}); } catch (e) { /* the code is on screen to type over */ }
  }
  else if (a === 'share-stop') { if (SYNC) SYNC.stop(); SYNC = null; delete S.home; delete S.joined; try { localStorage.removeItem('fc5q'); } catch (e) { /* nothing queued */ } save(); draw(true); }
});
document.addEventListener('keydown', ev => { if (ev.key === 'Escape' && sheet && sheet.kind !== 'who') close(); });
document.addEventListener('touchstart', () => {}, { passive: true });      // lets iOS show the pressed state
document.addEventListener('visibilitychange', () => { if (document.hidden) return; if (SYNC) SYNC.wake(); if (!sheet) { if (sel < todayStr() && tab === 'today') sel = todayStr(); draw(true); } });
window.addEventListener('online', () => { if (SYNC) SYNC.wake(); });

/* ---------- both phones ---------- */
let SYNC = null, SYNCSTATE = { live: false, waiting: 0, denied: false, known: false };
function share(path, key, value) { if (SYNC) SYNC.push(path, key, value); }
function asMap(x) { if (!x) return {}; if (!Array.isArray(x)) return x; const o = {}; x.forEach((v, i) => { if (v !== null && v !== undefined) o[i] = v; }); return o; }
function syncLine() {
  const s = SYNCSTATE, n = s.waiting;
  if (s.denied) return 'The shared menu refuses this code. Check it against the other phone.';
  if (!s.live) return n ? 'No connection. ' + n + (n === 1 ? ' change' : ' changes') + ' will be sent when there is one.' : (s.known ? 'No connection right now. The app works as usual.' : 'Connecting.');
  return n ? 'Sending ' + n + (n === 1 ? ' change.' : ' changes.') : 'Both phones are up to date.';
}
function adopt(d) {                    // the shared document arrived or changed: it replaces the shared part of the memory
  const remote = d.weeks || {}, next = {};
  Object.keys(S.weeks).concat(Object.keys(remote)).forEach(wk => {
    if (next[wk]) return;
    const r = remote[wk] || {}, old = S.weeks[wk] || {}, rp = asMap(r.plan), shop = {}, done = {};
    Object.keys(asMap(r.shop)).forEach(t => { shop[t] = {}; Object.keys(r.shop[t] || {}).forEach(k => { shop[t][syncKeys.decodeKey(k)] = true; }); });
    Object.keys(asMap(r.done)).forEach(p => { done[p] = Object.assign({}, asMap(r.done)[p]); });
    next[wk] = { plan: r.plan ? Array.from({ length: 7 }, (_, i) => Object.assign({}, rp[i] || {})) : old.plan, done: done, shop: shop };
  });
  S.weeks = next; S.gym = {};
  Object.keys(asMap(d.gym)).forEach(p => { const g = asMap(d.gym)[p] || {}; S.gym[p] = { next: g.next, log: Object.keys(asMap(g.log)).map(k => asMap(g.log)[k]) }; });
  checked = {}; save();
  const wk = E.weekOf(todayStr()), rp = asMap((remote[wk] || {}).plan);     // freeze this week, so a later menu update cannot reshuffle it
  if (![0, 1, 2, 3, 4, 5, 6].every(i => E.MOMS.every(m => E.DISH[(rp[i] || {})[m]]))) SYNC.push(['weeks', wk], 'plan', week(wk).plan);
  draw(true); if (sheet) drawSheet();
}
function startSync() {
  if (!DATA.sync.url || !S.home || SYNC) return;
  SYNC = makeSync({ url: DATA.sync.url, home: S.home, store: localStorage, fetch: (u, o) => fetch(u, o), EventSource: window.EventSource, adopt: adopt,
    status: st => { SYNCSTATE = st; const el = document.getElementById('syncline'); if (el) el.textContent = syncLine(); } });
  if (S.joined !== S.home) {           // first time on this phone: hand over what only this phone knows
    Object.keys(S.weeks).forEach(wk => { const mine = (S.weeks[wk].done || {})[me()] || {}; Object.keys(mine).forEach(k => SYNC.push(['weeks', wk, 'done', me()], k, mine[k])); });
    if (S.gym[me()]) SYNC.push(['gym'], me(), S.gym[me()]);
    S.joined = S.home; save();
  }
  SYNC.listen();
}

/* ---------- start ---------- */
const hashWho = DATA.people.findIndex(p => '#' + p.toLowerCase() === location.hash.toLowerCase());
if (S.who === null && hashWho >= 0) S.who = hashWho;
const join = /^#join=(.+)$/.exec(location.hash);
if (join && syncKeys.tidyCode(join[1]).length >= 24) { S.home = syncKeys.tidyCode(join[1]); delete S.joined; history.replaceState(null, '', location.pathname); }
draw();
if (S.who === null) open('who');
save();
startSync();

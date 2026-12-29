/* engine.js — the week logic, with no screen code. It runs in the page and under node (tests/test_engine.py).
   A week is seven days, Saturday (0) to Friday (6). A plan is an array of seven {moment: dishId}. */
(function (root) {
'use strict';

function makeEngine(DATA) {
  const DISH = {};
  DATA.dishes.forEach(d => { DISH[d.id] = d; });
  const MOMS = DATA.moments.map(m => m.id);
  const DAYS = DATA.days;
  const IN = {};
  MOMS.forEach(m => { IN[m] = DATA.dishes.filter(d => d.m === m); });
  const SHOPTRIP = {}; DATA.shops.forEach(sh => { if (sh.trip) SHOPTRIP[sh.id] = sh.trip; });      // shops visited on one trip only
  const STOPS = {};                      // dish id → the one-trip shops its foods come from
  DATA.dishes.forEach(d => { STOPS[d.id] = []; d.rows.forEach(r => { const sh = (DATA.foods[r[0]] || {}).shop; if (SHOPTRIP[sh] && STOPS[d.id].indexOf(sh) < 0) STOPS[d.id].push(sh); }); });

  /* ---------- dates: local time, the week starts on Saturday ---------- */
  function ymd(d) { return d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0'); }
  function parse(s) { const p = s.split('-').map(Number); return new Date(p[0], p[1] - 1, p[2]); }
  function addDays(s, n) { const d = parse(s); d.setDate(d.getDate() + n); return ymd(d); }
  function dayIndex(s) { return (parse(s).getDay() + 1) % 7; }
  function weekOf(s) { return addDays(s, -dayIndex(s)); }

  /* A day before the menu starts has no dishes: nothing to follow, count or shop for. */
  const START = DATA.start || '';
  function off(weekKey, d) { return !!START && addDays(weekKey, d) < START; }

  /* ---------- a small seeded random generator: both phones propose the same week ---------- */
  function hash(str) { let h = 2166136261; for (let i = 0; i < str.length; i++) { h ^= str.charCodeAt(i); h = Math.imul(h, 16777619); } return h >>> 0; }
  function rng(seed) {
    let a = seed >>> 0;
    return function () { a = (a + 0x6D2B79F5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
  }
  function shuffled(arr, r) { const a = arr.slice(); for (let i = a.length - 1; i > 0; i--) { const j = Math.floor(r() * (i + 1)); const t = a[i]; a[i] = a[j]; a[j] = t; } return a; }

  /* ---------- counting ---------- */
  function has(d, tag) { return !!d && d.tags.indexOf(tag) >= 0; }
  function dishAt(plan, day, m) { return DISH[(plan[day] || {})[m]]; }
  function countWeek(plan, tag) { let n = 0; for (let d = 0; d < 7; d++) for (const m of MOMS) if (has(dishAt(plan, d, m), tag)) n++; return n; }
  function countDay(plan, day, tag) { let n = 0; for (const m of MOMS) if (has(dishAt(plan, day, m), tag)) n++; return n; }
  function gramsWeek(plan, tag, who) { let g = 0; for (let d = 0; d < 7; d++) for (const m of MOMS) { const x = dishAt(plan, d, m); if (x && x.grams[tag]) g += x.grams[tag][who]; } return g; }
  function whereIs(plan, tag) { const out = []; for (let d = 0; d < 7; d++) for (const m of MOMS) if (has(dishAt(plan, d, m), tag)) out.push([d, m]); return out; }

  /* A dish that goes with another (the TV snack that is part of the social dinner) fills its moment on that dish's day. */
  const FOLLOW = {}; DATA.dishes.forEach(d => { if (d.goesWith) (FOLLOW[d.goesWith] = FOLLOW[d.goesWith] || []).push(d); });
  function leads(plan, day, f) { const main = DISH[f.goesWith]; return !!main && (plan[day] || {})[main.m] === main.id; }
  function settle(plan, weekKey) {       // onto the day its dish is on, and off the day its dish left
    for (let d = 0; d < 7; d++) for (const m of MOMS) {
      const lead = IN[m].find(f => f.goesWith && leads(plan, d, f)), cur = DISH[plan[d][m]];
      if (lead) plan[d][m] = lead.id;
      else if (cur && cur.goesWith) {
        delete plan[d][m];
        const r = rng(hash(weekKey + '|fill|' + d + m));
        const pick = shuffled(IN[m], r).find(x => !x.budget && !x.leftover && !used(plan, x) && !blocked(plan, d, m, x)) ||
                     shuffled(IN[m], r).find(x => !x.budget && !x.leftover && !blocked(plan, d, m, x));
        if (pick) plan[d][m] = pick.id;
      }
    }
    return plan;
  }

  /* Why a dish cannot go on (day, moment), given the rest of the week. null = it can. */
  function blocked(plan, day, m, dish) {
    if (dish.goesWith) return leads(plan, day, dish) ? null : 'Only with the ' + DISH[dish.goesWith].name.toLowerCase();
    const lead = IN[m].find(f => f.goesWith && leads(plan, day, f));
    if (lead) return lead.name;
    if (dish.days && dish.days.indexOf(day) < 0) return 'Only on ' + dish.days.map(i => DAYS[i]).join(' and ');
    if (dish.cook === 'sunday' && day < 1) return 'Made in the Sunday cook-up, so from Sunday on';
    const rest = plan.map((p, i) => { if (i !== day) return p; const c = Object.assign({}, p); delete c[m]; return c; });
    for (const c of DATA.counters) {
      if (!has(dish, c.tag)) continue;
      if (c.maxDay && countDay(rest, day, c.tag) >= c.maxDay) return c.label + ' is already on the menu that day';
      if (c.maxWeek === 1) continue;                        // a once-a-week dish moves instead (see place)
      if (c.maxWeek && countWeek(rest, c.tag) >= c.maxWeek) return c.label + ' is already on ' + c.maxWeek + ' dinners this week';
      if (c.maxGrams) for (let who = 0; who < 2; who++) {
        if (gramsWeek(rest, c.tag, who) + dish.grams[c.tag][who] > c.maxGrams[who]) return 'Would pass this week\'s ' + c.maxGrams[who] + ' g of ' + c.label.toLowerCase();
      }
    }
    return null;
  }

  /* Put a dish on (day, moment). A once-a-week dish (the social dinner) moves: its old place gets a new proposal. */
  function place(plan, day, m, id, weekKey) {
    const dish = DISH[id];
    const next = plan.map(p => Object.assign({}, p));
    for (const c of DATA.counters) {
      if (c.maxWeek !== 1 || !has(dish, c.tag)) continue;
      for (const [d2, m2] of whereIs(next, c.tag)) {
        if (d2 === day && m2 === m) continue;
        delete next[d2][m2];
        next[day][m] = id;
        const r = rng(hash(weekKey + '|move|' + d2 + m2));
        const pick = shuffled(IN[m2], r).find(x => !x.budget && !used(next, x) && !blocked(next, d2, m2, x)) ||
                     shuffled(IN[m2], r).find(x => !x.budget && !blocked(next, d2, m2, x));
        if (pick) next[d2][m2] = pick.id;
      }
    }
    next[day][m] = id;
    return settle(next, weekKey);
  }
  /* Where else this week the same dish sits in the same moment (so the picker can swap the two days). */
  function plannedOn(plan, m, id, notDay) { for (let d = 0; d < 7; d++) if (d !== notDay && (plan[d] || {})[m] === id) return d; return -1; }
  function swap(plan, dayA, dayB, m, weekKey) {
    const next = plan.map(p => Object.assign({}, p));
    const a = next[dayA][m], b = next[dayB][m];
    if (b) next[dayA][m] = b; else delete next[dayA][m];
    if (a) next[dayB][m] = a; else delete next[dayB][m];
    if (b && blocked(next, dayA, m, DISH[b])) return null;
    if (a && blocked(next, dayB, m, DISH[a])) return null;
    return settle(next, weekKey || '');
  }
  function used(plan, dish) { for (let d = 0; d < 7; d++) for (const m of MOMS) { const x = dishAt(plan, d, m); if (x && (x.id === dish.id || (dish.family && x.family === dish.family && x.m === dish.m))) return true; } return false; }

  /* ---------- the proposed week ---------- */
  /* The one extra stop the proposal plans for in a week (butcher or fish shop, in turn). */
  function stopOf(weekKey) {
    const R = DATA.stops;
    if (!R || !R.rota.length) return null;
    const n = Math.round((parse(weekKey) - parse(R.start)) / 6048e5), k = R.rota.length;
    return R.rota[((n % k) + k) % k];
  }
  function attempt(r, stop) {
    const away = d => stop !== null && STOPS[d.id].some(sh => sh !== stop);       // needs an extra stop that is not this week's
    const plan = Array.from({ length: 7 }, () => ({}));
    const social = IN.dinner.find(d => has(d, 'social'));
    if (social) { plan[DATA.socialDay].dinner = social.id; (FOLLOW[social.id] || []).forEach(f => { plan[DATA.socialDay][f.m] = f.id; }); }
    const free = []; for (let d = 0; d < 7; d++) if (!plan[d].dinner) free.push(d);
    const pool = shuffled(IN.dinner.filter(d => !d.budget && !away(d)), r);

    // 1. choose the dinners: first the ones the week needs (fish, legumes), then whatever sounds good
    const chosen = [];
    const fits = dish => {
      for (const c of DATA.counters) {
        if (!has(dish, c.tag)) continue;
        const n = chosen.filter(x => has(x, c.tag)).length;
        if (c.maxWeek && n >= c.maxWeek) return false;
        if (c.planDinners != null && n >= c.planDinners) return false;
        if (c.planMax != null && n >= c.planMax) return false;
        if (c.maxGrams) for (let who = 0; who < 2; who++) {
          const g = chosen.reduce((s, x) => s + (x.grams[c.tag] ? x.grams[c.tag][who] : 0), 0);
          if (g + dish.grams[c.tag][who] > c.maxGrams[who]) return false;
        }
      }
      if (dish.suits && chosen.filter(x => x.suits === dish.suits).length >= free.filter(d => (d < 2) === (dish.suits === 'weekend')).length) return false;
      return !chosen.some(x => x.id === dish.id || (dish.family && x.family === dish.family));
    };
    if (stop !== null) { const first = pool.find(d => STOPS[d.id].indexOf(stop) >= 0 && fits(d)); if (first) chosen.push(first); }     // the stop is worth making
    const spare = c => DATA.dishes.filter(d => d.m !== 'dinner' && has(d, c.tag) && !d.budget && !d.leftover && !d.days && !away(d));  // what the other moments can bring
    for (const c of DATA.counters) {
      if (!c.minWeek) continue;
      const want = Math.min(c.planDinners != null ? c.planDinners : 99, Math.max(0, c.minWeek - spare(c).length));
      for (const dish of pool) {
        if (chosen.length >= free.length) break;
        if (chosen.filter(x => has(x, c.tag)).length >= want) break;
        if (has(dish, c.tag) && fits(dish)) chosen.push(dish);
      }
    }
    for (const dish of pool) { if (chosen.length >= free.length) break; if (fits(dish)) chosen.push(dish); }

    // 2. give each dinner a day it suits (weekend, its own days, the cook-up), and no two alike back to back
    const suitsDay = (dish, day) => !(dish.days && dish.days.indexOf(day) < 0) && !(dish.cook === 'sunday' && (day < 1 || day > 5)) &&
                                    !(dish.suits === 'weekend' && day > 1) && !(dish.suits === 'workday' && day < 2);
    let best = null, bestCost = 1e9;
    for (let k = 0; k < 24; k++) {
      const order = shuffled(chosen, r);
      for (let i = 0; i < order.length; i++) {              // a dish on a day it does not suit trades places with one that can
        if (suitsDay(order[i], free[i])) continue;
        for (let j = 0; j < order.length; j++) if (suitsDay(order[i], free[j]) && suitsDay(order[j], free[i])) { const x = order[i]; order[i] = order[j]; order[j] = x; break; }
      }
      let cost = 0;
      order.forEach((dish, i) => {
        const day = free[i];
        if (!suitsDay(dish, day)) cost += 100;
        if (i > 0 && free[i - 1] === day - 1) {
          const prev = order[i - 1];
          if (DATA.counters.some(c => has(dish, c.tag) && has(prev, c.tag))) cost += 3;
        }
      });
      if (cost < bestCost) { bestCost = cost; best = order; }
    }
    (best || []).forEach((dish, i) => { plan[free[i]].dinner = dish.id; });

    // 3. a minimum the dinners leave open comes from the other moments, on days spread over the week
    for (const c of DATA.counters) {
      if (!c.minWeek) continue;
      const extras = shuffled(spare(c), r);
      const days = shuffled([0, 1, 2, 3, 4, 5, 6], r);
      for (let k = 0; k < extras.length * 2 && countWeek(plan, c.tag) < c.minWeek; k++) {
        const dish = extras[k % extras.length];
        const day = days.find(d => !plan[d][dish.m] && !IN[dish.m].some(x => x.days && x.days.indexOf(d) >= 0) && !blocked(plan, d, dish.m, dish));
        if (day !== undefined) plan[day][dish.m] = dish.id;
      }
    }

    // 4. the other moments, day by day
    let leftovers = 0;
    const pick = (day, m, prefer) => {
      if (plan[day][m]) return;
      const yesterday = day > 0 ? dishAt(plan, day - 1, m) : null;
      const full = d => DATA.counters.some(c => c.planMax != null && has(d, c.tag) && countWeek(plan, c.tag) >= c.planMax);
      const ok = shuffled(IN[m], r).filter(d => (!d.budget || d.days) && !d.leftover && !away(d) && !full(d)).filter(d => !blocked(plan, day, m, d));
      const today = MOMS.map(x => dishAt(plan, day, x)).filter(Boolean);
      const times = d => { let n = 0; for (let i = 0; i < 7; i++) for (const x of MOMS) { const y = dishAt(plan, i, x); if (y && (y.id === d.id || (d.family && y.family === d.family))) n++; } return n; };
      const short = DATA.counters.filter(c => c.minWeek && countWeek(plan, c.tag) < c.minWeek);        // minimums the week has not reached yet
      const score = d => (prefer(d) ? 0 : 8) - (d.days ? 16 : 0) + (yesterday && yesterday.id === d.id ? 4 : 0) +     // a dish of this day only comes first, at any moment
                         (today.some(x => x.family && x.family === d.family) ? 6 : 0) + times(d) -
                         (short.some(c => has(d, c.tag)) ? (times(d) ? 6 : 12) : 0);
      ok.sort((a, b) => score(a) - score(b));
      if (ok[0]) plan[day][m] = ok[0].id;
    };
    for (let day = 0; day < 7; day++) {
      const weekend = day < 2;
      pick(day, 'breakfast', d => weekend ? d.suits === 'weekend' : d.suits !== 'weekend');
      const last = day > 0 ? dishAt(plan, day - 1, 'dinner') : null;
      const second = last && last.family ? IN.lunch.find(d => d.leftover && d.family === last.family) : null;
      if (second && leftovers < DATA.leftoverLunches && !blocked(plan, day, 'lunch', second)) { plan[day].lunch = second.id; leftovers++; }
      else pick(day, 'lunch', d => !(last && last.family && last.family === d.family));
      pick(day, 'tea', () => true);
      pick(day, 'tv', () => true);
    }
    return plan;
  }

  function shortfall(plan) {            // how far the week is from its minimums
    let s = 0;
    for (const c of DATA.counters) if (c.minWeek) s += Math.max(0, c.minWeek - countWeek(plan, c.tag));
    for (let d = 0; d < 7; d++) for (const m of MOMS) if (!plan[d][m]) s += 10;
    return s;
  }

  function propose(weekKey) {
    const live = d => !off(weekKey, d);
    if (![0, 1, 2, 3, 4, 5, 6].some(live)) return Array.from({ length: 7 }, () => ({}));
    const byHand = (DATA.planned || {})[weekKey];           // a week that was planned by hand is proposed as written
    if (byHand && byHand.length === 7 && byHand.every((p, d) => !live(d) || (p && MOMS.every(m => DISH[p[m]] && DISH[p[m]].m === m)))) return byHand.map((p, d) => live(d) ? Object.assign({}, p) : {});
    return whole(weekKey).map((p, d) => live(d) ? p : {});
  }
  function whole(weekKey) {
    const base = hash(weekKey + '|' + DATA.dishes.length);
    let best = null, bestScore = 1e9;
    for (let i = 0; i < 40 && bestScore > 0; i++) {
      const plan = attempt(rng(base + i * 7919), stopOf(weekKey));
      const s = shortfall(plan);
      if (s < bestScore) { bestScore = s; best = plan; }
    }
    return best;
  }

  /* A stored plan may name a dish that a newer menu dropped, or miss a moment: fill those from a fresh proposal. */
  function repair(plan, weekKey) {
    let fresh = null;
    const out = Array.from({ length: 7 }, (_, d) => Object.assign({}, (plan || [])[d] || {}));
    for (let d = 0; d < 7; d++) {
      if (off(weekKey, d)) { out[d] = {}; continue; }
      for (const m of MOMS) {
        const x = DISH[out[d][m]];
        if (x && x.m === m) continue;
        fresh = fresh || propose(weekKey);
        out[d][m] = fresh[d][m];
      }
    }
    return settle(out, weekKey);
  }

  /* ---------- week counters, as shown on Today ---------- */
  function counters(plan) {
    return DATA.counters.filter(c => c.show).map(c => {
      const n = countWeek(plan, c.tag);
      const places = whereIs(plan, c.tag);
      return { tag: c.tag, label: c.label, n: n, max: c.maxWeek || null, min: c.minWeek || null, places: places,
               ok: (!c.maxWeek || n <= c.maxWeek) && (!c.minWeek || n >= c.minWeek) };
    });
  }

  /* ---------- shopping ---------- */
  function pos(day, m) { return day * 10 + MOMS.indexOf(m); }
  function tripOf(day, m, dish) {
    if (dish.cook === 'sunday' && day >= 1) return DATA.trips[0].id;     // bought on Saturday, cooked on Sunday
    const p = pos(day, m);
    for (const t of DATA.trips) if (p >= pos(t.first[0], t.first[1]) && p <= pos(t.last[0], t.last[1])) return t.id;
    return DATA.trips[0].id;
  }
  function amount(food, g) {            // grams → what you say at the counter
    const u = DATA.foods[food] || {};
    if (u.piece && u.unit) { const n = Math.round(g / u.piece); return n + ' ' + (n === 1 ? u.unit[0] : u.unit[1]); }
    return Math.round(g).toLocaleString('en-US') + ' g';
  }
  function buy(food, g) {               // grams → whole packs
    const u = DATA.foods[food] || {};
    if (u.pack) { const k = Math.ceil(g / u.pack - 1e-9); return k + ' × ' + u.label; }
    if (u.piece && u.unit) return amount(food, g);
    if (u.piece) { const k = Math.max(1, Math.ceil(g / u.piece - 0.05)); return Math.round(g).toLocaleString('en-US') + ' g · about ' + k; }
    return Math.round(g).toLocaleString('en-US') + ' g';
  }
  /* What is left of an open pack from an earlier trip of the week counts for this trip, as long as it keeps
     (DATA.foods[f].keeps = days after opening). Returns the grams of this trip's need that the open pack covers. */
  function carried(plan, tripId, f) {
    const u = DATA.foods[f] || {};
    if (!u.pack || u.keeps == null || SHOPTRIP[u.shop]) return 0;
    const uses = [];
    for (let d = 0; d < 7; d++) for (const m of MOMS) {
      const dish = dishAt(plan, d, m);
      if (!dish || dish.budget) continue;
      for (const row of dish.rows) if (row[0] === f) uses.push({ d: d, g: row[1] + row[2], trip: tripOf(d, m, dish) });
    }
    let left = 0, opened = 0;            // the open pack: grams in it, and the day it was opened
    for (const t of DATA.trips) {
      let fresh = 0, taken = 0;
      const mine = uses.filter(x => x.trip === t.id);
      for (const x of mine) {
        const k = x.d - opened <= u.keeps ? Math.min(left, x.g) : 0;
        left -= k; taken += k; x.rest = x.g - k; fresh += x.rest;
      }
      if (t.id === tripId) return taken;
      const packs = Math.ceil(fresh / u.pack - 1e-9);
      if (!packs) continue;
      let sum = 0;
      for (const x of mine) { sum += x.rest; if (sum > (packs - 1) * u.pack + 1e-9) { opened = x.d; break; } }      // the day the last pack is opened
      left = packs * u.pack - fresh;
    }
    return 0;
  }
  function shopping(plan, tripId) {
    const need = {};
    for (let d = 0; d < 7; d++) for (const m of MOMS) {
      const dish = dishAt(plan, d, m);
      if (!dish || dish.budget) continue;
      const usual = tripOf(d, m, dish);
      for (const row of dish.rows) {
        const f = row[0], u = DATA.foods[f] || {};
        if (u.pantry || (SHOPTRIP[u.shop] || usual) !== tripId) continue;
        const it = need[f] || (need[f] = { food: f, g: 0, dishes: [], keep: [] });
        it.g += row[1] + row[2];
        if (it.dishes.indexOf(dish.name) < 0) it.dishes.push(dish.name);
        if (usual === tripId) it.soon = true;
        else if (it.keep.indexOf(d) < 0) it.keep.push(d);                     // eaten after this trip's days: it waits in the freezer
      }
    }
    const groups = [];
    for (const shop of DATA.shops) for (const aisle of DATA.aisles) {
      const items = Object.keys(need).filter(f => DATA.foods[f].shop === shop.id && DATA.foods[f].aisle === aisle).sort()
        .map(f => { const have = carried(plan, tripId, f); return Object.assign(need[f], { carry: have, buy: buy(f, need[f].g - have), hint: DATA.foods[f].hint || '' }); })
        .filter(it => it.g - it.carry > 1e-9);                                  // the open pack covers it all: nothing to buy
      if (items.length) groups.push({ shop: shop.label, aisle: aisle, items: items });
    }
    return groups;
  }
  function tripMeals(plan, tripId, moments) {     // the cooked meals a trip shops for
    const out = [];
    for (let d = 0; d < 7; d++) for (const m of moments) {
      const dish = dishAt(plan, d, m);
      if (dish && tripOf(d, m, dish) === tripId) out.push({ day: d, m: m, dish: dish });
    }
    return out;
  }

  return { DISH, MOMS, IN, START, off, ymd, parse, addDays, dayIndex, weekOf, has, dishAt, blocked, place, swap, plannedOn, propose, repair,
           counters, countWeek, countDay, gramsWeek, shopping, carried, tripMeals, tripOf, stopOf, amount, buy };
}

root.makeEngine = makeEngine;
if (typeof module !== 'undefined') module.exports = { makeEngine: makeEngine };
})(typeof window !== 'undefined' ? window : globalThis);

/* Two phones, one stand-in database: a change on one phone shows on the other, "had it" ticks stay personal,
   and a change made without a connection arrives once the connection is back.
   Run by tests/test_sync.py, or by hand: node tests/sync_check.js */
const { chromium } = require('playwright');
const fs = require('fs'), path = require('path');
const { makeDb, serve } = require('./fake_db.js');

(async () => {
  const db = makeDb();
  let html = fs.readFileSync(path.resolve(__dirname, '..', 'index.html'), 'utf8');
  const server = serve(db, () => html).listen(0, '127.0.0.1');
  await new Promise(r => server.once('listening', r));
  const origin = 'http://127.0.0.1:' + server.address().port;
  if (!/"sync":\{"url":"[^"]*"\}/.test(html)) throw new Error('the page has no sync setting to point at the stand-in database');
  html = html.replace(/"sync":\{"url":"[^"]*"\}/, '"sync":{"url":"' + origin + '/db"}');

  const browser = await chromium.launch();
  const fails = [];
  const ok = (cond, what) => { if (!cond) fails.push(what); };
  const phone = async who => {
    const ctx = await browser.newContext({ viewport: { width: 390, height: 844 }, hasTouch: true, isMobile: true });
    const page = await ctx.newPage();
    await page.clock.install({ time: new Date('2027-01-05T16:05:00') });
    page.on('pageerror', e => fails.push(who + ' script error: ' + e.message));
    await page.goto(origin + '/');
    await page.click(`[data-act=iam][data-i="${who === 'Alireza' ? 0 : 1}"]`);
    return { ctx, page };
  };
  const dinner = p => p.locator('.moments [data-m=dinner] strong').first().textContent();
  const until = async (fn, what) => { for (let i = 0; i < 40; i++) { if (await fn()) return true; await new Promise(r => setTimeout(r, 100)); } fails.push('timed out: ' + what); return false; };

  const A = await phone('Alireza'), B = await phone('Ana');

  // A starts sharing, B joins with the code
  await A.page.click('.tabs [data-tab=guide]'); await A.page.click('[data-act=share-new]');
  const code = (await A.page.textContent('.code')).trim();
  ok(code.length >= 24 && /^[a-z0-9-]+$/.test(code), 'the code is readable and long enough: ' + code);
  await B.page.click('.tabs [data-tab=guide]'); await B.page.click('[data-act=share-ask]');
  await B.page.fill('#joincode', '  ' + code.toUpperCase().replace(/-/g, ' ') + ' '); await B.page.click('[data-act=share-join]');
  await until(async () => (await B.page.textContent('#syncline')) === 'Both phones are up to date.', 'B says it is up to date');
  await until(async () => (await A.page.textContent('#syncline')) === 'Both phones are up to date.', 'A says it is up to date');

  // A changes tonight's dinner; B sees it
  await A.page.click('.tabs [data-tab=today]'); await B.page.click('.tabs [data-tab=today]');
  const before = await dinner(B.page);
  await A.page.click('[data-act=change][data-m=dinner], .mo-main[data-m=dinner]');
  if (await A.page.locator('.acts [data-act=change]').count()) await A.page.click('.acts [data-act=change]');
  await A.page.click('.opt:not(.cur):not([disabled]):not([data-swap])');
  await A.page.click('[data-act=close]');
  const after = await dinner(A.page);
  ok(after !== before, 'A changed the dinner');
  await until(async () => (await dinner(B.page)) === after, 'B shows the dinner A picked (' + after + ')');

  // A says "had it" for breakfast; that tick is A's, not B's
  await A.page.click('.tick[data-m=breakfast]');
  await until(async () => { const d = db.out(db.get(['homes', code])); return JSON.stringify(d).includes('"1:breakfast":"y"') || JSON.stringify(d).includes('3:breakfast'); }, 'A\'s tick reached the database');
  ok((await B.page.getAttribute('.tick[data-m=breakfast]', 'aria-pressed')) === 'false', 'B\'s own breakfast is still unticked');

  // B ticks something on the shopping list; A sees it, even a food with a slash in its name
  await B.page.click('.tabs [data-tab=shop]'); await A.page.click('.tabs [data-tab=shop]');
  const food = await B.page.getAttribute('.it[data-f]', 'data-f');
  await B.page.click('.it[data-f]');
  await until(async () => (await A.page.getAttribute(`.it[data-f="${food}"]`, 'aria-pressed')) === 'true', 'A sees B\'s shopping tick for ' + food);
  await B.page.click('.seg button:nth-child(2)'); await A.page.click('.seg button:nth-child(2)');
  if (await B.page.locator('.it[data-f="Iraans/Turks brood"]').count()) {
    await B.page.click('.it[data-f="Iraans/Turks brood"]');
    await until(async () => (await A.page.getAttribute('.it[data-f="Iraans/Turks brood"]', 'aria-pressed')) === 'true', 'A sees the tick for the bread (a name with a slash)');
  }

  // A ticks today's move; it reaches the database under A's number and B's phone keeps it for A, not for itself
  await A.page.click('.tabs [data-tab=move]'); await A.page.click('.did');
  await until(async () => { const m = (db.out(db.get(['homes', code])) || {}).moves || {}; return !!(m[0] || {})['2027-01-05'] && !m[1]; }, 'A\'s move reached the database');   // an array or a map, as the database likes
  await until(async () => { const m = await B.page.evaluate(() => JSON.parse(localStorage.getItem('fc5')).moves || {}); return !!(m['0'] || {})['2027-01-05'] && !(m['1'] || {})['2027-01-05']; }, 'B\'s phone knows A moved today');
  await B.page.click('.tabs [data-tab=move]');
  ok((await B.page.getAttribute('.did', 'aria-pressed')) === 'false', 'B\'s own move is still unticked');

  // A loses the connection, changes the tea, and gets it back
  await A.page.click('.tabs [data-tab=today]'); await B.page.click('.tabs [data-tab=today]');
  await A.ctx.setOffline(true);
  const tea = p => p.locator('.moments [data-m=tea] strong').first().textContent();
  const teaBefore = await tea(B.page);
  await A.page.click('.next-acts [data-act=change]');
  await A.page.click('.opt:not(.cur):not([disabled])');
  await A.page.click('[data-act=close]');
  const teaAfter = await tea(A.page);
  ok(teaAfter !== teaBefore, 'A changed the tea while offline');
  await new Promise(r => setTimeout(r, 500));
  ok((await tea(B.page)) === teaBefore, 'B has not seen the offline change yet');
  await A.ctx.setOffline(false);
  await A.page.evaluate(() => window.dispatchEvent(new Event('online')));
  await until(async () => (await tea(B.page)) === teaAfter, 'B shows the tea A picked offline (' + teaAfter + ')');

  // B closes and opens the app: everything is still there
  await B.page.reload();
  await until(async () => (await dinner(B.page)) === after && (await tea(B.page)) === teaAfter, 'B still shows both changes after a reload');

  // nothing personal in the shared document, and the rule holds
  const stored = JSON.stringify(db.dump());
  ok(!/Alireza|Ana\b/.test(stored), 'no names in the shared document');
  const res = await A.page.evaluate(u => fetch(u).then(r => r.status), origin + '/db/homes/short.json');
  ok(res === 401, 'a short code is refused (got ' + res + ')');

  await browser.close(); server.close();
  if (fails.length) { console.log(fails.join('\n')); process.exit(1); }
  console.log('sync check passed: two phones, one shared week');
})().catch(e => { console.log('sync check crashed: ' + (e.stack || e.message)); process.exit(1); });

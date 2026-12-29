/* Render check at phone widths: every screen and sheet draws without a script error, nothing is wider than the
   screen, and everything you tap is at least 40 px tall. Run by tests/test_render.py; also usable by hand:
     node tests/render_check.js [folder for screenshots] */
const { chromium } = require('playwright');
const path = require('path');
const url = 'file://' + path.resolve(__dirname, '..', 'index.html');
const shots = process.argv[2];
const WIDTHS = [360, 390, 430];
const RUNNING = '2027-01-05T16:05:00', BEFORE = '2026-12-29T16:05:00';      // a day of the menu, and a day before it starts

(async () => {
  const browser = await chromium.launch();
  const problems = [];
  for (const w of WIDTHS) {
    const ctx = await browser.newContext({ viewport: { width: w, height: 800 }, hasTouch: true, isMobile: true });
    let page = await ctx.newPage();
    await page.clock.install({ time: new Date(RUNNING) });
    page.on('pageerror', e => problems.push(`${w}px script error: ${e.message}`));
    const check = async name => {
      await page.waitForTimeout(260);
      const bad = await page.evaluate(() => {
        const out = [], vw = window.innerWidth;
        if (document.documentElement.scrollWidth > vw) out.push('page is wider than the screen');
        for (const el of document.querySelectorAll('main *, .sheet:not([hidden]) *, .tabs *')) {
          const r = el.getBoundingClientRect();
          if (!r.width || !r.height) continue;
          if (r.right > vw + 0.5 || r.left < -0.5) out.push('off screen: ' + el.tagName + '.' + el.className);
          if (el.scrollWidth > el.clientWidth + 1 && getComputedStyle(el).overflowX === 'visible' && el.children.length === 0) out.push('text spills: ' + el.className + ' "' + el.textContent.slice(0, 30) + '"');
        }
        for (const b of document.querySelectorAll('button')) {
          const r = b.getBoundingClientRect();
          if (r.width && r.height < 40) out.push('small tap target: ' + (b.textContent || b.className).trim().slice(0, 30));
        }
        return out;
      });
      bad.forEach(b => problems.push(`${w}px ${name}: ${b}`));
      if (shots) await page.screenshot({ path: path.join(shots, `${name}-${w}.png`) });
    };
    await page.goto(url);
    await check('who');
    await page.click('[data-act=iam][data-i="0"]');
    await check('today');
    await page.click('.next-main'); await check('dish');
    await page.click('.acts [data-act=change]'); await check('pick');
    await page.click('.opt:not(.cur):not([disabled])'); await check('picked');
    await page.click('.acts [data-act=tick]'); await check('ticked');
    await page.click('.week .day:nth-of-type(6)'); await check('other-day');
    for (const t of ['shop', 'move', 'guide']) { await page.click(`.tabs [data-tab=${t}]`); await check(t); }
    await page.click('.tabs [data-tab=move]'); await page.click('.did'); await check('moved');
    await page.click('.tabs [data-tab=shop]'); await page.click('.it'); await page.click('.seg button:last-child'); await check('pantry');
    await ctx.close();

    // before the start: nothing to follow or tick, a look at the first week, and the first shopping list
    const ctx2 = await browser.newContext({ viewport: { width: w, height: 800 }, hasTouch: true, isMobile: true });
    const early = await ctx2.newPage();
    await early.clock.install({ time: new Date(BEFORE) });
    early.on('pageerror', e => problems.push(`${w}px script error before the start: ${e.message}`));
    const check2 = async name => { const keep = page; page = early; await check(name); page = keep; };
    await early.goto(url);
    await early.click('[data-act=iam][data-i="0"]');
    await check2('before');
    if (await early.locator('.soon').count()) {
      if (await early.locator('.moments, .tick, .tally').count()) problems.push(`${w}px before the start: there is something to follow or tick`);
      await early.click('.soon [data-act=goshop]'); await check2('first-shop');
      if (!(await early.locator('.it[data-f]').count())) problems.push(`${w}px before the start: the first shopping list is empty`);
      await early.click('.tabs [data-tab=move]'); await check2('move-before');
      await early.click('.tabs [data-tab=today]'); await early.click('.soon [data-act=day]'); await check2('first-day');
      if ((await early.locator('.moments .mo, .moments .next').count()) < 5) problems.push(`${w}px before the start: the first day of the menu shows no dishes`);
      if (await early.locator('.tick').count()) problems.push(`${w}px before the start: a coming day can be ticked`);
      await early.click('.mo-main[data-m=dinner]'); await check2('first-dish');
    }
    await ctx2.close();
  }
  await browser.close();
  if (problems.length) { console.log([...new Set(problems)].join('\n')); process.exit(1); }
  console.log('render check passed at ' + WIDTHS.join(', ') + ' px');
})().catch(e => { console.log('render check crashed: ' + e.message); process.exit(1); });

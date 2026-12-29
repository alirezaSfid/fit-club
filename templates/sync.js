/* sync.js — keeps the shared part of the memory the same on both phones.
   One JSON document per household in a Firebase Realtime Database, reached with plain REST and its event stream
   (no SDK). Local first: a change is applied on the phone at once and queued; the queue is sent when there is a
   connection, so the app works the same with no signal in the shop.
   The household code is the key to the document. It lives on the phones only, never in this repository. */
(function (root) {
'use strict';

function makeSync(opt) {       // { url, home, store, fetch, EventSource, adopt(doc), status(state) }
  const base = opt.url.replace(/\/+$/, '') + '/homes/' + encodeURIComponent(opt.home);
  const QKEY = 'fc5q';
  let queue = [];
  try { queue = JSON.parse(opt.store.getItem(QKEY)) || []; } catch (e) { queue = []; }
  let doc = null, known = false, busy = false, es = null, timer = null, live = false, denied = false;
  function saveQueue() { try { opt.store.setItem(QKEY, JSON.stringify(queue)); } catch (e) { /* keep going */ } }

  function setAt(obj, path, value) {
    let o = obj;
    for (let i = 0; i < path.length - 1; i++) { const k = path[i]; if (o[k] === null || typeof o[k] !== 'object') o[k] = {}; o = o[k]; }
    const k = path[path.length - 1];
    if (value === null || value === undefined) delete o[k]; else o[k] = value;
  }
  function merged() {          // what the phones agree on, plus what this phone still has to send
    const d = doc ? JSON.parse(JSON.stringify(doc)) : {};
    queue.forEach(op => setAt(d, op.p.concat([op.k]), op.v));
    return d;
  }
  function report() { opt.status({ live: live, waiting: queue.length, denied: denied, known: known }); }
  function emit() { if (known) opt.adopt(merged()); report(); }

  /* a change: path is the place in the document, key the child that changes, null removes it */
  function push(path, key, value) {
    queue.push({ p: path.map(String), k: String(key), v: value === undefined ? null : value });
    saveQueue(); report(); flush();
  }
  async function flush() {
    if (busy) return;
    busy = true; clearTimeout(timer);
    try {
      while (queue.length) {
        const op = queue[0];
        const res = await opt.fetch(base + op.p.map(s => '/' + encodeURIComponent(s)).join('') + '.json',
          { method: 'PATCH', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ [op.k]: op.v }) });
        if (res.status === 401 || res.status === 403) { denied = true; throw new Error('denied'); }
        if (!res.ok && res.status !== 400) throw new Error('http ' + res.status);
        denied = false; live = true;                      // a 400 is a change the database will never take: drop it
        if (res.ok && doc) setAt(doc, op.p.concat([op.k]), op.v);
        queue.shift(); saveQueue();
      }
    } catch (e) { live = false; timer = setTimeout(flush, 15000); }
    busy = false; report();
  }

  function apply(kind, msg) {  // the stream's own words: put replaces what is at a path, patch changes its children
    const path = String(msg.path || '/').split('/').filter(Boolean);
    if (kind === 'put') { if (!path.length) doc = msg.data || {}; else { doc = doc || {}; setAt(doc, path, msg.data); } }
    else { doc = doc || {}; Object.keys(msg.data || {}).forEach(k => setAt(doc, path.concat(k.split('/').filter(Boolean)), msg.data[k])); }
    known = true; live = true; denied = false; emit();
  }
  async function pull() {
    try {
      const res = await opt.fetch(base + '.json');
      if (res.status === 401 || res.status === 403) { denied = true; throw new Error('denied'); }
      if (!res.ok) throw new Error('http ' + res.status);
      doc = (await res.json()) || {}; known = true; live = true; denied = false; emit(); flush();
    } catch (e) { live = false; report(); }
  }
  function listen() {
    if (!opt.EventSource) { pull(); return; }
    es = new opt.EventSource(base + '.json');
    es.addEventListener('put', e => apply('put', JSON.parse(e.data)));
    es.addEventListener('patch', e => apply('patch', JSON.parse(e.data)));
    es.addEventListener('cancel', () => { denied = true; live = false; es.close(); report(); });
    es.addEventListener('auth_revoked', () => { denied = true; live = false; es.close(); report(); });
    es.onopen = () => { flush(); };
    es.onerror = () => { live = false; report(); };       // the browser reconnects by itself
  }
  function wake() {            // the app came back to the front
    if (!es || es.readyState === 2) { if (es) es.close(); listen(); }
    if (!opt.EventSource) pull();
    flush();
  }
  function stop() { if (es) es.close(); es = null; clearTimeout(timer); }

  return { push: push, listen: listen, pull: pull, wake: wake, stop: stop, merged: merged,
           waiting: () => queue.length, known: () => known };
}

/* Database keys may not hold . $ # [ ] / so a food name is written with those escaped. */
function encodeKey(s) { return String(s).replace(/[.$#\[\]\/%]/g, c => '%' + c.charCodeAt(0).toString(16).toUpperCase().padStart(2, '0')); }
function decodeKey(s) { return String(s).replace(/%([0-9A-F]{2})/g, (_, h) => String.fromCharCode(parseInt(h, 16))); }

/* A household code people can read to each other: five words and three digits, at least 24 characters. */
const WORDS = ('saffron mint walnut pistachio barberry pomegranate lemon tulip canal bicycle lantern river garden orchard basil ' +
  'cumin turmeric cardamom rosewater almond apricot fig quince olive honey bread table kettle teapot window morning evening ' +
  'summer winter spring autumn meadow harbor bridge market street village mountain valley island forest willow poplar cedar ' +
  'sparrow heron robin swallow pebble amber copper silver cobalt indigo scarlet ivory velvet linen cotton woolen candle ember').split(' ');
function newCode(random) {
  const pick = n => Math.floor(random() * n);
  for (;;) {
    const parts = []; for (let i = 0; i < 5; i++) parts.push(WORDS[pick(WORDS.length)]);
    const code = parts.join('-') + '-' + String(100 + pick(900));
    if (code.length >= 24) return code;
  }
}
function tidyCode(s) { return String(s || '').trim().toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-+|-+$/g, ''); }

root.makeSync = makeSync;
root.syncKeys = { encodeKey: encodeKey, decodeKey: decodeKey, newCode: newCode, tidyCode: tidyCode };
if (typeof module !== 'undefined') module.exports = { makeSync: makeSync, syncKeys: root.syncKeys };
})(typeof window !== 'undefined' ? window : globalThis);

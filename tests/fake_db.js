/* A stand-in for the Firebase Realtime Database REST API, for tests: GET, PUT, PATCH, DELETE on /db/<path>.json,
   the event stream (Accept: text/event-stream → put / patch events), numeric-key objects read back as arrays,
   empty objects dropped, null deletes, and the same rule as the real database: only /homes/<24+ characters>/… */
const http = require('http');

function makeDb() {
  let root = {};
  const listeners = new Set();
  const clean = v => {                       // arrays become index-keyed objects; empty objects and nulls vanish
    if (v === null || v === undefined) return undefined;
    if (typeof v !== 'object') return v;
    const o = {};
    for (const k of Object.keys(v)) { const c = clean(v[k]); if (c !== undefined) o[k] = c; }
    return Object.keys(o).length ? o : undefined;
  };
  const out = v => {                         // what a read returns: dense numeric keys come back as an array
    if (v === undefined) return null;
    if (v === null || typeof v !== 'object') return v;
    const keys = Object.keys(v), o = {};
    keys.forEach(k => { o[k] = out(v[k]); });
    if (keys.length && keys.every(k => /^(0|[1-9]\d*)$/.test(k))) {
      const max = Math.max(...keys.map(Number));
      if (keys.length * 2 > max + 1) { const a = []; for (let i = 0; i <= max; i++) a.push(i in o ? o[i] : null); return a; }
    }
    return o;
  };
  const get = path => path.reduce((o, k) => (o && typeof o === 'object' ? o[k] : undefined), root);
  const set = (path, value) => {
    if (!path.length) { root = clean(value) || {}; return; }
    let o = root;
    for (let i = 0; i < path.length - 1; i++) { if (o[path[i]] === undefined || typeof o[path[i]] !== 'object') o[path[i]] = {}; o = o[path[i]]; }
    const c = clean(value);
    if (c === undefined) delete o[path[path.length - 1]]; else o[path[path.length - 1]] = c;
    root = clean(root) || {};
  };
  const tell = (kind, path, data) => {
    for (const l of listeners) {
      const under = path.length >= l.path.length && l.path.every((k, i) => path[i] === k);
      const over = path.length < l.path.length && path.every((k, i) => l.path[i] === k);
      if (under) l.send(kind, { path: '/' + path.slice(l.path.length).join('/'), data: data });
      else if (over) l.send('put', { path: '/', data: out(get(l.path)) });
    }
  };
  return { get, set, out, tell, listeners, dump: () => root };
}

function serve(db, page) {
  return http.createServer((req, res) => {
    const cors = { 'Access-Control-Allow-Origin': '*', 'Access-Control-Allow-Methods': 'GET, PUT, PATCH, POST, DELETE, OPTIONS', 'Access-Control-Allow-Headers': 'Content-Type, Accept, Cache-Control' };
    const url = new URL(req.url, 'http://x');
    if (req.method === 'OPTIONS') { res.writeHead(204, cors); return res.end(); }
    if (url.pathname === '/' || url.pathname === '/index.html') { res.writeHead(200, { 'Content-Type': 'text/html; charset=utf-8' }); return res.end(page()); }
    if (!url.pathname.startsWith('/db/') || !url.pathname.endsWith('.json')) { res.writeHead(404, cors); return res.end('{"error":"not found"}'); }
    const path = url.pathname.slice(4, -5).split('/').filter(Boolean).map(decodeURIComponent);
    const json = (code, body) => { res.writeHead(code, Object.assign({ 'Content-Type': 'application/json' }, cors)); res.end(JSON.stringify(body)); };
    if (path[0] !== 'homes' || !path[1] || path[1].length < 24) return json(401, { error: 'Permission denied' });
    if (req.method === 'GET' && /text\/event-stream/.test(req.headers.accept || '')) {
      res.writeHead(200, Object.assign({ 'Content-Type': 'text/event-stream', 'Cache-Control': 'no-cache', Connection: 'keep-alive' }, cors));
      const l = { path: path, send: (kind, data) => res.write('event: ' + kind + '\ndata: ' + JSON.stringify(data) + '\n\n') };
      l.send('put', { path: '/', data: db.out(db.get(path)) });
      db.listeners.add(l);
      req.on('close', () => db.listeners.delete(l));
      return;
    }
    if (req.method === 'GET') return json(200, db.out(db.get(path)));
    let body = '';
    req.on('data', c => { body += c; });
    req.on('end', () => {
      let data;
      try { data = body ? JSON.parse(body) : null; } catch (e) { return json(400, { error: 'Invalid data; couldn\'t parse JSON object' }); }
      if (req.method === 'PUT') { db.set(path, data); db.tell('put', path, data); return json(200, data); }
      if (req.method === 'DELETE') { db.set(path, null); db.tell('put', path, null); return json(200, null); }
      if (req.method === 'PATCH') {
        if (!data || typeof data !== 'object' || Array.isArray(data)) return json(400, { error: 'Invalid data; expected an object' });
        for (const k of Object.keys(data)) {
          if (/[.$#\[\]]/.test(k)) return json(400, { error: 'Invalid path: Invalid token in path' });
          db.set(path.concat(k.split('/').filter(Boolean)), data[k]);
        }
        db.tell('patch', path, data); return json(200, data);
      }
      json(405, { error: 'method' });
    });
  });
}

module.exports = { makeDb, serve };

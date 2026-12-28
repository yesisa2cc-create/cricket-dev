/* Pitch Comedians Pavilion · service worker (1.32.1-ah43, ah48): lets the scorer app open with no signal.
   A service worker has to be its own file next to index.html. The page itself always comes from the network when there is one,
   so a new version shows straight away; the copy kept on the phone is only used when the network fails or takes over 5 seconds.
   It never touches match data, the stream overlay (?ov=1), the supporters' page (?watch=1), live/ or the previews (p/). */
const ROOT = new URL('./', self.location).pathname, CACHE = 'pavilion|' + ROOT;
const WAIT = 5000;
importScripts('sw-push.js');   // notifications. Not in a try: if it can't be fetched the browser keeps the old worker and tries again, rather than keeping one without it

const FIXED = /^https:\/\/(www\.gstatic\.com\/firebasejs\/|fonts\.gstatic\.com\/)/;          // these never change at the same address
const isCss = u => u.startsWith('https://fonts.googleapis.com/css');
const isPic = u => { const x = new URL(u); return x.origin === self.location.origin && x.pathname.startsWith(ROOT) && /^(icon-|signin-)[\w-]+\.(png|webp)$/.test(x.pathname.slice(ROOT.length)); };
const isCfg = u => { const x = new URL(u); return x.origin === self.location.origin && x.pathname === ROOT + 'config.js'; };
const keepable = u => FIXED.test(u) || isCss(u) || isPic(u) || isCfg(u);

async function add(c, u, again) {
  if (!again && await c.match(u)) return;
  const r = await fetch(u, { mode: 'cors', credentials: 'omit' });
  if (r.ok) await c.put(u, r);
}
/** Keeps everything the page needs: what index.html asks for, plus what the page says it loaded (fonts, pictures). */
async function warm(more) {
  const c = await caches.open(CACHE);
  if (!await c.match(ROOT)) await keepPage(await fetch(ROOT, { cache: 'no-cache' }));
  const page = await c.match(ROOT), html = page ? await page.text() : '';
  const need = [...html.matchAll(/<(?:script src|link href)="(https:\/\/(?:www\.gstatic\.com\/firebasejs|fonts\.googleapis\.com)\/[^"]+)"/g)].map(m => m[1].replace(/&amp;/g, '&'));
  const all = [...new Set([new URL('config.js', self.location).href, ...need, ...(more || []).filter(keepable)])];
  await Promise.all(all.map(u => add(c, u).catch(() => {})));
  for (const k of await c.keys()) if (/\/firebasejs\//.test(k.url) && need.length && !need.includes(k.url)) await c.delete(k);   // an older Firebase
}
async function keepPage(r) { if (r && r.ok && !r.redirected) await (await caches.open(CACHE)).put(ROOT, r.clone()); return r; }
const late = ms => new Promise(r => setTimeout(r, ms));

/** Network first; the kept copy if the network fails or is too slow. */
async function fresh(net, key) {
  const old = await (await caches.open(CACHE)).match(key);
  if (!old) return net;
  const r = await Promise.race([net.catch(() => null), late(WAIT)]);
  return r && r.ok ? r : old;
}
/** The kept copy first; the network when there is none. */
async function kept(e, u, refresh) {
  const c = await caches.open(CACHE), old = await c.match(u);
  if (old) { if (refresh) e.waitUntil(add(c, u, true).catch(() => {})); return old; }
  const r = await fetch(e.request);
  if (r.ok) e.waitUntil(c.put(u, r.clone()));
  return r;
}

self.addEventListener('install', e => { self.skipWaiting(); e.waitUntil(warm()); });
self.addEventListener('activate', e => e.waitUntil(self.clients.claim()));
self.addEventListener('message', e => { if (e.data && e.data.t === 'warm') e.waitUntil(warm(e.data.u).catch(() => {})); });
self.addEventListener('fetch', e => {
  const q = e.request, u = q.url.split('#')[0], x = new URL(u);
  if (q.method !== 'GET') return;
  if (q.mode === 'navigate') {
    if (x.origin !== self.location.origin || (x.pathname !== ROOT && x.pathname !== ROOT + 'index.html') || /[?&](ov|watch)=1/.test(x.search)) return;
    const net = fetch(ROOT, { cache: 'no-cache' }).then(keepPage);
    e.waitUntil(net.catch(() => {}));
    e.respondWith(fresh(net, ROOT));
  } else if (isCfg(u)) {
    const net = fetch(q).then(async r => { if (r.ok) await (await caches.open(CACHE)).put(u, r.clone()); return r; });
    e.waitUntil(net.catch(() => {}));
    e.respondWith(fresh(net, u));
  } else if (FIXED.test(u)) e.respondWith(kept(e, u, false));
  else if (isCss(u) || isPic(u)) e.respondWith(kept(e, u, true));
});

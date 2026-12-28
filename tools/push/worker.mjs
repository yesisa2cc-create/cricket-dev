/* Pitch Comedians Pavilion: the notification sender (1.32.1-ah45, ah48). A Cloudflare Worker, separate from pc-relay.
   Set-up steps: docs/NOTIFICATIONS.md. It runs once a minute (cron trigger * * * * *):
     1. reads the notices the scorers' phones left at pushq/, and sends each to the people who switched that kind on;
     2. at 6 pm UK time, asks players who haven't answered about a fixture in the next 5 days (once per fixture).
   Settings: SERVICE_ACCOUNT (secret: the Firebase service account JSON) and DB_URL (the database address). No keys in this file.
   Cloudflare's free plan allows 50 outside calls and 10 ms of work a run, so a long list is carried on in the next minute. */
const MAX_CALLS = 46, WAIT = 25e3, STALE = 10 * 60e3, ASK_DAYS = 5, ASK_HOUR = 18, ASK_AGAIN = 6 * 3600e3;
let TOK = null;            // the Google sign-in for this Worker, kept for its hour

const b64 = b => btoa(typeof b === 'string' ? b : String.fromCharCode(...new Uint8Array(b))).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
async function token(R) {
  if (TOK && TOK.p === R.sa.project_id && TOK.exp > R.now + 120e3) return TOK.t;
  const iat = Math.floor(R.now / 1000), scope = ['firebase.database', 'userinfo.email', 'firebase.messaging'].map(x => 'https://www.googleapis.com/auth/' + x).join(' ');
  const body = b64('{"alg":"RS256","typ":"JWT"}') + '.' + b64(JSON.stringify({ iss: R.sa.client_email, scope, aud: 'https://oauth2.googleapis.com/token', iat, exp: iat + 3600 }));
  const der = Uint8Array.from(atob(R.sa.private_key.replace(/-----[^-]+-----|\s/g, '')), c => c.charCodeAt(0));
  const key = await crypto.subtle.importKey('pkcs8', der, { name: 'RSASSA-PKCS1-v1_5', hash: 'SHA-256' }, false, ['sign']);
  const jwt = body + '.' + b64(await crypto.subtle.sign('RSASSA-PKCS1-v1_5', key, new TextEncoder().encode(body)));
  R.calls++;
  const r = await R.fetch('https://oauth2.googleapis.com/token', { method: 'POST', headers: { 'content-type': 'application/x-www-form-urlencoded' }, body: 'grant_type=urn%3Aietf%3Aparams%3Aoauth%3Agrant-type%3Ajwt-bearer&assertion=' + jwt });
  if (!r.ok) throw new Error('Google sign-in refused (' + r.status + '). Is SERVICE_ACCOUNT the whole JSON file?');
  const j = await r.json();
  TOK = { t: j.access_token, exp: R.now + j.expires_in * 1000, p: R.sa.project_id };
  return TOK.t;
}
async function db(R, method, path, val) {
  R.calls++;
  const r = await R.fetch(R.url + '/' + path + '.json', { method, headers: { authorization: 'Bearer ' + R.tok, 'content-type': 'application/json' }, body: val === undefined ? undefined : JSON.stringify(val) });
  if (!r.ok) { if (r.status === 401) TOK = null; throw new Error('Database ' + method + ' ' + path.split('/')[0] + ': ' + r.status); }
  return r.json();
}
const get = (R, p) => R.seen[p] || (R.seen[p] = db(R, 'GET', p));
const left = R => MAX_CALLS - R.calls;
const okId = s => typeof s === 'string' && /^[A-Za-z0-9_-]{1,60}$/.test(s);

/** Date and hour in the UK, so 6 pm is 6 pm in summer too. */
export function uk(now) {
  const p = Object.fromEntries(new Intl.DateTimeFormat('en-GB', { timeZone: 'Europe/London', year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', hourCycle: 'h23' }).formatToParts(new Date(now)).map(x => [x.type, x.value]));
  return { d: p.year + '-' + p.month + '-' + p.day, h: +p.hour, m: +p.minute };
}
/** The members a fixture is for who haven't answered: same rule as the app's This week page. */
export function unanswered(club, fx, avail) {
  const teams = Object.values(club.teams || {}), s = String(fx.team || '').toLowerCase(), i = teams.findIndex(t => s.includes(String(t).toLowerCase()));
  return new Set(Object.values(club.members || {}).filter(m => m && (i < 0 || m.team === 'both' || String(m.team) === String(i)) && !((avail || {})[m.id] || {}).v).map(m => m.id));
}
/** Every phone that should get this notice, in a fixed order, so a long list can be carried on next minute. */
export function phones(push, users, q, who, banned) {
  const out = [];
  for (const uid of Object.keys(push || {}).sort()) {
    const p = push[uid], u = (users || {})[uid];
    if (!p || !p.d || (banned || {})[uid]) continue;                              // shut out of the app by a Master (1.32.1-ah47)
    if (q.k === 'test' ? uid !== q.by : p[q.k] !== true) continue;
    if (!p.m && !(u && (u.r ? u.r !== 'removed' : u.ok || u.pl))) continue;      // left the club, or not approved
    if (who && !(u && u.mid && who.has(u.mid))) continue;
    for (const dev of Object.keys(p.d).sort()) if (p.d[dev] && p.d[dev].t) out.push({ uid, dev, t: p.d[dev].t, k: p.d[dev].k, key: uid + '/' + dev });
  }
  return out;
}
function message(q, x) {
  const u = '#pn-' + q.c + '__' + (q.k === 'avail' ? 'avail' : q.k === 'test' ? 'account' : okId(q.m) ? 'past-' + q.m : 'home'), g = q.k === 'avail' ? 'ask-' + q.fx : q.k === 'test' ? 'test' : 'm-' + q.m;
  const ttl = q.k === 'avail' ? 86400 : 3600, m = { token: x.t, data: { t: String(q.t), b: String(q.b), u, g } };
  if (x.k === 'ios' || x.k === 'android') {                                       // a store app, later: the phone itself draws these
    m.notification = { title: q.t, body: q.b };
    m.android = { priority: 'HIGH', ttl: ttl + 's', notification: { tag: g } };
    m.apns = { headers: { 'apns-collapse-id': g.slice(0, 64) }, payload: { aps: { sound: 'default', 'thread-id': g } } };
  } else m.webpush = { headers: { Urgency: 'high', TTL: String(ttl) } };
  return { message: m };
}
/** Sends one notice. Returns {n: people reached, more: true if some are left for the next minute}. */
async function send(R, q, id, who) {
  const c = 'clubs/' + q.c + '/', [push, users, banned] = await Promise.all([get(R, c + 'push'), get(R, c + 'users'), get(R, 'banned')]);
  let L = phones(push, users, q, who, banned);
  if (q.cur) L = L.filter(x => x.key > q.cur);
  const room = Math.max(0, left(R) - 3), now = L.slice(0, room), more = L.length > now.length;
  // marked before sending: if this run is cut short, someone may miss a notice, but nobody gets it twice
  await db(R, more ? 'PATCH' : 'DELETE', 'pushq/' + id, more ? { cur: now.length ? now[now.length - 1].key : q.cur || '', n: (q.n || 0) + new Set(now.map(x => x.uid)).size } : undefined);
  const gone = {}, got = new Set();
  await Promise.all(now.map(async x => {
    R.calls++;
    try {
      const r = await R.fetch('https://fcm.googleapis.com/v1/projects/' + R.sa.project_id + '/messages:send', { method: 'POST', headers: { authorization: 'Bearer ' + R.tok, 'content-type': 'application/json' }, body: JSON.stringify(message(q, x)) });
      if (r.ok) got.add(x.uid);
      const why = await r.text();
      if (r.status === 404 && /UNREGISTERED/.test(why)) gone[x.uid + '/d/' + x.dev] = null;   // that phone turned them off or removed the app
      else if (!r.ok) R.log('Not sent: ' + r.status + ' ' + why.slice(0, 200));
    } catch (e) { R.log('Not sent: ' + e.message); }
  }));
  if (Object.keys(gone).length) await db(R, 'PATCH', c + 'push', gone);
  return { n: (q.n || 0) + got.size, more };
}
async function ask(R, c, fxId, q, id) {
  const b = 'clubs/' + c + '/', [fx, avail, club] = await Promise.all([get(R, b + 'fixtures/' + fxId), get(R, b + 'avail/' + fxId), get(R, b + 'club/main')]);
  if (!fx || !club || fx.date < uk(R.now).d) { await db(R, 'DELETE', 'pushq/' + id); return; }
  // written first, so the same fixture isn't asked about twice
  if (!q.cur) await db(R, 'PUT', b + 'asked/' + fxId, { at: R.now, n: 0, auto: !!q.auto });
  const r = await send(R, q, id, unanswered(club, fx, avail));
  await db(R, 'PATCH', b + 'asked/' + fxId, { n: r.n });
}
const day = d => new Date(d + 'T12:00:00Z').toLocaleDateString('en-GB', { weekday: 'short', day: 'numeric', month: 'short', timeZone: 'UTC' });

export async function run(env, now, fetchFn, log) {
  const R = { sa: JSON.parse(env.SERVICE_ACCOUNT), url: String(env.DB_URL).replace(/\/+$/, ''), now, fetch: fetchFn || ((...a) => fetch(...a)), log: log || console.log, calls: 0, seen: {} };
  R.tok = await token(R);
  const [Q, info] = await Promise.all([db(R, 'GET', 'pushq'), db(R, 'GET', 'pushinfo')]);
  if (!info || now - info.at > 3600e3) await db(R, 'PUT', 'pushinfo', { at: now });   // tells the app that notifications work here
  const items = Object.entries(Q || {}).sort((a, b) => (a[1].at || 0) - (b[1].at || 0));
  for (const [id, q] of items) {
    if (left(R) < 10) return R;
    const age = now - (q && q.at || 0), bad = !q || !okId(q.c) || !q.t || (q.k === 'avail' && !okId(q.fx));
    if (bad || age > (q.cur ? 2 * 3600e3 : STALE)) { await db(R, 'DELETE', 'pushq/' + id); continue; }
    if (age < WAIT && age > -WAIT && q.k !== 'test' && q.k !== 'avail') continue;     // time to undo a slip
    try {
      if (q.k === 'avail') {
        const last = q.cur || q.auto ? null : await get(R, 'clubs/' + q.c + '/asked/' + q.fx);
        if (last && now - last.at < ASK_AGAIN) await db(R, 'DELETE', 'pushq/' + id); else await ask(R, q.c, q.fx, q, id);
      } else await send(R, q, id);
    } catch (e) { R.log(String(e.message)); }
  }
  const t = uk(now);
  if (t.h === ASK_HOUR && t.m < 30) {
    const upto = uk(now + ASK_DAYS * 86400e3).d, clubs = await get(R, 'clubIndex') || {};
    for (const c of Object.keys(clubs)) {
      if (!okId(c) || clubs[c].status !== 'active' || c.startsWith('test-')) continue;   // developers' test areas only ask when the button is tapped
      if (left(R) < 6) return R;                                                         // carries on next minute, until half past
      const b = 'clubs/' + c + '/', [F, A] = await Promise.all([get(R, b + 'fixtures'), get(R, b + 'asked')]);
      for (const [id, f] of Object.entries(F || {})) {
        if (!f || !okId(id) || !(f.date >= t.d && f.date <= upto) || f.matchId || (A || {})[id]) continue;
        if (left(R) < 4) return R;
        // left in the queue like any other notice, so it goes out next minute and a long list can be carried on
        const o = { c, k: 'avail', fx: id, t: 'Are you available?', b: `${f.team || ''} ${f.venue === 'Away' ? '@' : 'v'} ${f.opp || ''}, ${day(f.date)}${f.time ? ' ' + f.time : ''}`.trim().slice(0, 160), by: 'sender', at: now, auto: true };
        await db(R, 'PUT', b + 'asked/' + id, { at: now, n: 0, auto: true });
        await db(R, 'PUT', 'pushq/ask-' + c + '-' + id, o);
      }
    }
  }
  return R;
}
export default {
  async scheduled(ev, env, ctx) { ctx.waitUntil(run(env, Date.now()).catch(e => console.error(e.message))); },
  async fetch() { return new Response('Pavilion notification sender. It works by itself, once a minute.', { headers: { 'content-type': 'text/plain' } }); }
};

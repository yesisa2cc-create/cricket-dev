/* Pitch Comedians Pavilion: the notification sender (1.32.1-ah45, ah48, ah72). A Cloudflare Worker, separate from pc-relay.
   Set-up steps: docs/NOTIFICATIONS.md. It runs once a minute (cron trigger * * * * *):
     1. reads the notices the scorers' phones left at pushq/, and sends each to the people who switched that kind on;
     2. at 6 pm UK time, asks players who haven't answered about a match or event in the next 5 days (once each);
     3. answers people's own calendar links, /cal/<club>/<login>/<secret>.ics (1.32.1-ah72), when PUBLIC_URL is set.
   Settings: SERVICE_ACCOUNT (secret: the Firebase service account JSON) DB_URL (the database address) and PUBLIC_URL (this Worker's own address, for calendar links). No keys in this file.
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
/*cs-start: kept word for word the same in index.html and tools/push/worker.mjs (tests/push_unit.mjs checks)*/
/** The home ground from the club's page, for a home match with no place typed: the team's own, or the club's only one. */
function csGround(f,pub){const G=Object.values((pub||{}).grounds||{}),t=Object.values((pub||{}).teams||{}).find(t=>t&&t.n&&String(f.team||'').toLowerCase().includes(String(t.n).toLowerCase())),g=f.venue==='Away'?null:t&&t.g!=null?G[+t.g]:G.length===1?G[0]:null;return g?[g.n,g.post].filter(Boolean).join(', '):''}
/** The club's whole diary, oldest first: every fixture as a match, then the events admins added. events/<fixture id> only adds to a fixture. */
function csAll(fx,ev,club,pub){const L=[],T=Object.values(club.teams||{}),sh=club.short||'';
  for(const [id,f] of Object.entries(fx||{}))if(f&&f.date){const x=(ev||{})[id]||{},n=String(f.team||''),i=T.findIndex(t=>n.toLowerCase().includes(String(t).toLowerCase()));
    L.push({id,k:'match',f,date:f.date,time:f.time||'',meet:x.meet||'',place:x.place||csGround(f,pub),notes:x.notes||'',who:i<0?'all':String(i),off:false,at:x.at||0,title:[n.toLowerCase().startsWith(sh.toLowerCase())?'':sh,n,f.venue==='Away'?'@':'v',f.opp||'TBC'].filter(Boolean).join(' ')})}
  for(const [id,e] of Object.entries(ev||{}))if(e&&e.k!=='match'&&e.date)L.push(Object.assign({},e,{id,off:!!e.off}));
  return L.sort((a,b)=>(a.date+(a.time||'')).localeCompare(b.date+(b.time||''))||(a.id<b.id?-1:1))}
/** Is squad member m asked about e? jr = squad ids of juniors. */
const csIn=(e,m,jr)=>e.who==='all'||(e.who==='jun'?!!jr&&jr.has(m.id):m.team==='both'||String(m.team)===e.who);
/** Their answer: {v, at, n}. The later of what they tapped and an "I'm away" (a No, aw:1) counts. An answer from before the event moved doesn't. */
function csRec(e,id,av,away){const r=((av||{})[e.id]||{})[id],ok=r&&r.v&&!(e.mv&&(r.at||0)<e.mv)?r:null;
  const w=Object.values((away||{})[id]||{}).filter(w=>w&&w.f<=e.date&&w.t>=e.date).sort((a,b)=>b.at-a.at)[0];return w&&(!ok||(w.at||0)>(ok.at||0))?{v:'no',aw:1,at:w.at}:ok}
/** What belongs in one person's calendar: what they (or the juniors they look after) are asked about, without what they said No to or a match they were not picked for. */
function csMine(L,ids,d){const M=Object.values(d.club.members||{}).filter(m=>m&&ids.includes(m.id));if(!M.length)return L.filter(e=>e.who!=='jun');
  return L.filter(e=>M.some(m=>csIn(e,m,d.jr)&&(csRec(e,m.id,d.avail,d.away)||{}).v!=='no'&&!(e.k==='match'&&(d.xi||{})[e.id]&&!((d.xi[e.id].p||{})[m.id]))))}
/** An iCalendar file. Times are UK times. */
function csIcs(L,o){const p=n=>String(n).padStart(2,'0'),x=s=>String(s==null?'':s).replace(/\\/g,'\\\\').replace(/[;,]/g,m=>'\\'+m).replace(/\r?\n/g,'\\n'),day=(d,n)=>{const t=new Date(d+'T12:00:00Z');t.setUTCDate(t.getUTCDate()+n);return t.toISOString().slice(0,10)};
  const st=t=>new Date(t||0).toISOString().replace(/[-:]|\.\d+/g,''),at=(d,m)=>day(d,Math.floor(m/1440)).replace(/-/g,'')+'T'+p(Math.floor(m%1440/60))+p(m%60)+'00',mins=t=>+t.slice(0,2)*60+ +t.slice(3,5);
  const fold=s=>{const E=new TextEncoder();let out='',n=0;for(const c of s){const b=E.encode(c).length;if(n+b>73){out+='\r\n ';n=1}out+=c;n+=b}return out};
  const R=['BEGIN:VCALENDAR','VERSION:2.0','PRODID:-//Pitch Comedians//Pavilion//EN','CALSCALE:GREGORIAN','METHOD:PUBLISH','X-WR-CALNAME:'+x(o.name),'X-WR-TIMEZONE:Europe/London','REFRESH-INTERVAL;VALUE=DURATION:PT6H','X-PUBLISHED-TTL:PT6H',
    'BEGIN:VTIMEZONE','TZID:Europe/London','BEGIN:DAYLIGHT','TZOFFSETFROM:+0000','TZOFFSETTO:+0100','TZNAME:BST','DTSTART:19700329T010000','RRULE:FREQ=YEARLY;BYMONTH=3;BYDAY=-1SU','END:DAYLIGHT','BEGIN:STANDARD','TZOFFSETFROM:+0100','TZOFFSETTO:+0000','TZNAME:GMT','DTSTART:19701025T020000','RRULE:FREQ=YEARLY;BYMONTH=10;BYDAY=-1SU','END:STANDARD','END:VTIMEZONE'];
  for(const e of L){R.push('BEGIN:VEVENT','UID:'+e.id+'-'+o.club+'@pavilion','DTSTAMP:'+st(o.now),'SEQUENCE:'+Math.floor((e.at||0)/1000)%1e9);
    if(/^\d\d:\d\d$/.test(e.time||'')){const a=mins(e.time);let b=/^\d\d:\d\d$/.test(e.end||'')?mins(e.end):a+(e.k==='match'?360:120);if(b<=a)b+=1440;R.push('DTSTART;TZID=Europe/London:'+at(e.date,a),'DTEND;TZID=Europe/London:'+at(e.date,b))}
    else R.push('DTSTART;VALUE=DATE:'+e.date.replace(/-/g,''),'DTEND;VALUE=DATE:'+day(e.date,1).replace(/-/g,''));
    R.push('SUMMARY:'+x((e.off?'Cancelled: ':'')+e.title));if(e.place)R.push('LOCATION:'+x(e.place));const t=[e.meet&&'Meet at '+e.meet,e.notes,o.url&&o.url+'#event-'+e.id].filter(Boolean).join('\n');if(t)R.push('DESCRIPTION:'+x(t));if(e.off)R.push('STATUS:CANCELLED');R.push('END:VEVENT')}
  return R.concat('END:VCALENDAR').map(fold).join('\r\n')+'\r\n'}
/*cs-end*/
/** The members a fixture is for who haven't answered: same rule as the app's This week page. */
export function unanswered(club, fx, avail, away, jr) {
  const e = fx.k ? fx : csAll({ x: { date: '-', ...fx } }, null, club)[0];
  return new Set(Object.values(club.members || {}).filter(m => m && csIn(e, m, jr) && !csRec(e, m.id, { [e.id]: avail }, away)).map(m => m.id));
}
/** Every phone that should get this notice, in a fixed order, so a long list can be carried on next minute. who(user, uid): false, true, or their own wording {t, b}. */
export function phones(push, users, q, who, banned) {
  const out = [];
  for (const uid of Object.keys(push || {}).sort()) {
    const p = push[uid], u = (users || {})[uid];
    if (!p || !p.d || (banned || {})[uid]) continue;                              // shut out of the app by a Master (1.32.1-ah47)
    if (q.k === 'test' ? uid !== q.by : q.k === 'sel' || q.k === 'ev' ? p.sel === false : p[q.k] !== true) continue;   // team and event news: on unless switched off
    if (!p.m && !(u && (u.r ? u.r !== 'removed' : u.ok || u.pl))) continue;      // left the club, or not approved
    const w = who ? who(u || {}, uid) : true;
    if (!w) continue;
    for (const dev of Object.keys(p.d).sort()) if (p.d[dev] && p.d[dev].t) out.push({ uid, dev, t: p.d[dev].t, k: p.d[dev].k, key: uid + '/' + dev, w });
  }
  return out;
}
function message(q, x) {
  if (x.w && x.w.t) q = { ...q, ...x.w };
  const ev = q.k === 'sel' || q.k === 'ev', u = '#pn-' + q.c + '__' + (ev ? 'event-' + q.fx : q.k === 'avail' ? 'avail' : q.k === 'test' ? 'account' : okId(q.m) ? 'past-' + q.m : 'home'), g = ev ? q.k + '-' + q.fx : q.k === 'avail' ? 'ask-' + q.fx : q.k === 'test' ? 'test' : 'm-' + q.m;
  const ttl = q.k === 'avail' || ev ? 86400 : 3600, m = { token: x.t, data: { t: String(q.t), b: String(q.b), u, g } };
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
/** Match or event fxId as the app shows it, with the answers and the away dates. */
async function one(R, c, fxId) {
  const b = 'clubs/' + c + '/', [f, x, av, away, club, fl] = await Promise.all([get(R, b + 'fixtures/' + fxId), get(R, b + 'events/' + fxId), get(R, b + 'avail/' + fxId), get(R, b + 'away'), get(R, b + 'club/main'), get(R, b + 'jflags')]);
  const e = club && csAll(f && { [fxId]: f }, x && { [fxId]: x }, club)[0], J = Object.values(fl || {}).filter(j => j && j.mid);
  return e && e.date >= uk(R.now).d ? { e, av, away, club, J, jr: new Set(J.map(j => j.mid)) } : null;
}
/** A team was published: the picked are told so, and whoever said they could play and isn't in it hears that too. A junior's news goes to whoever looks after them. */
async function team(R, q, id) {
  const D = await one(R, q.c, q.fx), x = D && await get(R, 'clubs/' + q.c + '/xi/' + q.fx);
  if (!x) { await db(R, 'DELETE', 'pushq/' + id); return; }
  const P = x.p || {}, no = { t: 'The team is picked', b: ('Not in it this time: ' + q.b).slice(0, 160) };
  await send(R, q, id, (u, uid) => {
    if (u.mid && P[u.mid]) return true;
    const kid = D.J.find(j => j.g === uid && P[j.mid]);
    if (kid) { const m = Object.values(D.club.members || {}).find(m => m && m.id === kid.mid); return { t: (m ? String(m.name).split(' ')[0] : 'Your junior') + ' is in the team', b: q.b }; }
    return u.mid && /^yes/.test((csRec(D.e, u.mid, { [q.fx]: D.av }, D.away) || {}).v || '') ? no : false;
  });
}
/** An event was moved or cancelled: everyone it is for, and the guardians of juniors it is for, unless they had said No. */
async function news(R, q, id) {
  const D = await one(R, q.c, q.fx);
  if (!D) { await db(R, 'DELETE', 'pushq/' + id); return; }
  const inn = new Set(Object.values(D.club.members || {}).filter(m => m && csIn(D.e, m, D.jr) && (csRec(D.e, m.id, { [q.fx]: D.av }, D.away) || {}).v !== 'no').map(m => m.id));
  await send(R, q, id, (u, uid) => inn.has(u.mid) || D.J.some(j => j.g === uid && inn.has(j.mid)));
}
async function ask(R, c, fxId, q, id) {
  const b = 'clubs/' + c + '/', D = await one(R, c, fxId);
  if (!D || D.e.off) { await db(R, 'DELETE', 'pushq/' + id); return; }
  // written first, so the same fixture isn't asked about twice
  if (!q.cur) await db(R, 'PUT', b + 'asked/' + fxId, { at: R.now, n: 0, auto: !!q.auto });
  const L = unanswered(D.club, D.e, D.av, D.away, D.jr), r = await send(R, q, id, u => L.has(u.mid));
  await db(R, 'PATCH', b + 'asked/' + fxId, { n: r.n });
}
const day = d => new Date(d + 'T12:00:00Z').toLocaleDateString('en-GB', { weekday: 'short', day: 'numeric', month: 'short', timeZone: 'UTC' });

export async function run(env, now, fetchFn, log) {
  const R = { sa: JSON.parse(env.SERVICE_ACCOUNT), url: String(env.DB_URL).replace(/\/+$/, ''), now, fetch: fetchFn || ((...a) => fetch(...a)), log: log || console.log, calls: 0, seen: {} };
  R.tok = await token(R);
  const [Q, info] = await Promise.all([db(R, 'GET', 'pushq'), db(R, 'GET', 'pushinfo')]);
  const cal = /^https:\/\/[\w.-]+$/.test(String(env.PUBLIC_URL || '').trim().replace(/\/+$/, '')) ? String(env.PUBLIC_URL).trim().replace(/\/+$/, '') : '';
  if (!info || now - info.at > 3600e3 || (info.cal || '') !== cal) await db(R, 'PUT', 'pushinfo', cal ? { at: now, cal } : { at: now });   // tells the app that notifications work here
  const items = Object.entries(Q || {}).sort((a, b) => (a[1].at || 0) - (b[1].at || 0));
  for (const [id, q] of items) {
    if (left(R) < 10) return R;
    const age = now - (q && q.at || 0), bad = !q || !okId(q.c) || !q.t || (/^(avail|sel|ev)$/.test(q.k) && !okId(q.fx));
    if (bad || age > (q.cur ? 2 * 3600e3 : STALE)) { await db(R, 'DELETE', 'pushq/' + id); continue; }
    if (age < WAIT && age > -WAIT && q.k !== 'test' && q.k !== 'avail') continue;     // time to undo a slip
    try {
      if (q.k === 'avail') {
        const last = q.cur || q.auto ? null : await get(R, 'clubs/' + q.c + '/asked/' + q.fx);
        if (last && now - last.at < ASK_AGAIN) await db(R, 'DELETE', 'pushq/' + id); else await ask(R, q.c, q.fx, q, id);
      } else await (q.k === 'sel' ? team : q.k === 'ev' ? news : send)(R, q, id);
    } catch (e) { R.log(String(e.message)); }
  }
  const t = uk(now);
  if (t.h === ASK_HOUR && t.m < 30) {
    const upto = uk(now + ASK_DAYS * 86400e3).d, clubs = await get(R, 'clubIndex') || {};
    for (const c of Object.keys(clubs)) {
      if (!okId(c) || clubs[c].status !== 'active' || c.startsWith('test-')) continue;   // developers' test areas only ask when the button is tapped
      if (left(R) < 6) return R;                                                         // carries on next minute, until half past
      const b = 'clubs/' + c + '/', [F, A, V] = await Promise.all([get(R, b + 'fixtures'), get(R, b + 'asked'), get(R, b + 'events')]);
      // events for juniors only are left out: juniors have no login of their own to answer with
      const L = Object.entries(F || {}).concat(Object.entries(V || {}).filter(([, e]) => e && e.k !== 'match' && !e.off && e.who !== 'jun'));
      for (const [id, f] of L) {
        if (!f || !okId(id) || !(f.date >= t.d && f.date <= upto) || f.matchId || (A || {})[id]) continue;
        if (left(R) < 4) return R;
        // left in the queue like any other notice, so it goes out next minute and a long list can be carried on
        const o = { c, k: 'avail', fx: id, t: 'Are you available?', b: `${f.title || `${f.team || ''} ${f.venue === 'Away' ? '@' : 'v'} ${f.opp || ''}`}, ${day(f.date)}${f.time ? ' ' + f.time : ''}`.trim().slice(0, 160), by: 'sender', at: now, auto: true };
        await db(R, 'PUT', b + 'asked/' + id, { at: now, n: 0, auto: true });
        await db(R, 'PUT', 'pushq/ask-' + c + '-' + id, o);
      }
    }
  }
  return R;
}
/** Someone's own calendar: what they are asked to, without what they said No to. Null when the address is wrong, or they left or were shut out. */
export async function calendar(env, now, path, fetchFn) {
  const [, c, uid, k] = /^\/cal\/([A-Za-z0-9_-]{1,60})\/([A-Za-z0-9_-]{1,128})\/([0-9a-f]{32})\.ics$/.exec(path) || [];
  if (!c) return null;
  const R = { sa: JSON.parse(env.SERVICE_ACCOUNT), url: String(env.DB_URL).replace(/\/+$/, ''), now, fetch: fetchFn || ((...a) => fetch(...a)), log: console.log, calls: 0, seen: {} }, b = 'clubs/' + c + '/';
  R.tok = await token(R);
  const me = await get(R, b + 'cals/' + uid);
  if (!me || me.k !== k) return null;
  const [u, st, out] = await Promise.all([get(R, b + 'users/' + uid), get(R, 'clubIndex/' + c + '/status'), get(R, 'banned/' + uid)]);
  if (out || st === 'suspended' || !(me.m || (u && (u.r ? u.r !== 'removed' : u.ok || u.pl)))) return null;
  const [club, fx, ev, avail, away, xi, fl, grounds, teams] = await Promise.all(['club/main', 'fixtures', 'events', 'avail', 'away', 'xi', 'jflags', 'profile/pub/grounds', 'profile/pub/teams'].map(p => get(R, b + p)));
  const J = Object.values(fl || {}).filter(j => j && j.mid), from = uk(now - 30 * 86400e3).d;
  const L = csMine(csAll(fx, ev, club || {}, { grounds, teams }).filter(e => e.date >= from), [u && u.mid, ...J.filter(j => j.g === uid).map(j => j.mid)].filter(Boolean), { club: club || {}, jr: new Set(J.map(j => j.mid)), avail, away, xi });
  return csIcs(L, { club: c, name: (club || {}).name || 'Cricket', now });
}
export default {
  async scheduled(ev, env, ctx) { ctx.waitUntil(run(env, Date.now()).catch(e => console.error(e.message))); },
  async fetch(req, env) {
    const p = new URL(req.url).pathname;
    if (p.startsWith('/cal/')) {
      const x = await calendar(env, Date.now(), p).catch(e => (console.error(e.message), undefined));
      return x ? new Response(x, { headers: { 'content-type': 'text/calendar; charset=utf-8', 'cache-control': 'private, max-age=900' } }) : new Response(x === null ? 'This calendar link is not in use.' : 'Try again later.', { status: x === null ? 404 : 503 });
    }
    return new Response('Pavilion notification sender. It works by itself, once a minute.', { headers: { 'content-type': 'text/plain' } });
  }
};

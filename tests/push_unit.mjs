// The notification sender (tools/push/worker.mjs) against a made-up database and a made-up Firebase. Nothing is really sent.
import { generateKeyPairSync } from 'crypto';
import { readFileSync } from 'fs';
import { run, uk, unanswered, calendar } from '../tools/push/worker.mjs';
const pem = generateKeyPairSync('rsa', { modulusLength: 2048 }).privateKey.export({ type: 'pkcs8', format: 'pem' });
const env = { SERVICE_ACCOUNT: JSON.stringify({ project_id: 'demo', client_email: 's@demo', private_key: pem }), DB_URL: 'https://db.test/' };
let fails = 0; const chk = (n, ok, x = '') => { console.log(n, !!ok, x); if (!ok) fails++; };
const T0 = Date.UTC(2027, 5, 1, 11, 0);   // 1 June 2027, noon in the UK
function world(d) {
  const w = { d, sent: [], calls: 0, log: [], dead: new Set() };
  const at = (p, make) => { let o = w.d; const ks = p.split('/'); for (const k of ks.slice(0, -1)) { if (o[k] == null) { if (!make) return [{}, 'x']; o[k] = {}; } o = o[k]; } return [o, ks.at(-1)]; };
  w.fetch = async (u, o = {}) => {
    w.calls++; const J = (x, s = 200) => new Response(JSON.stringify(x), { status: s });
    if (u.includes('oauth2')) return J({ access_token: 'tok', expires_in: 3600 });
    if (o.headers.authorization !== 'Bearer tok') return J({}, 401);
    if (u.includes('fcm.')) { const m = JSON.parse(o.body).message; if (w.dead.has(m.token)) return J({ error: { status: 'NOT_FOUND', details: [{ errorCode: 'UNREGISTERED' }] } }, 404); w.sent.push(m); return J({ name: 'x' }); }
    const p = u.replace('https://db.test/', '').replace('.json', ''), [n, k] = at(p, o.method !== 'GET');
    if (o.method === 'GET') return J(n[k] ?? null);
    if (o.method === 'PUT') n[k] = JSON.parse(o.body);
    if (o.method === 'DELETE') delete n[k];
    if (o.method === 'PATCH') for (const [a, v] of Object.entries(JSON.parse(o.body))) { const [x, y] = at(p + '/' + a, true); if (v === null) delete x[y]; else x[y] = v; }
    return J(null);
  };
  w.go = async now => { w.sent = []; w.calls = 0; await run(env, now, w.fetch, x => w.log.push(x)); return w.sent.map(m => m.token).sort().join(); };
  return w;
}
const ph = (t, k = 'web') => ({ t, k, at: 1 }), all = { start: true, wkt: true, res: true, avail: true };
const base = () => ({
  clubIndex: { mkcc: { status: 'active' }, 'test-ah': { status: 'active' }, gone: { status: 'suspended' } }, pushinfo: { at: T0 },
  clubs: { mkcc: {
    club: { main: { teams: ['1st XI', '2nd XI'], members: [{ id: 'm1', team: '0' }, { id: 'm2', team: '1' }, { id: 'm3', team: 'both' }, { id: 'm4', team: '1' }] } },
    users: { a: { r: 'admin', mid: 'm1' }, b: { r: 'player', mid: 'm2' }, c: { r: 'player', mid: 'm3' }, d: { r: 'removed', mid: 'm4' }, e: { req: true }, f: { ok: true, mid: 'm4' } },
    push: { a: { ...all, wkt: false, d: { p1: ph('A1'), p2: ph('A2') } }, b: { ...all, d: { p: ph('B') } }, c: { ...all, avail: false, d: { p: ph('C', 'ios') } }, d: { ...all, d: { p: ph('D') } }, e: { ...all, d: { p: ph('E') } }, f: { ...all, d: { p: ph('F') } }, boss: { ...all, m: true, d: { p: ph('M') } }, none: { ...all } },
    fixtures: { f1: { date: '2027-06-05', team: '2nd XI', venue: 'Home', opp: 'Banbury', time: '13:00' }, f2: { date: '2027-06-20', team: '1st XI', opp: 'Oxford' }, f3: { date: '2027-06-04', team: '1st XI', opp: 'Played', matchId: 'x' }, old: { date: '2027-05-20', team: '1st XI', opp: 'Old' } },
    avail: { f1: { m2: { v: 'no' } } } } } });
const wk = o => ({ c: 'mkcc', k: 'wkt', m: 'abc', t: 'Wicket! Smith b Khan 12 (20)', b: 'BAN 40-3', by: 'a', at: T0 - 30e3, ...o });

let w = world({ ...base(), pushq: { x: wk() } }), s = await w.go(T0);
chk('a wicket goes to everyone with wickets on, not to those who left or wait for approval', s === 'B,C,F,M', s);
chk('the notice is taken off the queue', !w.d.pushq.x);
const web = w.sent.find(m => m.token === 'B'), ios = w.sent.find(m => m.token === 'C');
chk('a web phone gets data only', !web.notification && web.data.u === '#pn-mkcc__past-abc' && web.webpush.headers.Urgency === 'high', JSON.stringify(web));
chk('a store app phone gets one its phone can draw', ios.notification.title.startsWith('Wicket!') && ios.apns.payload.aps.sound);
s = await w.go(T0 + 60e3); chk('it isn\'t sent again', s === '', s);
w = world({ ...base(), banned: { b: { n: 'B', at: 1 } }, pushq: { x: wk() } }); s = await w.go(T0); chk('someone shut out of the app gets nothing', s === 'C,F,M', s);
w = world({ ...base(), pushq: { x: wk({ at: T0 - 5e3 }) } }); s = await w.go(T0); chk('a new one waits, so a slip can be undone', s === '' && w.d.pushq.x); s = await w.go(T0 + 60e3); chk('and goes next minute', s === 'B,C,F,M', s);
w = world({ ...base(), pushq: { x: wk({ at: T0 - 11 * 60e3 }) } }); s = await w.go(T0); chk('one from a phone that was offline for 10 minutes is dropped', s === '' && !w.d.pushq.x);
w = world({ ...base(), pushq: { x: wk({ k: 'start' }) } }); s = await w.go(T0); chk('match started goes to both of one person\'s phones', s === 'A1,A2,B,C,F,M', s);
w = world({ ...base(), pushq: { x: wk() } }); w.dead.add('B'); s = await w.go(T0); chk('a phone that is gone is forgotten, the others stay', s === 'C,F,M' && !w.d.clubs.mkcc.push.b.d.p && w.d.clubs.mkcc.push.f.d.p);
w = world({ ...base(), pushq: { x: wk({ k: 'test', by: 'a', at: T0 }) } }); s = await w.go(T0); chk('a test goes at once, only to whoever asked', s === 'A1,A2', s);
w = world({ ...base(), pushq: { x: wk({ c: '../x' }), y: { at: T0 }, z: wk({ c: 'nowhere' }) } }); s = await w.go(T0); chk('broken notices are thrown away', s === '' && !Object.keys(w.d.pushq).length, w.log.join());

const askq = { c: 'mkcc', k: 'avail', fx: 'f1', t: 'Are you available?', b: 'x', by: 'a', at: T0 };
w = world({ ...base(), pushq: { q: askq } }); s = await w.go(T0);
chk('asked: only that team, not answered, switch on, still in the club', s === 'F', s); chk('how many were notified is kept for the button', w.d.clubs.mkcc.asked.f1.n === 1 && w.d.clubs.mkcc.asked.f1.at === T0);
w.d.pushq.q = { ...askq, at: T0 + 3600e3 }; s = await w.go(T0 + 3600e3); chk('not again within 6 hours', s === '' && !w.d.pushq.q); w.d.pushq.q = { ...askq, at: T0 + 7 * 3600e3 };
w.d.clubs.mkcc.push.f.d = { p: ph('F') }; s = await w.go(T0 + 7 * 3600e3 + 31 * 60e3 - 31 * 60e3); chk('again after 6', s === 'F', s);
w = world({ ...base(), pushq: { q: { ...askq, fx: 'old' } } }); s = await w.go(T0); chk('never for a fixture that has gone', s === '' && !w.d.pushq.q);

const six = Date.UTC(2027, 5, 1, 17, 0), jan = Date.UTC(2027, 0, 5, 18, 0);
chk('6 pm in the UK, summer and winter', uk(six).h === 18 && uk(jan).h === 18 && uk(six).d === '2027-06-01');
w = world(base()); w.d.clubs['test-ah'] = base().clubs.mkcc; s = await w.go(six - 60e3); chk('nothing before 6 pm', !w.d.pushq && s === '');
await w.go(six); chk('at 6 pm the fixture in 4 days is asked about, not one 19 days off, played or gone, or in a test area', Object.keys(w.d.pushq).join() === 'ask-mkcc-f1', Object.keys(w.d.pushq).join());
s = await w.go(six + 60e3); chk('it goes out the next minute', s === 'F' && /2nd XI v Banbury, Sat,? 5 June? 13:00/.test(w.sent[0].data.b), JSON.stringify(w.sent[0].data));
s = await w.go(six + 120e3); chk('and once only', s === '' && !Object.keys(w.d.pushq).length); await w.go(six + 24 * 3600e3); chk('not the next day either', !Object.keys(w.d.pushq).length);

const big = base(); big.clubs.mkcc.push = {}; big.clubs.mkcc.users = {};
for (let i = 0; i < 130; i++) { const u = 'u' + String(i).padStart(3, '0'); big.clubs.mkcc.push[u] = { ...all, d: { p: ph('T' + i) } }; big.clubs.mkcc.users[u] = { r: 'player' }; }
w = world({ ...big, pushq: { x: wk() } }); const seen = []; let max = 0, mins = 0;
while (w.d.pushq.x && mins < 10) { await w.go(T0 + mins++ * 60e3); seen.push(...w.sent.map(m => m.token)); max = Math.max(max, w.calls); }
chk('130 phones: everyone once, over a few minutes', seen.length === 130 && new Set(seen).size === 130, seen.length + ' in ' + mins + ' min');
chk('never more than Cloudflare\'s 50 calls a run', max <= 50, max);
const c = { teams: ['1st XI', '2nd XI'], members: [{ id: 'a', team: '0' }, { id: 'b', team: '1' }] };
chk('a fixture for no listed team asks the whole squad', unanswered(c, { team: 'Sunday' }, null).size === 2 && unanswered(c, { team: '1st XI' }, null).size === 1);

// events, team selection and calendar links (1.32.1-ah72)
const block = p => /\/\*cs-start[\s\S]*?cs-end\*\//.exec(readFileSync(new URL(p, import.meta.url), 'utf8'))[0];
chk('the app and the sender work out events with the same code', block('../index.html') === block('../tools/push/worker.mjs'));
const evs = () => { const d = base(), k = d.clubs.mkcc; k.club.main.members.push({ id: 'j1', name: 'Sam Hill', team: '1' }, { id: 'm5', team: '1' }); k.jflags = { x: { g: 'g', mid: 'j1' } }; k.users.g = { r: 'player' }; k.users.n = { r: 'player', mid: 'm5' }; k.push.g = { ...all, d: { p: ph('G') } }; k.push.n = { ...all, sel: false, d: { p: ph('N') } };
  k.events = { e1: { k: 'nets', title: 'Winter nets', date: '2027-06-04', time: '18:00', who: '1', at: 1 }, e2: { k: 'training', title: 'Colts', date: '2027-06-03', who: 'jun', at: 1 }, e3: { k: 'social', title: 'Quiz', date: '2027-06-03', who: 'all', off: true, at: 1 }, f1: { k: 'match', meet: '12:00', place: 'Campbell Park', at: 1 } }; return d; };
const sq = o => ({ c: 'mkcc', k: 'ev', fx: 'e1', t: 'Changed: Winter nets', b: 'x', by: 'a', at: T0 - 30e3, ...o });
w = world({ ...evs(), pushq: { q: sq() } }); s = await w.go(T0);
chk('a changed event: those it is for and a junior\'s guardian, not who switched it off', s === 'B,C,F,G', s); chk('it opens the event', w.sent[0].data.u === '#pn-mkcc__event-e1');
w = world({ ...evs(), pushq: { q: sq() } }); w.d.clubs.mkcc.avail.e1 = { m2: { v: 'no', at: 2 } }; w.d.clubs.mkcc.away = { m3: { z: { f: '2027-06-01', t: '2027-06-09', at: 5 } } }; s = await w.go(T0); chk('not those who said No or are away', s === 'F,G', s);
w = world({ ...evs(), pushq: { q: sq({ fx: 'e2' }) } }); s = await w.go(T0); chk('a juniors\' session: guardians only', s === 'G', s);
w = world({ ...evs(), pushq: { q: sq({ k: 'sel', fx: 'f1', t: "You're in the team", b: 'MKCC 2nd XI v Banbury' }) } }); Object.assign(w.d.clubs.mkcc, { xi: { f1: { p: { m4: { o: 1 }, j1: { o: 2 } } } }, avail: { f1: { m1: { v: 'yes', at: 1 }, m2: { v: 'no', at: 1 }, m3: { v: 'yesh', at: 1 } } } });
s = await w.go(T0); const say = Object.fromEntries(w.sent.map(m => [m.token, m.data ? m.data.t : m.notification.title]));
chk('team published: picked, available but not picked, and a picked junior\'s guardian, each in their own words', s === 'A1,A2,C,F,G' && say.F === "You're in the team" && say.A1 === 'The team is picked' && say.G === 'Sam is in the team', JSON.stringify(say));
w = world({ ...evs(), pushq: { q: sq({ k: 'sel', fx: 'f1' }) } }); s = await w.go(T0); chk('taken down before it went out: nobody told', s === '' && !w.d.pushq.q);
w = world({ ...evs(), pushq: { q: { ...askq, fx: 'e3' } } }); s = await w.go(T0); chk('nobody is asked about a cancelled event', s === '' && !w.d.pushq.q);
w = world(evs()); w.d.clubs.mkcc.away = { m4: { z: { f: '2027-06-01', t: '2027-06-09', at: 5 } } }; await w.go(six); chk('6 pm: nets are asked about too, not juniors\' or cancelled ones', Object.keys(w.d.pushq).sort().join() === 'ask-mkcc-e1,ask-mkcc-f1', Object.keys(w.d.pushq).join());
s = await w.go(six + 60e3); chk('someone away is not asked', s === 'B,N,N', s); chk('and it names the nets', w.sent.some(m => /^Winter nets, Fri,? 4 June? 18:00$/.test(m.data.b)));
const K = 'a'.repeat(32), cal = async (d, p, e = {}) => { const w = world(d); return calendar({ ...env, ...e }, T0, p, w.fetch); }, cd = () => { const d = evs(); d.clubs.mkcc.cals = { b: { k: K, at: 1 }, d: { k: K, at: 1 }, g: { k: K, at: 1 }, boss: { k: K, at: 1, m: true } }; return d; };
let x = await cal(cd(), '/cal/mkcc/b/' + K + '.ics');
chk('my calendar: nets for my team, cancelled social marked, not the match I said No to, nor juniors', /SUMMARY:Winter nets/.test(x) && /DTSTART;TZID=Europe\/London:20270604T180000/.test(x) && /Cancelled: Quiz/.test(x) && !/Banbury|Colts/.test(x), x);
x = await cal(cd(), '/cal/mkcc/g/' + K + '.ics'); chk('a guardian\'s calendar has their junior\'s, with meet time and place', /Colts/.test(x) && /LOCATION:Campbell Park/.test(x) && /Meet at 12:00/.test(x), x);
x = await cal(cd(), '/cal/mkcc/boss/' + K + '.ics'); chk('a Master\'s works', /Oxford/.test(x));
for (const [n, p, f] of [['wrong secret', '/cal/mkcc/b/' + 'b'.repeat(32) + '.ics'], ['removed', '/cal/mkcc/d/' + K + '.ics'], ['no link', '/cal/mkcc/a/' + K + '.ics'], ['odd address', '/cal/../b/' + K + '.ics'], ['shut out', '/cal/mkcc/b/' + K + '.ics', d => { d.banned = { b: { at: 1 } }; }], ['club suspended', '/cal/mkcc/b/' + K + '.ics', d => { d.clubIndex.mkcc.status = 'suspended'; }]]) { const d = cd(); if (f) f(d); chk('no calendar: ' + n, await cal(d, p) === null); }
w = world(evs()); await run({ ...env, PUBLIC_URL: 'https://push.test/' }, T0, w.fetch, () => {}); chk('the app is told where calendar links live', w.d.pushinfo.cal === 'https://push.test');
console.log(fails ? fails + ' FAILED' : '[]'); process.exit(fails ? 1 : 0);

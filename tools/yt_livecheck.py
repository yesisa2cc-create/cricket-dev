"""Read-only: what the Dev database shows for last night's nets (20 Dec)."""
import os, re, sys, json, datetime
sys.path.insert(0, os.path.dirname(__file__))
import yt_schedule as Y
cfg = open(os.path.join(os.path.dirname(__file__), '..', 'config.js')).read()
fb = Y.Firebase(re.search(r'databaseURL\s*:\s*["\']([^"\']+)', cfg).group(1), os.environ['FIREBASE_SERVICE_ACCOUNT'])
B = 'clubs/mkcc/'
T = lambda ms: datetime.datetime.utcfromtimestamp(ms / 1000).strftime('%d %b %H:%M:%S') if isinstance(ms, (int, float)) and ms > 1e12 else ms
for ch in ('current', 'ch2'):
    L = fb.get(B + 'live/' + ch) or {}
    print('LIVE', ch, json.dumps({k: (T(v) if k in ('streamStart', 'netsEnd', 'card5', 'at') else v) for k, v in L.items() if k != 'theme'}))
N = fb.get(B + 'nets') or {}
for k, n in sorted(N.items(), key=lambda x: (x[1] or {}).get('created', 0))[-6:]:
    ev = n.get('ev') or []
    ev = ev if isinstance(ev, list) else list(ev.values())
    ev = [e for e in ev if e]
    print('NETS', k, '|', n.get('title'), '| created', T(n.get('created')), '| ended', T(n.get('ended')), '| ch', n.get('ch'), '| events', len(ev))
    for e in ev[:12]:
        print('    ', T(e.get('t')), json.dumps({a: b for a, b in e.items() if a != 't'})[:160])
    if len(ev) > 12: print('     ... last', T(ev[-1].get('t')), json.dumps(ev[-1])[:160])
print('USERS settings ch?', json.dumps(fb.get(B + 'settings/stream') or {})[:300])

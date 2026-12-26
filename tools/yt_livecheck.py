"""Read only: where old (Play-Cricket) statistics are in the Dev database."""
import os, re, sys, json
sys.path.insert(0, os.path.dirname(__file__))
import yt_schedule as Y
cfg = open(os.path.join(os.path.dirname(__file__), '..', 'config.js')).read()
fb = Y.Firebase(re.search(r'databaseURL\s*:\s*["\']([^"\']+)', cfg).group(1), os.environ['FIREBASE_SERVICE_ACCOUNT'])
top = Y.http('GET', fb.url + '/.json?shallow=true', headers=fb.h) or {}
print('TOP', sorted(top))
clubs = Y.http('GET', fb.url + '/clubs.json?shallow=true', headers=fb.h) or {}
print('CLUBS', sorted(clubs))
for c in sorted(clubs):
    keys = Y.http('GET', fb.url + '/clubs/%s.json?shallow=true' % c, headers=fb.h) or {}
    out = {}
    for k in ('hist', 'oldstats'):
        if k in keys:
            sub = Y.http('GET', fb.url + '/clubs/%s/%s.json?shallow=true' % (c, k), headers=fb.h) or {}
            out[k] = {s: len(json.dumps(fb.get('clubs/%s/%s/%s' % (c, k, s)) or '')) for s in sub}
    mem = ((fb.get('clubs/%s/club/main' % c) or {}).get('members')) or []
    if isinstance(mem, dict): mem = list(mem.values())
    nb = [m.get('name') for m in mem if isinstance(m, dict) and m.get('base')]
    cards = fb.get('clubs/%s/cards' % c) or {}
    ncs = [k for k, v in cards.items() if isinstance(v, dict) and isinstance(v.get('m'), dict) and v['m'].get('s')]
    print('CLUB', c, 'keys', sorted(keys), '| members with starting figures', len(nb), nb[:40], '| cards with published stats', len(ncs), '| old', json.dumps(out)[:600])
for k in ('hist', 'oldstats'):
    if k in top: print('TOPLEVEL', k, list((Y.http('GET', fb.url + '/%s.json?shallow=true' % k, headers=fb.h) or {}).keys())[:20])

"""Set up the four developers' test areas from the real Dev club, the same way the app's button does
(TA_COPY / TA_CLEAR read from index.html on main), and prove the Dev club is unchanged (fingerprint before/after)."""
import os, re, sys, json, hashlib, time, urllib.request
sys.path.insert(0, os.path.dirname(__file__))
import yt_schedule as Y
cfg = open(os.path.join(os.path.dirname(__file__), '..', 'config.js')).read()
fb = Y.Firebase(re.search(r'databaseURL\s*:\s*["\']([^"\']+)', cfg).group(1), os.environ['FIREBASE_SERVICE_ACCOUNT'])
app = urllib.request.urlopen('https://raw.githubusercontent.com/yesisa2cc-create/cricket-dev/main/index.html').read().decode()
lst = lambda n: re.findall(r"'([^']+)'", re.search(r"const %s=\[(.*?)\];" % n, app).group(1))
COPY, CLEAR = lst('TA_COPY'), lst('TA_CLEAR')
print('COPY', COPY); print('CLEAR', CLEAR)
fp = lambda: hashlib.sha256(json.dumps(fb.get('clubs/mkcc'), sort_keys=True).encode()).hexdigest()[:16]
fpi = lambda: hashlib.sha256(json.dumps(fb.get('clubIndex/mkcc'), sort_keys=True).encode()).hexdigest()[:16]
b, bi = fp(), fpi(); print('DEV CLUB fingerprint before', b, bi)
src = fb.get('clubIndex/mkcc') or {}
TEAM = {'ai': 'Aamir', 'ah': 'Ahsan', 'hk': 'Hassan', 'ma': 'Muhammad Ali'}
for ini, name in TEAM.items():
    c = 'test-' + ini
    if (fb.get('clubIndex/' + c) or {}).get('test'): print('AREA', c, 'already set up, left as it is'); continue
    fb.put('clubIndex/' + c, {'name': 'Test area · ' + name, 'short': str(src.get('short') or 'MKCC')[:8], 'status': 'active', 'by': 'setup', 'email': 'set up by Claude for ' + name, 'at': int(time.time() * 1000), 'test': True, 'from': 'mkcc'})
    for p in CLEAR: fb.delete('clubs/%s/%s' % (c, p))
    n = 0
    for p in COPY:
        v = fb.get('clubs/mkcc/' + p)
        if v and p == 'fixtures':
            for f in v.values():
                if isinstance(f, dict): f.pop('matchId', None)
        if v is None: fb.delete('clubs/%s/%s' % (c, p))
        else: fb.put('clubs/%s/%s' % (c, p), v); n += 1
    got = fb.get('clubs/' + c) or {}
    print('AREA', c, 'set up:', n, 'parts copied; has squad:', bool((got.get('club') or {}).get('main')), '| fixtures:', len(got.get('fixtures') or {}), '| no matches/users/profiles/juniors/memb:', not any(got.get(k) for k in ('matches', 'users', 'profiles', 'juniors', 'memb')))
a, ai = fp(), fpi(); print('DEV CLUB fingerprint after ', a, ai, '| UNCHANGED' if (a, ai) == (b, bi) else '| CHANGED!')
for u in ('https://yesisa2cc-create.github.io/cricket-dev/', 'https://yesisa2cc-create.github.io/cricket-dev/p/ai/'):
    h = urllib.request.urlopen(u + '?x=ta2').read().decode('utf-8', 'replace'); m = re.search(r'window\.PREVIEW_CLUB="[^"]*"', h)
    print('PAGE', u, (re.search(r'Version [0-9a-z.\-]+', h) or [''])[0], '| set:', m.group(0) if m else 'none', '|', (re.search(r'PREVIEW · [^<]*', h) or [''])[0][:110])

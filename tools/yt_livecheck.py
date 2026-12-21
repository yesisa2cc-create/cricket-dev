"""Read-only: a filled-in fixtures grid from last season (league archive / Internet Archive)."""
import re, urllib.request, os, gzip, base64, glob
def get(u):
    req = urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0 (Pavilion fixtures check)'})
    return urllib.request.urlopen(req, timeout=60).read().decode('utf-8', 'replace')
os.makedirs('out', exist_ok=True)
B = 'https://www.cherwellcricketleague.com/'
try:
    a = get(B + 'archive.php'); open('out/archive.html', 'w').write(a)
    print('ARCHIVE LINKS', sorted(set(l for l in re.findall(r'href="([^"]+)"', a) if re.search(r'fix|old|year|season', l, re.I)))[:40])
except Exception as e: print('ERR archive', e)
for d in ('59', '55', '57'):
    for ts in ('20260601', '20260715', '20250701'):
        u = 'https://web.archive.org/web/%sid_/https://www.cherwellcricketleague.com/fixtures.php?DivisionID=%s' % (ts, d)
        try:
            x = get(u); n = len(re.findall(r'\d{1,2}/\d{1,2}', x))
            print('WAYBACK', d, ts, len(x), 'date-like:', n, re.search(r'(20\d\d) Fixtures for Division [0-9A-Z]+', x).group(0) if re.search(r'(20\d\d) Fixtures for Division', x) else '')
            if n > 5: open('out/wb_%s_%s.html' % (d, ts), 'w').write(x); break
        except Exception as e: print('ERR wayback', d, ts, str(e)[:80])
for f in sorted(glob.glob('out/wb_*.html')) + ['out/archive.html']:
    if not os.path.exists(f): continue
    b = base64.b64encode(gzip.compress(open(f, 'rb').read())).decode()
    for i in range(0, len(b), 3000): print('B64|%s|%d|%s' % (os.path.basename(f), i, b[i:i+3000]))

"""Read-only: save raw HTML of MKCC's division fixtures pages and club results page."""
import re, urllib.request, os
B = 'https://www.cherwellcricketleague.com/'
def get(p):
    req = urllib.request.Request(B + p, headers={'User-Agent': 'Mozilla/5.0 (Pavilion fixtures check)'})
    return urllib.request.urlopen(req, timeout=30).read().decode('utf-8', 'replace')
os.makedirs('out', exist_ok=True)
for p in ('fixtures.php?DivisionID=55', 'fixtures.php?DivisionID=59', 'club_results.php?ClubID=154', 'fixtures.php?DivisionID=1'):
    try:
        x = get(p); open('out/' + re.sub(r'\W+', '_', p) + '.html', 'w').write(x); print('SAVED', p, len(x))
    except Exception as e: print('ERR', p, e)
import gzip, base64, glob
for f in sorted(glob.glob('out/*.html')):
    b = base64.b64encode(gzip.compress(open(f, 'rb').read())).decode()
    for i in range(0, len(b), 3000): print('B64|%s|%d|%s' % (os.path.basename(f), i, b[i:i+3000]))

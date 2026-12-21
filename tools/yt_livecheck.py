"""Read-only: find the Cherwell League fixtures pages for MKCC and save raw HTML samples."""
import re, urllib.request, os
B = 'https://www.cherwellcricketleague.com/'
def get(p):
    req = urllib.request.Request(B + p, headers={'User-Agent': 'Mozilla/5.0 (Pavilion fixtures check)'})
    return urllib.request.urlopen(req, timeout=30).read().decode('utf-8', 'replace')
os.makedirs('out', exist_ok=True)
h = get('clubdetails.php?ClubID=154'); open('out/club.html', 'w').write(h)
links = sorted(set(re.findall(r'href="([^"]+)"', h)))
print('CLUB LINKS', [l for l in links if re.search(r'fix|match|result|team|div|league', l, re.I)][:60])
h2 = get('index.php'); links2 = sorted(set(re.findall(r'href="([^"]+)"', h2)))
print('HOME LINKS', [l for l in links2 if re.search(r'fix|match|result', l, re.I)][:40])
for p in [l for l in links + links2 if re.search(r'fix', l, re.I)][:6]:
    try:
        x = get(p.lstrip('/')); fn = 'out/' + re.sub(r'\W+', '_', p)[:60] + '.html'; open(fn, 'w').write(x)
        print('SAVED', p, len(x))
    except Exception as e: print('ERR', p, e)

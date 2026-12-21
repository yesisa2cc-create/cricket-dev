"""Read-only: calendar and form-guide pages (fixture formats)."""
import re, urllib.request, os, gzip, base64
def get(u):
    req = urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0 (Pavilion fixtures check)'})
    return urllib.request.urlopen(req, timeout=60).read().decode('utf-8', 'replace')
B = 'https://www.cherwellcricketleague.com/'
os.makedirs('out', exist_ok=True)
for p in ('calendar_new.php', 'calendar_new.php?ClubID=154', 'formguide.php', 'hist_divs.php'):
    try:
        x = get(B + p); f = 'out/' + re.sub(r'\W+', '_', p) + '.html'; open(f, 'w').write(x)
        print('PAGE', p, len(x), 'dates', len(re.findall(r'\d{1,2}/\d{1,2}/\d{2,4}', x)), sorted(set(re.findall(r'[a-z_]+\.php\?[A-Za-z]+=', x)))[:15])
        b = base64.b64encode(gzip.compress(x.encode())).decode()
        for i in range(0, len(b), 3000): print('B64|%s|%d|%s' % (os.path.basename(f), i, b[i:i+3000]))
    except Exception as e: print('ERR', p, e)

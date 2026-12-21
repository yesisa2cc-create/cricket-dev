"""Read-only: does the real relay pass the league fixtures and club pages?"""
import urllib.request, urllib.parse, re
R = 'https://pc-relay.yesisa2-cc.workers.dev/?u='
for p in ('fixtures.php?DivisionID=59', 'fixtures.php?DivisionID=55', 'clubdetails.php?ClubID=154', 'leaguetable.php?DivisionID=59'):
    u = R + urllib.parse.quote('https://www.cherwellcricketleague.com/' + p, safe='')
    try:
        req = urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0', 'Origin': 'https://yesisa2cc-create.github.io'})
        r = urllib.request.urlopen(req, timeout=40); t = r.read().decode('utf-8', 'replace')
        print('RELAY', p, r.status, len(t), 'cors=', r.headers.get('Access-Control-Allow-Origin'), '|', (re.search(r'20\d\d Fixtures for Division \w+', t) or re.search(r'"error"\s*:\s*"[^"]*"', t) or [''])[0] if not isinstance(re.search(r'x', ''), type(None)) else '', t[:120].replace('\n', ' ') if t.lstrip().startswith('{') else (re.search(r'20\d\d Fixtures for Division \w+|Captains', t).group(0) if re.search(r'20\d\d Fixtures for Division \w+|Captains', t) else 'html'))
    except Exception as e: print('RELAY', p, 'ERR', e)

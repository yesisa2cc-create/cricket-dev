import urllib.request, re
for u in ('https://yesisa2cc-create.github.io/cricket-dev/', 'https://yesisa2cc-create.github.io/cricket-dev/p/ai/', 'https://yesisa2cc-create.github.io/cricket-dev/p/'):
    h = urllib.request.urlopen(u + '?x=ta1').read().decode('utf-8', 'replace')
    m = re.search(r'window\.PREVIEW_CLUB="[^"]*"', h)
    print('PAGE', u, (re.search(r'Version [0-9a-z.\-]+', h) or [''])[0], '| set:', m.group(0) if m else 'none', '| strip:', (re.search(r'PREVIEW · [^<]*', h) or [''])[0][:120], '|', 'own test area' in h)

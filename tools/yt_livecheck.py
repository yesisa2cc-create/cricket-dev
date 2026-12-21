import urllib.request
for u in ('https://yesisa2cc-create.github.io/cricket-dev/p/', 'https://yesisa2cc-create.github.io/cricket-dev/p/ai/', 'https://yesisa2cc-create.github.io/cricket-dev/p/ah/', 'https://yesisa2cc-create.github.io/cricket-dev/'):
    try:
        r = urllib.request.urlopen(u + '?x=pv'); h = r.read().decode('utf-8', 'replace')
        import re; print('PAGE', u, r.status, (re.search(r'Version [0-9a-z.\-]+', h) or [''])[0], 'PREVIEW' in h, h[:0])
    except Exception as e: print('PAGE', u, 'ERR', e)

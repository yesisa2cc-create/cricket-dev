import urllib.request, re
for u in ('https://yesisa2cc-create.github.io/cricket-dev/', 'https://yesisa2cc-create.github.io/cricket-dev/p/', 'https://yesisa2cc-create.github.io/cricket-dev/p/ai/', 'https://yesisa2cc-create.github.io/cricket-dev/p/ah/', 'https://yesisa2cc-create.github.io/cricket-dev/p/hk/', 'https://yesisa2cc-create.github.io/cricket-dev/p/ma/', 'https://yesisa2cc-create.github.io/cricket-dev/live/', 'https://yesisa2cc-create.github.io/cricket-dev/config.js', 'https://yesisa2cc-create.github.io/cricket-dev/p/ai/config.js'):
    try:
        r = urllib.request.urlopen(u + ('?x=pv2' if not u.endswith('.js') else '')); h = r.read().decode('utf-8', 'replace')
        print('PAGE', u, r.status, len(h), (re.search(r'Version [0-9a-z.\-]+', h) or [''])[0], 'PREVIEW' if 'PREVIEW' in h else '', 'APP_ENV=dev' if "APP_ENV='dev'" in h or 'APP_ENV="dev"' in h else '', re.sub(r'<[^>]+>', ' ', h)[:160].replace('\n', ' ') if '/p/' in u and u.endswith('/p/') else '')
    except Exception as e: print('PAGE', u, 'ERR', e)

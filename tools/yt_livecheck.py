import urllib.request, re
for u in ('https://yesisa2cc-create.github.io/cricket-dev/p/ah/', 'https://yesisa2cc-create.github.io/cricket-dev/config.js', 'https://yesisa2cc-create.github.io/cricket-dev/p/ai/config.js', 'https://yesisa2cc-create.github.io/cricket-dev/live/'):
    h = urllib.request.urlopen(u).read().decode()
    print('CHECK', u, '| mkcc-dev' if 'mkcc-dev' in h else '', '| APP_ENV dev' if re.search(r"APP_ENV\s*=\s*['\"]dev", h) else '', '|', re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', h))[:140] if u.endswith('/') else '')

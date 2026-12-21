import urllib.request, re
h = urllib.request.urlopen('https://yesisa2cc-create.github.io/cricket-dev/?x=fx32').read().decode()
print('DEPLOYED', re.search(r'Version [0-9a-z.\-]+', h).group(0), '| import buttons:', 'data-a="fximport"' in h, 'data-fxcsv' in h)

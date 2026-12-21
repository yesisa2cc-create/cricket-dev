"""Read-only: club page HTML for tests."""
import urllib.request, gzip, base64
req = urllib.request.Request('https://www.cherwellcricketleague.com/clubdetails.php?ClubID=154', headers={'User-Agent': 'Mozilla/5.0 (Pavilion fixtures check)'})
x = urllib.request.urlopen(req, timeout=60).read()
b = base64.b64encode(gzip.compress(x)).decode()
for i in range(0, len(b), 3000): print('B64|club.html|%d|%s' % (i, b[i:i+3000]))

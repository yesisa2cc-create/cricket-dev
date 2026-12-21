"""Read-only: Dev database live/ch2 + latest nets, then open the real Dev overlay (CH1, CH2) in Chrome."""
import os, re, sys, json, datetime, asyncio, urllib.request
sys.path.insert(0, os.path.dirname(__file__))
import yt_schedule as Y
cfg = open(os.path.join(os.path.dirname(__file__), '..', 'config.js')).read()
fb = Y.Firebase(re.search(r'databaseURL\s*:\s*["\']([^"\']+)', cfg).group(1), os.environ['FIREBASE_SERVICE_ACCOUNT'])
B = 'clubs/mkcc/'
T = lambda ms: datetime.datetime.utcfromtimestamp(ms / 1000).strftime('%d %b %H:%M:%S') if isinstance(ms, (int, float)) and ms > 1e12 else ms
for ch in ('current', 'ch2'):
    L = fb.get(B + 'live/' + ch) or {}
    print('LIVE', ch, '=', json.dumps({k: T(v) if isinstance(v, (int, float)) else v for k, v in L.items() if k != 'theme'}).replace('{', '(').replace('}', ')'))
N = fb.get(B + 'nets') or {}
for k, n in sorted(N.items(), key=lambda x: (x[1] or {}).get('created', 0))[-5:]:
    ev = n.get('ev') or []; ev = [e for e in (ev if isinstance(ev, list) else list(ev.values())) if e]
    print('NETS', k, '|', n.get('title'), '| created', T(n.get('created')), '| ended', T(n.get('ended')), '| events', len(ev), '|', ' ; '.join('%s %s' % (e.get('k'), e.get('name') or e.get('r', '')) for e in ev[:8]))
site = 'https://yesisa2cc-create.github.io/cricket-dev/'
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for q in ('?ov=1&ch=2&v=2', '?ov=1&v=2'):
            pg = await (await b.new_context(viewport={'width': 1280, 'height': 720})).new_page()
            await pg.goto(site + q + '#overlay'); await pg.wait_for_timeout(8000)
            print('OVERLAY', q, '|', (await pg.evaluate("document.body.innerText")).replace(chr(10), ' / ')[:200])
        await b.close()
asyncio.run(main())

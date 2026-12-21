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
for k, n in sorted(N.items(), key=lambda x: (x[1] or {}).get('created', 0))[-3:]:
    ev = n.get('ev') or []; ev = [e for e in (ev if isinstance(ev, list) else list(ev.values())) if e]
    print('NETS', k, '|', n.get('title'), '| created', T(n.get('created')), '| ended', T(n.get('ended')), '| events', len(ev), '|', ' ; '.join('%s %s' % (e.get('k'), e.get('name') or e.get('r', '')) for e in ev[:8]))
site = 'https://yesisa2cc-create.github.io/cricket-dev/'
html = urllib.request.urlopen(site + '?nocache=1').read().decode()
print('DEPLOYED', re.search(r'Version [0-9a-z.\-]+', html).group(0))
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for q in ('?ov=1&ch=2', '?ov=1'):
            pg = await (await b.new_context(viewport={'width': 1280, 'height': 720})).new_page(); errs, logs = [], []
            pg.on('pageerror', lambda e: errs.append(str(e))); pg.on('console', lambda m: logs.append(m.type + ': ' + m.text) if m.type in ('error', 'warning') else None)
            await pg.goto(site + q + '#overlay'); await pg.wait_for_timeout(9000)
            r = await pg.evaluate("""()=>({view: typeof view!=='undefined'?view:'?', idle: !!(document.querySelector('#ovidle')&&document.querySelector('#ovidle').classList.contains('show')),
                bar: (document.querySelector('#bar')||{}).className, txt: ((document.querySelector('#bar')||{}).innerText||'').slice(0,100),
                live: (typeof live!=='undefined')?JSON.stringify(live).slice(0,250):'?', netsOn: (typeof netsOn==='function')?netsOn():'?', NETS: (typeof NETS!=='undefined'&&NETS)?(NETS.id+' ev='+(NETS.ev||[]).length):String(typeof NETS!=='undefined'?NETS:'?'),
                body: document.body.innerText.slice(0,200)})""")
            print('OVERLAY', q, json.dumps(r).replace('{', '(').replace('}', ')'))
            print('   errors', errs[:5], 'console', logs[:6])
            await pg.screenshot(path='ov%s.png' % ('2' if 'ch=2' in q else '1'))
        await b.close()
asyncio.run(main())

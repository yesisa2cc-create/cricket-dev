"""Read only, after Ahsan's ah58 merge: what's waiting on each key, the scheduler's records, and the real Dev overlays."""
import os, re, sys, json, asyncio
sys.path.insert(0, os.path.dirname(__file__))
import yt_schedule as Y
yt = Y.YouTube()
cfg = open(os.path.join(os.path.dirname(__file__), '..', 'config.js')).read()
fb = Y.Firebase(re.search(r'databaseURL\s*:\s*["\']([^"\']+)', cfg).group(1), os.environ['FIREBASE_SERVICE_ACCOUNT'])
B = 'clubs/mkcc/'
rs = fb.get(B + 'ytsched') or {}
for k in ('_run', '_ready', '_ready1'): print('REC', k, json.dumps(rs.get(k))[:260])
print('YTSB', json.dumps(fb.get(B + 'settings/ytsb')))
for name, sid in yt.keys().items():
    print('ONKEY', name, [(b['vid'], b['lc'], b['title'], 'auto' if b['auto'] else 'NOAUTO', 'STOP' if b['stop'] else 'nostop') for b in yt.on_key(sid)])
r = yt.call('GET', 'liveBroadcasts', {'part': 'snippet,status', 'broadcastStatus': 'upcoming', 'broadcastType': 'all', 'maxResults': 50})
for b in r.get('items', []): print('BC', b['id'], '|', b['snippet']['title'], '|', b['status']['privacyStatus'])
from playwright.async_api import async_playwright
async def ov():
    async with async_playwright() as p:
        br = await p.chromium.launch()
        for name, url in (('CH2', 'https://yesisa2cc-create.github.io/cricket-dev/?ov=1&ch=2&v=2#overlay'), ('CH1', 'https://yesisa2cc-create.github.io/cricket-dev/?ov=1&v=2#overlay'),
                          ('APP', 'https://yesisa2cc-create.github.io/cricket-dev/'), ('WATCH', 'https://yesisa2cc-create.github.io/cricket-dev/live')):
            pg = await br.new_page(viewport={'width': 1280 if name.startswith('CH') else 400, 'height': 720 if name.startswith('CH') else 850}); errs = []
            pg.on('pageerror', lambda e: errs.append(str(e)[:200]))
            await pg.goto(url, wait_until='networkidle'); await pg.wait_for_timeout(6000)
            info = await pg.evaluate("""()=>({ver:(document.body.innerText.match(/Version [0-9.]+-?[a-z]*[0-9]*/)||[''])[0],
              errbar:(document.getElementById('errbar')||{}).textContent||'',text:document.body.innerText.replace(/\\s+/g,' ').slice(0,220)})""")
            print('PAGE', name, json.dumps(info), 'errors', errs)
        await br.close()
asyncio.run(ov())

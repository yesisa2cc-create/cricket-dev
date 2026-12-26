"""Nets on YouTube (1.32.1-ai36): schedule a nets stream from the app. The card on the Nets page and
on Scheduled streams saves ytnets/<id> {date, time, ch, priv, title, at, by}; Channel 2 and Public to
start with; a past time, a clash on the same channel and a bad date are refused; the plan's state comes
from the scheduler's ytsched/nt-<id> record; Cancel (tap twice) removes it; hidden without the stream
permission; the Nets page and a session in progress are untouched; Help has the FAQ and What's new line."""
import asyncio, json, os, pathlib, time, datetime
from playwright.async_api import async_playwright
HERE = pathlib.Path(__file__).resolve().parent
U = (HERE / '_build' / 'index.html').as_uri()
CHROME = os.environ.get('CHROME', '/usr/bin/google-chrome')
os.chdir(HERE / '_build')
now = int(time.time() * 1000)
club = {'main': {'name': 'Milton Keynes CC', 'short': 'MKCC', 'teams': ['1st XI', '2nd XI'], 'members': []}}
day = lambda n: (datetime.date.today() + datetime.timedelta(days=n)).isoformat()
fails = []
def chk(n, ok):
    print(n, bool(ok))
    if not ok: fails.append(n)
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path=CHROME)
        ctx = await b.new_context(viewport={'width': 400, 'height': 900}); pg = await ctx.new_page(); errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        async def load(d, view, role=None):
            await pg.goto(U + '#home')
            await pg.evaluate("localStorage.clear();sessionStorage.clear();localStorage.setItem('mockdb',%s)" % json.dumps(json.dumps(d)))
            if role: await pg.evaluate("localStorage.setItem('mockrole',%s)" % json.dumps(role))
            await pg.goto(U + '#' + view); await pg.reload(); await pg.wait_for_timeout(1000)
            return await pg.evaluate("(document.querySelector('#ytnets')||{}).innerText||''")
        async def saved():
            s = await pg.evaluate("JSON.parse(localStorage.getItem('mockdb'))")
            return ((s.get('clubs') or {}).get('mkcc') or s).get('ytnets') or {}
        async def toast(): return await pg.evaluate("[...document.querySelectorAll('.toast,#toast')].map(x=>x.innerText).join(' ')")
        t = await load({'club': club}, 'nets')
        chk('Nets page: Nets on YouTube card', 'Nets on YouTube' in t and 'Schedule nets stream' in t)
        chk('...Channel 2 and Public picked to start with', await pg.evaluate("document.querySelector('#ytn_ch').value==='2'&&document.querySelector('#ytn_priv').value==='public'"))
        chk('...date today (or tomorrow late at night), a start time filled in', await pg.evaluate("/^\\d{4}-\\d\\d-\\d\\d$/.test(document.querySelector('#ytn_date').value)&&/^\\d\\d:\\d\\d$/.test(document.querySelector('#ytn_time').value)"))
        chk('...start nets session form still there', await pg.evaluate("!!document.querySelector('[data-a=ntstart]')"))
        await pg.screenshot(path='yt_nets_card.png', full_page=True)
        await pg.fill('#ytn_date', day(1)); await pg.fill('#ytn_time', '21:00'); await pg.fill('#ytn_title', 'Winter nets')
        await pg.click('[data-a=ytnetsave]'); await pg.wait_for_timeout(700)
        sv = await saved(); n = list(sv.values())
        chk('Schedule: saved once, Channel 2, Public, 9pm tomorrow, name, who and when', len(n) == 1 and n[0]['ch'] == 2 and n[0]['priv'] == 'public'
            and n[0]['date'] == day(1) and n[0]['time'] == '21:00' and n[0]['title'] == 'Winter nets' and isinstance(n[0]['at'], int) and isinstance(n[0]['by'], str))
        chk('...id the rules accept', all(__import__('re').match(r'^[A-Za-z0-9_-]{1,30}$', k) for k in sv))
        t = await pg.evaluate("document.querySelector('#ytnets').innerText")
        chk('...listed, waiting for the next check, with Cancel', 'Channel 2' in t and 'Winter nets' in t and 'Waiting for the next check' in t and 'Cancel' in t)
        await pg.fill('#ytn_date', day(1)); await pg.fill('#ytn_time', '22:30'); await pg.click('[data-a=ytnetsave]'); await pg.wait_for_timeout(500)
        chk('same channel within 3 hours: refused', len(await saved()) == 1 and 'already a nets stream' in await toast())
        await pg.fill('#ytn_date', day(1)); await pg.fill('#ytn_time', '22:30'); await pg.select_option('#ytn_ch', '1'); await pg.select_option('#ytn_priv', 'unlisted')
        await pg.click('[data-a=ytnetsave]'); await pg.wait_for_timeout(500)
        sv = await saved()
        chk('...other channel at the same time: fine (Channel 1, Unlisted, no name)', len(sv) == 2 and any(x['ch'] == 1 and x['priv'] == 'unlisted' and 'title' not in x for x in sv.values()))
        await pg.fill('#ytn_date', day(-1)); await pg.fill('#ytn_time', '20:00'); await pg.click('[data-a=ytnetsave]'); await pg.wait_for_timeout(500)
        chk('a time that has passed: refused', len(await saved()) == 2 and 'has passed' in await toast())
        await pg.fill('#ytn_date', day(90)); await pg.click('[data-a=ytnetsave]'); await pg.wait_for_timeout(500)
        chk('more than 60 days ahead: refused', len(await saved()) == 2)
        # state from the scheduler
        k = [k for k, x in sv.items() if x['ch'] == 2][0]
        d = {'club': club, 'ytnets': sv, 'ytsched': {'nt-' + k: {'vid': 'nv1', 'url': 'https://youtube.com/live/nv1', 'st': 'upcoming', 'kind': 'nets', 'ch': 2,
             'title': '🏏 Winter nets', 'start': now + 86400e3, 'priv': 'public'}}}
        t = await load(d, 'ytstreams')
        chk('Scheduled streams page: card there too, made on YouTube with the link', 'Nets on YouTube' in t and 'On YouTube' in t and 'youtube.com/live/nv1' in t)
        whole = await pg.evaluate("document.querySelector('#app').innerText")
        chk('...also in Coming up', 'Winter nets' in whole.split('Coming up')[1])
        await pg.screenshot(path='yt_nets_streams.png', full_page=True)
        await pg.evaluate("firebase.database().ref('clubs/mkcc/ytsched/nt-%s/st').set('live')" % k); await pg.wait_for_timeout(600)
        chk('goes live: the card updates by itself', 'Live now' in await pg.evaluate("document.querySelector('#ytnets').innerText"))
        # cancel: tap twice
        btn = '#ytnets [data-a=ytnetdel][data-v="%s"]' % k
        await pg.click(btn); await pg.wait_for_timeout(300)
        chk('Cancel first tap: asks, nothing removed', len(await saved()) == 2 and 'Cancel it?' in await pg.evaluate("document.querySelector(%s).innerText" % json.dumps(btn)))
        await pg.click(btn); await pg.wait_for_timeout(600)
        sv2 = {a: x for a, x in (await saved()).items() if x}  # the fake database keeps a removed item as null
        chk('...second tap: removed, the other kept', k not in sv2 and len(sv2) == 1)
        # a session in progress, and permissions
        d = {'club': club, 'ytnets': {}, 'roles': {'sc': {'name': 'Scorer', 'o': 5, 'p': {'score': True}}}, 'users': {'u1': {'email': 'me@test.com', 'r': 'sc'}}}
        t = await load(d, 'nets', role='x')
        whole = await pg.evaluate("document.querySelector('#app').innerText")
        chk('scorer without the stream permission: Nets page opens, no Nets on YouTube card', 'Start nets session' in whole and 'Nets on YouTube' not in whole)
        t = await load({'club': club, 'ytnets': {'x1': {'date': day(-2), 'time': '20:00', 'ch': 2, 'priv': 'public', 'at': 1, 'by': 'x'}}}, 'ytstreams')
        chk('old plans (over 4 hours past) not listed', 'Cancel' not in t)
        h = (HERE.parent / 'index.html').read_text()
        chk('Help: FAQ and What\'s new line', 'How do I schedule a nets stream?' in h and "{v:'1.32.1-ai36'" in h)
        print('FAILED:', ', '.join(fails) or 'none')
        print('page errors', errs)
        await b.close()
asyncio.run(main())

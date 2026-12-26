"""Check YouTube now (1.32.1-ai38): a link to the scheduler's GitHub page (Run workflow), on the Dev site
only, with the Stream permission: Scheduled streams; Nets on YouTube while a plan isn't on YouTube yet;
the YouTube box while a Public/Unlisted switch is waiting. Not on Live; no token in the page."""
import asyncio, json, os, pathlib, time, datetime
from playwright.async_api import async_playwright
HERE = pathlib.Path(__file__).resolve().parent
U = (HERE / '_build' / 'index.html').as_uri()
CHROME = os.environ.get('CHROME', '/usr/bin/google-chrome')
os.chdir(HERE / '_build')
now = int(time.time() * 1000)
club = {'main': {'name': 'Milton Keynes CC', 'short': 'MKCC', 'teams': ['1st XI', '2nd XI'], 'members': []}}
URL = 'https://github.com/yesisa2cc-create/cricket-dev/actions/workflows/yt-schedule.yml'
READY = {'vid': 'sb1', 'url': 'https://youtube.com/live/sb1', 'title': 'MKCC Live', 'kind': 'standby', 'st': 'ready', 'sb': True, 'priv': 'unlisted', 'at': now, 'key': 'MKCC 2s', 'ch': 2}
fails = []
def chk(n, ok):
    print(n, bool(ok))
    if not ok: fails.append(n)
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path=CHROME)
        async def page(env):
            ctx = await b.new_context(viewport={'width': 400, 'height': 900})
            if env: await ctx.add_init_script("window.APP_ENV=%s" % json.dumps(env))
            pg = await ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e))); return pg, errs
        async def load(pg, d, view, role=None):
            await pg.goto(U + '#home')
            await pg.evaluate("localStorage.clear();sessionStorage.clear();localStorage.setItem('mockdb',%s)" % json.dumps(json.dumps(d)))
            if role: await pg.evaluate("localStorage.setItem('mockrole',%s)" % json.dumps(role))
            await pg.goto(U + '#' + view); await pg.reload(); await pg.wait_for_timeout(1000)
        n = lambda pg, sel='#app': pg.evaluate("document.querySelectorAll(%s).length" % json.dumps(sel + ' a[href="%s"]' % URL))
        pg, errs = await page('dev')
        await load(pg, {'club': club, 'ytsched': {'_run': {'at': now}, '_ready': READY}}, 'ytstreams')
        chk('Dev, Scheduled streams: one Check YouTube now button, opening the scheduler page in a new tab', await n(pg) == 1
            and await pg.evaluate("[...document.querySelectorAll('#app a')].some(a=>a.textContent.includes('Check YouTube now')&&a.target==='_blank')"))
        chk('...says to tap Run workflow', 'Run workflow' in await pg.evaluate("document.querySelector('#app').innerText"))
        html = await pg.content()
        chk('...no GitHub token anywhere in the page', not any(x in html for x in ('ghp_', 'github_pat_', 'Authorization')))
        await pg.screenshot(path='yt_check_now.png', full_page=True)
        day = (datetime.date.today() + datetime.timedelta(days=1)).isoformat()
        nets = {'n1': {'date': day, 'time': '20:00', 'ch': 2, 'priv': 'public', 'at': 1, 'by': 'x'}}
        await load(pg, {'club': club, 'ytnets': nets, 'ytsched': {'_run': {'at': now}}}, 'nets')
        chk('Nets page: shown on Nets on YouTube while the plan is waiting', await n(pg, '#ytnets') == 1)
        await load(pg, {'club': club, 'ytnets': nets, 'ytsched': {'_run': {'at': now}, 'nt-n1': {'vid': 'v', 'url': 'https://youtube.com/live/v', 'st': 'upcoming'}}}, 'nets')
        chk('...not once it is on YouTube', await n(pg, '#ytnets') == 0)
        await load(pg, {'club': club, 'ytsched': {'_run': {'at': now}, '_ready': READY}, 'settings': {'ytsb': {'p2': 'public', 'at': 1, 'by': 'x'}}}, 'stream')
        chk('YouTube box: shown while a Public/Unlisted switch is waiting', await n(pg, '#ytready') == 1)
        await load(pg, {'club': club, 'ytsched': {'_run': {'at': now}, '_ready': READY}}, 'stream')
        chk('...not when nothing is waiting', await n(pg, '#ytready') == 0)
        d = {'club': club, 'ytsched': {'_run': {'at': now}}, 'roles': {'sc': {'name': 'Scorer', 'o': 5, 'p': {'score': True}}}, 'users': {'u1': {'email': 'me@test.com', 'r': 'sc'}}}
        await load(pg, d, 'nets', role='x')
        chk('without the Stream permission: no button', await n(pg) == 0)
        pg2, errs2 = await page('')
        await load(pg2, {'club': club, 'ytsched': {'_run': {'at': now}, '_ready': READY}}, 'ytstreams')
        chk('Live (not Dev): no button', await n(pg2) == 0)
        h = (HERE.parent / 'index.html').read_text()
        chk("Help: FAQ and What's new line", 'Can I make YouTube check straight away?' in h and "{v:'1.32.1-ai38'" in h)
        print('FAILED:', ', '.join(fails) or 'none')
        print('page errors', errs + errs2)
        await b.close()
asyncio.run(main())

"""The YouTube box (1.32.1-ai29) on Media -> Scheduled streams and on the Stream page: what is
waiting on the MKCC 2s key, live, a problem, GitHub slow, not checked yet; it updates by itself on the
Stream page; PRISM wording says stream key, not YouTube sign-in;
new FAQs and the What's new line."""
import asyncio, json, os, pathlib, time
from playwright.async_api import async_playwright
HERE = pathlib.Path(__file__).resolve().parent
U = (HERE / '_build' / 'index.html').as_uri()
CHROME = os.environ.get('CHROME', '/usr/bin/google-chrome')
os.chdir(HERE / '_build')
now = int(time.time() * 1000)
club = {'main': {'name': 'Milton Keynes CC', 'short': 'MKCC', 'teams': ['1st XI', '2nd XI'], 'members': []}}
def db(ready, run_ago=120000):
    y = {'_run': {'at': now - run_ago, 'n': 0, 'errors': 0}}
    if ready:
        y['_ready'] = dict(ready, at=now - run_ago, key='MKCC 2s')
    return {'club': club, 'ytsched': y}
READY = {'vid': 'sb1', 'url': 'https://youtube.com/live/sb1', 'title': '🏏 MKCC Live · Sun 27 Dec 2026', 'kind': 'standby', 'st': 'ready'}
fails = []
def chk(n, ok):
    print(n, bool(ok))
    if not ok: fails.append(n)
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path=CHROME)
        ctx = await b.new_context(viewport={'width': 400, 'height': 900}); pg = await ctx.new_page(); errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        async def load(d, view):
            await pg.goto(U + '#home')
            await pg.evaluate("localStorage.clear();sessionStorage.clear();localStorage.setItem('mockdb',%s)" % json.dumps(json.dumps(d)))
            await pg.goto(U + '#' + view); await pg.reload(); await pg.wait_for_timeout(1000)
            return await pg.evaluate("(document.querySelector('#ytready')||{}).innerText||''")
        t = await load(db(READY), 'ytstreams')
        chk('streams page: ready on MKCC 2s with the link', 'Ready to go live' in t and 'MKCC 2s' in t and 'youtube.com/live/sb1' in t and 'standby' in t)
        chk('...says use the stream key, not a YouTube sign-in', 'stream key (RTMP)' in t and 'not a YouTube sign-in' in t)
        chk('...no GitHub warning when checked 2 minutes ago', 'Not checked for' not in t)
        await pg.screenshot(path='yt_ready_streams.png', full_page=True)
        t = await load(db(READY), 'stream')
        chk('Stream page shows the same box', 'Ready to go live' in t and 'youtube.com/live/sb1' in t)
        whole = await pg.evaluate("document.querySelector('#app').innerText")
        chk('Stream page setup says Custom RTMP with the MKCC 2s key', 'Custom RTMP' in whole and 'rtmp://a.rtmp.youtube.com/live2' in whole)
        chk('...and never shows a stream key itself', 'live2/' not in whole)
        await pg.screenshot(path='yt_ready_stream.png')
        # live update on the Stream page: the box changes, the rest is not redrawn
        await pg.evaluate("firebase.database().ref('clubs/mkcc/ytsched/_ready').set(%s)" % json.dumps(dict(READY, st='live', at=now, key='MKCC 2s')))
        await pg.wait_for_timeout(600)
        t = await pg.evaluate("(document.querySelector('#ytready')||{}).innerText||''")
        chk('goes live: the box on the Stream page changes to Live now by itself', 'Live now' in t)
        t = await load(db({'st': 'error', 'err': '403 liveBroadcasts: quota'}), 'ytstreams')
        chk('a YouTube problem is shown in red with the reason', 'YouTube problem' in t and 'quota' in t)
        t = await load(db(READY, run_ago=55 * 60000), 'ytstreams')
        chk('GitHub slow (55 min): warning with how to run it now', 'Not checked for 55 minutes' in t and 'Run workflow' in t)
        t = await load(db(None), 'stream')
        chk('never checked: says so', 'Not checked yet' in t)
        t = await load(db({'vid': None, 'kind': 'standby', 'st': 'soon'}), 'ytstreams')
        chk('after a stream ends: getting the next one ready', 'Getting the next stream ready' in t)
        # Help
        await pg.goto(U + '#help'); await pg.wait_for_timeout(500)
        h = (HERE.parent / 'index.html').read_text()
        chk('admin FAQs: going live from PRISM, restricted / no channel information, drop-outs',
            'How do I go live from PRISM?' in h and 'No channel information' in h and 'The stream dropped out' in h)
        chk("What's new leads with 1.32.1-ai29", await pg.evaluate("HELPMAP.newest()") == '1.32.1-ai29')
        ft = await pg.evaluate("document.body.innerText")
        print('FAILED:', ', '.join(fails) or 'none')
        print('page errors', errs)
        await b.close()
asyncio.run(main())

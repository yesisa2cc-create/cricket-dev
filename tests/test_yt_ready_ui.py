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
def db(ready, run_ago=120000, ready1=None):
    y = {'_run': {'at': now - run_ago, 'n': 0, 'errors': 0}}
    if ready:
        y['_ready'] = dict(ready, at=now - run_ago, key='MKCC 2s', ch=2)
    if ready1:
        y['_ready1'] = dict(ready1, at=now - run_ago, key='MKCC 1s', ch=1)
    return {'club': club, 'ytsched': y}
READY1 = {'vid': 'sb9', 'url': 'https://youtube.com/live/sb9', 'title': '🏏 MKCC 1st XI Live · Sun 27 Dec 2026', 'kind': 'standby', 'st': 'ready'}
READY = {'vid': 'sb1', 'url': 'https://youtube.com/live/sb1', 'title': '🏏 MKCC Live · Sun 27 Dec 2026', 'kind': 'standby', 'st': 'ready', 'sb': True, 'priv': 'unlisted'}
fails = []
def chk(n, ok):
    print(n, bool(ok))
    if not ok: fails.append(n)
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path=CHROME)
        ctx = await b.new_context(viewport={'width': 400, 'height': 900}); pg = await ctx.new_page(); errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        async def load(d, view, ch='2', box='#ytready'):
            await pg.goto(U + '#home')
            await pg.evaluate("localStorage.clear();sessionStorage.clear();localStorage.setItem('pcs_ch',%s);localStorage.setItem('mockdb',%s)" % (json.dumps(ch), json.dumps(json.dumps(d))))
            await pg.goto(U + '#' + view); await pg.reload(); await pg.wait_for_timeout(1000)
            return await pg.evaluate("(document.querySelector(%s)||{}).innerText||''" % json.dumps(box))
        t1 = await load(db(READY, ready1=READY1), 'ytstreams', box='#ytready1')
        chk('streams page: a Channel 1 box for MKCC 1s with its own link', 'Channel 1' in t1 and 'MKCC 1s' in t1 and 'youtube.com/live/sb9' in t1)
        t = await load(db(READY), 'ytstreams', box='#ytready1')
        chk('...Channel 1 not checked yet: says so', 'Not checked yet' in t and 'MKCC 1s' in t)
        t = await load(db(READY), 'ytstreams')
        chk('streams page: ready on MKCC 2s with the link', 'Ready to go live' in t and 'MKCC 2s' in t and 'youtube.com/live/sb1' in t and 'standby' in t)
        chk('...says use the stream key, not a YouTube sign-in', 'stream key (RTMP)' in t and 'not a YouTube sign-in' in t)
        chk('...no GitHub warning when checked 2 minutes ago', 'Not checked for' not in t)
        chk('...labelled Channel 2', 'Channel 2' in t)
        await pg.screenshot(path='yt_ready_streams.png', full_page=True)
        t = await load(db(READY), 'stream')
        chk('Stream page shows the same box', 'Ready to go live' in t and 'youtube.com/live/sb1' in t)
        whole = await pg.evaluate("document.querySelector('#app').innerText")
        chk('Stream page setup says Custom RTMP with the MKCC 2s key', 'Custom RTMP' in whole and 'rtmp://a.rtmp.youtube.com/live2' in whole and 'MKCC 2s key' in whole)
        chk('...only this channel\'s box', await pg.evaluate("!document.querySelector('#ytready1')"))
        chk('...and never shows a stream key itself', 'live2/' not in whole)
        await pg.screenshot(path='yt_ready_stream.png')
        # live update on the Stream page: the box changes, the rest is not redrawn
        await pg.evaluate("firebase.database().ref('clubs/mkcc/ytsched/_ready').set(%s)" % json.dumps(dict(READY, st='live', at=now, key='MKCC 2s')))
        await pg.wait_for_timeout(600)
        t = await pg.evaluate("(document.querySelector('#ytready')||{}).innerText||''")
        chk('goes live: the box on the Stream page changes to Live now by itself', 'Live now' in t)
        t = await load(db(READY, ready1=READY1), 'stream', ch='1', box='#ytready1')
        whole = await pg.evaluate("document.querySelector('#app').innerText")
        chk('1st XI phone (Channel 1): Stream page shows MKCC 1s and its link', 'MKCC 1s' in t and 'youtube.com/live/sb9' in t and 'MKCC 1s key' in whole and 'youtube.com/live/sb1' not in whole)
        await pg.screenshot(path='yt_ready_stream_ch1.png')
        # public / unlisted switch for the standby (1.32.1-ai31)
        t = await load(db(READY), 'stream')
        chk('standby box says Unlisted, with a Make public button', 'Standby stream is Unlisted' in t and await pg.evaluate("!!document.querySelector('#ytready [data-a=ytsbpriv][data-v=\\'2:public\\']')"))
        await pg.click('#ytready [data-a=ytsbpriv]'); await pg.wait_for_timeout(700)
        saved = await pg.evaluate("JSON.parse(localStorage.getItem('mockdb'))")
        ys = ((saved.get('clubs') or {}).get('mkcc') or saved).get('settings', {}).get('ytsb', {})
        t = await pg.evaluate("(document.querySelector('#ytready')||{}).innerText||''")
        chk('tap Make public: saved for Channel 2 only, with who and when', ys.get('p2') == 'public' and 'p1' not in ys and isinstance(ys.get('at'), int) and isinstance(ys.get('by'), str))
        chk('...box says switching at the next check, and how to do it now in Studio', 'Switching to Public' in t and 'Content → Live' in t and 'Make unlisted' in t)
        await pg.screenshot(path='yt_ready_priv.png')
        d = db(dict(READY, priv='public')); d['settings'] = {'ytsb': {'p2': 'public', 'at': 1, 'by': 'x'}}
        t = await load(d, 'stream')
        chk('once the scheduler has done it: Public, no "switching" line', 'Standby stream is Public' in t and 'Switching' not in t and 'Make unlisted' in t)
        t = await load(db(dict(READY, kind='fixture', sb=False, title='🏏 MKCC 2nd XI v Olney')), 'stream')
        chk("a fixture's stream: no standby switch (the fixture has its own Public/Unlisted)", 'Standby stream' not in t)
        t = await load(db({'st': 'error', 'err': '403 liveBroadcasts: quota'}), 'ytstreams')
        chk('a YouTube problem is shown in red with the reason', 'YouTube problem' in t and 'quota' in t)
        t = await load(db(READY, run_ago=70 * 60000), 'ytstreams')
        chk('checked 70 min ago (normal for GitHub): no warning', 'Not checked for' not in t)
        t = await load(db(READY, run_ago=200 * 60000), 'ytstreams')
        chk('not checked for 200 min: warning with how to run it now', 'Not checked for 200 minutes' in t and 'Run workflow' in t)
        t = await load(db(None), 'stream')
        chk('never checked: says so', 'Not checked yet' in t)
        t = await load(db({'vid': None, 'kind': 'standby', 'st': 'soon'}), 'ytstreams')
        chk('after a stream ends: getting the next one ready', 'Getting the next stream ready' in t)
        # Help
        await pg.goto(U + '#help'); await pg.wait_for_timeout(500)
        h = (HERE.parent / 'index.html').read_text()
        chk('admin FAQs: going live from PRISM, restricted / no channel information, drop-outs',
            'How do I go live from PRISM?' in h and 'No channel information' in h and 'The stream dropped out' in h)
        chk("What's new leads with 1.32.1-ai31", await pg.evaluate("HELPMAP.newest()") == '1.32.1-ai31')
        chk('FAQ names both keys', 'MKCC 1s</b> on the 1st XI phone' in h)
        ft = await pg.evaluate("document.body.innerText")
        print('FAILED:', ', '.join(fails) or 'none')
        print('page errors', errs)
        await b.close()
asyncio.run(main())

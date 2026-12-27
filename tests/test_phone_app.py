"""Inside a phone app (1.32.1-ah44), with a stand-in for Capacitor: links use the website's address, commentary plays the
Sound Studio clips (quiet without a computer voice), YouTube goes through ?ytplay=, files go to the phone's share sheet.
The same checks on the website, which must behave as before."""
import asyncio, base64, functools, http.server, json, os, pathlib, threading, time
from playwright.async_api import async_playwright
HERE = pathlib.Path(__file__).resolve().parent
CHROME = os.environ.get('CHROME', '/usr/bin/google-chrome')
os.chdir(HERE / '_build')
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=str(HERE / '_build')))
threading.Thread(target=srv.serve_forever, daemon=True).start()
ROOT = 'http://127.0.0.1:%d/' % srv.server_port
U = ROOT + 'index.html'
DEV = 'https://yesisa2cc-create.github.io/cricket-dev/'
LIVE = 'https://yesisa2cc-create.github.io/cricket/'
# a very short, silent WAV
import struct
WAV = 'data:audio/wav;base64,' + base64.b64encode(b'RIFF' + struct.pack('<I', 36 + 160) + b'WAVEfmt ' + struct.pack('<IHHIIHH', 16, 1, 1, 8000, 16000, 2, 16) + b'data' + struct.pack('<I', 160) + bytes(160)).decode()
CLIP = {'data': WAV, 'who': 'X', 'dur': .1}
M = {'id': 'm1', 'title': 'League', 'created': int(time.time() * 1000), 'overs': 20, 'maxOv': 4, 'yt': 'https://youtu.be/abcdefghijk',
     'teams': [{'name': 'MKCC', 'players': ['A One', 'B Two'], 'col': '#123456'}, {'name': 'Stony', 'players': ['C Three', 'D Four'], 'col': '#654321'}],
     'toss': {'w': 0, 'el': 'bat'}, 'batFirst': 0, 'ev': []}
DB = {'club': {'main': {'name': 'Milton Keynes CC', 'short': 'MKCC', 'teams': ['1st XI'], 'members': []}},
      'matches': {'m1': M}, 'live': {'current': {'matchId': 'm1'}}, 'sounds': {'six': {'c1': CLIP}, 'wicket': {'c2': CLIP}}}
APP = """(()=>{const L=window.__n=[];const say=(p,m)=>async o=>{L.push([p+'.'+m,o]);if(p==='Share'&&window.__cancel)throw new Error('Share canceled');return m==='writeFile'?{uri:'file:///cache/'+o.path}:{}};
window.Capacitor={isNativePlatform:()=>true,Plugins:{Share:{share:say('Share','share')},Filesystem:{writeFile:say('Filesystem','writeFile')}}}})();"""
SPY = "window.__clip=0;const _st=AudioBufferSourceNode.prototype.start;AudioBufferSourceNode.prototype.start=function(){if(!this.loop&&this.buffer&&this.buffer.duration<.5)window.__clip++;return _st.apply(this,arguments)};"
MUTE = "delete window.speechSynthesis;delete Window.prototype.speechSynthesis;delete window.SpeechSynthesisUtterance;"
VOICE = "window.__said=[];Object.defineProperty(window,'speechSynthesis',{configurable:true,value:{speak:u=>{window.__said.push(u.text)},cancel(){},getVoices:()=>[],addEventListener(){}}});window.SpeechSynthesisUtterance=function(t){this.text=t};"
fails = []
def chk(n, ok):
    print(n, bool(ok))
    if not ok: fails.append(n)
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path=CHROME, args=['--autoplay-policy=no-user-gesture-required']); allerr = []
        async def page(*scripts, env='dev', view='home', q=''):
            ctx = await b.new_context(viewport={'width': 400, 'height': 900})
            async def yt(route): yts.append(dict(url=route.request.url, ref=(await route.request.all_headers()).get('referer'))); await route.fulfill(content_type='text/html', body='<p>player</p>')
            yts = []
            await ctx.route('https://www.youtube.com/**', yt)
            await ctx.route(DEV + '**', lambda r: r.fulfill(content_type='text/html', body='<p>our page</p>'))
            await ctx.add_init_script("window.APP_ENV=%s;if(!localStorage.getItem('mockdb'))localStorage.setItem('mockdb',%s);" % (json.dumps(env), json.dumps(json.dumps(DB))))
            for s in scripts: await ctx.add_init_script(s)
            pg = await ctx.new_page(); pg.on('pageerror', lambda e: allerr.append(str(e)))
            await pg.goto(U + q + '#' + view); await pg.wait_for_timeout(1300)
            return pg, yts
        val = lambda pg, s: pg.evaluate("document.querySelector(%s)?.value||''" % json.dumps(s))
        natives = lambda pg: pg.evaluate("window.__n")

        # ---- links
        for name, scr, env, want in (('website', [], 'dev', U), ('Dev app', [APP], 'dev', DEV), ('Live app', [APP], 'live', LIVE)):
            pg, _ = await page(*scr, env=env, view='stream')
            w, o = await val(pg, '#st_watch'), await val(pg, '#st_link')
            chk(name + ': supporters\' link and overlay link start with ' + want, w.startswith(want + '?watch=1') and o.startswith(want + '?ov=1'))
            pv = await pg.evaluate("[...document.querySelectorAll('#app a')].filter(a=>a.textContent==='Preview').map(a=>a.href)")
            chk(name + ': overlay Preview stays on this page', len(pv) == 2 and all(x.startswith(U + '?ov=1&pv=1') for x in pv))
            await pg.context.close()

        # ---- commentary
        async def six(pg, v='6'):
            await pg.click('[data-a=sttest][data-v="%s"]' % v); await pg.wait_for_timeout(900)
        pg, _ = await page(APP, SPY, MUTE, view='stream')
        note = await pg.evaluate("document.querySelector('#appclips')?.innerText||''"); print(note)
        chk('App without a computer voice: says so, lists moments with no clip', 'no computer voice' in note and 'Four' in note and 'Six' not in note and 'Caught' not in note)
        chk('...no empty voice pickers', not await pg.evaluate("!!document.querySelector('#st_va')"))
        await six(pg); chk('...a six plays its clip though Use recorded clips is off', await pg.evaluate("window.__clip") >= 1)
        n = await pg.evaluate("window.__clip"); await six(pg, 'W'); chk('...a catch plays the wicket clip', await pg.evaluate("window.__clip") > n)
        n = await pg.evaluate("window.__clip"); await six(pg, '4'); chk('...a four with no clip is quiet, no error', await pg.evaluate("window.__clip") == n and not allerr)
        await pg.screenshot(path='phone_app_stream.png', full_page=True); await pg.context.close()
        pg, _ = await page(APP, SPY, VOICE, view='stream')
        await six(pg)
        chk('App with a computer voice: the clip plays, the voice stays quiet', await pg.evaluate("window.__clip") >= 1 and not await pg.evaluate("window.__said.length"))
        await six(pg, '4'); chk('...and the voice fills a gap', await pg.evaluate("window.__said.length") >= 1); await pg.context.close()
        pg, _ = await page(SPY, VOICE, view='stream')
        await six(pg); chk('Website, recorded clips off: computer voice as before, no app note', await pg.evaluate("window.__said.length") >= 1 and await pg.evaluate("window.__clip") == 0 and not await pg.evaluate("!!document.querySelector('#appclips')"))
        await pg.context.close()

        # ---- YouTube
        for name, scr, want in (('website', [], 'https://www.youtube.com/embed/abcdefghijk?'), ('app', [APP], DEV + '?ytplay=abcdefghijk')):
            pg, _ = await page(*scr, view='watch', q='?watch=1')
            await pg.click('button[data-a=wembed]'); await pg.wait_for_timeout(400)
            chk('Watch here, ' + name, (await pg.evaluate("document.querySelector('.wvid iframe').src")).startswith(want)); await pg.context.close()
        pg, yts = await page(q='?ytplay=abcdefghijk'); print(yts)
        chk('?ytplay= plays that video and tells YouTube our address', len(yts) == 1 and '/embed/abcdefghijk?' in yts[0]['url'] and (yts[0]['ref'] or '').startswith(ROOT))
        chk('...and nothing else of the app starts', await pg.evaluate("typeof firebase==='undefined'&&typeof inApp==='undefined'&&!document.querySelector('#app')&&document.body.innerText.trim()===''"))
        chk('...the player fills the page', await pg.evaluate("(r=>r.width===innerWidth&&r.height===innerHeight)(document.querySelector('iframe').getBoundingClientRect())")); await pg.context.close()
        pg, yts = await page(q='?ytplay=%22%3E%3Cscript%3E'); chk('A made-up ?ytplay= is ignored', not yts and await pg.evaluate("!!document.querySelector('#app')")); await pg.context.close()

        # ---- files and sharing
        pg, _ = await page(view='home')
        async with pg.expect_download() as d: await pg.evaluate("saveFile(new Blob(['a,b']),'a/b.csv')")
        chk('Website: a normal download', (await d.value).suggested_filename == 'a-b.csv'); await pg.context.close()
        pg, _ = await page(APP)
        r = await pg.evaluate("saveFile(new Blob(['a,b']),'list.csv')"); L = await natives(pg); print(L)
        chk('App: the file is written, then shared', r == 'shared' and [x[0] for x in L] == ['Filesystem.writeFile', 'Share.share'] and base64.b64decode(L[0][1]['data']) == b'a,b' and L[0][1]['directory'] == 'CACHE' and L[1][1]['files'] == ['file:///cache/list.csv'])
        chk('App: text goes to the share sheet', await pg.evaluate("shareIt({text:'hi'})") and (await natives(pg))[-1] == ['Share.share', {'text': 'hi'}])
        await pg.evaluate("window.__cancel=1"); chk('App: closing the share sheet is not an error', await pg.evaluate("saveFile(new Blob(['x']),'x.csv')") == 'cancel' and await pg.evaluate("shareIt({text:'x'})"))
        await pg.evaluate("location.hash='cleardata'"); await pg.wait_for_selector('#clr_ok'); await pg.wait_for_timeout(600)
        await pg.fill('#clr_ok', 'CLEAR'); await pg.click('[data-a=clrgo]'); await pg.wait_for_timeout(900)
        left = lambda: pg.evaluate("Object.keys(((d=>d.matches||((d.clubs||{}).mkcc||{}).matches)(JSON.parse(localStorage.mockdb)))||{}).length")
        chk('App: no backup saved, so nothing is cleared, and the form is still there', await left() == 1 and await pg.evaluate("!!document.querySelector('#clr_ok')"))
        await pg.evaluate("window.__cancel=0"); await pg.fill('#clr_ok', 'CLEAR'); await pg.click('[data-a=clrgo]'); await pg.wait_for_timeout(1200)
        chk('App: backup saved, then cleared', await left() == 0)
        await pg.evaluate("delete Capacitor.Plugins.Filesystem"); chk('App without the file part: says it could not', await pg.evaluate("saveFile(new Blob(['x']),'x.csv')") == ''); await pg.context.close()
        print('FAILED:', ', '.join(fails) or 'none'); print('page errors', allerr); await b.close()
asyncio.run(main())

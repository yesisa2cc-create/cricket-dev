import asyncio,json,sys,pathlib,shutil,re
from playwright.async_api import async_playwright
HERE=pathlib.Path(__file__).resolve().parent
src=str(HERE.parent/'index.html');D=HERE/'_build_ch';D.mkdir(exist_ok=True)
import os
CHROME=os.environ.get('CHROME','/usr/bin/google-chrome')
s=open(src).read();L=[];sw=0
for ln in s.split('\n'):
    t=ln.strip()
    if 'gstatic.com/firebasejs' in t or t=='<script src="config.js"></script>':
        if sw==0:L.append('<script src="mockfb.js"></script><script>FIREBASE_CONFIG={apiKey:"test"};'+('window.APP_ENV="dev"' if os.environ.get('ENV','dev')=='dev' else '')+'</script>')
        sw+=1;continue
    L.append(ln)
(D/'index.html').write_text('\n'.join(L));shutil.copy(HERE/'mockfb.js',D/'mockfb.js')
U=(D/'index.html').as_uri()
base={'club':{'main':{'name':'Milton Keynes CC','short':'MKCC','teams':['1st XI','2nd XI'],'members':[]}},
 'matches':{'old':{'id':'old','created':__import__('time').time()*1000,'title':'t','overs':20,'wdR':1,'nbR':1,'teams':[{'name':'MKCC','players':['A','B']},{'name':'Away','players':['C','D']}],'ev':[]}},
 'live':{'current':{'matchId':'old','show':''},'ch2':{}}}
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=CHROME);ctx=await b.new_context(viewport={'width':420,'height':900});pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    await pg.goto(U+'#home');await pg.evaluate("localStorage.clear();localStorage.setItem('mockdb',%s);localStorage.setItem('pcs_ch','2')"%json.dumps(json.dumps(base)))
    await pg.goto(U+'#nets');await pg.reload();await pg.wait_for_timeout(1200)
    t=await pg.evaluate("document.body.innerText")
    print('banner ch2:', 'STREAMS TO' in t and 'CHANNEL 2' in t.upper(), '| no warning on the default channel (2):', 'This phone is on Channel' not in t)
    print('status:', [l for l in t.split('\n') if l.startswith('Channel')][:2])
    await pg.screenshot(path=str(D)+'/nets_ch2.png',full_page=True)
    await pg.select_option('#nt_ch','1');await pg.wait_for_timeout(1500)
    t=await pg.evaluate("document.body.innerText");print('after switch ch1:', 'CHANNEL 1' in t.upper(), '| busy warning:', 'Starting nets takes over' in t)
    await pg.click('[data-a=ntstart]');await pg.wait_for_timeout(500)
    d=json.loads(await pg.evaluate("localStorage.getItem('mockdb')"));print('first tap did not start:', d['live']['current'].get('mode')!='nets', '| button:', await pg.evaluate("document.querySelector('[data-a=ntstart]').textContent"))
    await pg.click('[data-a=ntstart]');await pg.wait_for_timeout(800)
    d=json.loads(await pg.evaluate("localStorage.getItem('mockdb')"));print('second tap -> ch1 nets:', d['live']['current'].get('mode'), '| ch2 untouched:', d['live'].get('ch2',{}).get('mode'))
    t=await pg.evaluate("document.body.innerText");print('running banner:', 'STREAMS TO' in t)
    await pg.screenshot(path=str(D)+'/nets_running.png',full_page=True)
    o=await ctx.new_page();o.on('pageerror',lambda e:errs.append('ov:'+str(e)))
    await o.goto(U+'?ov=1');await o.wait_for_timeout(1500)
    print('overlay tag:', await o.evaluate("[...document.querySelectorAll('div')].map(d=>d.textContent).find(t=>/· CH1 ·/.test(t))"))
    await o.screenshot(path=str(D)+'/ov.png')
    await o.goto(U+'?ov=1&ch=2');await o.wait_for_timeout(1500)
    print('overlay ch2 tag:', await o.evaluate("[...document.querySelectorAll('div')].map(d=>d.textContent).find(t=>/· CH2 ·/.test(t))"))
    await pg.goto(U+'#stream');await pg.wait_for_timeout(600);t=await pg.evaluate("document.body.innerText");print('stream page status:', 'showing' in t and 'NETS' in t)
    print(errs);await b.close()
asyncio.run(main())

"""Overlay links when an app passes & as &amp; (PRISM's web widget, 1.32.1-ai25): the link is put right before the app
reads it, so FIFA mode and Channel 2 still work; the short FIFA link ?ov=fifa needs no & at all."""
import asyncio,json,os,pathlib
from playwright.async_api import async_playwright
HERE=pathlib.Path(__file__).resolve().parent
U=(HERE/'_build'/'index.html').as_uri()
CHROME=os.environ.get('CHROME','/usr/bin/google-chrome')
os.chdir(HERE/'_build')
fails=[]
def chk(n,ok):
  print(n,bool(ok))
  if not ok:fails.append(n)
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=CHROME);pg=await b.new_page(viewport={'width':1280,'height':720});errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    await pg.goto(U+'#home');await pg.evaluate("localStorage.clear();localStorage.setItem('mockdb',%s)"%json.dumps(json.dumps({'club':{'main':{'name':'MKCC','short':'MKCC','teams':['1st XI'],'members':[]}}})))
    async def at(q):
      await pg.goto(U+q+'#overlay');await pg.wait_for_timeout(1300)
      return await pg.evaluate("({q:location.search,fifa:!!document.querySelector('#fw'),idle:!!document.querySelector('#ovidle'),ch:typeof OVCH!=='undefined'?OVCH:null})")
    r=await at('?ov=fifa');print(r);chk('?ov=fifa is the FIFA overlay',r['fifa'] and not r['idle'])
    r=await at('?ov=1&amp;fifa=1');print(r);chk('&amp; put right: FIFA overlay',r['q']=='?ov=1&fifa=1' and r['fifa'])
    r=await at('?ov=1&amp;ch=2&amp;sz=2');print(r);chk('&amp; put right: cricket Channel 2',r['q']=='?ov=1&ch=2&sz=2' and not r['fifa'])
    r=await at('?ov=1&fifa=1');chk('old FIFA link still works',r['fifa'])
    print('FAILED:',', '.join(fails) or 'none');print('page errors',errs);await b.close()
asyncio.run(main())

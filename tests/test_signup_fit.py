"""Signing in and signing up fit the screen without scrolling (1.32.1-ah37): phones, iPads and computers, upright and on their side,
also between Dev's red strip and a preview's purple one. The badge is only the badge and its steam: no opening animation.
Both the Google and the Apple button are on (1.32.1-ah42), the fullest the pages get."""
import asyncio,json,os,pathlib,sys
from playwright.async_api import async_playwright
U='file://'+str(pathlib.Path(__file__).parent/'_build'/'index.html');CHROME=os.environ.get('CHROME','/usr/bin/google-chrome')
# width, height left by the browser, height of the purple strip (0 = no strips)
SIZES=[(360,640,0),(375,553,0),(390,664,0),(393,660,38),(440,772,38),(744,1030,0),(768,930,23),(820,1106,0),(1024,675,23),(1180,745,0),(1280,640,0),(1440,780,23),(1920,970,0),(2560,1300,0),(844,340,0),(932,370,0)]
PAGES=['signin','signup','signup-join','signup-join-email','signup-join-password','signup-junior','signup-club']
STRIPS="""h=>{for(const [id,css] of [['','height:22px'],['pvstrip',`position:fixed;left:0;right:0;bottom:0;height:${h}px`]]){const d=document.createElement('div');d.id=id;d.style.cssText=css;id?document.body.append(d):document.body.prepend(d)}dispatchEvent(new Event('resize'))}"""
# how far the page, its last line and its tile go past the bottom, and past the side; how tall the picture is
OVER="""()=>{const s=document.getElementById('pvstrip'),b=document.querySelector('.ovb'),e=innerHeight-(s?s.offsetHeight:0),D=document.documentElement;
 return {scroll:D.scrollHeight-innerHeight,last:b.lastElementChild.getBoundingClientRect().bottom-e,tile:b.getBoundingClientRect().bottom-e,side:D.scrollWidth-innerWidth,pic:document.querySelector('.ovh').clientHeight}}"""
async def main():
  fails=[];errs=[]
  def check(n,c,x=''):
    print(('PASS ' if c else 'FAIL ')+n,'' if c else x)
    if not c:fails.append(n)
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=CHROME);sem=asyncio.Semaphore(4)
    async def size(w,h,st):
      async with sem:
        c=await b.new_context(viewport={'width':w,'height':h});g=await c.new_page();g.on('pageerror',lambda e:errs.append(str(e)));bad=[]
        await g.add_init_script("sessionStorage.setItem('mockout','1');window.OA_TEST=['google','apple']");await g.goto(U+'#signin');await g.wait_for_selector('#lf')
        if st:await g.evaluate(STRIPS,st)
        for v in PAGES:
          await g.evaluate("v=>{SUD.fn='Muhammad';SUD.ln='Ali';SUD.ad=SUD.tm=true;SUD.em='a@b.com';location.hash=v}",v);await g.wait_for_timeout(650);r=await g.evaluate(OVER)
          if max(r['scroll'],r['last'],r['tile'],r['side'])>1 or r['pic']<76:bad.append((v,r))
        if (w,h)==(390,664):check('badge and steam, no opening animation',await g.evaluate("!!document.querySelector('.bdg .stm')&&!document.querySelector('.bdg .fly,button.bdg')&&!performance.getEntriesByType('resource').some(x=>x.name.includes('intro-logo'))"))
        # the name page after Google or Apple, for a login that is new here (1.32.1-ah47)
        await c.close();c=await b.new_context(viewport={'width':w,'height':h});g=await c.new_page();g.on('pageerror',lambda e:errs.append(str(e)))
        await g.add_init_script("sessionStorage.setItem('mockprov','google.com');sessionStorage.setItem('mockuid','u9');localStorage.setItem('mockrole','x');localStorage.setItem('mockclubs','1')");await g.goto(U);await g.wait_for_selector('#oan')
        if st:await g.evaluate(STRIPS,st)
        await g.wait_for_timeout(650);r=await g.evaluate(OVER)
        if max(r['scroll'],r['last'],r['tile'],r['side'])>1 or r['pic']<76:bad.append(('oan',r))
        check(f'{w} x {h} fits'+(' between the strips' if st else ''),not bad,bad)
        await c.close()
    await asyncio.gather(*[size(*z) for z in SIZES]);await b.close()
  print('FAILED:',fails or 'none');print('page errors',errs);sys.exit(1 if fails or errs else 0)
asyncio.run(main())

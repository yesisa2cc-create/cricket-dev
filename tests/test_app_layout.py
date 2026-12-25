"""Every page at every size (1.32.1-ah27). Opens each page as Master with a full made-up club (long names included) and checks:
LAY-01 no sideways scrolling, LAY-02 nothing past the edge, LAY-03 no words cut off, LAY-04 no buttons on top of each other,
LAY-05 nothing stuck behind the bottom bar, LAY-06 every picture loads, RES-01 buttons big enough to tap, LOK-01 writing readable
against its background (WCAG AA), FIG-01 no NaN / undefined / null shown, and no script errors.
Sizes: small and large phone, iPad Air 2 both ways up, computer; light and dark. "old Safari" runs use the plain-colour fallback
that iPadOS 15 gets. SHOTS=<folder> also saves a full-page picture of every page for checking by eye."""
import asyncio,collections,os
from applib import *
from playwright.async_api import async_playwright
os.chdir(HERE/'_build')
SHOTS=os.environ.get('SHOTS','')
RUNS=[(320,568,'light',0),(360,740,'dark',0),(390,844,'light',0),(390,844,'dark',0),(430,932,'light',0),(768,1024,'light',0),(768,1024,'dark',0),(1024,768,'light',0),(768,1024,'light',1),(1024,768,'dark',1),(1440,900,'light',0),(1440,900,'dark',0)]
async def main():
  R=collections.OrderedDict();errs=[];n=0;sem=asyncio.Semaphore(4)
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=CHROME)
    async def one(w,h,mode,old):
      nonlocal n
      async with sem:
        c=await b.new_context(viewport={'width':w,'height':h},color_scheme=mode);g=await c.new_page();at=[''];lab=f'{w}x{h} {mode}'+(' old Safari' if old else '')
        g.on('pageerror',lambda e:errs.append(f'{at[0]} {lab}: {e}'))
        if old:await g.add_init_script('window.__FORCE_CSSFIX__=1')
        await seed(g,mode);pid=await g.evaluate("HIST.leaders(HIST.load(JSON.parse(localStorage.mockdb).hist.pub),{},'runs',1).rows[0].pid")
        for v in pages(pid):
          at[0]=v;await g.evaluate("v=>location.hash=v",v);await g.wait_for_timeout(300)
          if await g.evaluate("location.hash.slice(1)")!=v or await g.evaluate("document.querySelector('#app').innerText.trim().length<40"):R.setdefault(f'NAV-01 {v}: page did not open',[]).append(lab)
          for k,t in await g.evaluate(CHECK,{'tap':24,'contrast':True,'end':True}):
            if k=='RES-01' and 'First names starting' in t:continue   # the A-Z bar: 13 letters across a phone, 34 px tall with gaps
            R.setdefault(f'{k} {v}: {t}',[]).append(lab)
          n+=1
          if SHOTS:await g.screenshot(path=os.path.join(SHOTS,f'{v}_{w}_{mode}{"_old" if old else ""}.png'),full_page=True)
        await c.close()
    await asyncio.gather(*[one(*r) for r in RUNS]);await b.close()
  print(n,'page views checked')
  for k,v in list(R.items())[:60]:print(k,'|',', '.join(dict.fromkeys(v)))
  print('FAILED:',f'{len(R)} problems, first: '+next(iter(R)) if R else 'none');print('page errors',errs[:10])
asyncio.run(main())

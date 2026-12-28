"""Every page at every size (1.32.1-ah27). Opens each page as Master with a full made-up club (long names included) and checks:
LAY-01 no sideways scrolling, LAY-02 nothing past the edge, LAY-03 no words cut off, LAY-04 no buttons on top of each other,
LAY-08 no word split over two lines, LAY-09 no empty header, LAY-05 nothing stuck behind the bottom bar, LAY-06 every picture loads, RES-01 buttons big enough to tap, LOK-01 writing readable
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
        async def look(v):
          for k,t in await g.evaluate(CHECK,{'tap':24,'contrast':True,'end':True}):
            if k=='RES-01' and 'First names starting' in t:continue   # the A-Z bar: 13 letters across a phone, 34 px tall with gaps
            R.setdefault(f'{k} {v}: {t}',[]).append(lab)
        for v in pages(pid):
          at[0]=v;await g.evaluate("v=>location.hash=v",v);await g.wait_for_timeout(300)
          if await g.evaluate("location.hash.slice(1)")!=v or await g.evaluate("document.querySelector('#app').innerText.trim().length<40"):R.setdefault(f'NAV-01 {v}: page did not open',[]).append(lab)
          await look(v)
          n+=1
          if v=='score':   # the live score after leaving scoring mode, as people who are not scoring see it
            for _ in 'ab':await g.click('[data-a=exitsm]');await g.wait_for_timeout(150)   # asks "Tap again to exit"
            for t in ('live','card','hl'):await g.click(f'[data-a=sctab][data-v={t}]');await g.wait_for_timeout(200);await look('score, not scoring, '+t);n+=1
          if v in ('analytics','compare','histimport','help','stream'):   # tap-to-open parts opened
            await g.evaluate("document.querySelectorAll('#app .band details').forEach(d=>d.open=true)");await g.wait_for_timeout(200);await look(v+', all parts open');n+=1
          if v=='pl-'+pid:   # every By Team table, and the match scorecards opened
            for t in ('bowl','field','bat'):
              if await g.query_selector(f'[data-a=plbt][data-v={t}]'):await g.click(f'[data-a=plbt][data-v={t}]');await g.wait_for_timeout(200);await look('player, By Team '+t);n+=1
              bt=await g.evaluate("()=>{const t=document.querySelector('.bytm');return t?t.parentElement.scrollWidth-t.parentElement.clientWidth:0}")
              if bt>1:R.setdefault(f'LAY-03 By Team {t}: table is {bt} px wider than its tile',[]).append(lab)
            await g.evaluate("document.querySelectorAll('#app details').forEach(d=>d.open=true)");await g.wait_for_timeout(200);await look('player, scorecards open');n+=1
            yr=await g.evaluate("()=>{const m=[...document.querySelectorAll('.chnum td')].map(e=>e.textContent).find(t=>/^2,0\\d\\d$/.test(t));return m||''}")
            if yr:R.setdefault(f'FIG-01 season written as {yr}',[]).append(lab)
          if SHOTS:await g.screenshot(path=os.path.join(SHOTS,f'{v}_{w}_{mode}{"_old" if old else ""}.png'),full_page=True)
        await c.close()
    await asyncio.gather(*[one(*r) for r in RUNS]);await b.close()
  print(n,'page views checked')
  for k,v in list(R.items())[:60]:print(k,'|',', '.join(dict.fromkeys(v)))
  print('FAILED:',f'{len(R)} problems, first: '+next(iter(R)) if R else 'none');print('page errors',errs[:10])
asyncio.run(main())

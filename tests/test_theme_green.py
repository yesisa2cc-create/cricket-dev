"""Theme colours (1.32.1-ah27): with a theme on, no button, link or tab on any page is in the app's first green, light or dark.
Kept green on purpose: the 4 and 6 keys, the shot direction label, FOUR chips, WhatsApp, the colour swatches and club badges."""
import asyncio,os
from applib import *
from playwright.async_api import async_playwright
os.chdir(HERE/'_build')
KEEP='.k4,.k6,.dok,.chip,.badge,[data-a=thset],a[href*="wa.me"],a[href*="whatsapp"]'
JS=r"""keep=>{const o=[];for(const e of document.querySelectorAll('button,a,summary,[role=button],.btn,.minibar,.ts')){if(e.closest(keep)||!e.getBoundingClientRect().width)continue;const s=getComputedStyle(e);
 for(const k of ['backgroundColor','color','borderBottomColor','backgroundImage']){if(k==='borderBottomColor'&&parseFloat(s.borderBottomWidth)<1)continue;
  if((s[k].match(/rgba?\([^)]*\)/g)||[]).some(m=>{const c=m.match(/[\d.]+/g).map(Number);return !(c.length>3&&c[3]<.2)&&c[1]>45&&c[1]>c[0]+14&&c[1]>c[2]+8})){o.push((e.innerText||e.dataset.a||e.className||'').toString().trim().slice(0,24)+' '+k+' '+s[k].slice(0,60));break}}}return [...new Set(o)]}"""
async def main():
  errs=[];bad=[];n=0
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=CHROME)
    P=[x for x in pages('') if x!='pl-']
    async def run(mode,L):
      nonlocal n
      g=await b.new_page(viewport={'width':1200,'height':900},color_scheme=mode);g.on('pageerror',lambda e:errs.append(str(e)));await seed(g,mode)
      for v in L:
        await g.evaluate("v=>{location.hash=v}",v);await g.wait_for_timeout(300);n+=1
        for x in await g.evaluate(JS,KEEP):bad.append(f'{v} {mode}: {x}')
    await asyncio.gather(*[run(m,P[i::2]) for m in ('light','dark') for i in (0,1)]);await b.close()
  for x in bad[:40]:print('BAD',x)
  print('pages checked',n);print('FAILED:',len(bad) or 'none');print('page errors',errs)
asyncio.run(main())

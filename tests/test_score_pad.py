"""Scoring pad (1.32.1-ah27): run keys all one size and font, Undo / Swap Ends / End Innings each their own colour, labels inside
their keys, readable writing, keys sink when pressed, and every wedge of the shot direction field saves its own direction."""
import asyncio,os
from applib import *
from playwright.async_api import async_playwright
os.chdir(HERE/'_build')
PAD=r"""()=>{const rgb=c=>c.match(/[\d.]+/g).map(Number),lum=c=>{const f=c.slice(0,3).map(v=>{v/=255;return v<=.03928?v/12.92:((v+.055)/1.055)**2.4});return .2126*f[0]+.7152*f[1]+.0722*f[2]};
 return [...document.querySelectorAll('.pad button')].map(e=>{const s=getComputedStyle(e),r=e.getBoundingClientRect(),g=document.createRange();g.selectNodeContents(e);const q=g.getBoundingClientRect(),a=lum(rgb(s.color)),b=lum(rgb(s.backgroundColor));
  return {k:e.dataset.a+(e.dataset.v||''),t:e.innerText.trim(),font:s.fontSize+s.fontFamily+s.fontWeight,bg:s.backgroundColor,w:Math.round(r.width),h:Math.round(r.height),fits:q.left>=r.left-.5&&q.right<=r.right+.5&&q.top>=r.top-.5&&q.bottom<=r.bottom+.5,con:(Math.max(a,b)+.05)/(Math.min(a,b)+.05),edge:/ 5px 0px/.test(s.boxShadow)}})}"""
LAST="()=>{const d=JSON.parse(localStorage.mockdb).matches.ml.ev;return d[d.length-1]}"
async def main():
  errs=[];bad=[]
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=CHROME)
    async def one(w,h,mode,old):
      lab=f'{w} {mode}'+(' old Safari' if old else '')
      def chk(t,ok,x=''):
        if not ok:bad.append(f'{lab}: {t} {x}')
      c=await b.new_context(viewport={'width':w,'height':h},color_scheme=mode);g=await c.new_page();g.on('pageerror',lambda e:errs.append(f'{lab}: {e}'))
      if old:await g.add_init_script('window.__FORCE_CSSFIX__=1')
      await seed(g,mode);await g.evaluate("location.hash='score'");await g.wait_for_timeout(300)
      K={x['k']:x for x in await g.evaluate(PAD)};runs=[K['run%d'%i] for i in range(7)]
      chk('all 15 keys there',len(K)==15,len(K))
      chk('0 to 6 share one font',len({x['font'] for x in runs})==1,{x['font'] for x in runs})
      chk('0 to 6 are one size',max(x['w'] for x in runs)-min(x['w'] for x in runs)<=1 and len({x['h'] for x in runs})==1)
      chk('Undo, Swap Ends, End Innings, WICKET and runs all differ in colour',len({K[k]['bg'] for k in ('undo','swap','end','wk','run1','xwd')})==6)
      for k,x in K.items():
        chk(k+' label fits',x['fits']);chk(k+' readable',x['con']>=4.5,round(x['con'],1));chk(k+' is raised',x['edge'])
      two=g.locator('[data-a=run][data-v="2"]');await two.evaluate("e=>e.scrollIntoView({block:'center'})");box=await two.bounding_box();await g.mouse.move(box['x']+20,box['y']+20);await g.mouse.down();await g.wait_for_timeout(150)
      chk('key sinks when pressed',await g.evaluate("getComputedStyle(document.querySelector('[data-a=run][data-v=\"2\"]')).transform")=='matrix(1, 0, 0, 1, 0, 4)')
      await g.mouse.up();await g.wait_for_timeout(250);e=await g.evaluate(LAST);chk('2 scored',e.get('k')=='ball' and e.get('r')==2,e)
      for z in ('fl','sq','mw','lo','lf','cv','pt','tm'):   # tap where the words are
        q=g.locator(f'g.dz[data-v={z}] text').first;await q.evaluate("e=>e.scrollIntoView({block:'center'})");r=await q.bounding_box();await g.mouse.click(r['x']+r['width']/2,r['y']+r['height']/2);await g.wait_for_timeout(120)
        e=await g.evaluate(LAST);chk(f'wedge {z} saves {z}',e.get('k')=='fix' and e.get('d')==z,e);chk(f'wedge {z} lit',await g.get_attribute(f'g.dz[data-v={z}]','aria-pressed')=='true')
      await g.focus('g.dz[data-v=cv]');await g.keyboard.press('Enter');await g.wait_for_timeout(120);chk('Enter key picks a wedge',(await g.evaluate(LAST)).get('d')=='cv')
      chk('field 220 px or less, words 12 px or more',await g.evaluate("(()=>{const e=document.querySelector('.dwh'),k=e.getBoundingClientRect().width;return k<=221&&17*k/300>=12})()"))
      chk('words stay inside their wedge',await g.evaluate("[...document.querySelectorAll('g.dz')].every(z=>{const p=z.querySelector('path'),m=p.getScreenCTM().inverse();return [...z.querySelectorAll('text')].every(t=>{const r=t.getBoundingClientRect();return [[r.left+1,r.top+5],[r.right-1,r.top+5],[r.left+1,r.bottom-4],[r.right-1,r.bottom-4]].every(([x,y])=>p.isPointInFill(new DOMPoint(x,y).matrixTransform(m)))})})"))
      n=await g.evaluate("JSON.parse(localStorage.mockdb).matches.ml.ev.filter(e=>e.k==='ball').length")
      await g.click('.pad [data-a=undo]');await g.wait_for_timeout(200)
      chk('Undo takes the ball off',await g.evaluate("JSON.parse(localStorage.mockdb).matches.ml.ev.filter(e=>e.k==='ball').length")==n-1)
      print('checked',lab);await c.close()
    await asyncio.gather(*[one(*x) for x in [(320,568,'light',0),(390,844,'light',0),(390,844,'dark',0),(768,1024,'light',1),(1024,768,'dark',1),(1440,900,'light',0)]]);await b.close()
  for x in bad[:30]:print('BAD',x)
  print('FAILED:',len(bad) or 'none');print('page errors',errs)
asyncio.run(main())

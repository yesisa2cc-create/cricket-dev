"""Home (1.32.1-ah51): the coloured panel at the top lines up with the tiles under it. On phones, iPads and computers, with
and without a live match, everything on Home starts and ends on the same two lines, and the panel's button words stay on one line."""
import asyncio
from applib import *
from playwright.async_api import async_playwright
SIZES=[(320,640),(390,844),(430,932),(767,900),(820,1180),(1180,820),(1440,900),(1920,1080)]
MEASURE="""()=>{const R=q=>{const e=document.querySelector(q);if(!e)return null;const r=e.getBoundingClientRect();return [Math.round(r.left),Math.round(r.right)]};
  const nets=[...document.querySelectorAll('.hst .dbtn>*')].find(b=>/nets/i.test(b.innerText)),g=document.createRange();let lines=0;
  if(nets){g.selectNodeContents(nets);lines=new Set([...g.getClientRects()].filter(r=>r.width>1).map(r=>Math.round(r.top))).size}
  return {top:R('.hmtop'),panel:R('.hst'),side:R('.hmside>*'),tiles:R('.hmg'),card:R('.dash>.card'),lines,scroll:document.documentElement.scrollWidth-innerWidth}}"""
fails=[];errs=[]
def chk(n,ok,x=''):
  print(n,bool(ok),x)
  if not ok:fails.append(n)
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=CHROME)
    for live in (True,False):
      pg=await (await b.new_context(viewport={'width':390,'height':844})).new_page();pg.on('pageerror',lambda e:errs.append(str(e)))
      await seed(pg,live=live)
      for w,h in SIZES:
        await pg.set_viewport_size({'width':w,'height':h});await pg.wait_for_timeout(300)
        m=await pg.evaluate(MEASURE);n='%d px, %s'%(w,'live match' if live else 'next match');T=m['tiles']
        near=lambda a,c:abs(a-c)<=1
        chk(n+': top row lines up with the tiles',T and near(m['top'][0],T[0]) and near(m['top'][1],T[1]),m)
        stacked=not m['side'] or w<768
        chk(n+': panel lines up',near(m['panel'][0],T[0]) and near((m['panel'] if stacked else m['side'])[1],T[1]))
        if m['side'] and w<768:chk(n+': tiles beside the panel stack at the same width',near(m['side'][0],T[0]) and near(m['side'][1],T[1]))
        if m['card']:chk(n+': Club Profile card is the same width',near(m['card'][0],T[0]) and near(m['card'][1],T[1]))
        if w>=390 and not live:chk(n+': Start nets session is on one line',m['lines']==1,m['lines'])
        chk(n+': no sideways scroll',m['scroll']<=0)
    await b.close()
  print('FAILED:',', '.join(fails) or 'none');print('page errors',errs)
asyncio.run(main())

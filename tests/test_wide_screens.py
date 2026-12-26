"""Every page fills the screen it is opened on (1.32.1-ah31): on an upright iPad, a sideways iPad, a laptop and a big
monitor the cards reach across at least 85% of the space beside the menu, cards don't overlap, and nothing scrolls sideways.
On a phone the cards stay in one column."""
import asyncio
from applib import *
from playwright.async_api import async_playwright
SIZES=[(820,1180),(1180,820),(1440,900),(1920,1080)]
SKIP={'score','sponsors'}   # the scoring pad sits beside its cards; sponsors has no cards until one is added
MEASURE="""()=>{const a=document.querySelector('#app'),n=document.querySelector('.appnav'),r=n&&n.getBoundingClientRect(),
  room=innerWidth-(r&&r.height>300?r.right:0),B=[...a.querySelectorAll('.card,.dc,.hubt,.hst')].map(e=>[e,e.getBoundingClientRect()]).filter(x=>x[1].width>40&&x[1].height>20);
  const top=B.filter(([e])=>!e.parentElement.closest('.card,.dc,.hst')).map(x=>x[1]);let over=0;
  top.forEach((p,i)=>top.slice(i+1).forEach(q=>{if(p.left<q.right-1&&q.left<p.right-1&&p.top<q.bottom-1&&q.top<p.bottom-1)over++}));
  return {fill:B.length?Math.round((Math.max(...B.map(x=>x[1].right))-Math.min(...B.map(x=>x[1].left)))/room*100):0,over,
    side:document.documentElement.scrollWidth-innerWidth,cols:new Set(top.map(p=>Math.round(p.left))).size}}"""
fails=[];errs=[]
async def size(b,w,h):
  pg=await (await b.new_context(viewport={'width':w,'height':h})).new_page();pg.on('pageerror',lambda e:errs.append(str(e)))
  await seed(pg)
  for v in pages('101'):
    if v in SKIP:continue
    await pg.evaluate("v=>location.hash=v",v);await pg.wait_for_timeout(300);m=await pg.evaluate(MEASURE)
    if m['side']>0:fails.append('%d %s scrolls sideways'%(w,v))
    if m['over']:fails.append('%d %s cards overlap'%(w,v))
    if w>=768 and m['fill']<85:fails.append('%d %s fills only %d%%'%(w,v,m['fill']))
    if w<768 and v in('account','favs','colours','privacy','users') and m['cols']!=1:fails.append('%d %s is not one column'%(w,v))
    if w>=1180 and v in('account','favs','colours','privacy','users') and m['cols']<2:fails.append('%d %s cards are not side by side'%(w,v))
  print('%d px: %d pages checked'%(w,len(pages('101'))-len(SKIP)))
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=CHROME)
    await asyncio.gather(*[size(b,*s) for s in [(390,844)]+SIZES]);await b.close()
  print('FAILED:',', '.join(fails) or 'none');print('page errors',errs)
asyncio.run(main())

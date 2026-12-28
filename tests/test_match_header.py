"""Scoring header (1.32.1-ah27): the match title with Team v Team under it, in scoring mode, out of it, and while another
phone is scoring. No title, or a title that is only the two teams, shows the teams once."""
import asyncio,os
from applib import *
from playwright.async_api import async_playwright
os.chdir(HERE/'_build')
A_,B_='Milton Keynes CC 2nd XI','Fringford CC Test 2nd XI'
CASES=[('League Div 4 · Round 2','League Div 4 · Round 2',A_+' v '+B_),('',A_+' v '+B_,None),(A_+' vs '+B_,A_+' v '+B_,None),('<b>Cup</b> & Final','<b>Cup</b> & Final',A_+' v '+B_)]
HEAD="()=>{const q=s=>{const e=document.querySelector('#app>.top '+s);return e?e.innerText.replace(/\\s+/g,' ').trim():null};return [q('h1'),q('p.mvs')]}"
async def main():
  errs=[];bad=[]
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=CHROME)
    async def one(title,h1,sub):
      d=club_db();d['matches']['ml']['title']=title;d['matches']['ml']['teams'][1]['name']=B_
      c=await b.new_context(viewport={'width':390,'height':844});g=await c.new_page();g.on('pageerror',lambda e:errs.append(str(e)))
      await seed(g,db=d);await g.evaluate("location.hash='score'");await g.wait_for_timeout(300)
      async def look(where):
        got=await g.evaluate(HEAD);ok=got==[h1,sub];print('ok ' if ok else 'BAD',where,'| title:',title or '(none)','|',got)
        if not ok:bad.append(where)
      await look('scoring mode')
      for _ in 'ab':await g.click('[data-a=exitsm]');await g.wait_for_timeout(150)
      for t in ('live','card','hl'):await g.click(f'[data-a=sctab][data-v={t}]');await g.wait_for_timeout(150);await look('not scoring, '+t)
      await g.evaluate("()=>{const d=JSON.parse(localStorage.mockdb);d.locks={ml:{uid:'u9',name:'Ben Ford',at:Date.now()}};localStorage.mockdb=JSON.stringify(d)}")
      await g.reload();await g.wait_for_timeout(900);await look('another phone scoring')
      if not await g.query_selector('[data-a=locktake]'):bad.append('no Take over button')
      await c.close()
    await asyncio.gather(*[one(*x) for x in CASES]);await b.close()
  print('FAILED:',bad or 'none');print('page errors',errs)
asyncio.run(main())

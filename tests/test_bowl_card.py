"""Batting Card and Bowling Card on the stream (1.32.1-ah27): each button shows its own board on the overlay for about 5 seconds,
the last one pressed wins, and the board then goes by itself. Figures on the board match the scorer's page."""
import asyncio,os
from applib import *
from playwright.async_api import async_playwright
os.chdir(HERE/'_build')
BD="(()=>{const b=document.querySelector('#board');return b&&b.classList.contains('show')?b.innerText.replace(/\\s+/g,' '):''})()"
async def main():
  errs=[];bad=[]
  def chk(t,ok,x=''):
    print(('ok  ' if ok else 'BAD ')+t);ok or bad.append((t,x))
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=CHROME);c=await b.new_context(viewport={'width':390,'height':844});g=await c.new_page();g.on('pageerror',lambda e:errs.append(str(e)))
    await seed(g,'light');await g.evaluate("location.hash='score'");await g.wait_for_timeout(400)
    ch=await g.evaluate("(()=>{const l=JSON.parse(localStorage.mockdb).live||{};return l.ch2&&l.ch2.matchId?2:1})()")
    o=await c.new_page();await o.set_viewport_size({'width':1280,'height':720});o.on('pageerror',lambda e:errs.append('ov: '+str(e)))
    await o.goto((HERE/'_build'/'index.html').as_uri()+f'?ov=1&ch={ch}#overlay');await o.wait_for_timeout(1500)
    chk('no board to start with',await o.evaluate(BD)=='')
    figs=await g.evaluate("[...document.querySelectorAll('table')].map(t=>t.innerText).find(t=>/bowlers/i.test(t))")
    await g.click('.l-ctrl [data-a=bowl5]');await o.wait_for_timeout(1200);t=await o.evaluate(BD);await o.screenshot(path='bowl_card.png')
    chk('bowling board shows','BOWLING' in t and 'ECON' in t,t)
    nm=[l.split('\t')[0].replace('*','').strip() for l in figs.split('\n') if '\t' in l and l.split('\t')[1].replace('.','').isdigit()]
    chk('every bowler on the scorer page is on the board',len(nm)>=2 and all(n.upper() in t for n in nm),(nm,t))
    r=await o.evaluate("(()=>{const r=document.querySelector('#board').getBoundingClientRect();return [r.left,r.top,innerWidth-r.right,innerHeight-r.bottom]})()");chk('board inside the picture',min(r)>=0,r)
    await o.wait_for_timeout(5200);chk('gone after 5 seconds',await o.evaluate(BD)=='')
    await g.click('.l-ctrl [data-a=card5]');await o.wait_for_timeout(1000);t=await o.evaluate(BD);chk('batting board shows',t!='' and 'ECON' not in t,t)
    await g.click('.l-ctrl [data-a=bowl5]');await o.wait_for_timeout(1000);chk('last one pressed wins','ECON' in await o.evaluate(BD))
    await o.wait_for_timeout(5200);chk('gone again',await o.evaluate(BD)=='')
    await g.click('[data-a=sctab][data-v=card]');await g.wait_for_timeout(200);chk('both buttons on the scorecard page',await g.locator('[data-a=card5]').count()==1 and await g.locator('[data-a=bowl5]').count()==1)
    await b.close()
  for x in bad:print(x)
  print('FAILED:',len(bad) or 'none');print('page errors',errs)
asyncio.run(main())

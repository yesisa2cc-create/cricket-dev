"""Undo Last keeps its arrow while a batter or bowler is being chosen, and no unfilled code shows on the page (1.32.1-ah49)."""
import asyncio,json,os,pathlib
from playwright.async_api import async_playwright
HERE=pathlib.Path(__file__).resolve().parent;B=HERE/'_build'
CHROME=os.environ.get('CHROME','/usr/bin/google-chrome')
P=['Player %d'%i for i in range(1,12)]
st,ns,bo={'k':'bat','s':'st','p':0},{'k':'bat','s':'ns','p':1},{'k':'bowl','p':3}
ball=lambda r,i,**k:dict({'k':'ball','r':r,'t':1000+i},**k)
STEPS={'opening partner':([st],'Opening Batter'),'opening bowler':([st,ns],'Opening Bowler'),
 'new batter after a wicket':([st,ns,bo,ball(4,1),ball(0,2,w={'p':0,'how':'bowled'})],'New Batter'),
 'new over':([st,ns,bo]+[ball(0,i) for i in range(6)],'New Over')}
FAIL=[]
def ok(n,c,x=''):
  print(('ok   ' if c else 'FAIL ')+n,x if not c else '')
  if not c:FAIL.append(n)
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=CHROME);errs=[]
    for name,(ev,title) in STEPS.items():
      g=await (await b.new_context(viewport={'width':400,'height':860},device_scale_factor=2)).new_page();g.on('pageerror',lambda e:errs.append(str(e)))
      m={'id':'m1','title':'T','created':1790000000000,'overs':20,'maxBo':4,'wdR':1,'nbR':1,'ball':'leather','toss':{'w':0,'el':'bat'},'batFirst':0,'ch':2,
        'teams':[{'name':'Home','short':'HOM','col':'#0b4169','players':P},{'name':'Away','short':'AWA','col':'#a00','players':P}],'ev':ev}
      await g.goto('file://'+str(B/'index.html'))
      await g.evaluate("d=>localStorage.setItem('mockdb',d)",json.dumps({'matches':{'m1':m},'live':{'ch2':{'matchId':'m1','pcMode':'score'}}}))
      await g.goto('file://'+str(B/'index.html')+'#score');await g.reload();await g.wait_for_timeout(900)
      if name=='new over':await g.click('[data-a=overok]');await g.wait_for_timeout(200)   # the over is confirmed first (1.32.1-ah67)
      t=await g.evaluate('document.body.innerText');ok(name+': the choice is showing',title in t,t[:300])
      u=await g.query_selector('.card.sheet [data-a=undo]');ok(name+': Undo Last is there',u)
      ok(name+': with its arrow and nothing else',u and await u.query_selector('svg') and (await u.inner_text()).strip()=='Undo Last',u and await u.inner_text())
      ok(name+': no unfilled code on the page','${' not in t)
      if name.startswith('new batter') and u:
        await u.scroll_into_view_if_needed();await g.screenshot(path=str(B/'undo_symbol.png'))
        await u.click();await g.wait_for_timeout(300);ok('it undoes the wicket',not await g.query_selector('.card.sheet [data-a=pick]'))
      await g.context.close()
    await b.close()
  print('FAILED:',FAIL or 'none');print('page errors',errs);assert not FAIL and not errs
asyncio.run(main())

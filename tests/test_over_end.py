"""End of an over (1.32.1-ah67): after the last ball the scorer confirms End Over, and can still put that shot on the field. Only then
come the new batter (after a wicket) and "New Over: Who Is Bowling?". Undo goes back one step at a time. The field also stays after the
last ball of an innings. Checked on a phone, an iPad both ways and a computer."""
import asyncio,os
from applib import *
from playwright.async_api import async_playwright
os.chdir(HERE/'_build')
def db1(n,runs,o=10,out=(),first=None):
  d=club_db();ev=(first or [])+overs(n,runs,out);d['matches']['ml']=match('ml',o,ev);return d
EV="()=>JSON.parse(localStorage.mockdb).matches.ml.ev"
async def main():
  errs=[];bad=[];n=0
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=CHROME)
    for w,h,mode in ((400,800,'light'),(768,954,'dark'),(1024,698,'light'),(1366,768,'dark')):
      c=await b.new_context(viewport={'width':w,'height':h},color_scheme=mode);g=await c.new_page();g.on('pageerror',lambda e:errs.append(str(e)))
      def ok(t,v,x=''):
        nonlocal n;n+=1
        if not v:bad.append(f'{w}: {t} {x}')
      async def start(d):await seed(g,mode,db=d);await g.evaluate("location.hash='score'");await g.wait_for_timeout(400)
      body=lambda:g.evaluate("document.querySelector('.l-body').innerText");has=lambda q:g.evaluate("q=>!!document.querySelector('.l-body '+q)",q)
      async def tap(q):await g.locator(q).first.click(timeout=5000);await g.wait_for_timeout(150)
      last=lambda:g.evaluate("()=>{const e=JSON.parse(localStorage.mockdb).matches.ml.ev;return e[e.length-1]}")
      balls=lambda:g.evaluate("()=>JSON.parse(localStorage.mockdb).matches.ml.ev.filter(e=>e.k==='ball').length")
      cov='.dkeys [data-v=cv][data-r=o]'
      # a scoring shot off the last ball
      await start(db1(5,[1,0,0,0,0]));await tap('.pad [data-a=run][data-v="4"]');t=await body()
      ok('End of Over 1 shown, with the runs off it','End of Over 1' in t and '5 runs off the over' in t,t[:200]);ok('no bowler question yet','Who Is Bowling' not in t and not await has('[data-a=pick]'));ok('no scoring keys',not await has('.pad'))
      ok('field shown for the last ball',await has('.dwh') and 'Tap where the 4 went' in t)
      F=await g.evaluate("()=>[...document.querySelectorAll('.ovend .k3g button')].map(e=>{const r=e.getBoundingClientRect();return [e.innerText.trim(),Math.round(r.width),Math.round(r.height),r.left>=0&&r.right<=innerWidth]})")
      ok('two buttons, one size, on the screen',[x[0] for x in F]==['End Over','Undo Last'] and abs(F[0][1]-F[1][1])<=1 and F[0][2]==F[1][2] and all(x[3] for x in F),F);ok('nothing wider than the screen',await g.evaluate("document.documentElement.scrollWidth<=innerWidth"))
      await g.evaluate("document.querySelector('.ovend').scrollIntoView({block:'start'})");await g.wait_for_timeout(100)
      Y=await g.evaluate("()=>{const q=s=>document.querySelector(s).getBoundingClientRect(),o=q('.ovend [data-a=overok]'),f=q('.ovend .dwh');return [Math.round(f.top),Math.round(f.bottom),Math.round(o.top),Math.round(o.bottom),innerHeight,document.elementFromPoint(o.x+o.width/2,o.y+o.height/2)?.closest('[data-a]')?.dataset.a]}")
      ok('field first, then End Over, both on one screen',0<=Y[0]<Y[1]<=Y[2]<Y[3]<=Y[4] and Y[5]=='overok',Y)
      await g.evaluate("scrollTo(0,0)");await g.wait_for_timeout(100)
      if w==400:ok('End Over in view from the top of the page on a phone',await g.evaluate("document.querySelector('[data-a=overok]').getBoundingClientRect().bottom<=innerHeight"))
      await g.screenshot(path=f'over_end_{w}.png')
      await g.locator(cov).dispatch_event('click');await g.wait_for_timeout(150);e=await last();ok('shot saved on the last ball',e.get('d')=='cv' and e.get('k')=='fix',e);t=await body();ok('still waiting for End Over','End of Over 1' in t and 'Deep cover' in t,t[:200])
      await tap('.l-ctrl [data-a=mark]') if await g.locator('.l-ctrl [data-a=mark]').count() else None
      ok('Mark Moment does not end the over','End of Over 1' in await body());await tap('.ovend [data-a=undo]')
      k=await balls();await tap('[data-a=overok]');t=await body();ok('then the bowler question','Who Is Bowling' in t and 'End of Over' not in t,t[:200]);ok('nothing extra saved',(await last()).get('k')=='fix')
      await tap('.l-body [data-a=undo]');ok('Undo goes back to End of Over and keeps the ball','End of Over 1' in await body() and await balls()==k)
      await tap('.ovend [data-a=undo]');ok('Undo again takes the ball off',await has('.pad') and await balls()==k-1)
      await tap('.pad [data-a=run][data-v="0"]');t=await body();ok('asked again for the new last ball, no field for a dot ball','End of Over 1' in t and '1 run off' in t and not await has('.dwh'),t[:200])
      await tap('[data-a=overok]');await tap('.l-body [data-a=pick]');ok('scoring goes on',await has('.pad') and (await last()).get('k')=='bowl')
      await tap('.pad [data-a=undo]');ok('Undo after the bowler asks for the bowler again','Who Is Bowling' in await body())
      await g.reload();await g.wait_for_timeout(1200);ok('opened again between overs: asks once more','End of Over 1' in await body())
      await tap('.l-ctrl [data-a=end]');ok('End Innings still opens from here',await has('.sheet [data-a=cancel]'));await tap('.sheet [data-a=cancel]');ok('and Cancel comes back','End of Over 1' in await body())
      # a wicket off the last ball
      await start(db1(5,[0]));await tap('[data-a=wk]');await tap('[data-a=wok]') if await g.locator('[data-a=wok]').count() else await tap('.sheet .kgo, .sheet .kend');t=await body()
      ok('wicket: End of Over first','End of Over 1' in t,t[:200]);await tap('[data-a=overok]');t=await body();ok('then the new batter','New Batter' in t,t[:200]);await tap('.l-body [data-a=pick]');ok('then the bowler','Who Is Bowling' in await body())
      # the last ball of an innings, and of the match
      await start(db1(11,[1,0],2));await tap('.pad [data-a=run][data-v="4"]');t=await body();ok('innings over: field stays','Overs complete' in t and 'End of Over' not in t and await has('.dwh') and await has('[data-a=nextinn]'),t[:200])
      await g.locator(cov).dispatch_event('click');await g.wait_for_timeout(150);ok('and saves',(await last()).get('d')=='cv');await tap('.l-body [data-a=nextinn]');ok('second innings starts','Opening Batter' in await body() and not await has('.dwh'))
      d=db1(12,[0],2);d['matches']['ml']['ev']+=[{'k':'inn'}]+overs(2,[0]);await start(d);await tap('.pad [data-a=run][data-v="6"]');t=await body();ok('match won: field stays','Target reached' in t and await has('.dwh'),t[:200])
      await g.locator(cov).dispatch_event('click');await g.wait_for_timeout(150);ok('and saves after the match',(await last()).get('d')=='cv' and 'Target reached' in await body())
      await c.close()
    await b.close()
  print(n,'checks');print('FAILED:',bad or 'none');print(errs)
  if bad or errs:raise SystemExit(1)
asyncio.run(main())

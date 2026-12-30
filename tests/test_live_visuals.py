"""Phase 4 (1.32.1-ah25): optional shot direction, match fields, and the live worm,
Manhattan and wagon wheel on the scorecard (with a labelled demo before the first ball)."""
import asyncio,os,pathlib
from playwright.async_api import async_playwright
HERE=pathlib.Path(__file__).resolve().parent
U=(HERE/'_build'/'index.html').as_uri()
CHROME=os.environ.get('CHROME','/usr/bin/google-chrome')
os.chdir(HERE/'_build')
bad=[]
def check(n,ok):
  print(n,ok)
  if not ok:bad.append(n)
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=CHROME)
    pg=await b.new_page(viewport={'width':430,'height':900});errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    await pg.goto(U+'#home');await pg.evaluate("localStorage.clear()");await pg.reload();await pg.wait_for_timeout(500)
    await pg.goto(U+'#new');await pg.wait_for_timeout(500)
    await pg.fill('#overs','5')
    await pg.fill('#apl','\n'.join('A%d'%i for i in range(1,12)));await pg.fill('#bpl','\n'.join('B%d'%i for i in range(1,12)))
    await pg.click('button[type=submit]');await pg.wait_for_timeout(700)
    db=lambda:pg.evaluate("JSON.parse(localStorage.getItem('mockdb')||'{}')")
    m=list((await db())['matches'].values())[0]
    meta=m.get('meta') or {}
    check('match fields saved alongside',all(k in meta for k in ['season','team_id','team_category','game_type','competition','rule_type','pc_match_id']))
    # demo before the first ball
    await pg.goto(U+'#card');await pg.wait_for_timeout(500)
    t=await pg.inner_text('#lviz')
    check('demo charts clearly labelled','Demo' in t and 'made-up' in t)
    check('demo has worm, Manhattan, wagon wheel',all(x in t for x in ['Worm','Manhattan','Wagon Wheel']))
    await pg.goto(U+'#score');await pg.wait_for_timeout(500)
    async def picks():
      for _ in range(7):
        el=await pg.query_selector('[data-a=overok],[data-a=pick]')
        if not el:return
        await el.click();await pg.wait_for_timeout(60)
    await picks()
    check('no direction row before a scoring shot',await pg.query_selector('.dirp') is None)
    await pg.click('[data-a=run][data-v="4"] >> nth=0');await pg.wait_for_timeout(200);await picks()
    check('direction row after a four',await pg.query_selector('.dirp') is not None)
    await pg.locator('[data-a=dir][data-v=cv]').first.dispatch_event('click');await pg.wait_for_timeout(200)
    check('chosen zone shown','Cover' in await pg.inner_text('.dirp'))
    m=list((await db())['matches'].values())[0];ev=m['ev']
    check('direction saved as a fix on the ball',ev[-1].get('k')=='fix' and ev[-1].get('d')=='cv' and ev[ev[-1]['i']]['k']=='ball')
    await pg.click('[data-a=run][data-v="0"] >> nth=0');await pg.wait_for_timeout(150);await picks()
    check('no direction row after a dot',await pg.query_selector('.dirp') is None)
    await pg.click('[data-a=run][data-v="1"] >> nth=0');await pg.wait_for_timeout(150);await picks()
    await pg.locator('[data-a=dir][data-v=mw]').first.dispatch_event('click');await pg.wait_for_timeout(150)
    n0=len(list((await db())['matches'].values())[0]['ev'])
    await pg.click('[data-a=undo]');await pg.wait_for_timeout(200)
    n1=len(list((await db())['matches'].values())[0]['ev'])
    check('undo removes the ball and its direction',n0-n1==2)
    for r in ['6','2','0','1','4','0','0','1']:
      await pg.click(f'[data-a=run][data-v="{r}"] >> nth=0');await pg.wait_for_timeout(80);await picks()
      if r in ('6','2') and await pg.query_selector('.dirp'):
        await pg.locator('[data-a=dir][data-v=%s]'%('lo' if r=='6' else 'sq')).first.dispatch_event('click');await pg.wait_for_timeout(80)
    await pg.goto(U+'#card');await pg.wait_for_timeout(500)
    t=await pg.inner_text('#lviz')
    check('real charts, no demo label','Demo' not in t)
    check('wagon wheel has 3 shots',await pg.locator('#lviz .wag .wl').count()==3)
    # the stands (1.32.1-ah63): a 4 to cover, a 6 to long on, a 2 to square leg; best stand gold; a line only for boundaries
    Z=await pg.evaluate("Object.fromEntries([...document.querySelectorAll('#lviz .wag .wst')].map(g=>[g.dataset.z,+g.querySelector('.wsv').textContent]))")
    check('runs in each stand',Z=={'fl':0,'sq':2,'mw':0,'lo':6,'lf':0,'cv':4,'pt':0,'tm':0})
    check('only the best stand is gold',await pg.evaluate("[...document.querySelectorAll('#lviz .wag .top')].map(g=>g.dataset.z).join()")=='lo')
    check('a line for each shot, ball for the 6',[await pg.locator('#lviz .wag '+q).count() for q in ('.w2 path','.w4 path','.w6 path:not(.wlh)','.w6 circle')]==[1,1,1,1])
    check('1, 2, 3, 4 and 6 each have their own colour, same in the key',await pg.evaluate("(()=>{const k=[...document.querySelectorAll('#lviz .wgk i')].map(e=>getComputedStyle(e).backgroundColor);return k.length===5&&new Set(k).size===5&&k[3]===getComputedStyle(document.querySelector('#lviz .wag .w4 path')).stroke})()"))
    check('grass goes past the rope, a 4 stops at it, a 6 clears it',await pg.evaluate("(()=>{const g=q=>+document.querySelector('#lviz .wag '+q).getAttribute('r'),len=q=>document.querySelector('#lviz .wag '+q).getTotalLength(),R=g('.wgb');return g('.wgi')<R&&R<g('.wgr')&&Math.abs(len('.w4 path')-R)<.5&&len('.w6 path')>R+5})()"))
    check('both circles one thickness; every line one thickness',await pg.evaluate("""()=>{const g=document.querySelector('#lviz .wag'),sw=(e)=>parseFloat(getComputedStyle(e).strokeWidth),L=[1,2,3,4,6].map(r=>{const n=document.createElementNS('http://www.w3.org/2000/svg','g'),p=document.createElementNS('http://www.w3.org/2000/svg','path');n.setAttribute('class','wl w'+r);n.append(p);g.append(n);const v=sw(p);n.remove();return v});
      return sw(g.querySelector('.wgb'))===sw(g.querySelector('.wgi'))&&L[0]===L[1]&&L[1]===L[2]&&L[3]===L[2]&&L[4]===L[2]&&sw(g.querySelector('.w6 .wlh'))>L[4]}"""))
    check('key counts each kind',await pg.evaluate("[...document.querySelectorAll('#lviz .wgk li')].map(e=>e.innerText.replace(/\\s+/g,' ').trim()).join()")=='0 Ones,1 Twos,0 Threes,1 Fours,1 Sixes')
    check('says how many runs have no direction','12 of 18 runs off the bat have a direction' in t)
    async def inside():return await pg.evaluate("""()=>{const g=document.querySelector('#lviz .wag'),r=g.getBoundingClientRect(),c=[r.x+r.width/2,r.y+r.height/2],u=r.width/308;
      return [...g.querySelectorAll('.wst')].every(s=>{const n=s.querySelector('.wsv').getBoundingClientRect(),d=Math.hypot(n.x+n.width/2-c[0],n.y+n.height/2-c[1])/u;return d>112&&d<135&&s.querySelector('textPath').getComputedTextLength()<100})}""")
    check('names and totals fit their stands',await inside())
    check('Manhattan has bars',await pg.locator('#lviz svg rect.k1').count()>=2)
    await pg.screenshot(path='live-visuals.png',full_page=True)
    for md in ['light','dark']:
      await pg.emulate_media(color_scheme=md);await pg.wait_for_timeout(200)
      el=pg.locator('#lviz .wag');await el.scroll_into_view_if_needed();bx=await el.bounding_box()
      await pg.screenshot(path=f'wagon-{md}.png',clip={'x':0,'y':bx['y']-30,'width':430,'height':bx['height']+70})
    check('wagon wheel field is grass green',await pg.evaluate("getComputedStyle(document.querySelector('#lviz .wag .wgr')).fill")=='rgb(47, 125, 58)')
    await pg.set_viewport_size({'width':1280,'height':900});await pg.wait_for_timeout(300)
    w=await pg.evaluate("document.documentElement.scrollWidth");check('no sideways scroll on desktop',w<=1280)
    print('FAILED:',bad or 'none')
    print(errs);await b.close()
asyncio.run(main())

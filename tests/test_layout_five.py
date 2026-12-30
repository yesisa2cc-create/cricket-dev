"""Layout fixes from the design review (1.32.1-ah57): scoring keys on the first screen of a phone with the full tables under them, scoring tables
whole on an upright iPad, Club Squad fields not cut off, Club Fines' Owed always in view, and button groups one size on phones."""
import asyncio
from applib import *
from playwright.async_api import async_playwright
CUT="""()=>[...document.querySelectorAll('.mbt input,.mbt select')].filter(e=>{const r=e.getBoundingClientRect(),t=e.tagName==='SELECT'?(e.selectedOptions[0]||{}).text||'':e.value,x=document.createElement('canvas').getContext('2d');x.font=getComputedStyle(e).font;
 return x.measureText(t).width+(e.tagName==='SELECT'?30:20)>r.width}).map(e=>e.value+' '+Math.round(e.getBoundingClientRect().width))"""
EQ="""()=>[...document.querySelectorAll('.row.eqb')].filter(p=>p.offsetWidth).flatMap(p=>{const W=p.getBoundingClientRect().width,k=[...p.children].filter(e=>e.matches('button,.btn')&&e.offsetWidth).map(e=>e.getBoundingClientRect()),part=k.filter(r=>r.width<W-2).map(r=>Math.round(r.width));
 return part.length&&Math.max(...part)-Math.min(...part)>1||k.some(r=>r.right>innerWidth)?[p.innerText.slice(0,40)]:[]})"""
SIDE="()=>document.documentElement.scrollWidth-innerWidth"
bad=[];errs=[]
def ok(t,c,x=''):
  if not c:bad.append(f'{t} {x}')
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=CHROME)
    async def page(w,h,mode='light',old=False):
      c=await b.new_context(viewport={'width':w,'height':h},color_scheme=mode);g=await c.new_page();g.on('pageerror',lambda e:errs.append(f'{w}: {e}'))
      if old:await g.add_init_script('window.__FORCE_CSSFIX__=1')
      await seed(g,mode);return g
    async def go(g,v):
      await g.evaluate("v=>location.hash=v",v);await g.wait_for_timeout(350)
    async def score(w,h,mode,old=False):
      g=await page(w,h,mode,old);await go(g,'score');lab=f'score {w}x{h} {mode}'
      P=await g.evaluate("(()=>{const q=s=>document.querySelector(s).getBoundingClientRect();return [q('.pad').top,q('.pad').bottom,q('.l-info').top,q('.l-quick').height]})()")
      ok(lab+': every key on the first screen',P[0]>0 and P[1]<=h,P);ok(lab+': full tables under the keys',P[2]>=P[1],P);ok(lab+': nothing off the side',await g.evaluate(SIDE)<=0)
      T=await g.evaluate("""()=>[...document.querySelectorAll('.qk .qbt')].map(e=>{const r=e.getBoundingClientRect(),b=e.querySelector('button'),x=r.right-20;let n=0;for(let y=r.top-30;y<r.bottom+30;y++)if(document.elementFromPoint(x,y)===b)n++;return n})""")
      ok(lab+': both batters easy to tap, 44 px high across the line',len(T)==2 and min(T)>=43,T)
      t=await g.inner_text('.qk');ok(lab+': short score says it all',all(x in t for x in ('51/2','Need 30 from 21','B Ford *','D Lee','J Carter','0/27')),t)
      if w==390 and mode=='light':
        await g.click('.pad [data-a=run][data-v="4"]');await g.wait_for_timeout(250);t=await g.inner_text('.qk');ok('a four moves the short score','55/2' in t and 'Need 26 from 20' in t,t)
        await g.click('.pad [data-a=undo]');await g.wait_for_timeout(250);ok('undo puts it back','51/2' in await g.inner_text('.qk'))
        await g.click('.qk [data-a=batmenu]');await g.wait_for_timeout(250);ok('tapping a batter opens the options',await g.locator('.l-body .sheet').count()==1)
      await g.context.close()
    async def wide(w,h):
      g=await page(w,h);await go(g,'score');lab=f'score {w}x{h}'
      ok(lab+': short score is for phones only',not await g.is_visible('.l-quick'))
      C=await g.evaluate("[...document.querySelectorAll('.l-info .scroll')].map(e=>e.scrollWidth-e.clientWidth)");ok(lab+': no table column cut off',len(C)==2 and max(C)<=0,C);await g.context.close()
    async def rest(w):
      g=await page(w,800);await go(g,'club')
      C=[x for x in await g.evaluate(CUT) if len(x.rsplit(' ',1)[0])<=(16 if w==390 else 6)];ok(f'club {w}: roles, teams and usual names in full',not C and await g.locator('.mbt tr').count()>5,C)
      H=await g.evaluate("[...document.querySelectorAll('.mbt input,.mbt select,.mbt button,.mba input,.mba select,.mba>button')].map(e=>Math.round(e.getBoundingClientRect().height))");ok(f'club {w}: every box one height',len(set(H))==1 and H[0]>=40,set(H))
      if w==390:
        W=await g.evaluate("[...document.querySelectorAll('.mbt input,.mbt select,.mba input,.mba select,.mba>button')].map(e=>Math.round(e.getBoundingClientRect().width))");ok('club: name, role and team one width',max(W)-min(W)<=1,set(W))
      await go(g,'fines');R=await g.evaluate("[...document.querySelectorAll('.fnt tbody tr')].map(r=>Math.max(...[...r.children].filter(c=>c.offsetWidth).map(c=>c.getBoundingClientRect().right)))")
      ok(f'fines {w}: Owed and Paid all in view',R and max(R)<=w-16,R);t=await g.inner_text('.fnt');ok(f'fines {w}: fined and paid still shown','fine: £5.00 · paid £0.00' in t,t)
      for v in ('fixtures','card','fines','hl','report','membership','clubprofile','past-md','analysis','users','stream','club','score'):
        await go(g,v);E=await g.evaluate(EQ);ok(f'{v} {w}: buttons in a group are one size',not E,E);ok(f'{v} {w}: nothing off the side',await g.evaluate(SIDE)<=0)
        if v in ('fixtures','card','fines','hl'):ok(f'{v} {w}: has a button group',await g.locator('.row.eqb').count()>0)
      await g.context.close()
    async def after(mode):   # the buttons when a match is over: all 3D, one size, a symbol each in the colour of the writing
      g=await page(390,844,mode);await go(g,'score')
      for _ in range(12):
        if await g.locator('.sheet a[href="#report"]').count():break
        k=g.locator('.pad [data-a=run][data-v="6"]');await (k if await k.count() else g.locator('.l-body [data-a=pick]:not([disabled]),.l-body [data-a=overok]').last).click(timeout=5000);await g.wait_for_timeout(200)   # the over is confirmed, then a new one asks for the bowler
      R=await g.evaluate("""()=>[...document.querySelectorAll('.sheet .k3g>*')].map(e=>{const v=e.querySelector('svg'),r=e.getBoundingClientRect();return [e.innerText.trim(),e.classList.contains('k3d'),!!v&&getComputedStyle(v).stroke===getComputedStyle(e).color,Math.round(r.width),Math.round(r.height)]})""")
      ok(f'after a match {mode}: five buttons, all 3D with a symbol in the colour of the writing',len(R)==5 and all(x[1] and x[2] for x in R),R);ok(f'after a match {mode}: one size',len({x[3] for x in R[:4]})==1 and len({x[4] for x in R})==1,R)
      await g.context.close()
    async def emoji():
      g=await page(390,844)
      await go(g,'home');T=await g.evaluate("[...document.querySelectorAll('.abt')].map(e=>[e.innerText.trim(),e.querySelector('img').alt])");ok('the top bar says Pavilion next to the badge',T and all(x==['Pavilion','Pitch Comedians'] for x in T),T)
      for v in pages('101')+['score']:
        await go(g,v);E=await g.evaluate("[...document.querySelectorAll('#app button,#app .btn')].map(e=>e.innerText).filter(t=>/[\\u{1F300}-\\u{1FAFF}\\u25B6\\u25A0]/u.test(t))");ok(f'{v}: no emoji on a button',not E,E)
        E=await g.evaluate("[...document.querySelectorAll('#app button,#app .btn')].map(e=>e.innerText).filter(t=>t.includes('${')||t.includes('undefined'))");ok(f'{v}: no code on a button',not E,E)
        E=await g.evaluate("""()=>[...document.querySelectorAll('#app .row,#app .k3g')].map(p=>[...p.children].filter(e=>e.matches('button,.btn')&&e.offsetWidth&&e.dataset.a!=='scinn'/* a team badge */)).filter(k=>{const n=k.filter(e=>e.querySelector('svg.ks')).length;return n&&n<k.length}).map(k=>k.map(e=>e.innerText.trim()+(e.querySelector('svg')?'*':'')).join(' | '))""");ok(f'{v}: a symbol on every button in a group, or on none',not E,E)
      await g.context.close()
    async def week(mode):   # headings in a week with a fixture, whatever day the test runs
      g=await page(390,800,mode);await go(g,'availweek')
      for _ in range(3):
        if await g.get_by_text('Back-up (').count():break
        await g.click('[data-a=avwk][data-v="1"]');await g.wait_for_timeout(200)
      R=await g.evaluate("""()=>{const n=c=>c.match(/[\\d.]+/g).map(Number),L=c=>{const f=n(c).slice(0,3).map(v=>{v/=255;return v<=.03928?v/12.92:((v+.055)/1.055)**2.4});return .2126*f[0]+.7152*f[1]+.0722*f[2]};
       return [...document.querySelectorAll('#app .card .sm')].filter(e=>/^(Yes|No|Back-up).*\\(\\d+\\)$/.test(e.innerText)).map(e=>{const a=L(getComputedStyle(e).color),b=L(getComputedStyle(e.closest('.card')).backgroundColor);return (Math.max(a,b)+.05)/(Math.min(a,b)+.05)})}""")
      ok(f'this week {mode}: headings easy to read',len(R)>=4 and min(R)>=4.5,R);await g.context.close()
    await asyncio.gather(after('light'),after('dark'),emoji(),week('light'),week('dark'),score(390,664,'light'),score(430,740,'dark'),score(375,667,'light'),score(360,640,'light',True),wide(820,1180),wide(834,1194),wide(1024,768),rest(390),rest(320))
    await b.close()
  print('layout checks failed:',bad);print(errs+bad)
asyncio.run(main())

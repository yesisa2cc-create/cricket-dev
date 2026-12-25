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
NAME=dict(fl='Fine leg',sq='Square leg',mw='Midwicket',lo='Long on',lf='Long off',cv='Cover',pt='Point',tm='Third man')
POS="(()=>{const w=document.querySelector('.dwh').getBoundingClientRect(),X=w.x+w.width/2,Y=w.y+w.width/2,o={};document.querySelectorAll('g.dz').forEach(z=>{const t=[...z.querySelectorAll('text')].map(t=>t.getBoundingClientRect());o[z.dataset.v]=[t.reduce((a,r)=>a+r.x+r.width/2,0)/t.length-X,t.reduce((a,r)=>a+r.y+r.height/2,0)/t.length-Y]});return o})()"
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
        chk(f'{z} says recorded',await g.locator('.dok').inner_text()==NAME[z]+' recorded');chk(f'{z} ball shown',await g.locator('.dhit.new').count()==1)
      P0=await g.get_attribute('[data-a=dhand][data-v=R]','aria-pressed');P=await g.evaluate(POS)
      chk('batter at the top, off side on the left',all(P[z][0]<0 for z in ('lf','cv','pt','tm')) and all(P[z][0]>0 for z in ('lo','mw','sq','fl')) and P['tm'][1]<0 and P['fl'][1]<0 and P['lf'][1]>0 and P['lo'][1]>0 and P['cv'][1]>P['pt'][1] and P['mw'][1]>P['sq'][1],P)
      chk('right-hander unless told otherwise',P0=='true')
      await g.click('[data-a=dhand][data-v=L]');await g.wait_for_timeout(150)
      Q=await g.evaluate(POS);chk('left-hander is the mirror image',all(abs(P[z][0]+Q[z][0])<2 and abs(P[z][1]-Q[z][1])<2 for z in P),(P,Q));chk('side labels swap',(await g.locator('.dfld>span').first.inner_text()).split()[0]=='Leg')
      chk('hand saved with the match',list((await g.evaluate("JSON.parse(localStorage.mockdb).matches.ml.hands")).values())==['L']);chk('hand choice is not an event',(await g.evaluate(LAST)).get('d')=='tm')
      q=g.locator('g.dz[data-v=cv] text').first;await q.evaluate("e=>e.scrollIntoView({block:'center'})");r=await q.bounding_box();await g.mouse.click(r['x']+r['width']/2,r['y']+r['height']/2);await g.wait_for_timeout(120);chk('left-hander cover saves cover',(await g.evaluate(LAST)).get('d')=='cv')
      await g.focus('g.dz[data-v=cv]');await g.keyboard.press('Enter');await g.wait_for_timeout(120);chk('Enter key picks a wedge',(await g.evaluate(LAST)).get('d')=='cv')
      chk('field 220 px or less, words 12 px or more',await g.evaluate("(()=>{const e=document.querySelector('.dwh'),k=e.getBoundingClientRect().width;return k<=221&&17*k/300>=12})()"))
      chk('words stay inside their wedge',await g.evaluate("[...document.querySelectorAll('g.dz')].every(z=>{const p=z.querySelector('path'),m=p.getScreenCTM().inverse();return [...z.querySelectorAll('text')].every(t=>{const r=t.getBoundingClientRect();return [[r.left+1,r.top+5],[r.right-1,r.top+5],[r.left+1,r.bottom-4],[r.right-1,r.bottom-4]].every(([x,y])=>p.isPointInFill(new DOMPoint(x,y).matrixTransform(m)))})})"))
      n=await g.evaluate("JSON.parse(localStorage.mockdb).matches.ml.ev.filter(e=>e.k==='ball').length")
      await g.click('.pad [data-a=undo]');await g.wait_for_timeout(200)
      chk('Undo takes the ball off',await g.evaluate("JSON.parse(localStorage.mockdb).matches.ml.ev.filter(e=>e.k==='ball').length")==n-1)
      D={}
      for r in (1,2,3,4,5,6):
        await g.click(f'.pad [data-a=run][data-v="{r}"]');await g.wait_for_timeout(120)
        if await g.locator('g.dz').count()==0:chk(f'field shown after a {r}',False);continue
        await g.locator('g.dz[data-v=cv]').dispatch_event('click');await g.wait_for_timeout(1300)
        D[r]=await g.evaluate("(()=>{const q=document.querySelector('.dhit circle'),x=q.getAttribute('cx')-150,y=q.getAttribute('cy')-150;return Math.hypot(x,y)/141})()")
        chk(f'only a 6 flies ({r})',(await g.locator('.dhit.fly').count()==1)==(r==6))
        if r==6:chk('ball clear of the side labels',await g.evaluate("(()=>{const b=document.querySelector('.dhit circle').getBoundingClientRect();return [...document.querySelectorAll('.dfld>span')].every(s=>{const k=s.getBoundingClientRect();return b.right<=k.left||b.left>=k.right||b.bottom<=k.top||b.top>=k.bottom})&&b.left>=0&&b.right<=innerWidth})()"))
        await g.click('.pad [data-a=undo]');await g.wait_for_timeout(120)
      chk('ball stops short for 1, 2, 3, reaches the rope for 4, clears it for 6',D[1]<D[2]<D[3]<.8 and abs(D[4]-1)<.01 and D[5]<1 and D[6]>1.05,D)
      # the batting hand on the career card turns the field by itself, for the batter who hit the ball even after a single
      await g.evaluate("()=>{const d=JSON.parse(localStorage.mockdb),M=d.matches.ml;delete M.hands;for(const T of M.teams)for(const n of T.players){const x=d.club.main.members.find(y=>y.name===n);if(x)x.hand='RHB';else d.club.main.members.push({id:'z'+n,name:n,hand:'RHB'})}localStorage.mockdb=JSON.stringify(d)}");await g.reload();await g.wait_for_timeout(500)
      await g.click('.pad [data-a=run][data-v="1"]');await g.wait_for_timeout(200);who=(await g.locator('.dhnd>span').inner_text()).replace(' bats','');onst=await g.evaluate("[...document.querySelectorAll('td')].map(t=>t.innerText.trim()).find(t=>/ \\*$/.test(t))")
      chk('after a single the field is for who hit it',who not in (onst or ''),(who,onst))
      await g.evaluate("n=>{const d=JSON.parse(localStorage.mockdb);d.club.main.members.find(y=>y.name===n).hand='LHB';localStorage.mockdb=JSON.stringify(d)}",who);await g.reload();await g.wait_for_timeout(500)
      chk('left-hander on the career card turns the field',await g.get_attribute('[data-a=dhand][data-v=L]','aria-pressed')=='true' and (await g.evaluate(POS))['cv'][0]>0)
      # the wagon wheel chart turns the same way when that batter is picked
      W="[...document.querySelectorAll('#lviz .wag text')].map(t=>t.textContent).join()";X="(()=>{const l=document.querySelector('#lviz .wag .wl');return l.getAttribute('x2')-l.getAttribute('x1')})()"
      await g.evaluate("()=>{const d=JSON.parse(localStorage.mockdb),M=d.matches.ml;M.ev=M.ev.filter(e=>!(e.k==='fix'&&e.d));const j=M.ev.map(e=>e.k).lastIndexOf('ball');M.ev.push({k:'fix',i:j,d:'cv',t:1});localStorage.mockdb=JSON.stringify(d)}");await g.evaluate("location.hash='card'");await g.reload();await g.wait_for_timeout(600)
      await g.click('[data-a=lvinn][data-v="1"]');await g.wait_for_timeout(200)
      chk('chart with only a left-hander is mirrored',await g.evaluate(W)=='Behind,Off,Leg,Straight' and await g.evaluate(X)>0,await g.evaluate(W))
      await g.evaluate("()=>{const d=JSON.parse(localStorage.mockdb),M=d.matches.ml;M.ev.forEach((e,i)=>{if(e.k==='ball'&&e.r>0)M.ev.push({k:'fix',i,d:'cv',t:1})});localStorage.mockdb=JSON.stringify(d)}");await g.reload();await g.wait_for_timeout(600);await g.click('[data-a=lvinn][data-v="1"]');await g.wait_for_timeout(200)
      chk('chart for the whole innings: off side on the left',await g.evaluate(W)=='Behind,Leg,Off,Straight' and await g.evaluate(X)<0,await g.evaluate(W))
      print('checked',lab);await c.close()
    await asyncio.gather(*[one(*x) for x in [(320,568,'light',0),(390,844,'light',0),(390,844,'dark',0),(768,1024,'light',1),(1024,768,'dark',1),(1440,900,'light',0)]]);await b.close()
  for x in bad[:30]:print('BAD',x)
  print('FAILED:',len(bad) or 'none');print('page errors',errs)
asyncio.run(main())

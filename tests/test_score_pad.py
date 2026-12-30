"""Scoring pad (1.32.1-ah27): run keys all one size and font, Undo / Swap Ends / End Innings each their own colour, labels inside
their keys, readable writing, keys sink when pressed, and the shot direction field saves the exact spot tapped (1.32.1-ah68)."""
import asyncio,math,os
from applib import *
from playwright.async_api import async_playwright
os.chdir(HERE/'_build')
PAD=r"""()=>{const rgb=c=>c.match(/[\d.]+/g).map(Number),lum=c=>{const f=c.slice(0,3).map(v=>{v/=255;return v<=.03928?v/12.92:((v+.055)/1.055)**2.4});return .2126*f[0]+.7152*f[1]+.0722*f[2]};
 return [...document.querySelectorAll('.pad button')].map(e=>{const s=getComputedStyle(e),r=e.getBoundingClientRect(),g=document.createRange();g.selectNodeContents(e);const q=g.getBoundingClientRect(),a=lum(rgb(s.color)),b=lum(rgb(s.backgroundColor));
  return {k:e.dataset.a+(e.dataset.v||''),t:e.innerText.trim(),font:s.fontSize+s.fontFamily+s.fontWeight,bg:s.backgroundColor,w:Math.round(r.width),h:Math.round(r.height),fits:q.left>=r.left-.5&&q.right<=r.right+.5&&q.top>=r.top-.5&&q.bottom<=r.bottom+.5,con:(Math.max(a,b)+.05)/(Math.min(a,b)+.05),edge:/ 5px 0px/.test(s.boxShadow)}})}"""
GREEN=r"""()=>[...document.querySelectorAll('#app button.on,#app .kon,#app .minibar,#app .ts')].filter(e=>e.offsetWidth).filter(e=>{const s=getComputedStyle(e);return ['backgroundColor','color','borderBottomColor'].some(k=>{const c=(s[k].match(/[\d.]+/g)||[]).map(Number);return !(c.length>3&&c[3]<.2)&&c[1]>45&&c[1]>c[0]+14&&c[1]>c[2]+8})}).map(e=>e.innerText.slice(0,20))"""
LAST="()=>{const d=JSON.parse(localStorage.mockdb).matches.ml.ev;return d[d.length-1]}"
NAME=dict(o=dict(fl='Fine leg',sq='Deep square leg',mw='Deep midwicket',lo='Long on',lf='Long off',cv='Deep cover',pt='Deep point',tm='Third man'),
          i=dict(fl='Short fine leg',sq='Square leg',mw='Midwicket',lo='Mid on',lf='Mid off',cv='Cover',pt='Point',tm='Slips'))
ANG=dict(lf=22.5,cv=67.5,pt=112.5,tm=157.5,fl=202.5,sq=247.5,mw=292.5,lo=337.5)
SPOT="(()=>{const c=document.querySelector('.dhit circle');return [(c.getAttribute('cx')-150)/120,(c.getAttribute('cy')-150)/120]})()"
async def tap(g,x,y):   # x, y from the middle of the pitch, 1 = the rope
  await g.evaluate("document.querySelector('.dwh').scrollIntoView({block:'center'})");r=await g.locator('.dwh').bounding_box();k=r['width']/300*120
  await g.mouse.click(r['x']+r['width']/2+x*k,r['y']+r['height']/2+y*k);await g.wait_for_timeout(120)
def scr(a,l,left=False):   # where an angle and distance are on the screen: batter at the top, off side on the left for a right-hander
  t=math.radians((-a if left else a)+180);return l*math.sin(t),-l*math.cos(t)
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
      chk('WICKET has its icon',await g.locator('.pad .kw svg').count()==1)
      R=[(x['w']/x['h']) for x in runs];chk('keys are in proportion (1.1 to 2.4 wide for 1 high)',1.1<=min(R) and max(R)<=2.4,R)
      H=await g.evaluate("(()=>{const e=document.querySelector('#app>.top'),r=e.getBoundingClientRect(),q=e.querySelector('[data-a=exitsm]'),s=getComputedStyle(q);return [parseFloat(getComputedStyle(e).borderRadius),r.left,innerWidth-r.right,s.color!==s.backgroundColor]})()")
      chk('scoring header is a rounded tile like the other pages',H[0]>=20 and H[1]>=10 and H[2]>=10 and H[3],H)
      two=g.locator('[data-a=run][data-v="2"]');await two.evaluate("e=>e.scrollIntoView({block:'center'})");box=await two.bounding_box();await g.mouse.move(box['x']+20,box['y']+20);await g.mouse.down();await g.wait_for_timeout(150)
      chk('key sinks when pressed',await g.evaluate("getComputedStyle(document.querySelector('[data-a=run][data-v=\"2\"]')).transform")=='matrix(1, 0, 0, 1, 0, 4)')
      await g.mouse.up();await g.wait_for_timeout(250);e=await g.evaluate(LAST);chk('2 scored',e.get('k')=='ball' and e.get('r')==2,e)
      OV=await g.evaluate("(()=>{const q=s=>document.querySelector(s).getBoundingClientRect(),h=q('.dhb2'),b=q('.l-body'),i=q('.l-info'),f=q('.dwh'),x=(a,c)=>a.left<c.right-1&&a.right>c.left+1&&a.top<c.bottom-1&&a.bottom>c.top+1;return [h.left>=b.left-1&&h.right<=b.right+1,!x(h,i),!x(h,f)]})()")
      chk('Right / Left stay in their own column, clear of the score and the field',OV==[True]*3,OV)
      if w in (768,1024):   # iPad: batting hand, whole field and keys on one screen (on its side: from the top of the page)
        await g.set_viewport_size({'width':w,'height':954 if w==768 else 698});await g.evaluate("w=>scrollTo(0,w===1024?0:document.querySelector('.pad').getBoundingClientRect().top+scrollY-12)",w);await g.wait_for_timeout(150)
        V=await g.evaluate("['.pad','.dhnd','.dwh'].map(q=>{const r=document.querySelector(q).getBoundingClientRect();return [Math.round(r.top),Math.round(r.bottom),innerHeight]})");chk('iPad: keys, field and Right / Left on one screen',all(t>=0 and b<=i for t,b,i in V),V)
      chk('nothing written on the field before a tap',await g.locator('.dwh text').count()==0)
      for ring,z,off,l in [(q,z,o,d) for q,o,d in (('i',-14,.35),('o',13,.8)) for z in ANG]:   # anywhere in an area, close in and in the deep: the exact spot is saved, and the position worked out from it
        A=ANG[z]+off;x,y=scr(A,l);await tap(g,x,y);e=await g.evaluate(LAST)
        chk(f'{ring} {z}: exact spot saved',e.get('k')=='fix' and e.get('d')==z and e.get('dr')==ring and abs(e.get('a',999)-A)<=2 and abs(e.get('l',9)-l)<=.02,e)
        P=await g.evaluate(SPOT);chk(f'{ring} {z}: ball lands where tapped',math.hypot(P[0]-x,P[1]-y)<.03,(P,x,y))
        chk(f'only {z} stand lit',await g.evaluate("[...document.querySelectorAll('.dzs.on')].map(e=>e.dataset.z).join()")==z)
        chk(f'{ring} {z} shows its name, outside the field',await g.locator('.dok').inner_text()==NAME[ring][z] and await g.locator('.dwh .dok').count()==0);chk(f'{z} ball shown',await g.locator('.dhit.new').count()==1)
      n0=await g.evaluate("JSON.parse(localStorage.mockdb).matches.ml.ev.length");await tap(g,.99,-.99);await tap(g,0,0);chk('the corners and the middle of the pitch save nothing',await g.evaluate("JSON.parse(localStorage.mockdb).matches.ml.ev.length")==n0)
      await tap(g,*scr(60,.3));q=await g.evaluate(SPOT);await tap(g,*scr(75,.45));P=await g.evaluate(SPOT);chk('two shots to Cover land in two places',math.hypot(P[0]-q[0],P[1]-q[1])>.1,(q,P))
      P0=await g.get_attribute('[data-a=dhand][data-v=R]','aria-pressed')
      chk('right-hander unless told otherwise',P0=='true')
      # drawn like the wagon wheel chart, with its inner circle (1.32.1-ah68)
      chk('two circles, one thickness, grass past the boundary, inner circle as on the chart',await g.evaluate("(()=>{const c=[...document.querySelectorAll('.dwc')],r=c.map(e=>+e.getAttribute('r'));return c.length===2&&getComputedStyle(c[0]).strokeWidth===getComputedStyle(c[1]).strokeWidth&&Math.abs(r[0]/r[1]-56/92)<.005&&r[1]<+document.querySelector('.dwf').getAttribute('r')})()"))
      chk('no position names on the field, only the ball',await g.evaluate("[...document.querySelectorAll('.dwh text')].map(t=>t.textContent).join()")=='2')
      # batting hand switched after a tap: the ball stays put and the name changes sides
      await tap(g,*scr(75,.45));P=await g.evaluate(SPOT);await g.click('[data-a=dhand][data-v=L]');await g.wait_for_timeout(150);Q=await g.evaluate(SPOT);e=await g.evaluate(LAST)
      chk('switching hand keeps the ball where it was tapped',math.hypot(P[0]-Q[0],P[1]-Q[1])<.02,(P,Q));chk('and names it for a left-hander',e.get('d')=='mw' and e.get('dr')=='i' and abs(e['a']-285)<=2 and await g.locator('.dok').inner_text()=='Midwicket',e)
      chk('side labels swap',(await g.locator('.dfld>span').first.inner_text()).split()[0]=='Leg');chk('hand saved with the match',list((await g.evaluate("JSON.parse(localStorage.mockdb).matches.ml.hands")).values())==['L'])
      await g.click('[data-a=dhand][data-v=L]');await g.wait_for_timeout(120);chk('pressing the same hand again changes nothing',(await g.evaluate(LAST))==e)
      await tap(g,*scr(60,.8,True));e=await g.evaluate(LAST);chk('left-hander: cover is on the right',e.get('d')=='cv' and e.get('dr')=='o' and abs(e['a']-60)<=2,e)
      # by name, for a keyboard or a screen reader: out of sight until a key reaches it, saves the area with no spot
      chk('names for the keyboard are out of sight',await g.evaluate("(()=>{const r=document.querySelector('.dkeys').getBoundingClientRect();return r.width<=1&&r.height<=1&&document.querySelectorAll('.dkeys button').length===16})()"))
      await g.focus('.dkeys [data-v=pt][data-r=i]');chk('they show when a key moves to them',(await g.locator('.dkeys').bounding_box())['height']>30);await g.keyboard.press('Enter');await g.wait_for_timeout(120);e=await g.evaluate(LAST)
      chk('Enter picks a position, with no made-up spot',e.get('d')=='pt' and e.get('dr')=='i' and 'a' not in e,e);P=await g.evaluate(SPOT);x,y=scr(112.5,.44,True);chk('and the old spot is not kept',math.hypot(P[0]-x,P[1]-y)<.02,(P,x,y))
      chk('field 291 px or less',await g.evaluate("document.querySelector('.dwh').getBoundingClientRect().width<=291"))
      n=await g.evaluate("JSON.parse(localStorage.mockdb).matches.ml.ev.filter(e=>e.k==='ball').length")
      await g.click('.pad [data-a=undo]');await g.wait_for_timeout(200)
      chk('Undo takes the ball off',await g.evaluate("JSON.parse(localStorage.mockdb).matches.ml.ev.filter(e=>e.k==='ball').length")==n-1)
      B=await g.evaluate("[...document.querySelectorAll('.l-ctrl .k3g .k3d')].map(e=>{const r=e.getBoundingClientRect(),q=document.createRange();q.selectNodeContents(e);const k=q.getBoundingClientRect();return {t:e.innerText.trim(),h:Math.round(r.height),fits:k.left>=r.left+2&&k.right<=r.right-2&&k.top>=r.top&&k.bottom<=r.bottom,edge:/ 5px 0px/.test(getComputedStyle(e).boxShadow),svg:!!e.querySelector('svg')}})")
      chk('innings and match buttons are 3D, one height, labels fit',len(B)>=5 and len({x['h'] for x in B})==1 and all(x['fits'] and x['edge'] for x in B),B);chk('End Match has the power symbol',[x['svg'] for x in B if x['t']=='End Match']==[True],B)
      D={}
      # a 1 or 3 stops where tapped but never on the rope; a 4 reaches the rope and a 6 clears it, even when tapped short
      E={}
      for r,l,want in ((1,.2,.2),(1,.7,.7),(3,1.1,.96),(4,.4,1),(4,1.1,1),(6,.4,1.16)):
        await g.click(f'.pad [data-a=run][data-v="{r}"]');await g.wait_for_timeout(100);left=await g.get_attribute('[data-a=dhand][data-v=L]','aria-pressed')=='true';x,y=scr(100,l,left);await tap(g,x,y);P=await g.evaluate(SPOT);E[r,l]=[math.hypot(*P),want]
        chk(f'{r} tapped at {l}: right length and direction',abs(math.hypot(*P)-want)<.03 and abs(math.atan2(*P)-math.atan2(x,y))<.06,(P,want));await g.click('.pad [data-a=undo]');await g.wait_for_timeout(100)
      chk('ball is red, not pink',await g.evaluate("[...document.querySelectorAll('#dwbl stop')].every(s=>{const c=s.getAttribute('stop-color').slice(1).match(/../g).map(x=>parseInt(x,16));return c[0]>c[1]*2&&c[0]>c[2]*2})"))
      # pop-ups: every button a 3D key, labels fit and start with a capital
      KC="q=>{const k=[...document.querySelectorAll(q+' .kon')];return [k.length,k.filter(e=>{const p=document.createElement('i');p.style.background=getComputedStyle(document.documentElement).getPropertyValue('--tile');document.body.append(p);const v=c=>{const n=c.match(/[\d.]+/g).slice(0,3).map(Number);return c.startsWith('color(')?n.map(x=>x*255):n},t=v(getComputedStyle(p).backgroundColor),b=v(getComputedStyle(e).backgroundColor);p.remove();return b.every((x,i)=>Math.abs(x-t[i]*.82)<2)}).length]}";KN={'page':await g.evaluate(KC,'.l-ctrl .card:first-child')}
      await g.click('.pad [data-a=run][data-v="1"]');await g.wait_for_timeout(120);KN['hand']=await g.evaluate(KC,'.dhb2');await g.click('.pad [data-a=undo]');await g.wait_for_timeout(120)
      SH=r"()=>[...document.querySelectorAll('.sheet button')].map(e=>{const r=e.getBoundingClientRect(),q=document.createRange();q.selectNodeContents(e);const k=q.getBoundingClientRect(),s=getComputedStyle(e);return {t:e.innerText.trim(),a:e.dataset.a,ok:/ 5px 0px/.test(s.boxShadow)&&parseFloat(s.borderRadius)>=10&&s.outlineStyle==='none'&&k.left>=r.left+2&&k.right<=r.right-2&&k.top>=r.top&&k.bottom<=r.bottom&&r.left>=0&&r.right<=innerWidth,svg:!!e.querySelector('svg path')}})"
      for sel in ('[data-a=wk]','[data-a=x][data-v=wd]','[data-a=x][data-v=nb]','[data-a=x][data-v=b]','[data-a=x][data-v=lb]','[data-a=end]','.l-ctrl [data-a=endm]'):
        await g.locator(sel).first.click();await g.wait_for_timeout(100);B=[]
        for how in ((None,'caught','run out','stumped') if sel=='[data-a=wk]' else (None,)):
          if how:await g.click(f'[data-a=wh][data-v="{how}"]');await g.wait_for_timeout(80)
          B+=await g.evaluate(SH)
        KN['wk' if 'wk' in sel else sel[-3:-1]]=await g.evaluate(KC,'.sheet')
        chk('pop-up buttons are 3D and fit '+sel,len(B)>=2 and all(x['ok'] for x in B),[x for x in B if not x['ok']][:3])
        chk('pop-up capitals '+sel,all(w[0].isupper() for x in B if x['a']!='wf' for w in x['t'].replace('(','').split() if w[0].isalpha() and w not in ('the','from')),[x['t'] for x in B])
        if sel=='[data-a=wk]':chk('8 wicket types, words only',len({x['t'] for x in B if x['a']=='wh'})==8 and not any(x['svg'] for x in B if x['a']=='wh') and 'LBW' in [x['t'] for x in B])
        await g.locator('.sheet [data-a=cancel]').click();await g.wait_for_timeout(80)
      chk('Right / Left are 3D',await g.evaluate("[...document.querySelectorAll('[data-a=dhand]')].every(e=>/ 5px 0px/.test(getComputedStyle(e).boxShadow))"))
      # one style: same face shading and same rim on every key, nothing drawn round the chosen one
      ST=await g.evaluate("[...document.querySelectorAll('.pad button,.k3d')].filter(e=>e.offsetWidth).map(e=>{const s=getComputedStyle(e);return [e.innerText.trim(),s.backgroundImage,s.boxShadow.replace(/(rgba?|color)\\([^)]*\\) 0px 5px 0px 0px/,'EDGE'),s.outlineStyle,s.borderTopWidth].concat([])})")
      chk('all keys drawn the same way',len(ST)>25 and len({tuple(x[1:]) for x in ST})==1 and 'EDGE' in ST[0][2] and ST[0][3]=='none',{tuple(x[1:]):x[0] for x in ST})
      chk('chosen keys are a darker shade of the theme colour',all(KN[k][0]>=1 and KN[k][0]==KN[k][1] for k in ('page','wk','nb','hand')),KN)
      for r in (1,2,3,4,5,6):
        await g.click(f'.pad [data-a=run][data-v="{r}"]');await g.wait_for_timeout(120)
        if await g.locator('.dwh').count()==0:chk(f'field shown after a {r}',False);continue
        await g.locator('.dkeys [data-v=cv][data-r=o]').dispatch_event('click');await g.wait_for_timeout(1300)
        D[r]=await g.evaluate("+document.querySelector('.dhit').dataset.d")
        chk(f'only a 6 flies and leaves a curve ({r})',(await g.locator('.dhit.fly').count()==1)==(r==6) and ('Q' in await g.get_attribute('.dhl','d'))==(r==6));chk(f'line for a {r} has the wagon wheel colour',await g.evaluate("getComputedStyle(document.querySelector('.dhl')).stroke")=={1:'rgb(255, 255, 255)',2:'rgb(79, 195, 255)',3:'rgb(27, 42, 107)',4:'rgb(255, 216, 77)',5:'rgb(255, 159, 67)',6:'rgb(211, 32, 43)'}[r]);chk(f'ball in the right place for {r} in the deep',await g.evaluate("(()=>{const q=document.querySelector('.dhit circle'),d=Math.hypot(q.getAttribute('cx')-150,q.getAttribute('cy')-150),[i,R]=[...document.querySelectorAll('.dwc')].map(e=>+e.getAttribute('r'));return %d===6?d>R+5:%d===4?Math.abs(d-R)<1:d>i&&d<R})()"%(r,r)));chk(f'ball says {r}',await g.locator('.dhit text').text_content()==str(r))
        if r==6:chk('ball clear of the side labels',await g.evaluate("(()=>{const b=document.querySelector('.dhit circle').getBoundingClientRect();return [...document.querySelectorAll('.dfld>span')].every(s=>{const k=s.getBoundingClientRect();return b.right<=k.left||b.left>=k.right||b.bottom<=k.top||b.top>=k.bottom})&&b.left>=0&&b.right<=innerWidth})()"))
        await g.click('.pad [data-a=undo]');await g.wait_for_timeout(120)
      chk('ball stops short for 1, 2, 3, reaches the rope for 4, clears it for 6',D[1]<D[2]<D[3]<.9 and abs(D[4]-1)<.01 and D[5]<1 and D[6]>1.05,D)
      # the batting hand on the career card turns the field by itself, for the batter who hit the ball even after a single
      await g.evaluate("()=>{const d=JSON.parse(localStorage.mockdb),M=d.matches.ml;delete M.hands;for(const T of M.teams)for(const n of T.players){const x=d.club.main.members.find(y=>y.name===n);if(x)x.hand='RHB';else d.club.main.members.push({id:'z'+n,name:n,hand:'RHB'})}localStorage.mockdb=JSON.stringify(d)}");await g.reload();await g.wait_for_timeout(500)
      await g.click('.pad [data-a=run][data-v="1"]');await g.wait_for_timeout(200);who=(await g.locator('.dhnd>span').inner_text()).replace(' bats','');onst=await g.evaluate("[...document.querySelectorAll('td')].map(t=>t.innerText.trim()).find(t=>/ \\*$/.test(t))")
      chk('after a single the field is for who hit it',who not in (onst or ''),(who,onst))
      await g.evaluate("n=>{const d=JSON.parse(localStorage.mockdb);d.club.main.members.find(y=>y.name===n).hand='LHB';localStorage.mockdb=JSON.stringify(d)}",who);await g.reload();await g.wait_for_timeout(500)
      chk('left-hander on the career card turns the field',await g.get_attribute('[data-a=dhand][data-v=L]','aria-pressed')=='true' and (await g.locator('.dfld>span').first.inner_text()).split()[0]=='Leg')
      # the wagon wheel chart turns the same way when that batter is picked
      W="[...document.querySelectorAll('#lviz .wag .wst')].map(g=>[g.dataset.z,g.querySelector('.wsv').getAttribute('x')<150?'left':'right']).filter(z=>['cv','mw'].includes(z[0])).join()";X="+document.querySelector('#lviz .wag .wl').dataset.x"
      await g.evaluate("()=>{const d=JSON.parse(localStorage.mockdb),M=d.matches.ml;M.ev=M.ev.filter(e=>!(e.k==='fix'&&e.d));const j=M.ev.map(e=>e.k).lastIndexOf('ball');M.ev.push({k:'fix',i:j,d:'cv',t:1});localStorage.mockdb=JSON.stringify(d)}");await g.evaluate("location.hash='card'");await g.reload();await g.wait_for_timeout(600)
      await g.click('[data-a=lvinn][data-v="1"]');await g.wait_for_timeout(200)
      chk('chart with only a left-hander is mirrored',await g.evaluate(W)=='mw,left,cv,right' and await g.evaluate(X)>0,await g.evaluate(W))
      await g.evaluate("()=>{const d=JSON.parse(localStorage.mockdb),M=d.matches.ml;M.ev.forEach((e,i)=>{if(e.k==='ball'&&e.r>0)M.ev.push({k:'fix',i,d:'cv',t:1})});localStorage.mockdb=JSON.stringify(d)}");await g.reload();await g.wait_for_timeout(600);await g.click('[data-a=lvinn][data-v="1"]');await g.wait_for_timeout(200)
      chk('chart for the whole innings: off side on the left',await g.evaluate(W)=='mw,right,cv,left' and await g.evaluate(X)<0,await g.evaluate(W))
      # the chart draws a shot at the spot tapped, and an older shot as before
      await g.evaluate("()=>{const d=JSON.parse(localStorage.mockdb),M=d.matches.ml;M.ev=M.ev.filter(e=>!(e.k==='fix'&&e.d));const B=M.ev.map((e,i)=>e.k==='ball'&&e.r===1&&!e.x?i:-1).filter(i=>i>=0).slice(-2);M.ev.push({k:'fix',i:B[0],d:'cv',dr:'o',t:1},{k:'fix',i:B[1],d:'cv',dr:'o',a:50,l:.7,t:1});localStorage.mockdb=JSON.stringify(d)}");await g.reload();await g.wait_for_timeout(600);await g.click('[data-a=lvinn][data-v="1"]');await g.wait_for_timeout(200)
      Z=await g.evaluate("[...document.querySelectorAll('#lviz .wag .wl path')].map(p=>{const m=p.getAttribute('d').match(/[\\d.]+/g).map(Number);return [(m[2]-150)/92,(m[3]-150)/92]})");x,y=scr(50,.7)
      chk('chart: one shot at the exact spot, the older one still drawn',len(Z)==2 and sum(math.hypot(a-x,b-y)<.02 for a,b in Z)==1 and all(a<0 for a,b in Z),(Z,x,y))
      # nothing chosen is in the app's first green when a theme is on (4s, 6s and FOUR chips keep it on purpose)
      for t in ('live','card','hl'):
        await g.evaluate("location.hash='score'");await g.wait_for_timeout(100);await g.click(f'[data-a=sctab][data-v={t}]');await g.wait_for_timeout(200)
        G=await g.evaluate(GREEN);chk(f'theme colours on the {t} tab',G==[],G)
      print('checked',lab);await c.close()
    await asyncio.gather(*[one(*x) for x in [(320,568,'light',0),(390,844,'light',0),(390,844,'dark',0),(768,1024,'light',1),(1024,768,'dark',1),(1440,900,'light',0)]]);await b.close()
  for x in bad[:30]:print('BAD',x)
  print('FAILED:',len(bad) or 'none');print('page errors',errs)
asyncio.run(main())

"""Scoring pad (1.32.1-ah27): run keys all one size and font, Undo / Swap Ends / End Innings each their own colour, labels inside
their keys, readable writing, keys sink when pressed, and every wedge of the shot direction field saves its own direction."""
import asyncio,os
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
POS="(()=>{const w=document.querySelector('.dwh').getBoundingClientRect(),X=w.x+w.width/2,Y=w.y+w.width/2,o={};document.querySelectorAll('g.dz.out').forEach(z=>{const t=[...z.querySelectorAll('text')].map(t=>t.getBoundingClientRect());o[z.dataset.v]=[t.reduce((a,r)=>a+r.x+r.width/2,0)/t.length-X,t.reduce((a,r)=>a+r.y+r.height/2,0)/t.length-Y]});return o})()"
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
      for ring,z in [(q,z) for q in 'io' for z in ('fl','sq','mw','lo','lf','cv','pt','tm')]:   # tap where the words are: 8 positions inside the circle, 8 in the deep
        q=g.locator(f'g.dz[data-v={z}][data-r={ring}] text').first;await q.evaluate("e=>e.scrollIntoView({block:'center'})");r=await q.bounding_box();await g.mouse.click(r['x']+r['width']/2,r['y']+r['height']/2);await g.wait_for_timeout(120)
        e=await g.evaluate(LAST);chk(f'{ring} {z} saves itself',e.get('k')=='fix' and e.get('d')==z and e.get('dr')==ring,e);chk(f'only {ring} {z} lit',await g.evaluate("[...document.querySelectorAll('g.dz[aria-pressed=true]')].map(e=>e.dataset.r+e.dataset.v).join()")==ring+z)
        chk(f'{z} shows its name',await g.locator('.dok').inner_text()==NAME[ring][z]);chk(f'{z} ball shown',await g.locator('.dhit.new').count()==1)
      P0=await g.get_attribute('[data-a=dhand][data-v=R]','aria-pressed');P=await g.evaluate(POS)
      chk('batter at the top, off side on the left',all(P[z][0]<0 for z in ('lf','cv','pt','tm')) and all(P[z][0]>0 for z in ('lo','mw','sq','fl')) and P['tm'][1]<0 and P['fl'][1]<0 and P['lf'][1]>0 and P['lo'][1]>0 and P['cv'][1]>P['pt'][1] and P['mw'][1]>P['sq'][1],P)
      chk('right-hander unless told otherwise',P0=='true')
      # drawn like the wagon wheel chart (1.32.1-ah66)
      CON=await g.evaluate("""()=>{const cv=document.createElement('canvas').getContext('2d',{willReadFrequently:true}),px=(...c)=>{cv.clearRect(0,0,1,1);for(const x of c){cv.fillStyle=x;cv.fillRect(0,0,1,1)}return [...cv.getImageData(0,0,1,1).data]},lum=c=>{const f=c.slice(0,3).map(v=>{v/=255;return v<=.03928?v/12.92:((v+.055)/1.055)**2.4});return .2126*f[0]+.7152*f[1]+.0722*f[2]};
        let bg=[];for(let e=document.querySelector('.dwh');e;e=e.parentElement){const c=getComputedStyle(e).backgroundColor;bg.unshift(c)}
        return Math.min(...[...document.querySelectorAll('g.dz:not(.on):not(.via)')].map(z=>{const out=z.dataset.r==='o',f=getComputedStyle(z.querySelector(out?'.dzs':'.dzg')).fill,a=lum(px(...bg,f)),b=lum(px(getComputedStyle(z.querySelector('text')).fill));return (Math.max(a,b)+.05)/(Math.min(a,b)+.05)}))}""")
      chk('names on the field and stands are readable',4.5<=CON<22,CON)
      chk('two circles, one thickness, grass past the boundary',await g.evaluate("(()=>{const c=[...document.querySelectorAll('.dwc')],r=c.map(e=>+e.getAttribute('r'));return c.length===2&&getComputedStyle(c[0]).strokeWidth===getComputedStyle(c[1]).strokeWidth&&r[0]<r[1]&&r[1]<+document.querySelector('.dwf').getAttribute('r')})()"))
      await g.click('[data-a=dhand][data-v=L]');await g.wait_for_timeout(150)
      Q=await g.evaluate(POS);chk('left-hander is the mirror image',all(abs(P[z][0]+Q[z][0])<2 and abs(P[z][1]-Q[z][1])<2 for z in P),(P,Q));chk('side labels swap',(await g.locator('.dfld>span').first.inner_text()).split()[0]=='Leg')
      chk('hand saved with the match',list((await g.evaluate("JSON.parse(localStorage.mockdb).matches.ml.hands")).values())==['L']);chk('hand choice is not an event',(await g.evaluate(LAST)).get('d')=='tm')
      q=g.locator('g.dz.out[data-v=cv] text').first;await q.evaluate("e=>e.scrollIntoView({block:'center'})");r=await q.bounding_box();await g.mouse.click(r['x']+r['width']/2,r['y']+r['height']/2);await g.wait_for_timeout(120);chk('left-hander cover saves cover',(await g.evaluate(LAST)).get('d')=='cv')
      await g.focus('g.dz.out[data-v=cv]');await g.keyboard.press('Enter');await g.wait_for_timeout(120);chk('Enter key picks a wedge',(await g.evaluate(LAST)).get('d')=='cv')
      chk('field 291 px or less, words 10.4 px or more',await g.evaluate("(()=>{const e=document.querySelector('.dwh'),k=e.getBoundingClientRect().width;return k<=291&&12*k/300>=10.4})()"),await g.evaluate("document.querySelector('.dwh').getBoundingClientRect().width"))
      O=await g.evaluate("[...document.querySelectorAll('g.dz')].filter(z=>!(()=>{if(z.dataset.r==='o')return z.querySelector('text').getComputedTextLength()<=z.querySelector('.dzp').getTotalLength()-2;const p=z.querySelector('path'),m=p.getScreenCTM().inverse();return [...z.querySelectorAll('text')].every(t=>{const r=t.getBoundingClientRect();return [[r.left+1,r.top+5],[r.right-1,r.top+5],[r.left+1,r.bottom-4],[r.right-1,r.bottom-4]].every(([x,y])=>p.isPointInFill(new DOMPoint(x,y).matrixTransform(m)))})})()).map(z=>z.dataset.r+z.dataset.v)");chk('words stay inside their wedge',O==[],O)
      n=await g.evaluate("JSON.parse(localStorage.mockdb).matches.ml.ev.filter(e=>e.k==='ball').length")
      await g.click('.pad [data-a=undo]');await g.wait_for_timeout(200)
      chk('Undo takes the ball off',await g.evaluate("JSON.parse(localStorage.mockdb).matches.ml.ev.filter(e=>e.k==='ball').length")==n-1)
      B=await g.evaluate("[...document.querySelectorAll('.l-ctrl .k3g .k3d')].map(e=>{const r=e.getBoundingClientRect(),q=document.createRange();q.selectNodeContents(e);const k=q.getBoundingClientRect();return {t:e.innerText.trim(),h:Math.round(r.height),fits:k.left>=r.left+2&&k.right<=r.right-2&&k.top>=r.top&&k.bottom<=r.bottom,edge:/ 5px 0px/.test(getComputedStyle(e).boxShadow),svg:!!e.querySelector('svg')}})")
      chk('innings and match buttons are 3D, one height, labels fit',len(B)>=5 and len({x['h'] for x in B})==1 and all(x['fits'] and x['edge'] for x in B),B);chk('End Match has the power symbol',[x['svg'] for x in B if x['t']=='End Match']==[True],B)
      D={}
      # inside the circle the ball stays inside it for 1, 2 and 3; in the deep it goes past it; a 4 reaches the rope from either
      E={}
      for r in (1,3,4):
        await g.click(f'.pad [data-a=run][data-v="{r}"]');await g.wait_for_timeout(100)
        for ring in 'io':
          await g.locator(f'g.dz.{"in" if ring=="i" else "out"}[data-v=lf]').dispatch_event('click');await g.wait_for_timeout(100);E[ring,r]=float(await g.get_attribute('.dhit','data-d'))
        await g.click('.pad [data-a=undo]');await g.wait_for_timeout(100)
      chk('distance fits the ring',E['i',1]<E['i',3]<.62<E['o',1]<E['o',3]<1 and abs(E['i',4]-1)<.01 and abs(E['o',4]-1)<.01,E)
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
        if await g.locator('g.dz').count()==0:chk(f'field shown after a {r}',False);continue
        await g.locator('g.dz.out[data-v=cv]').dispatch_event('click');await g.wait_for_timeout(1300)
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
      chk('left-hander on the career card turns the field',await g.get_attribute('[data-a=dhand][data-v=L]','aria-pressed')=='true' and (await g.evaluate(POS))['cv'][0]>0)
      # the wagon wheel chart turns the same way when that batter is picked
      W="[...document.querySelectorAll('#lviz .wag .wst')].map(g=>[g.dataset.z,g.querySelector('.wsv').getAttribute('x')<150?'left':'right']).filter(z=>['cv','mw'].includes(z[0])).join()";X="+document.querySelector('#lviz .wag .wl').dataset.x"
      await g.evaluate("()=>{const d=JSON.parse(localStorage.mockdb),M=d.matches.ml;M.ev=M.ev.filter(e=>!(e.k==='fix'&&e.d));const j=M.ev.map(e=>e.k).lastIndexOf('ball');M.ev.push({k:'fix',i:j,d:'cv',t:1});localStorage.mockdb=JSON.stringify(d)}");await g.evaluate("location.hash='card'");await g.reload();await g.wait_for_timeout(600)
      await g.click('[data-a=lvinn][data-v="1"]');await g.wait_for_timeout(200)
      chk('chart with only a left-hander is mirrored',await g.evaluate(W)=='mw,left,cv,right' and await g.evaluate(X)>0,await g.evaluate(W))
      await g.evaluate("()=>{const d=JSON.parse(localStorage.mockdb),M=d.matches.ml;M.ev.forEach((e,i)=>{if(e.k==='ball'&&e.r>0)M.ev.push({k:'fix',i,d:'cv',t:1})});localStorage.mockdb=JSON.stringify(d)}");await g.reload();await g.wait_for_timeout(600);await g.click('[data-a=lvinn][data-v="1"]');await g.wait_for_timeout(200)
      chk('chart for the whole innings: off side on the left',await g.evaluate(W)=='mw,right,cv,left' and await g.evaluate(X)<0,await g.evaluate(W))
      # nothing chosen is in the app's first green when a theme is on (4s, 6s and FOUR chips keep it on purpose)
      for t in ('live','card','hl'):
        await g.evaluate("location.hash='score'");await g.wait_for_timeout(100);await g.click(f'[data-a=sctab][data-v={t}]');await g.wait_for_timeout(200)
        G=await g.evaluate(GREEN);chk(f'theme colours on the {t} tab',G==[],G)
      print('checked',lab);await c.close()
    await asyncio.gather(*[one(*x) for x in [(320,568,'light',0),(390,844,'light',0),(390,844,'dark',0),(768,1024,'light',1),(1024,768,'dark',1),(1440,900,'light',0)]]);await b.close()
  for x in bad[:30]:print('BAD',x)
  print('FAILED:',len(bad) or 'none');print('page errors',errs)
asyncio.run(main())

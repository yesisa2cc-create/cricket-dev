"""The top bar and the sliding menu (1.32.1-ah56), the same on a phone, iPad and computer: hamburger, badge, name and gear;
the menu has Home, Match Centre, Analytics, Media, Settings and More, with Me at the bottom. More (Help, FAQs, What's New, Privacy,
Terms, About) and Me open inside it. Signed out it has the information pages only. Me is only about the person, with one Admin entry."""
import asyncio,json,os,pathlib,re
from playwright.async_api import async_playwright
HERE=pathlib.Path(__file__).resolve().parent
U=(HERE/'_build'/'index.html').as_uri()
CHROME=os.environ.get('CHROME','/usr/bin/google-chrome')
os.chdir(HERE/'_build')
PK=['score','stream','squad','fixtures','media','settings','finesSee','finesEdit','availAll','users','clear','juniors','members']
base={'club':{'main':{'name':'Milton Keynes CC','short':'MKCC','teams':['1st XI'],'members':[{'id':'m1','name':'Ali Khan','role':'Batter','team':'0'}]}},
 'roles':{'admin':{'name':'Admin','o':1,'p':{k:True for k in PK}},'player':{'name':'Player','o':3,'p':{k:False for k in PK}}},
 'profiles':{'u1':{'first':'Ali','last':'Khan','dob':'1990-05-04','post':'MK9 3EP','pid':'pc-ali123'}},'pids':{'pc-ali123':{'u':'u1','c':'mkcc'}}}
fails=[];errs=[]
def check(t,ok,x=''):
  print(('ok  ' if ok else 'BAD ')+t+('' if ok else ' '+str(x)[:400]))
  if not ok:fails.append(t)
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=CHROME)
    async def page(w=390,h=844,role='master',hash='#home',out=False):
      c=await b.new_context(viewport={'width':w,'height':h});pg=await c.new_page();pg.on('pageerror',lambda e:errs.append(str(e)))
      d=json.loads(json.dumps(base))
      if role!='master':d['users']={'u1':{'email':'me@test.com','r':role,'mid':'m1'}}
      await pg.goto(U+'#home');await pg.evaluate("""([d,r,o])=>{localStorage.clear();sessionStorage.clear();localStorage.setItem('mockdb',d);if(r!=='master')localStorage.setItem('mockrole','x');if(o)sessionStorage.setItem('mockout','1')}""",[json.dumps(d),role,out])
      await pg.goto(U+hash);await pg.reload();await pg.wait_for_timeout(900);return pg
    go=lambda pg,h:pg.evaluate("h=>{location.hash=h}",h)
    h1=lambda pg:pg.evaluate("(document.querySelector('#app h1')||{}).textContent")
    me=lambda pg:pg.evaluate("[...document.querySelectorAll('.appnav .avdd a')].map(a=>a.getAttribute('href'))")
    MAIN=['Home','Match Centre','Analytics','Media','Settings','More','Me']
    HB=['Help','FAQs',"What's New",'Privacy Notice','Terms of Use','About Pitch Comedians Pavilion']
    OPEN="!!document.querySelector('#drw.on')";BTN='[data-a=drw]:visible'
    OPEN="!!document.querySelector('#drw.on')";BTN='#app [data-a=drw]'
    ROWS="s=>[...document.querySelectorAll(s)].map(a=>{const r=a.getBoundingClientRect(),t=document.elementFromPoint(r.x+r.width/2,r.y+r.height/2);return [(a.querySelector('b')||a.querySelector('span:not(.pcmark,.avp)')||a).innerText.trim(),!!t&&a.contains(t)&&r.right<=innerWidth&&r.height>=44]})"
    # colour (Ahsan, 28 Dec): white, or dark in dark mode, readable in all ten themes; a colour picked by hand is used
    src=open(HERE.parent/'index.html',encoding='utf-8').read();src=src[src.index('const TH_PRESETS='):]
    TH=[dict(zip(('n','top','tile','icon'),m)) for m in re.findall(r"n:'([^']+)',top:'(#\w+)',tile:'(#\w+)',icon:'(#\w+)'",src[:src.index('const TH_DEF')])];check('ten themes',len(TH)==10)
    COL="""t=>{localStorage.setItem('pcs_theme',JSON.stringify(t));applyTheme();const c=document.createElement('canvas').getContext('2d',{willReadFrequently:true}),P=x=>{c.clearRect(0,0,1,1);c.fillStyle=x;c.fillRect(0,0,1,1);return [...c.getImageData(0,0,1,1).data].slice(0,3)},
      L=x=>P(x).map(v=>(v/=255)<=.03928?v/12.92:((v+.055)/1.055)**2.4).reduce((s,v,i)=>s+v*[.2126,.7152,.0722][i],0),R=(a,b)=>{const [x,y]=[L(a),L(b)].sort((p,q)=>q-p);return (x+.05)/(y+.05)},
      bg=getComputedStyle(document.querySelector('.abw')).backgroundColor,bar=getComputedStyle(document.querySelector('.abw .abar')),si=document.querySelector('.absi'),m=document.querySelector('meta[name=theme-color]');
      return {bg:P(bg),same:P(bar.backgroundColor).join()===P(bg).join(),text:R(getComputedStyle(document.querySelector('.abt')).color,bg),btn:si?R(getComputedStyle(si).backgroundColor,bg):9,meta:P(m.content).join()===P(bg).join()}}"""
    for out in [0,1]:
      pg=await page(390,844,out=out);bad=[]
      for md in ['light','dark']:
        for th in TH:
          r=await pg.evaluate(COL,{k:th[k] for k in ('top','tile','icon')}|{'mode':md})
          if not(r['same'] and r['meta'] and r['text']>=7 and r['btn']>=2.5 and (r['bg']==[255]*3 if md=='light' else max(r['bg'])<60)):bad.append([md,th['n'],r])
      check(f"{'signed out' if out else 'signed in'}: the bar is white or dark, and easy to read, in all ten themes",not bad,bad)
      r=await pg.evaluate(COL,{'top':'#1565c0','mode':'light'});check('a Top bar colour picked by hand is used',r['bg']==[0x15,0x65,0xc0] and r['text']>=4.5 and r['meta'],r)
      if not out:
        await pg.evaluate("localStorage.setItem('pcs_theme','{\"mode\":\"light\"}');applyTheme()");await go(pg,'#colours');await pg.wait_for_timeout(300);BG="getComputedStyle(document.querySelector('.abw')).backgroundColor"
        await pg.click('[data-a=thset][data-k=top][data-v="#0b3b2c"]');b1=await pg.evaluate(BG);await pg.click('[data-a=thpre][data-v=blue]');b2=await pg.evaluate(BG)
        await pg.click('[data-a=thset][data-k=top][data-v="#0b4169"]');b3=await pg.evaluate(BG);await pg.click('[data-a=threset][data-k=top]');b4=await pg.evaluate(BG)
        check("App Colours: a quick pick colours the bar even if a theme uses it too, a theme or Reset makes it white again",[b1,b2,b3,b4]==['rgb(11, 59, 44)','rgb(255, 255, 255)','rgb(11, 65, 105)','rgb(255, 255, 255)'],[b1,b2,b3,b4])
      await pg.context.close()
    # the bar stays in place on every page while someone scrolls down and up (Ahsan, 27 Dec)
    STAY="""async()=>{const A=document.querySelector('#app>.abw');if(!A)return 'no bar';document.querySelector('#app').style.minHeight='4000px';const y=[],W=()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)));
      for(const s of [0,40,900,2500,700,0]){scrollTo(0,s);await W();const r=A.getBoundingClientRect(),e=document.elementFromPoint(r.left+r.width/2,r.top+r.height/2);y.push(A.contains(e)?Math.round(r.top):'hidden at '+s)}
      document.querySelector('#app').style.minHeight='';return new Set(y).size===1&&y[0]===0?'':y.join()}"""
    src=open(HERE.parent/'index.html',encoding='utf-8').read();src=src[src.index('const SECS=['):];SV=re.findall(r"\['([a-z]+)','",src[:src.index('const secOk')])
    ALL=list(dict.fromkeys(['home','settings','colours','account','profile','following','find','myclubs','myjuniors','favs','help','help-map','help-new','privacy','terms','about','delete','mc','media','stats','admin','availweek']+SV))
    for w,h in [(390,844),(820,1180),(1366,860)]:
      for out in [0,1]:
        pg=await page(w,h,out=out);bad=[]
        V=['home','help-faq','help-map','help-new','privacy','terms','about'] if out else ALL
        for v in V:
          await go(pg,'#'+v);await pg.wait_for_timeout(200);r=await pg.evaluate(STAY)
          if r:bad.append([v,r])
        check(f"{w} px {'signed out' if out else 'signed in'}: the bar stays in place on all {len(V)} pages",not bad and len(V)>=(7 if out else 30),(len(V),bad));await pg.context.close()
    for w,h in [(390,844),(1366,860)]:
      pg=await page(w,h,out=1);bad=[]
      for v in ['#help','#terms','#about']:
        await go(pg,v);await pg.wait_for_timeout(250);r=await pg.evaluate("(()=>{const a=document.querySelector('.abw .abar').getBoundingClientRect(),e=document.querySelector('#app>.top'),t=e.getBoundingClientRect();return [document.querySelector('.abw .abb svg').getBoundingClientRect().left-t.left,document.querySelector('.absi').getBoundingClientRect().right-t.right,t.top-a.bottom,parseFloat(getComputedStyle(e).borderTopLeftRadius)]})()")
        if abs(r[0])>1 or abs(r[1])>1 or r[2]<8 or r[3]<18:bad.append([v,r])
      check(f'{w} px signed out: the page header is a tile in line with the bar',not bad,bad);await pg.context.close()
    async def widths(w,h):
      pg=await page(w,h);bad=[]
      for v in ['#home','#mc','#fixtures','#users','#account','#settings','#help','#terms','#about','#analytics']:
        await go(pg,v);await pg.wait_for_timeout(250)
        r=await pg.evaluate("""()=>{const B=[...document.querySelectorAll('.abar .abb')].map(e=>e.getBoundingClientRect()),a=document.querySelector('#app .abw').getBoundingClientRect(),t=document.querySelector('#app>.top,.hst').getBoundingClientRect();
          return B.length===2&&B.every(r=>r.width===44&&r.height===44&&r.left>=0&&r.right<=innerWidth&&r.bottom<=t.top)&&B[0].left<B[1].left&&a.left===0&&Math.round(a.right)===document.documentElement.clientWidth&&document.documentElement.scrollWidth<=innerWidth}""")
        if not r:bad.append(v)
      check(f'{w} px: the bar with hamburger and gear on top of every page',not bad,bad)
      bad=[]
      for v in ['#home','#fixtures','#settings','#help']:
        await go(pg,v);await pg.wait_for_timeout(250)
        r=await pg.evaluate("""()=>{const W=document.querySelector('#app>.abw'),x=W.getBoundingClientRect(),B=[...W.querySelectorAll('.abb svg')].map(e=>e.getBoundingClientRect()),t=document.querySelector('#app>.top,.hst').getBoundingClientRect();
          return [x.left===0&&Math.round(x.right)===document.documentElement.clientWidth&&x.top===0,x.height<=62,t.top-x.bottom>=8,Math.abs(B[0].left-t.left)<=1&&Math.abs(B[1].right-t.right)<=1]}""")
        if not all(r):bad.append([v,r])
      check(f'{w} px: the bar is slim and full width, its icons in line with the tile below it',not bad,bad)
      SZ="[...document.querySelectorAll('.drr')].map(e=>{const c=getComputedStyle(e.querySelector('b')||e),i=e.firstElementChild.getBoundingClientRect();return [c.fontSize,c.fontWeight,c.fontFamily.split(',')[0],Math.round(i.width),Math.round(e.getBoundingClientRect().width),getComputedStyle(e).borderTopRightRadius].join(' ')})"
      TILE="(()=>{const L=[...document.querySelectorAll('.drr.on')],c=L[0]&&getComputedStyle(L[0]);return [L.map(e=>(e.querySelector('b')||e.querySelector('span:not(.pcmark,.avp)')).innerText.trim()).join(),c&&c.backgroundImage+c.color]})()"
      z=[];tiles=[]
      await go(pg,'#fixtures');await pg.wait_for_timeout(250);await pg.click(BTN);await pg.wait_for_timeout(400)
      L=await pg.evaluate(ROWS,'.drl .drr,.drf .drr');check(f'{w} px: Home, the sections, Settings, More, and Me, all in view',[x[0] for x in L]==MAIN and all(x[1] for x in L),L)
      b_=await pg.evaluate("(()=>{const r=document.querySelector('.drp').getBoundingClientRect(),m=document.querySelector('.drf').getBoundingClientRect();return [r.left,r.top,r.height,r.right,m.bottom]})()")
      check(f'{w} px: full height at the left edge, Me at its foot, the page showing beside it',b_[0]==0 and b_[1]==0 and b_[2]==h and b_[3]<=w*.85 and b_[4]==h,b_)
      z+=await pg.evaluate(SZ);tiles.append(await pg.evaluate(TILE))
      await pg.click('.drp [data-dr=more]');await pg.wait_for_timeout(350);L=await pg.evaluate(ROWS,'.drl .drr')
      check(f'{w} px: More opens the six pages inside the menu',[x[0] for x in L]==['More']+HB and all(x[1] for x in L) and await pg.evaluate(OPEN),L);z+=(await pg.evaluate(SZ))[1:]
      await pg.click('.drp [data-dr=""]');await pg.wait_for_timeout(250);check(f'{w} px: and back',[x[0] for x in await pg.evaluate(ROWS,'.drl .drr,.drf .drr')]==MAIN)
      await pg.click('.drp [data-dr=me]');await pg.wait_for_timeout(350);L=await pg.evaluate("[...document.querySelectorAll('.drl .drr')].map(a=>a.getAttribute('href')||a.dataset.a||'back')")
      check(f'{w} px: Me opens inside the menu',L==['back','#profile','#following','#myclubs','#myjuniors','#favs','#account','#admin','signout'],L);z+=(await pg.evaluate(SZ))[1:]
      check(f'{w} px: every row has one text size, weight, font, icon size, width and corner',len(set(z))==1 and z[0].startswith('15px 600'),sorted(set(z)))
      await pg.evaluate("render()");check(f'{w} px: a redraw of the page leaves it open',await pg.evaluate(OPEN))
      await pg.mouse.click(w-15,h//2);await pg.wait_for_selector('.drp',state='hidden',timeout=5000);check(f'{w} px: tapping the page closes it',not await pg.evaluate(OPEN) and not await pg.is_visible('.drp'))
      for v,pgs in [('#terms','more'),('#favs','me'),('#settings','')]:
        await go(pg,v);await pg.wait_for_timeout(200);await pg.click(BTN);await pg.wait_for_timeout(300);tiles.append(await pg.evaluate(TILE))
        if pgs:await pg.click(f'.drp [data-dr={pgs}]');await pg.wait_for_timeout(300);tiles.append(await pg.evaluate(TILE))
        await pg.keyboard.press('Escape');await pg.wait_for_timeout(300)
      check(f'{w} px: the page you are on has the same tile everywhere',[t[0] for t in tiles]==['Match Centre','More','Terms of Use','Me','Favourites','Settings'] and len({t[1] for t in tiles})==1,tiles)
      await pg.context.close()
    async def master():
      pg=await page()
      for t,h,want in [('Help','#help','map'),('FAQs','#help','faq'),("What's New",'#help','new'),('Privacy Notice','#privacy',''),('Terms of Use','#terms',''),('About Pitch Comedians Pavilion','#about','')]:
        await pg.click(BTN);await pg.click('.drp [data-dr=more]');await pg.click(f'.drp a:has(span:text-is("{t}"))');await pg.wait_for_timeout(250)
        on=await pg.evaluate("(document.querySelector('[data-a=helpsec].on')||{dataset:{v:''}}).dataset.v")
        check(t+' opens and the menu closes',await pg.evaluate("location.hash")==h and on==want and not await pg.evaluate(OPEN),[await pg.evaluate("location.hash"),on])
      t=await pg.evaluate("document.querySelector('#about').innerText");check('About: version, contact and credits, no text about the app',await pg.evaluate("HELPMAP.newest()") in t and 'Get in touch' in t and 'four friends' not in t,t)
      for t,h in [('Home','#home'),('Match Centre','#mc'),('Analytics','#stats'),('Media','#media'),('Settings','#settings')]:
        await pg.click(BTN);await pg.click(f'.drp a:has(span:text-is("{t}"))');await pg.wait_for_timeout(250);check(t+' opens from the menu',await pg.evaluate("location.hash")==h and not await pg.evaluate(OPEN))
      await go(pg,'#about')
      await pg.click(BTN);await pg.keyboard.press('Escape');check('Escape closes it, back on the button',not await pg.evaluate(OPEN) and await pg.evaluate("document.activeElement.dataset.a")=='drw')
      await pg.click(BTN);await pg.wait_for_timeout(350);await pg.evaluate("""()=>{const d=document.querySelector('.drp'),t=x=>new Touch({identifier:1,target:d,clientX:x,clientY:300});d.dispatchEvent(new TouchEvent('touchstart',{bubbles:true,touches:[t(250)]}));d.dispatchEvent(new TouchEvent('touchend',{bubbles:true,changedTouches:[t(120)]}))}""")
      check('a swipe to the left closes it',not await pg.evaluate(OPEN))
      await pg.click('.abar a[href="#settings"]');await pg.wait_for_timeout(250);check('the gear opens App Settings, with notifications','App Settings' in await h1(pg) and await pg.is_visible('#settings :is(#pncard,#pnnone)'))
      await pg.click('#settings [data-a=thmode][data-v=dark]');await pg.wait_for_timeout(200)
      check('dark mode from App Settings, staying on the page',await pg.evaluate("JSON.parse(localStorage.getItem('pcs_theme')).mode")=='dark' and await pg.evaluate("!!document.querySelector('#settings [data-v=dark].on')"))
      await pg.click('#settings a[href="#colours"]');await pg.wait_for_timeout(250);check('App Colours opens, gear marked',await pg.evaluate("!!document.querySelector('.abb.cur[href=\"#settings\"]')&&!!document.querySelector('#thmodecard')"))
      await go(pg,'#media');await pg.wait_for_timeout(200);check('App Colours is no longer under Media',not await pg.query_selector('.hubt[href="#colours"]'))
      L=await me(pg);check('Me: only the person\'s pages and one Admin entry',L==['#profile','#following','#myclubs','#myjuniors','#favs','#account','#admin'],L)
      await go(pg,'#admin');await pg.wait_for_timeout(200);A=await pg.evaluate("[...document.querySelectorAll('.hubt')].map(a=>a.getAttribute('href'))");bad=[]
      for a in A:
        await go(pg,a);await pg.wait_for_timeout(200)
        if not await pg.is_visible('#app>.top a.admup[href="#admin"]'):bad.append(a)
      check(f'the Admin menu lists the admin pages ({len(A)}), and each has a way back to it',len(A)>=9 and not bad,bad)
      await go(pg,'#account');await pg.wait_for_timeout(300);t=await pg.evaluate("document.querySelector('#account').innerText")
      check('Account Settings: personal information, communication preferences, no app colours',all(x in t for x in ['Personal Information','Khan','04/05/1990','MK9 3EP','Communication Preferences']) and 'App Colours' not in t,t)
      await pg.click('[data-a=acedit]');await pg.wait_for_timeout(400);check('Edit my details opens the form',await pg.evaluate("location.hash")=='#profile' and await pg.is_visible('#pf_first'))
      await pg.context.close()
      pg=await page(820,1180,hash='#colours');await pg.click('[data-a=navback]');await pg.wait_for_timeout(200);check('Back from App Colours goes to App Settings',await pg.evaluate("location.hash")=='#settings');await pg.context.close()
    async def player():
      pg=await page(role='player');L=await me(pg);check('a player has no Admin entry',L==['#profile','#following','#myclubs','#myjuniors','#favs','#account'],L)
      await go(pg,'#clubprofile');await pg.wait_for_timeout(250);check('and no Admin menu button on the club page',not await pg.query_selector('.admup'))
      await go(pg,'#account');await pg.wait_for_timeout(250);check('Delete my account is in Account Settings',await pg.is_visible('#delcard'));await pg.context.close()
    async def others():
      pg=await page(out=True);await pg.click(BTN);await pg.wait_for_timeout(300);L=[x[0] for x in await pg.evaluate(ROWS,'.drr')];check('signed out: the menu has the six information pages',L==HB,L);await pg.keyboard.press('Escape');await pg.wait_for_timeout(300)
      check('signed out: the hamburger is there, the gear is not',await pg.is_visible(BTN) and not await pg.query_selector('a[href="#settings"]'))
      for h,t in [('#about','About'),('#terms','Terms of Use'),('#privacy','Privacy Notice'),('#help','Help')]:
        await go(pg,h);await pg.wait_for_timeout(200);check(f'signed out: {t} opens with the hamburger',await h1(pg)==t and await pg.is_visible(BTN),await h1(pg))
      await pg.context.close()
      pg=await page(role='pending',hash='#following')
      check('waiting for approval: gear and hamburger work',await pg.is_visible(BTN) and await pg.is_visible('.abar a[href="#settings"]'))
      await pg.click('.abar a[href="#settings"]');await pg.wait_for_timeout(250);check('App Settings opens for them too','App Settings' in (await h1(pg) or ''));await pg.context.close()
      pg=await page()
      for q in ['?ov=1','?watch=1']:
        await pg.goto(U+q);await pg.wait_for_timeout(900);check(q+' has no strip',not await pg.query_selector('.abar'))
      await pg.context.close()
    await asyncio.gather(widths(360,740),widths(820,1180),widths(1024,660),widths(1366,860),master(),player(),others())
    await b.close()
  print('FAILED:',', '.join(fails) if fails else 'none');print('page errors',errs)
asyncio.run(main())

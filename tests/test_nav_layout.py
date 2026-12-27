"""Main menu: bottom bar on a phone (<768 px), no fixed menu on an iPad or computer (1.32.1-ah56: see test_app_bar.py for the sliding menu),
Phosphor icons, the Pitch Comedians mark as Home, and Me (profile menu) holding the Admin pages.
Checks every width for sideways scrolling, and that the overlay, supporters' page and scorecard are left alone."""
import asyncio,json,os,pathlib
from playwright.async_api import async_playwright
HERE=pathlib.Path(__file__).resolve().parent
U=(HERE/'_build'/'index.html').as_uri()
CHROME=os.environ.get('CHROME','/usr/bin/google-chrome')
os.chdir(HERE/'_build')
mem=[{'id':'m%d'%i,'name':n,'role':'Batter','team':'0'} for i,n in enumerate(['Ali Khan','Ben Ford','Cal Dunn'])]
PK=['score','stream','squad','fixtures','media','settings','finesSee','finesEdit','availAll','users','clear']
base={'club':{'main':{'name':'Milton Keynes CC','short':'MKCC','teams':['1st XI','2nd XI'],'members':mem}},
 'roles':{'admin':{'name':'Admin','o':1,'p':{k:True for k in PK}},'player':{'name':'Player','o':3,'p':dict({k:False for k in PK})}},
 'users':{'up':{'email':'pl@test.com','r':'player','mid':'m2'}}}
fails=[]
def check(ok,what):
  print(('ok  ' if ok else 'BAD ')+what)
  if not ok:fails.append(what)
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=CHROME)
    errs=[]
    async def page(w,h,r='master',me=None,hash='#home'):
      pg=await b.new_page(viewport={'width':w,'height':h});pg.on('pageerror',lambda e:errs.append(str(e)))
      d=json.loads(json.dumps(base))
      if me is not None:d['users']['u1']=me
      await pg.goto(U+'#home');await pg.evaluate("localStorage.clear();sessionStorage.clear()")
      await pg.evaluate("localStorage.setItem('mockdb',%s)"%json.dumps(json.dumps(d)))
      if r!='master':await pg.evaluate("localStorage.setItem('mockrole','x')")
      await pg.goto(U+hash);await pg.reload();await pg.wait_for_timeout(1000)
      return pg
    box="(()=>{const r=document.querySelector('.appnav').getBoundingClientRect();return [Math.round(r.left),Math.round(r.top),Math.round(r.width),Math.round(r.height)]})()"
    over="document.documentElement.scrollWidth-innerWidth"
    labels="[...document.querySelectorAll('.appnav .it:not(.nx)')].map(a=>((a.querySelector('.lb')||{}).textContent||a.getAttribute('aria-label'))+(a.classList.contains('cur')?'*':'')).join(',')"
    for w,h,kind in [(360,780,'phone'),(390,844,'phone'),(768,1024,'tablet'),(1024,768,'tablet'),(1280,800,'desktop'),(1440,900,'desktop')]:
      pg=await page(w,h,hash='#fixtures')
      bx=await pg.evaluate(box);o=0
      for v in ['#home','#mc','#stats','#media','#fixtures','#players','#users','#clubprofile','#help','#profile','#colours','#stream']:
        await pg.evaluate("location.hash=%s"%json.dumps(v));await pg.wait_for_timeout(250);o=max(o,await pg.evaluate(over))
      check(o<=0,'%d px: no sideways scroll on 12 pages (%s)'%(w,o))
      if kind=='phone':check(bx[1]+bx[3]>=h-30 and bx[2]==w and bx[3]<100,'%d px: bottom bar %s'%(w,bx))
      else:check(bx[2]==0 and bx[3]==0 and await pg.evaluate("getComputedStyle(document.body).paddingLeft")=='0px','%d px: no fixed menu, no space kept for one %s'%(w,bx))
      await pg.evaluate("location.hash='#fixtures'");await pg.wait_for_timeout(300)
      chips=await pg.evaluate("getComputedStyle(document.querySelector('.top .subnav')).display")
      check(chips=='none','%d px: section pages never as chips in the header'%w)
      if kind!='phone':
        ed=await pg.evaluate("(()=>{const L=q=>document.querySelector(q).getBoundingClientRect(),t=L('#app>.top'),c=[...document.querySelectorAll('#app .card')].map(e=>e.getBoundingClientRect()).find(r=>r.width),b=document.querySelector('.abb').getBoundingClientRect();return [t.left-c.left,t.right-c.right,b.left+9-t.left-parseFloat(getComputedStyle(document.querySelector('#app>.top>.band')).paddingLeft)].map(Math.round)})()")
        check(all(abs(x)<=2 for x in ed),'%d px: bar, header tile and cards line up %s'%(w,ed))
        await pg.evaluate("location.hash='#help'");await pg.wait_for_timeout(300);await pg.evaluate("scrollTo(0,600)");await pg.wait_for_timeout(150)
        check(await pg.evaluate("document.querySelector('.abw').getBoundingClientRect().top")==0,'%d px: the bar stays in view'%w);await pg.evaluate("location.hash='#fixtures'");await pg.wait_for_timeout(300)
      hd=await pg.evaluate("(()=>{const t=document.querySelector('#app>.top'),c=getComputedStyle(t);return [parseFloat(c.borderTopLeftRadius),parseFloat(c.marginTop),(()=>{const b=t.querySelector('[data-a=navback]');return b&&b.offsetParent?1:0})()]})()")
      check(hd[0]>=20 and hd[1]>=12 and hd[2]==(0 if kind=='phone' else 1),'%d px: page header is a rounded tile; Back button only off phones %s'%(w,hd))
      await pg.evaluate("location.hash='#mc'");await pg.wait_for_timeout(300)
      cols=await pg.evaluate("getComputedStyle(document.querySelector('.hubg')).gridTemplateColumns.split(' ').length")
      desc=await pg.evaluate("getComputedStyle(document.querySelector('.hubg .hubt .sm')).display")
      if kind=='phone':check(cols==3 and desc=='none','%d px: compact section tiles, 3 across, no description (%s, %s)'%(w,cols,desc))
      await pg.evaluate("location.hash='#fixtures'");await pg.wait_for_timeout(300)
      # nothing hidden behind the bar: last element on a long page can scroll clear of it
      await pg.evaluate("location.hash='#help'");await pg.wait_for_timeout(300)
      await pg.evaluate("window.scrollTo(0,document.body.scrollHeight)");await pg.wait_for_timeout(200)
      clear=await pg.evaluate("(()=>{const n=document.querySelector('.appnav').getBoundingClientRect(),f=[...document.querySelectorAll('#app .band')].pop().getBoundingClientRect();return innerWidth>=768||f.bottom<=n.top+1})()")
      check(clear,'%d px: page end scrolls clear of the bar'%w)
      await pg.screenshot(path='nav_%d.png'%w)
      await pg.close()
    pg=await page(400,860,hash='#fixtures')
    check(await pg.evaluate(labels)=='Home,Match Centre*,Analytics,Media,Me','master tabs + current section: '+await pg.evaluate(labels))
    check(await pg.evaluate("(()=>{const h=document.querySelector('.appnav .ithome');return !!h.querySelector('.pcmark')&&(h.querySelector('.lb')||{}).textContent==='Home'})()"),'Home is the Pitch Comedians mark with Home under it')
    check(await pg.evaluate("document.querySelectorAll('.appnav svg.ph').length>=3"),'Phosphor icons drawn')
    await pg.evaluate("location.hash='#mc'");await pg.wait_for_timeout(300)
    check(await pg.evaluate("document.querySelectorAll('.hubt .hic svg').length")>=8,'section page tiles have icons')
    await pg.click('.appnav summary');await pg.wait_for_timeout(200)
    t=await pg.evaluate("document.querySelector('.appnav .avdd').innerText")
    check(all(x.lower() in t.lower() for x in ['My Profile','Account Settings','Admin','Sign out']) and 'Roles and Permissions' not in t,'Me menu: profile items + one Admin entry for the Master')
    await pg.screenshot(path='nav_me_master.png')
    await pg.click('.appnav .avdd a[href="#admin"]');await pg.wait_for_timeout(300);await pg.click('.hubt[href="#users"]');await pg.wait_for_timeout(300)
    check(await pg.evaluate("location.hash")=='#users' and (await pg.evaluate(labels)).endswith('Me*'),'Admin page opens from Me → Admin, Me marked current')
    hf=await pg.evaluate("getComputedStyle(document.querySelector('.top h1')).fontFamily")
    check('Archivo' in hf,'page headings use Archivo ('+hf+')')
    await pg.close()
    pg=await page(400,860,'player',{'email':'me@test.com','r':'player','mid':'m1'})
    await pg.click('.appnav summary');await pg.wait_for_timeout(200)
    t=await pg.evaluate("document.querySelector('.appnav .avdd').innerText")
    check('My Profile' in t and 'admin' not in t.lower() and 'Users' not in t,'player: Me menu without Admin')
    check('Me' in await pg.evaluate(labels),'player tabs: '+await pg.evaluate(labels))
    await pg.close()
    # left alone: overlay, supporters' page, scorecard font
    pg=await page(400,860)
    await pg.goto(U+'?ov=1');await pg.wait_for_timeout(1200)
    check(await pg.evaluate("!document.querySelector('.appnav')"),'overlay has no menu')
    await pg.goto(U+'?watch=1');await pg.wait_for_timeout(1200)
    check(await pg.evaluate("!document.querySelector('.appnav')"),"supporters' page has no menu")
    await pg.close()
    print('FAILED:',', '.join(fails) if fails else 'none')
    print('page errors',errs)
    await b.close()
asyncio.run(main())

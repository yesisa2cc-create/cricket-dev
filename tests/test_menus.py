"""Menus (1.32.1-ai6; main menu moved to the bottom bar / rail / side menu in 1.32.1-ah18, Admin now inside Me):
Home + Match centre / Analytics / Media / Me with sub-menus,
a Back button on every page, a tidy home screen, and a Back bar on the overlay Preview only."""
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
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=CHROME)
    pg=await b.new_page(viewport={'width':400,'height':900});errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    await pg.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.classList.add('standalone'))")   # as a Home Screen app, so Back shows on a phone
    async def as_role(r,me=None):
      d=json.loads(json.dumps(base))
      if me is not None:d['users']['u1']=me
      await pg.goto(U+'#home');await pg.evaluate("localStorage.clear();sessionStorage.clear()")
      await pg.evaluate("localStorage.setItem('mockdb',%s)"%json.dumps(json.dumps(d)))
      if r!='master':await pg.evaluate("localStorage.setItem('mockrole','x')")
      await pg.reload();await pg.wait_for_timeout(900)
    nav="[...document.querySelectorAll('.appnav .it')].map(a=>((a.querySelector('.lb')||{}).textContent||a.getAttribute('aria-label'))+(a.classList.contains('cur')?'*':'')).join(',')"
    sub="[...document.querySelectorAll('.subnav a')].map(a=>a.textContent+(a.classList.contains('cur')?'*':'')).join(',')"
    tiles="[...document.querySelectorAll('.hubt b')].map(x=>x.textContent).join(',')"
    hasBack="!!document.querySelector('[data-a=navback]')"
    h=lambda: pg.evaluate("location.hash")
    async def go(x):
      await pg.evaluate("location.hash=%s"%json.dumps(x));await pg.wait_for_timeout(300)
    await as_role('master')
    print('home nav',await pg.evaluate(nav),'| back on home',await pg.evaluate(hasBack))
    print('home tiles',await pg.evaluate(tiles))
    t=await pg.evaluate("document.body.innerText")
    print('home keeps start buttons',('Start a new match' in t) and ('nets' in t.lower()),'| old link row gone','Stream setup' not in t)
    await pg.screenshot(path='menus_home.png',full_page=True)
    for sec in ['mc','media','stats','admin']:
      await go('#'+sec);print(sec,'hub:',await pg.evaluate(tiles),'| nav',await pg.evaluate(nav))
    await pg.screenshot(path='menus_hub.png',full_page=True)
    # Back follows the path you took
    await go('#mc');await go('#fixtures')
    print('fixtures sub-menu',await pg.evaluate(sub),'| back',await pg.evaluate(hasBack))
    await go('#avail');await pg.screenshot(path='menus_sub.png')
    await pg.click('[data-a=navback]');await pg.wait_for_timeout(300)
    print('back from availability ->',await h())
    await pg.click('[data-a=navback]');await pg.wait_for_timeout(300);print('back again ->',await h())
    # opened directly (no history): Back goes to the section, then Home
    await pg.goto(U+'#sponsors');await pg.reload();await pg.wait_for_timeout(900)
    print('sponsors nav',await pg.evaluate(nav),'| sub',await pg.evaluate(sub))
    await pg.click('[data-a=navback]');await pg.wait_for_timeout(300);print('direct back ->',await h())
    await pg.click('[data-a=navback]');await pg.wait_for_timeout(300);print('then ->',await h())
    # deep pages get the right section and Back
    pages={'#players':'Analytics','#compare':'Analytics','#analysis':'Analytics','#users':'Me','#roles':'Me','#club':'Me','#cleardata':'Me',
      '#matches':'Match centre','#card':'Match centre','#report':'Match centre','#dls':'Match centre','#nets':'Match centre','#new':'Match centre','#fines':'Match centre',
      '#hl':'Media','#stream':'Media','#logos':'Media','#sounds':'Media','#colours':'Media'}
    bad=[]
    for k,v in pages.items():
      await go(k);n=await pg.evaluate(nav);bk=await pg.evaluate(hasBack)
      if (v+'*') not in n or not bk:bad.append((k,n,bk))
    print('every page: right section + Back',not bad,bad[:3])
    await go('#profile');print('profile page: picture menu marked, Back',await pg.evaluate("!!document.querySelector('summary.avb.cur')"),await pg.evaluate(hasBack))
    # overlay preview: Back bar only on the Preview link
    await go('#stream')
    links=await pg.evaluate("[...document.querySelectorAll('a.btn')].filter(a=>a.textContent==='Preview').map(a=>a.getAttribute('href'))")
    prism=await pg.evaluate("document.querySelector('#st_link').value")
    print('preview links have pv=1',len(links)==2 and all('pv=1' in l for l in links),'| PRISM link has no pv',('pv=1' not in prism))
    await pg.goto(links[0].replace('http://localhost','')) if links[0].startswith('http://localhost') else await pg.goto(links[0])
    await pg.wait_for_timeout(1200)
    bar=await pg.evaluate("(()=>{const d=document.getElementById('ovpv');return d?[...d.querySelectorAll('a')].map(a=>a.textContent+'>'+a.getAttribute('href').split('#')[1]):null})()")
    print('preview bar',bar)
    await pg.screenshot(path='menus_preview.png')
    await pg.goto(prism);await pg.wait_for_timeout(1000)
    print('PRISM overlay has no bar',await pg.evaluate("!document.getElementById('ovpv')"))
    # a player sees no Admin
    await as_role('player',{'email':'me@test.com','r':'player','mid':'m1'})
    print('player nav',await pg.evaluate(nav),'| tiles',await pg.evaluate(tiles))
    await go('#mc');print('player match centre',await pg.evaluate(tiles))
    print('page errors',errs)
    await b.close()
asyncio.run(main())

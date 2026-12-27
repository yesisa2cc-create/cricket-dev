# Multi-club (1.32.1-ah7): register a club, Master approves, MKCC one-time copy. Joining is in test_signup_page.py.
import asyncio,json,os,pathlib
from playwright.async_api import async_playwright
HERE=pathlib.Path(__file__).resolve().parent
U=(HERE/'_build'/'index.html').as_uri()
CHROME=os.environ.get('CHROME','/usr/bin/google-chrome')
os.chdir(HERE/'_build')
# Old-style MKCC data at the top of the database, before the one-time copy
legacy={'settings':{'join':{'code':'MKCCAB12'},'master':True},'users':{'uP':{'email':'p@x','r':'player'}},'matches':{'mx':{'id':'mx','created':1,'a':1}},
        'roles':{'player':{'name':'Player','o':3,'p':{'score':True}}},'club':{'main':{'name':'Milton Keynes CC','short':'MKCC','teams':['1st XI','2nd XI'],'members':[]}}}
async def main():
  ok=[]
  def check(name,cond):ok.append((name,bool(cond)));print(('PASS ' if cond else 'FAIL ')+name)
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=CHROME);ctx=await b.new_context(viewport={'width':420,'height':900})
    errs=[]
    A=await ctx.new_page();A.on('pageerror',lambda e:errs.append('A:'+str(e)))
    db=lambda: ctx.pages[-1].evaluate("JSON.parse(localStorage.getItem('mockdb'))")
    await A.goto(U+'#home');await A.wait_for_timeout(200)
    await A.evaluate("localStorage.clear();localStorage.setItem('mockclubs','1');localStorage.setItem('mockdb',%s);localStorage.setItem('mockrole','x');sessionStorage.setItem('mockuid','uN');sessionStorage.setItem('mockemail','new@x')"%json.dumps(json.dumps(legacy)))
    await A.reload();await A.wait_for_timeout(900)
    check('new account sees choose-club screen',await A.is_visible('#jn_q') and bool(await A.query_selector('#regcard')))
    await A.evaluate("document.querySelector('#regcard').closest('details').open=true");await A.select_option('#rpos','Chair');await A.check('#rauth')
    await A.fill('#rname','Bletchley Town CC');await A.fill('#rshort','btcc');await A.fill('#rgname','Manor Fields');await A.fill('#rgpost','mk22hb');await A.fill('#remail','sec@btcc.org');await A.click('[data-a=clubreg]');await A.wait_for_timeout(1200)
    d=await db()
    check('club registered as pending',d.get('clubIndex',{}).get('btcc',{}).get('status')=='pending' and d['clubIndex']['btcc']['by']=='uN')
    check('creator is owner admin',d['clubs']['btcc']['users']['uN'].get('r')=='admin' and d['clubs']['btcc']['users']['uN'].get('owner'))
    check('roles seeded in club',set(d['clubs']['btcc']['roles'].keys())>={'admin','captain','player'})
    check('member record points to club',d['members']['uN']['c']=='btcc')
    check('MKCC data untouched',d['users']['uP']['email']=='p@x' and 'btcc' not in json.dumps(d['users']))
    await A.goto(U+'#users');await A.wait_for_timeout(800)
    t=await A.evaluate("document.body.innerText")
    check('Users shows club card and pending note','Bletchley Town CC' in t and 'waiting for approval by the Master' in t)
    check('footer/club name shown','you are the club owner' in t)
    check('registering as Chair: listed as an official, not the secretary',(await db())['clubs']['btcc']['profile']['priv'].get('offs',[{}])[0].get('t')=='Chair')
    check('no club code, no join link until approved',await A.query_selector('#jc_code') is None and await A.query_selector('[data-a=joinshare]') is None and 'once the club is approved' in t)
    # scoring writes into the club's own space
    await A.goto(U+'#new');await A.wait_for_timeout(700)
    await A.fill('#aname','BTCC 1st XI');await A.fill('#bname','Wolverton 1');await A.click('button[type=submit]');await A.wait_for_timeout(1200)
    d=await db()
    L=d['clubs']['btcc'].get('live',{});check('new match saved under clubs/btcc',(L.get('ch2') or L.get('current') or {}).get('matchId') in d['clubs']['btcc'].get('matches',{}) and 'live' not in d)  # phones start on Channel 2 since 1.32.1-ai11
    lk=await A.evaluate("[ovLink(1),wLink()]");await A.close()
    # Master: approve the club, copy MKCC data
    M=await ctx.new_page();M.on('pageerror',lambda e:errs.append('M:'+str(e)))
    await M.goto(U+'#home');await M.evaluate("localStorage.setItem('mockrole','master');localStorage.setItem('pcs_club','mkcc');sessionStorage.setItem('mockuid','uM');sessionStorage.setItem('mockemail','your.email@example.com')")
    await M.goto(U+'#users');await M.reload();await M.wait_for_timeout(1200)
    t=await M.evaluate("document.body.innerText")
    check('Master sees all clubs and copy button','All Clubs (1)' in t and 'Bletchley Town CC' in t and await M.evaluate("!!document.querySelector('[data-a=clubmig]')"))
    await M.click('[data-a=clubstat][data-s=active]');await M.wait_for_timeout(500);d=await db()
    check('Master approves club',d['clubIndex']['btcc']['status']=='active')
    await M.click('[data-a=clubmig]');await M.wait_for_timeout(200);await M.click('[data-a=clubmig]');await M.wait_for_timeout(2500);d=await db()
    mk=d['clubs'].get('mkcc',{})
    check('MKCC copied into clubs/mkcc',mk.get('users',{}).get('uP',{}).get('email')=='p@x' and 'mx' in mk.get('matches',{}) and 'master' not in mk.get('settings',{}))
    check('MKCC registered active, code indexed, members added',d['clubIndex']['mkcc']['status']=='active' and d['codes']['MKCCAB12']['c']=='mkcc' and d['members']['uP']['c']=='mkcc')
    check('old copy kept',d['users']['uP']['email']=='p@x')
    await M.wait_for_timeout(800);await M.goto(U+'#users');await M.wait_for_timeout(800);t=await M.evaluate("document.body.innerText")
    check('Master can open another club',await M.evaluate("!!document.querySelector('[data-a=clubgo][data-v=btcc]')"))
    await M.click('[data-a=clubgo][data-v=btcc]');await M.wait_for_timeout(1200);t=await M.evaluate("document.body.innerText")
    check('Master now viewing BTCC users','new@x' in t)
    # overlay / watch links carry the club
    check('overlay and watch links carry ?club=btcc',all('club=btcc' in x for x in lk))
    f=[n for n,c in ok if not c];print('passed',len(ok)-len(f),'of',len(ok));print('FAILED:',', '.join(f) if f else 'none')
    print(errs);await b.close()
asyncio.run(main())

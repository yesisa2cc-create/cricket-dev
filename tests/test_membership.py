"""Membership (1.32.1-ai9): Admin -> Membership. Set fees per type, record what each member owes and has paid,
see paid / part paid / not paid / exempt and totals, filter and search. A player sees their own status on their profile."""
import asyncio,json,os,pathlib,datetime
from playwright.async_api import async_playwright
HERE=pathlib.Path(__file__).resolve().parent
U=(HERE/'_build'/'index.html').as_uri()
CHROME=os.environ.get('CHROME','/usr/bin/google-chrome')
os.chdir(HERE/'_build')
Y=str(datetime.date.today().year)
mem=[{'id':'m%d'%i,'name':n,'role':'Batter','team':'0'} for i,n in enumerate(['Ali Khan','Ben Ford','Cal Dunn','Dev Shah'])]
PK=['score','stream','squad','fixtures','media','settings','finesSee','finesEdit','availAll','users','clear','juniors','members']
base={'club':{'main':{'name':'Milton Keynes CC','short':'MKCC','teams':['1st XI','2nd XI'],'members':mem}},
 'roles':{'admin':{'name':'Admin','o':1,'p':{k:True for k in PK}},'player':{'name':'Player','o':3,'p':dict({k:False for k in PK},score=True)}},
 'users':{'u1':{'email':'ali@test.com','r':'player','mid':'m0','at':1}},
 'profiles':{'u1':{'first':'Ali','last':'Khan','pid':'pc-ali123','at':1,'by':'u1'}},'pids':{'pc-ali123':{'u':'u1','at':1}}}
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=CHROME)
    pg=await b.new_page(viewport={'width':400,'height':900});errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    dbv=lambda: pg.evaluate("JSON.parse(localStorage.getItem('mockdb'))")
    async def boot(d,r=None,uid=None,email=None,h='#membership'):
      await pg.goto(U+'#home');await pg.evaluate("localStorage.clear();sessionStorage.clear()")
      js="localStorage.setItem('mockdb',%s);"%json.dumps(json.dumps(d))
      if r:js+="localStorage.setItem('mockrole',%s);"%json.dumps(r)
      if uid:js+="sessionStorage.setItem('mockuid',%s);sessionStorage.setItem('mockemail',%s);"%(json.dumps(uid),json.dumps(email))
      await pg.evaluate(js);await pg.goto(U+h);await pg.reload();await pg.wait_for_timeout(1000)
    tiles="Object.fromEntries([...document.querySelectorAll('.itile')].map(t=>[t.children[0].innerText,t.children[1].innerText]))"
    status="Object.fromEntries([...document.querySelectorAll('.band > div > .card')].map(c=>[c.querySelector('b').innerText,c.querySelector('div[style*=right] b').innerText]))"
    await boot(base,h='#admin')
    print('Admin has Membership',await pg.evaluate("[...document.querySelectorAll('.hubt b')].some(x=>x.textContent==='Membership')"))
    await pg.goto(U+'#membership');await pg.wait_for_timeout(600)
    print('start',await pg.evaluate(tiles))
    # fees: Full playing 120 -> 100
    await pg.click('#app .band details summary');await pg.fill('[data-mbfa="0"]','100');await pg.click('[data-a=mbfeesave]');await pg.wait_for_timeout(400)
    d=await dbv();print('fees saved',(d.get('settings',{}).get('memb',{}).get('fees') or [{}])[0])
    # Ali: Full playing, paid 50 by bank -> Part paid
    await pg.click('[data-a=mbedit][data-v=m0]');await pg.wait_for_timeout(200)
    await pg.select_option('#mb_type','full');await pg.wait_for_timeout(100)
    print('picking a type fills what they owe',await pg.input_value('#mb_due'))
    await pg.fill('#mb_paid','50');await pg.select_option('#mb_meth','bank');await pg.click('[data-a=mbsave][data-v=m0]');await pg.wait_for_timeout(400)
    # Ben: paid in full today
    await pg.click('[data-a=mbedit][data-v=m1]');await pg.wait_for_timeout(200);await pg.select_option('#mb_type','full');await pg.click('[data-a=mbfull][data-v=m1]');await pg.wait_for_timeout(400)
    # Cal: exempt
    await pg.click('[data-a=mbedit][data-v=m2]');await pg.wait_for_timeout(200);await pg.check('#mb_ex');await pg.click('[data-a=mbsave][data-v=m2]');await pg.wait_for_timeout(400)
    st=await pg.evaluate(status);print('statuses',st)
    print('right statuses',st=={'Ali Khan':'Part paid','Ben Ford':'Paid','Cal Dunn':'Exempt','Dev Shah':'Not paid'})
    t=await pg.evaluate(tiles);print('totals',t)
    print('totals right',t.get('Paid')=='1' and t.get('Part paid')=='1' and t.get('Not paid')=='1' and t.get('Collected')=='£150.00' and t.get('Still owed')=='£50.00')
    d=await dbv();r=d['memb'][Y]
    print('saved records',r['m0'].get('paid'),r['m0'].get('method'),r['m1'].get('paid'),r['m1'].get('date')==str(datetime.date.today()),r['m2'].get('ex'))
    await pg.screenshot(path='membership.png',full_page=True)
    await pg.click('[data-a=mbfilt][data-v=unpaid]');await pg.wait_for_timeout(200);print('Not paid filter',list((await pg.evaluate(status)).keys()))
    await pg.click('[data-a=mbfilt][data-v=""]');await pg.fill('[data-mbq]','ben');await pg.wait_for_timeout(200);print('search ben',list((await pg.evaluate(status)).keys()))
    # clear needs two taps
    await pg.fill('[data-mbq]','');await pg.click('[data-a=mbedit][data-v=m2]');await pg.wait_for_timeout(200);await pg.click('[data-a=mbclear][data-v=m2]');await pg.wait_for_timeout(200)
    d=await dbv();print('first tap does not clear','m2' in d['memb'][Y])
    await pg.click('[data-a=mbclear][data-v=m2]');await pg.wait_for_timeout(400);d=await dbv();print('second tap clears',not d['memb'][Y].get('m2'))
    # another season is separate
    await pg.select_option('[data-mbseason]',str(int(Y)+1));await pg.wait_for_timeout(500);print('next season starts empty',(await pg.evaluate(tiles)).get('Collected'))
    # the player: own status on the profile, no Membership page, no Admin
    await boot(d,r='x',uid='u1',email='ali@test.com',h='#profile');await pg.wait_for_timeout(1500)
    txt=await pg.evaluate("document.body.innerText")
    print('player sees own membership','Membership '+Y in txt and 'Part paid' in txt and '£50.00 of £100.00' in txt)
    await pg.screenshot(path='membership_profile.png',full_page=True)
    await pg.goto(U+'#membership');await pg.wait_for_timeout(600)
    print('player has no Membership page','Who has paid' not in await pg.evaluate("document.body.innerText"),'| no Admin tab',not await pg.evaluate("[...document.querySelectorAll('nav a')].some(a=>a.textContent==='Admin')"))
    print('page errors',errs)
    await b.close()
asyncio.run(main())

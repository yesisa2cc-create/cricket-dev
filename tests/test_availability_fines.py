import asyncio,json,os,pathlib,datetime
from playwright.async_api import async_playwright
HERE=pathlib.Path(__file__).resolve().parent
U=(HERE/'_build'/'index.html').as_uri()
CHROME=os.environ.get('CHROME','/usr/bin/google-chrome')
os.chdir(HERE/'_build')
d=datetime.date.today();sat_d=d+datetime.timedelta(days=(5-d.weekday())%7);sat=sat_d.isoformat();nxt=(sat_d+datetime.timedelta(days=7)).isoformat()  # next Saturday (today if Saturday), so it also works on Sundays
mem=[{'id':'m%d'%i,'name':n,'role':'Batter','team':t} for i,(n,t) in enumerate([('Ali Khan','0'),('Ben Ford','0'),('Cal Dunn','both'),('Dev Rao','1'),('Eli Gray','1')])]
db={'club':{'main':{'name':'Milton Keynes CC','short':'MKCC','teams':['1st XI','2nd XI'],'members':mem}},
 'fixtures':{'f1':{'date':sat,'time':'12:30','team':'MKCC 1st XI','venue':'Home','opp':'Chinnor 1'},'f2':{'date':sat,'time':'13:00','team':'MKCC 2nd XI','venue':'Away','opp':'Westcott 2'},'f3':{'date':nxt,'team':'MKCC 1st XI','venue':'Away','opp':'Banbury 1'}},
 'matches':{'mx':{'id':'mx','created':1765000000000,'title':'Cherwell','teams':[{'name':'MKCC 1st XI','players':['Ali Khan','Ben Ford','Cal Dunn'],'pids':['m0','m1','m2']},{'name':'Chinnor 1','players':['X','Y']}],'ev':[]}},
 'users':{'u1':{'email':'me@test.com','r':'player','mid':'m1'},'u2':{'email':'new@test.com','req':True,'at':1}}}
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=CHROME)
    pg=await b.new_page(viewport={'width':420,'height':900});errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    await pg.goto(U+'#home');await pg.evaluate("localStorage.clear()")
    await pg.wait_for_timeout(400);await pg.evaluate("localStorage.clear();localStorage.setItem('mockdb',%s);localStorage.setItem('mockrole','player')"%json.dumps(json.dumps(db)))
    await pg.goto(U+'#avail');await pg.reload();await pg.wait_for_timeout(900)
    t=await pg.evaluate("document.body.innerText")
    print('player home = availability',('Availability' in t and 'Ben Ford' in t),'nav',await pg.evaluate("[...document.querySelectorAll('nav a')].map(a=>a.textContent)"))
    print('fixtures listed',await pg.evaluate("document.querySelectorAll('[data-av]').length"))
    await pg.select_option('[data-av=f1]','yesh');await pg.wait_for_timeout(300)
    print('saved own',await pg.evaluate("JSON.parse(localStorage.getItem('mockdb')).avail.f1.m1.v"))
    await pg.screenshot(path='av_my.png',full_page=True)
    await pg.goto(U+'#club');await pg.wait_for_timeout(300);print('player blocked from club page',await pg.evaluate("document.body.innerText.includes('Not part of your role')"))
    # as master
    await pg.evaluate("localStorage.removeItem('mockrole')");await pg.goto(U+'#avail');await pg.reload();await pg.wait_for_timeout(800)
    await pg.select_option('[data-avwho]','m0');await pg.wait_for_timeout(200)
    await pg.select_option('[data-av=f1]','yes');await pg.select_option('[data-av=f2]','no');await pg.wait_for_timeout(200)
    await pg.select_option('[data-avwho]','m3');await pg.wait_for_timeout(200);await pg.select_option('[data-av=f2]','backup');await pg.wait_for_timeout(300)
    await pg.goto(U+'#availweek');await pg.wait_for_timeout(500)
    t=await pg.evaluate("document.body.innerText");print('week view',[l for l in t.split('\n') if 'available' in l or l.startswith(('Yes','Back','No'))][:12])
    print('read only',await pg.evaluate("document.querySelectorAll('[data-av]').length==0"))
    await pg.screenshot(path='av_week.png',full_page=True)
    # fines
    await pg.goto(U+'#fines-mx');await pg.wait_for_timeout(500)
    print('xi rows',await pg.evaluate("[...document.querySelectorAll('[data-famt]')].map(e=>e.dataset.famt)"))
    await pg.fill('[data-famt=m0]','2');await pg.fill('[data-fwhy=m0]','Duck');await pg.fill('[data-famt=m2]','1.5')
    await pg.select_option('[data-fother]','m4');await pg.fill('[data-famt=__o]','5');await pg.fill('[data-fwhy=__o]','Late')
    await pg.click('[data-a=finesave]');await pg.wait_for_timeout(500)
    await pg.screenshot(path='fn_match.png',full_page=True)
    f=await pg.evaluate("Object.values(JSON.parse(localStorage.getItem('mockdb')).fines).map(x=>[x.name,x.amt,x.why,x.paid])");print('fines',sorted(f))
    await pg.goto(U+'#fines');await pg.wait_for_timeout(500)
    await pg.click('[data-a=finepayall][data-v=m0]');await pg.wait_for_timeout(500)
    t=await pg.evaluate("document.querySelector('.itiles').innerText.replace(/\\n/g,' ')");print('totals',t)
    await pg.screenshot(path='fn_club.png',full_page=True)
    print(await pg.evaluate("finesText()"))
    print(await pg.evaluate("finesCsv()"))
    await pg.goto(U+'#users');await pg.wait_for_timeout(500);await pg.select_option('[data-uappr=u2]','player');await pg.click('[data-a=userappr][data-k=u2]');await pg.wait_for_timeout(300)
    await pg.select_option('[data-umid=u2]','m4');await pg.wait_for_timeout(400)
    print('u2',await pg.evaluate("JSON.parse(localStorage.getItem('mockdb')).users.u2"))
    await pg.screenshot(path='users.png',full_page=True)
    # report shows fines card, picker shows availability
    await pg.goto(U+'#fixtures');await pg.wait_for_timeout(500);await pg.click('[data-a=fxstart][data-v=f1]');await pg.wait_for_timeout(800)
    t=await pg.evaluate("[...document.querySelectorAll('[data-a=xiadd]')].map(b=>b.innerText.replace(/\\s+/g,' '))")
    print('XI picker with availability',t[:5])
    await pg.screenshot(path='av_picker.png',full_page=True)
    await pg.goto(U+'#fines-mx');await pg.wait_for_timeout(300)
    print(errs);await b.close()
asyncio.run(main())

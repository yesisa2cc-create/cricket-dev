import asyncio,json,os,pathlib
from playwright.async_api import async_playwright
HERE=pathlib.Path(__file__).resolve().parent
U=(HERE/'_build'/'index.html').as_uri()
CHROME=os.environ.get('CHROME','/usr/bin/google-chrome')
os.chdir(HERE/'_build')
PK=['score','stream','squad','fixtures','media','settings','finesSee','finesEdit','availAll','users','clear']
mem=[{'id':'m%d'%i,'name':n,'role':'Batter','team':'0'} for i,n in enumerate(['Ali Khan','Ben Ford','Cal Dunn'])]
base={'codes':{'MKCCAB12':{'c':'mkcc'}},'club':{'main':{'name':'Milton Keynes CC','short':'MKCC','teams':['1st XI','2nd XI'],'members':mem}},
 'users':{'uA':{'email':'ali@x','r':'player','mid':'m0'},'uB':{'email':'ben@x','r':'player','mid':'m1'}}}
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=CHROME);ctx=await b.new_context(viewport={'width':420,'height':900})
    errs=[]
    A=await ctx.new_page();A.on('pageerror',lambda e:errs.append('A:'+str(e)))
    await A.goto(U+'#home');await A.wait_for_timeout(300)
    await A.evaluate("localStorage.clear();localStorage.setItem('pcs_ch','1');localStorage.setItem('mockdb',%s);localStorage.setItem('mockrole','x');sessionStorage.setItem('mockuid','uA');sessionStorage.setItem('mockemail','ali@x')"%json.dumps(json.dumps(base)))
    await A.goto(U+'#new');await A.reload();await A.wait_for_timeout(900)
    await A.fill('#aname','MKCC 1st XI');await A.fill('#bname','Chinnor 1');await A.click('button[type=submit]');await A.wait_for_timeout(1200)
    db=lambda: A.evaluate("JSON.parse(localStorage.getItem('mockdb'))")
    d=await db();mid=d['live']['current']['matchId'];print('match started by A; lock',d['locks'][mid]['name'],d['locks'][mid]['uid'])
    # A scores a ball (find a run button)
    await A.goto(U+'#score');await A.wait_for_timeout(500)
    st=await A.evaluate("[...document.querySelectorAll('button')].map(b=>b.dataset.a).filter(Boolean).slice(0,60).join(' ')")
    print('A score buttons sample',st[:200])
    # Phone B
    B=await ctx.new_page();B.on('pageerror',lambda e:errs.append('B:'+str(e)))
    await B.goto(U+'#home');await B.evaluate("sessionStorage.setItem('mockuid','uB');sessionStorage.setItem('mockemail','ben@x')");await B.goto(U+'#score');await B.reload();await B.wait_for_timeout(1000)
    t=await B.evaluate("document.body.innerText");print('B sees lock banner','Being scored on another phone by Ali Khan' in t,'| take over button',await B.evaluate("!!document.querySelector('[data-a=locktake]')"))
    await B.screenshot(path='lock_b.png',full_page=True)
    await B.click('[data-a=locktake]');await B.wait_for_timeout(200);print('armed',await B.evaluate("document.querySelector('[data-a=locktake]').textContent"))
    await B.click('[data-a=locktake]');await B.wait_for_timeout(800)
    print('lock now',(await db())['locks'][mid]['name'])
    await A.wait_for_timeout(800);print('A now locked out','Being scored on another phone by Ben Ford' in await A.evaluate("document.body.innerText"))
    # channel warning: B starts new match on channel 1
    await B.goto(U+'#new');await B.wait_for_timeout(700);await B.fill('#aname','MKCC 2nd XI');await B.fill('#bname','Westcott 2')
    await B.click('button[type=submit]');await B.wait_for_timeout(800)
    w=await B.evaluate("(document.querySelector('#chwarn')||{}).innerText||''");print('channel warning:',w.replace('\n',' ')[:160])
    print('live still old match',(await db())['live']['current']['matchId']==mid)
    await B.screenshot(path='chwarn.png',full_page=True)
    await B.click('button[type=submit]');await B.wait_for_timeout(1200)
    print('after 2nd tap live switched',(await db())['live']['current']['matchId']!=mid)
    # signup with code
    C=await ctx.new_page();C.on('pageerror',lambda e:errs.append('C:'+str(e)))
    await C.goto(U+'#home');await C.evaluate("sessionStorage.setItem('mockuid','uC');sessionStorage.setItem('mockemail','cal@x');sessionStorage.setItem('pcs_su',JSON.stringify({code:'MKCCAB12',em:'cal@x'}))");await C.reload();await C.wait_for_timeout(1000)
    print('signup with code ->',(await db())['users'].get('uC'),'| nav',await C.evaluate("[...document.querySelectorAll('nav a')].length"))
    D=await ctx.new_page();D.on('pageerror',lambda e:errs.append('D:'+str(e)))
    await D.goto(U+'#home');await D.evaluate("sessionStorage.setItem('mockuid','uD');sessionStorage.setItem('mockemail','dan@x');sessionStorage.setItem('pcs_su',JSON.stringify({code:'',em:'dan@x'}))");await D.reload();await D.wait_for_timeout(1000)
    print('signup without code ->',(await db())['users'].get('uD'),'| choose-club screen','Which club are you with?' in await D.evaluate("document.body.innerText"),'| code box',await D.evaluate("!!document.querySelector('#ncode')"))
    await D.screenshot(path='pending.png',full_page=True)
    # login screen
    await D.evaluate("localStorage.setItem('x','1')")
    # icons per URL
    E=await ctx.new_page()
    for url,dev in [('#home',False),('?watch=1',False),('#home',True),('?watch=1',True)]:
      await E.goto('about:blank')
      if dev: await E.add_init_script("window.APP_ENV='dev'")
      await E.goto(U.replace('index.html','index.html'+(url if url.startswith('?') else ''))+(url if url.startswith('#') else ''));await E.wait_for_timeout(500)
      ic=await E.evaluate("[document.querySelector('link[rel=apple-touch-icon]').getAttribute('href'),document.querySelector('meta[name=apple-mobile-web-app-title]').content]")
      print('dev' if dev else 'live','audience' if 'watch' in url else 'scorer',ic)
    print(errs);await b.close()
asyncio.run(main())

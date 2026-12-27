"""The strip at the top of every page and the Me menu (1.32.1-ah53): the hamburger holds Help, FAQs, What's New, Privacy,
Terms and About (signed in or not), the gear opens App Settings, and Me is only about the person, with one Admin entry."""
import asyncio,json,os,pathlib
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
    HB=['Help','FAQs',"What's New",'Privacy Notice','Terms of Use','About Pitch Comedians Pavilion']
    async def widths(w,h):
      pg=await page(w,h);bad=[]
      for v in ['#home','#mc','#fixtures','#users','#account','#settings','#help','#terms','#about','#analytics']:
        await go(pg,v);await pg.wait_for_timeout(250)
        r=await pg.evaluate("""()=>{const B=[...document.querySelectorAll('.abar .abb')].map(e=>e.getBoundingClientRect()),t=document.querySelector('#app>.top,.hst').getBoundingClientRect(),n=document.querySelector('.appnav').getBoundingClientRect();
          return B.length===2&&B.every(r=>r.width>=44&&r.width===B[0].width&&r.height===B[0].height&&r.left>=0&&r.right<=innerWidth&&r.bottom<=t.top)&&B[0].left<B[1].left&&(innerWidth<768||B[0].left>=n.right)&&document.documentElement.scrollWidth<=innerWidth}""")
        if not r:bad.append(v)
      check(f'{w} px: hamburger left, gear right, same size, clear of the page and menu',not bad,bad)
      await pg.click('.hbw summary');await pg.wait_for_timeout(150)
      L=await pg.evaluate("[...document.querySelectorAll('.hbdd a')].map(a=>{const r=a.getBoundingClientRect(),t=document.elementFromPoint(r.x+r.width/2,r.y+r.height/2);return [a.querySelector('b').textContent,!!t&&a.contains(t)&&r.right<=innerWidth&&r.height>=44]})")
      check(f'{w} px: all six can be seen and tapped',[x[0] for x in L]==HB and all(x[1] for x in L),L)
      await pg.context.close()
    async def master():
      pg=await page()
      for t,h,want in [('Help','#help','map'),('FAQs','#help','faq'),("What's New",'#help','new'),('Privacy Notice','#privacy',''),('Terms of Use','#terms',''),('About Pitch Comedians Pavilion','#about','')]:
        await pg.click('.hbw summary');await pg.click(f'.hbdd a:has(b:text-is("{t}"))');await pg.wait_for_timeout(250)
        on=await pg.evaluate("(document.querySelector('[data-a=helpsec].on')||{dataset:{v:''}}).dataset.v")
        check(t+' opens and the menu closes',await pg.evaluate("location.hash")==h and on==want and await pg.evaluate("!document.querySelector('.hbw[open]')"),[await pg.evaluate("location.hash"),on])
      check('About shows the version',await pg.evaluate("document.querySelector('#about').innerText.includes(HELPMAP.newest())"))
      await pg.click('.hbw summary');await pg.keyboard.press('Escape');check('Escape closes it',await pg.evaluate("!document.querySelector('.hbw[open]')"))
      await pg.click('.hbw summary');await pg.click('#about');check('tapping elsewhere closes it',await pg.evaluate("!document.querySelector('.hbw[open]')"))
      await pg.click('.abar a[href="#settings"]');await pg.wait_for_timeout(250);check('the gear opens App Settings','App Settings' in await h1(pg))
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
      pg=await page(out=True);check('signed out: the hamburger is there, the gear is not',await pg.is_visible('.hbw summary') and not await pg.query_selector('a[href="#settings"]'))
      for h,t in [('#about','About'),('#terms','Terms of Use'),('#privacy','Privacy Notice'),('#help','Help')]:
        await go(pg,h);await pg.wait_for_timeout(200);check(f'signed out: {t} opens with the hamburger',await h1(pg)==t and await pg.is_visible('.hbw summary'),await h1(pg))
      await pg.context.close()
      pg=await page(role='pending',hash='#following')
      check('waiting for approval: gear and hamburger work',await pg.is_visible('.hbw summary') and await pg.is_visible('.abar a[href="#settings"]'))
      await pg.click('.abar a[href="#settings"]');await pg.wait_for_timeout(250);check('App Settings opens for them too','App Settings' in (await h1(pg) or ''));await pg.context.close()
      pg=await page()
      for q in ['?ov=1','?watch=1']:
        await pg.goto(U+q);await pg.wait_for_timeout(900);check(q+' has no strip',not await pg.query_selector('.abar'))
      await pg.context.close()
    await asyncio.gather(widths(360,740),widths(820,1180),widths(1366,860),master(),player(),others())
    await b.close()
  print('FAILED:',', '.join(fails) if fails else 'none');print('page errors',errs)
asyncio.run(main())

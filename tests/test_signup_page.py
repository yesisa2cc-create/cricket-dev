"""Sign-in and sign-up pages (1.32.1-ah28): sign-in has no sign-up form; #signup asks what brings you here; the join, club and
parent routes each end on the right next step; club code checked before the account is made; messages by each box; show password;
typed details kept (never the password); sign-up links; layout, tap size and contrast on phone, iPad and computer, light and dark."""
import asyncio,json,os
from applib import CHECK,CHROME,HERE,U
from playwright.async_api import async_playwright
os.chdir(HERE/'_build')
SHOTS=os.environ.get('SHOTS','')
P=lambda *a:{'name':a[0],'o':a[1],'p':{k:True for k in a[2:]}}
def base():
  return {'clubIndex':{'mkcc':{'name':'Milton Keynes CC','short':'MKCC','by':'uO','status':'active','at':1},'new':{'name':'Newbies CC','short':'NEW','by':'uN','status':'pending','at':1}},
   'codes':{'MKCCAB12CD34':{'c':'mkcc'},'NEWCODE12':{'c':'new'}},
   'clubs':{'mkcc':{'roles':{'admin':P('Admin',1,'users','score'),'captain':P('Captain',2,'score'),'player':P('Player',3,'score')},'settings':{'join':{'code':'MKCCAB12CD34'}},'users':{'uO':{'email':'o@x.org','r':'admin'}},'club':{'main':{'name':'Milton Keynes CC','short':'MKCC','teams':['1st XI'],'members':[]}}}},
   'members':{'uO':{'c':'mkcc'}}}
async def main():
  ok=[];errs=[]
  def check(n,c,x=''):ok.append((n,bool(c)));print(('PASS ' if c else 'FAIL ')+n,'' if c else x)
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=CHROME)
    async def out(h='#home',q='',uid='u9',**k):
      """A fresh phone, signed out, at this address"""
      c=await b.new_context(viewport={'width':390,'height':844},**k);g=await c.new_page();g.on('pageerror',lambda e:errs.append(str(e)))
      await g.goto(U+'#privacy')
      await g.evaluate("([d,u])=>{localStorage.clear();sessionStorage.clear();localStorage.setItem('mockclubs','1');localStorage.setItem('mockdb',d);localStorage.setItem('mockrole','x');sessionStorage.setItem('mockout','1');sessionStorage.setItem('mockuid',u)}",[json.dumps(base()),uid])
      await g.goto('about:blank');await g.goto(U+q+h);await g.wait_for_selector('#lf,#signup,#help,#privacy');await g.wait_for_timeout(200);return g
    txt=lambda g:g.evaluate("document.querySelector('#app').innerText")
    db=lambda g:g.evaluate("JSON.parse(localStorage.getItem('mockdb'))")
    hsh=lambda g:g.evaluate('location.hash')
    async def fill(g,em,code=None,fn='Zara',pw='three random words'):
      if code is not None:await g.fill('#lcode',code)
      await g.fill('#lfn',fn);await g.fill('#lln','Patel');await g.fill('#le',em);await g.fill('#lp',pw);await g.check('#ladult')
    send=lambda g:g.click('#sf button[type=submit]')
    err=lambda g,i:g.inner_text(f'#{i}_e')
    # 1. sign-in page: only sign-in
    g=await out()
    check('sign-in page has no sign-up form',await g.query_selector('#lf') and not await g.query_selector('#lfn,#lcode,#ladult'))
    await g.fill('#le','zara@x.org');await g.click('a[href="#signup"]');await g.wait_for_selector('.suopt')
    check('sign-up asks what brings you here',await g.evaluate("[...document.querySelectorAll('.suopt')].map(a=>a.hash)")==['#signup-join','#signup-club','#signup-junior'])
    await g.click('.suopt[href="#signup-join"]');await g.wait_for_selector('#sf')
    check('email typed on sign-in comes along',await g.input_value('#le')=='zara@x.org')
    check('password managers get the right hints',await g.evaluate("[document.querySelector('#le').autocomplete,document.querySelector('#lp').autocomplete]")==['username','new-password'])
    # 2. messages by each box, nothing created
    await g.fill('#le','zara@');await g.fill('#lp','short');await send(g);await g.wait_for_timeout(200)
    check('a message by every box that needs one',all([await err(g,i) for i in ('lfn','le','lp','ladult')]) and not await g.evaluate('window.__made'))
    check('first wrong box is focused and marked',await g.evaluate("document.activeElement.id+document.activeElement.getAttribute('aria-invalid')")=='lfntrue')
    await g.fill('#lp','password1');await send(g);await g.wait_for_timeout(200);check('easy password refused','too easy' in await err(g,'lp'))
    await g.fill('#lp','three random words');check('message goes once you type',await err(g,'lp')=='')
    await g.click('[data-a=pwshow]');a=await g.get_attribute('#lp','type');await g.click('[data-a=pwshow]');check('show and hide password',a=='text' and await g.get_attribute('#lp','type')=='password')
    # 3. club code checked first
    await g.fill('#lcode','NOPE99999');await g.click('#lfn');await g.wait_for_timeout(200);check('unknown code caught before sign-up',"doesn't match" in await err(g,'lcode'))
    await g.fill('#lcode','newcode12');await g.click('#lfn');await g.wait_for_timeout(200);check('club waiting for approval: says so','Newbies CC' in await err(g,'lcode'))
    await fill(g,'zara@x.org');await send(g);await g.wait_for_timeout(300);check('no account made with a code that cannot work',not await g.evaluate('window.__made'))
    await g.fill('#lcode','mkcc-ab12 cd34');await g.click('#lfn');await g.wait_for_timeout(200);check('right code names the club','joining Milton Keynes CC' in await err(g,'lcode'))
    # 4. typed details kept while reading the privacy notice, but not the password
    await g.click('#sf a[href="#privacy"]');await g.wait_for_selector('#privacy');await g.go_back();await g.wait_for_selector('#sf')
    check('details kept, password not',[await g.input_value(x) for x in ('#lfn','#lln','#le','#lp')]==['Zara','Patel','zara@x.org',''])
    await g.evaluate('rSignup()');await g.fill('#lp','half typed');await g.evaluate('rSignup()');check('a late update does not clear the form',await g.input_value('#lp')=='half typed')
    # 5. taken email, no connection
    await fill(g,'taken@x.org');await send(g);await g.wait_for_timeout(300)
    check('taken email: says so, offers sign in','already has an account' in await err(g,'le') and await g.query_selector('#lmsg a[href="#signin"]'))
    await g.click('#lmsg a');await g.wait_for_selector('#lf');check('sign in keeps the email',await g.input_value('#le')=='taken@x.org')
    await g.goto(U+'#signup-join');await g.wait_for_selector('#sf');await fill(g,'offline@x.org');await send(g);await g.wait_for_timeout(300)
    check('no connection: says so, can try again','No connection' in await g.inner_text('#lmsg') and await g.is_enabled('#sf button[type=submit]'))
    # 6. join with the code: straight in
    await fill(g,'zara@x.org');await send(g);await g.wait_for_function("document.querySelector('.appnav')",timeout=8000);d=await db(g)
    check('joined as a player',d['clubs']['mkcc']['users']['u9']['r']=='player' and d['clubs']['mkcc']['users']['u9']['name']=='Zara Patel' and await hsh(g)=='#home')
    await g.goto(U+'#signup');await g.wait_for_timeout(400);check('signed in: sign-up goes Home',await hsh(g)=='#home' and not await g.query_selector('#signup'))
    # 7. no code: ask to join first, register tucked away
    g=await out('#signup-join');await fill(g,'nocode@x.org','');await send(g);await g.wait_for_selector('#nclub')
    check('no code: ask to join comes first',await g.is_visible('#nclub') and not await g.is_visible('#rname'))
    # 8. register a club
    g=await out('#signup-club');check('club route has no code box',not await g.query_selector('#lcode'))
    await fill(g,'sec@btcc.org');await send(g);await g.wait_for_selector('#rname')
    check('club route goes to the club form',await g.is_visible('#rname') and not await g.is_visible('#ncode') and 'tell us about your club' in await txt(g))
    for i,v in (('rname','Bletchley Town CC'),('rshort','btcc'),('rgname','Manor Fields'),('rgpost','mk22hb')):await g.fill('#'+i,v)
    await g.click('[data-a=clubreg]');await g.wait_for_function("location.hash=='#clubsetup'&&document.querySelector('.appnav')",timeout=8000)
    check('club registered, on to its teams',(await db(g))['clubIndex']['btcc']['status']=='pending')
    # 9. parent
    g=await out('#signup-junior');await fill(g,'mum@x.org','MKCCAB12CD34');await send(g);await g.wait_for_function("document.querySelector('.appnav')",timeout=8000);await g.wait_for_timeout(300)
    check('parent lands on My Juniors',await hsh(g)=='#myjuniors' and 'My Juniors' in await txt(g))
    # 10. links
    g=await out('#home','?join=MKCCAB12CD34');await g.wait_for_timeout(300)
    check('sign-up link opens the join page, code in, club named',await hsh(g)=='#signup-join' and await g.input_value('#lcode')=='MKCCAB12CD34' and 'Milton Keynes CC' in await err(g,'lcode'))
    await g.click('a[href="#signin"]');await g.wait_for_selector('#lf');check('sign-up link: can still sign in',True)
    g=await out('#tjoin-t1.ABC');await g.wait_for_selector('#lf');await g.click('a[href="#signup"]');await g.click('.suopt');await g.wait_for_selector('#sf')
    await fill(g,'team@x.org','');await send(g);await g.wait_for_timeout(700);check('tournament link kept through sign-up',await hsh(g)=='#tjoin-t1.ABC',await hsh(g))
    g=await out('#fixtures');await g.click('a[href="#signup"]');await g.click('a[href="#signin"]');await g.wait_for_selector('#lf')
    await g.evaluate("sessionStorage.setItem('mockuid','uO')");await g.fill('#le','o@x.org');await g.fill('#lp','secret');await g.click('#lf button[type=submit]');await g.wait_for_timeout(500)
    check('sign in returns to the page asked for',await hsh(g)=='#fixtures',await hsh(g))
    # 11. looks: every signed-out page, four sizes, light and dark
    bad={}
    for mode in ('light','dark'):
      g=await out(color_scheme=mode)
      for w,h in ((320,568),(390,844),(768,1024),(1440,900)):
        await g.set_viewport_size({'width':w,'height':h})
        for v in ('signin','signup','signup-join','signup-club','signup-junior'):
          await g.goto(U+'#'+v);await g.wait_for_timeout(200)
          if v=='signup-join':await send(g);await g.wait_for_timeout(150)
          for k,t in await g.evaluate(CHECK,{'tap':24,'contrast':True,'end':True}):bad.setdefault(f'{k} {v}: {t}',[]).append(f'{w} {mode}')
          if SHOTS:await g.screenshot(path=os.path.join(SHOTS,f'{v}_{w}_{mode}.png'),full_page=True)
    for k,v in bad.items():print(k,v)
    check('layout, tap size and contrast',not bad)
    await b.close()
  f=[n for n,c in ok if not c];print('passed',len(ok)-len(f),'of',len(ok));print('FAILED:',', '.join(f) if f else 'none');print('page errors',errs)
asyncio.run(main())

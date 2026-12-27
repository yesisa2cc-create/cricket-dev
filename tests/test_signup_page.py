"""Sign-in and sign-up pages (1.32.1-ah28): sign-in has no sign-up form; #signup asks what brings you here; every new account
confirms its email first; joining always waits for the club's admin; registering checks for duplicates; admins see who is waiting;
members from before get a reminder only; join links; layout, tap size and contrast on phone, iPad and computer, light and dark."""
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
    async def out(h='#signin',q='',uid='u9',**k):
      """A fresh phone, signed out, at this address"""
      c=await b.new_context(viewport={'width':390,'height':844},**k);g=await c.new_page();g.set_default_timeout(8000);g.on('pageerror',lambda e:errs.append(str(e)))
      await g.goto(U+'#privacy')
      await g.evaluate("([d,u])=>{localStorage.clear();sessionStorage.clear();localStorage.setItem('mockclubs','1');localStorage.setItem('mockdb',d);localStorage.setItem('mockrole','x');sessionStorage.setItem('mockout','1');sessionStorage.setItem('mockuid',u)}",[json.dumps(base()),uid])
      await g.goto('about:blank');await g.goto(U+q+h);await g.wait_for_selector('#lf,#signup,#help,#privacy');await g.wait_for_timeout(200);return g
    txt=lambda g:g.evaluate("document.querySelector('#app').innerText")
    db=lambda g:g.evaluate("JSON.parse(localStorage.getItem('mockdb'))")
    hsh=lambda g:g.evaluate('location.hash')
    async def fill(g,em,fn='Zara',pw='three random words'):
      """Balls 2 to 4: name, email, password. Stops before Create account"""
      if '-email' in await hsh(g) or '-password' in await hsh(g):await g.evaluate("suGo('name')")
      await g.fill('#lfn',fn);await g.fill('#lln','Patel');await g.check('#ladult');await g.check('#lterms');await send(g);await g.wait_for_selector('#le',state='visible')
      await g.fill('#le',em);await send(g);await g.wait_for_selector('#lp',state='visible');await g.fill('#lp',pw)
    async def pick(g,q='milton'):
      """Search for the club and tap it, unless it is picked already"""
      if await g.query_selector('#jn_q'):await g.fill('#jn_q',q);await g.click('[data-a=clubpick][data-v=mkcc]')
      await g.wait_for_selector('[data-a=clubunpick]')
    send=lambda g:g.click('#sf button[type=submit]')
    ball=lambda g:g.evaluate("[document.querySelector('.step').textContent,[...document.querySelectorAll('.bl')].filter(x=>x.style.visibility==='visible').length]")
    err=lambda g,i:g.inner_text(f'#{i}_e')
    # 1. sign-in page: only sign-in
    g=await out()
    check('sign-in page has no sign-up form',await g.query_selector('#lf') and not await g.query_selector('#lfn,#lcode,#ladult'))
    await g.fill('#le','zara@x.org');await g.click('a[href="#signup"]');await g.wait_for_selector('.suopt')
    check('sign-up asks what brings you here',await g.evaluate("[...document.querySelectorAll('.suopt')].map(a=>a.hash)")==['#signup-join','#signup-club','#signup-junior','#signup-follow'])
    await g.click('.suopt[href="#signup-join"]');await g.wait_for_selector('#sf')
    check('email typed on sign-in comes along',await g.input_value('#le')=='zara@x.org')
    check('password managers get the right hints',await g.evaluate("[document.querySelector('#le').autocomplete,document.querySelector('#lp').autocomplete]")==['username','new-password'])
    # 2. one question at a time, a message by each box, nothing created
    vis=lambda g:g.evaluate("[...document.querySelectorAll('#sf input')].filter(x=>x.offsetWidth).map(x=>x.id).join()")
    check('ball 2 asks only for the name, 18 or over and the terms',await vis(g)=='lfn,lln,ladult,lterms' and await g.inner_text('#sf button[type=submit]')=='Next',await vis(g))
    await send(g);await g.wait_for_timeout(100)
    check('a message by every box that needs one',all([await err(g,i) for i in ('lfn','ladult','lterms')]) and not await g.evaluate('window.__made') and await hsh(g)=='#signup-join')
    check('first wrong box is focused and marked',await g.evaluate("document.activeElement.id+document.activeElement.getAttribute('aria-invalid')")=='lfntrue')
    await g.fill('#lfn','Zara');await g.check('#ladult');await g.check('#lterms');check('message goes once you type',await err(g,'lfn')=='' and await err(g,'ladult')=='')
    await send(g);await g.wait_for_timeout(100)
    check('ball 3 asks for the email by name, box ready to type in',await vis(g)=='le' and 'Zara' in await g.inner_text('.ovb h1') and await g.evaluate('document.activeElement.id')=='le' and await hsh(g)=='#signup-join-email')
    await g.fill('#le','zara@');await send(g);await g.wait_for_timeout(100);check('wrong email stays on ball 3','name@example.com' in await err(g,'le') and await vis(g)=='le')
    await g.fill('#le','zara@x.org');await g.press('#le','Enter');await g.wait_for_timeout(2300)
    check('ball 4 asks for the password, four balls lined up',await vis(g)=='lp,lkeep' and await ball(g)==['Ball 4 of 6',4] and await g.inner_text('#sf button[type=submit]')=='Create account',await ball(g))
    await g.fill('#lp','short');await send(g);await g.wait_for_timeout(100);check('short password refused','8 characters' in await err(g,'lp'))
    await g.fill('#lp','password1');await send(g);await g.wait_for_timeout(200);check('easy password refused','too easy' in await err(g,'lp') and not await g.evaluate('window.__made'))
    await g.fill('#lp','three random words')
    await g.go_back();await g.wait_for_timeout(150);a=await vis(g);await g.click('.ovh .bk');await g.wait_for_timeout(150);check("the phone's Back and the back arrow go one ball back, nothing lost",a=='le' and await vis(g)=='lfn,lln,ladult,lterms' and await g.input_value('#lp')=='three random words' and await g.is_checked('#ladult'))
    await send(g);await send(g);await g.wait_for_timeout(100)
    await g.click('[data-a=pwshow]');a=await g.get_attribute('#lp','type');await g.click('[data-a=pwshow]');check('show and hide password',a=='text' and await g.get_attribute('#lp','type')=='password')
    h=await out('#signup-club-password');await h.wait_for_selector('#sf');check('opened half way: starts at the first question',await hsh(h)=='#signup-club' and await vis(h)=='lfn,lln,ladult,lterms')
    check('no club code box',not await g.query_selector('#lcode'))
    await fill(g,'zara@x.org')
    # 4. typed details kept while reading the privacy notice, but not the password
    await g.click('#sf a[href="#privacy"]');await g.wait_for_selector('#privacy');await g.go_back();await g.wait_for_selector('#sf')
    check('details kept, password not',[await g.input_value(x) for x in ('#lfn','#lln','#le','#lp')]==['Zara','Patel','zara@x.org',''])
    await g.evaluate('rSignup()');await g.fill('#lp','half typed');await g.evaluate('rSignup()');check('a late update does not clear the form',await g.input_value('#lp')=='half typed')
    # 5. taken email, no connection
    await fill(g,'taken@x.org');await send(g);await g.wait_for_timeout(300)
    check('taken email: back to the email box',await vis(g)=='le' and await g.evaluate('document.activeElement.id')=='le')
    check('taken email: says so, offers sign in','already has an account' in await err(g,'le') and await g.query_selector('#lmsg a[href="#signin"]'))
    await g.click('#lmsg a');await g.wait_for_selector('#lf');check('sign in keeps the email',await g.input_value('#le')=='taken@x.org')
    await g.goto(U+'#signup-join');await g.wait_for_selector('#sf');await fill(g,'offline@x.org');await send(g);await g.wait_for_timeout(300)
    check('no connection: says so, can try again','No connection' in await g.inner_text('#lmsg') and await g.is_enabled('#sf button[type=submit]'))
    # 6. confirm the email, then ask to join; nobody gets in without the admin
    done=lambda g:g.evaluate("(document.querySelector('[data-a=evdone]')||{click(){}}).click()")# the page also looks by itself every few seconds, and may have moved on already
    confirm=lambda g:g.evaluate("sessionStorage.removeItem('mockunver')")
    await fill(g,'zara@x.org');await send(g);await g.wait_for_selector('#evpage');await g.wait_for_timeout(200)
    check('new account must confirm its email',await g.evaluate('window.__vmail')==1 and 'zara@x.org' in await txt(g) and not await g.query_selector('#jncard'))
    await g.click('[data-a=evdone]');await g.wait_for_timeout(200);check('not confirmed yet: says so','Not confirmed yet' in await g.inner_text('#evmsg'))
    check('page says the email was sent','Check your inbox' in await g.inner_text('#evbody') and 'spam or junk' in await g.inner_text('#evbody'))
    check('sending again waits a minute, with a countdown',await g.is_disabled('[data-a=evsend]') and 'Send again in' in await g.inner_text('[data-a=evsend]'))
    bx=[await (await g.query_selector(f'[data-a={k}]')).bounding_box() for k in ('evdone','evsend')];check('the two buttons are the same size',bx[0]['width']==bx[1]['width'] and bx[0]['height']==bx[1]['height'],bx)
    await g.evaluate("(()=>{window.__vat=0;const x=JSON.parse(localStorage.pcs_ev);x.at-=61000;localStorage.pcs_ev=JSON.stringify(x)})()");await g.wait_for_selector('[data-a=evsend]:not([disabled])')
    await g.click('[data-a=evsend]');await g.wait_for_timeout(200);check('link can be sent again',await g.evaluate('window.__vmail')==2)
    # the email really could not be sent: say so, never "we sent"
    h=await out('#signup-join');await fill(h,'fail@x.org');await h.evaluate("sessionStorage.setItem('mockmailfail','1')");await send(h);await h.wait_for_selector('#evpage');await h.wait_for_timeout(300);t=await h.inner_text('#evbody')
    check('email not sent: the page says so',"couldn't send" in t and 'We sent' not in t and 'No connection' in t,t)
    await h.evaluate("sessionStorage.removeItem('mockmailfail')");await h.click('[data-a=evsend]');await h.wait_for_timeout(200);check('try again sends it','Check your inbox' in await h.inner_text('#evbody'))
    await confirm(h);await h.wait_for_selector('#jncard',timeout=8000);check('confirmed on another device: carries on by itself',True)
    await g.reload();await g.wait_for_selector('#evpage');check('still asked after a reload',True)
    await confirm(g);await done(g);await g.wait_for_selector('#jncard')
    check('ask to join comes first, register tucked away',await g.is_visible('#jn_q') and not await g.is_visible('#rname'))
    check('no clubs listed and no radio buttons for them',await g.inner_text('#jnlist')=='' and not await g.query_selector('input[name=jn_c]') and 'Milton Keynes' not in await txt(g))
    await g.click('[data-a=clubask]');check('asked to search first','Search for your club' in await g.inner_text('#nmsg'))
    for q in ('m','cricket club'):await g.fill('#jn_q',q);check(f'"{q}" alone lists nothing',not await g.query_selector('[data-a=clubpick]') and 'Keep typing' in await g.inner_text('#jnlist'))
    await g.fill('#jn_q','newb');check('clubs waiting for approval are not offered',"No club with that name" in await g.inner_text('#jnlist'))
    await g.fill('#jn_q','zzz');t=await g.inner_text('#jnlist');await g.fill('#jn_q','milton');check('search',"No club with that name" in t and 'Milton Keynes CC' in await g.inner_text('#jnlist'))
    await g.click('[data-a=clubpick]');check('tapped club replaces the search box','Milton Keynes CC' in await g.inner_text('#jnpick') and not await g.query_selector('#jn_q'))
    await g.click('[data-a=clubunpick]');check('Change brings the empty search back',await g.input_value('#jn_q')=='' and await g.evaluate("document.activeElement.id")=='jn_q')
    await pick(g);await g.check('input[name=jn_w][value=helper]');await g.click('[data-a=clubask]')
    await g.wait_for_selector('[data-a=rolerecheck]');d=await db(g);r=d['clubs']['mkcc']['users']['u9']
    check('request saved, no role',r.get('req') and r['want']=='helper' and r['name']=='Zara Patel' and 'r' not in r and d['members']['u9']['c']=='mkcc',r)
    lk=await g.get_attribute('a[href^="https://wa.me"]','href');check('WhatsApp nudge names the club and person','Milton%20Keynes%20CC' in lk and 'Zara%20Patel' in lk and lk.endswith('%23users'))
    if SHOTS:await g.screenshot(path=os.path.join(SHOTS,'waiting.png'),full_page=True)
    await g.click('[data-a=askcancel]');check('cancel asks twice','Tap again' in await g.inner_text('[data-a=askcancel]'));await g.click('[data-a=askcancel]');await g.wait_for_selector('#jncard');d=await db(g)
    check('request cancelled',not d['clubs']['mkcc']['users'].get('u9') and not d['members'].get('u9'))
    await pick(g);await g.check('input[name=jn_w][value=helper]');await g.click('[data-a=clubask]');await g.wait_for_selector('[data-a=rolerecheck]')
    # the signal dropped between the two saves of a request: asking again finishes it (1.32.1-ah35; the rules refuse saving the first one twice)
    await g.evaluate("()=>{const d=JSON.parse(localStorage.mockdb);delete d.members.u9;localStorage.mockdb=JSON.stringify(d)}");await g.reload();await g.wait_for_selector('#jncard');at=(await db(g))['clubs']['mkcc']['users']['u9']['at']
    await pick(g);await g.click('[data-a=clubask]');await g.wait_for_selector('[data-a=rolerecheck]');d=await db(g);check('a half-sent request can be finished',d['members']['u9']['c']=='mkcc' and d['clubs']['mkcc']['users']['u9']['at']==at)
    # 7. the admin sees and approves it
    await g.evaluate("sessionStorage.setItem('mockuid','uO');sessionStorage.setItem('mockemail','o@x.org');localStorage.removeItem('mockrole')")
    await g.goto('about:blank');await g.goto(U+'#home');await g.wait_for_selector('#waitcard');check('admin sees who is waiting on Home','1 person is waiting to join' in await g.inner_text('#waitcard'))
    if SHOTS:await g.screenshot(path=os.path.join(SHOTS,'admin_home.png'))
    await g.click('#waitcard');await g.wait_for_selector('[data-a=userappr]');t=await txt(g);check('request shows name, email and what they do',all(x in t for x in ('Zara Patel','zara@x.org','Scorer or helper')))
    if SHOTS:await g.screenshot(path=os.path.join(SHOTS,'admin_users.png'),full_page=True)
    await g.evaluate("navigator.clipboard.writeText=t=>{window.__clip=t;return Promise.resolve()}");await g.click('[data-a=joinshare]');await g.wait_for_timeout(200)
    check('join link to share carries the club, not a code','?join=mkcc' in await g.evaluate("window.__clip||''"))
    await g.select_option('[data-uappr]','captain');await g.click('[data-a=userappr]');await g.wait_for_timeout(400);check('approved with the role the admin picked',(await db(g))['clubs']['mkcc']['users']['u9'].get('r')=='captain')
    # 8. declined: back to choosing a club
    async def login(g,uid,em,h='#home'):
      await g.evaluate("([u,e])=>{sessionStorage.setItem('mockuid',u);sessionStorage.setItem('mockemail',e);localStorage.setItem('mockrole','x')}",[uid,em]);await g.goto('about:blank');await g.goto(U+h)
    await g.evaluate("(()=>{const d=JSON.parse(localStorage.mockdb);d.members.u8={c:'mkcc'};localStorage.mockdb=JSON.stringify(d)})()")
    await login(g,'u8','no@x.org');await g.wait_for_selector('#jncard');check('declined: told, can ask again',"not in a club" in await txt(g) and not (await db(g))['members'].get('u8') and not (await db(g))['clubs']['mkcc']['users'].get('u8'))
    # 9. a member from before, email not confirmed: reminder, no lock-out
    await g.evaluate("sessionStorage.setItem('mockunver','1')");await login(g,'u9','zara@x.org');await g.wait_for_selector('#evcard');check('existing member keeps the app, sees a reminder',await g.query_selector('.appnav') and not await g.query_selector('#evpage'))
    await confirm(g);await g.click('#evcard [data-a=evdone]');await g.wait_for_timeout(300);check('reminder goes once confirmed',not await g.query_selector('#evcard'))
    await g.goto(U+'#signup');await g.wait_for_timeout(400);check('signed in: sign-up goes Home',await hsh(g)=='#home' and not await g.query_selector('#signup'))
    # 10. register a club
    g=await out('#signup-club');await fill(g,'sec@btcc.org');await send(g);await g.wait_for_selector('#evpage');await confirm(g)
    await g.evaluate("document.dispatchEvent(new Event('visibilitychange'))");await g.wait_for_selector('#regcard');check('coming back from the email carries on by itself',await g.is_visible('#rname') and not await g.is_visible('#jn_q'))
    await g.fill('#rname','Milton Keynes Cricket Club');check('similar club pointed out','Milton Keynes CC is already here' in await g.inner_text('#rlike'))
    await g.fill('#rname','MKCC');check('its initials point it out too','Milton Keynes CC is already here' in await g.inner_text('#rlike'))
    await g.fill('#rname','Somewhere Else');none_=await g.inner_text('#rlike');await g.fill('#rshort','mkcc');check('and so does its short name',none_=='' and 'Milton Keynes CC is already here' in await g.inner_text('#rlike'));await g.fill('#rshort','');await g.fill('#rname','Milton Keynes Cricket Club')
    for i,v in (('rshort','btcc'),('rgname','Manor Fields'),('rgpost','mk22hb')):await g.fill('#'+i,v)
    await g.click('[data-a=clubreg]');await g.wait_for_timeout(200);check('permission needed','permission' in await g.inner_text('#rmsg'))
    await g.check('#rauth');await g.click('[data-a=clubreg]');await g.wait_for_timeout(200);check('position needed','position' in await g.inner_text('#rmsg'))
    await g.select_option('#rpos','Treasurer');await g.click('[data-a=clubreg]');await g.wait_for_timeout(300);check('duplicate refused','already registered' in await g.inner_text('#rmsg'))
    await g.fill('#rname','Bletchley Town CC');await g.click('[data-a=clubreg]');await g.wait_for_function("location.hash=='#clubsetup'&&document.querySelector('.appnav')",timeout=8000);d=await db(g)
    check('club registered, waiting for approval, on to its teams',d['clubIndex']['btcc']['status']=='pending' and d['clubs']['btcc']['profile']['priv']['offs'][0]['t']=='Treasurer')
    # 11. parent, from an old link that carries a club code
    g=await out('#home','?join=MKCCAB12CD34');await g.wait_for_timeout(300);check('old link opens the join page, club named',await hsh(g)=='#signup-join' and 'Milton Keynes CC' in await g.inner_text('#jcnote'))
    await g.click('a[href="#signin"]');await g.wait_for_selector('#lf');check('join link: can still sign in',True)
    await g.goto(U+'?join=mkcc#signup-junior');await g.wait_for_selector('#sf');await fill(g,'mum@x.org');await send(g);await g.wait_for_selector('#evpage');await confirm(g);await done(g);await g.wait_for_selector('#jncard')
    check('club from the link and Parent already picked','Milton Keynes CC' in await g.inner_text('.jns') and await g.evaluate("document.querySelector('#jncard input:checked').value")=='parent')
    if SHOTS:await g.screenshot(path=os.path.join(SHOTS,'ask.png'),full_page=True)
    await g.click('[data-a=clubask]');await g.wait_for_selector('[data-a=rolerecheck]');d=await db(g);check('old code lets nobody straight in','r' not in d['clubs']['mkcc']['users']['u9'] and 'My Juniors' in await txt(g))
    await g.evaluate("(()=>{const d=JSON.parse(localStorage.mockdb);d.clubs.mkcc.users.u9.r='player';localStorage.mockdb=JSON.stringify(d)})()");await g.reload();await g.wait_for_selector('.appnav')
    check('once approved the parent lands on My Juniors',await hsh(g)=='#myjuniors',await hsh(g))
    g=await out('#home','?join=new');await g.wait_for_timeout(300);check('link to a club waiting for approval says so',"isn't taking requests" in await g.inner_text('#jcnote'))
    # 12. links to other pages
    g=await out('#tjoin-t1.ABC');await g.wait_for_selector('#lf');await g.click('a[href="#signup"]');await g.click('.suopt');await g.wait_for_selector('#sf')
    await fill(g,'team@x.org');await send(g);await g.wait_for_selector('#evpage');await confirm(g);await done(g);await g.wait_for_timeout(400);check('tournament link kept through sign-up',await hsh(g)=='#tjoin-t1.ABC' and not await g.query_selector('#evpage'),await hsh(g))
    g=await out('#fixtures');await g.click('a[href="#signup"]');await g.click('a[href="#signin"]');await g.wait_for_selector('#lf')
    await g.evaluate("sessionStorage.setItem('mockuid','uO')");await g.fill('#le','o@x.org');await g.fill('#lp','secret');await g.click('#lf button[type=submit]');await g.wait_for_timeout(500)
    check('sign in returns to the page asked for',await hsh(g)=='#fixtures',await hsh(g))
    # club search: however people type it
    g=await out()
    hits=await g.evaluate("(qs=>qs.map(q=>[q,[{name:'Milton Keynes CC',short:'MKCC',cid:'cl-mkc553'},{name:'Bletchley Town Cricket Club',short:'BTCC'},{name:\"St Mary's & Newport CC\",short:'SMN'}].filter(x=>clubHit(x,q)).map(x=>x.short).join()]))(['Milton Keynes Cricket Club','milton keynes c.c.','Milton Keynes C','miltonkeynes','keynes','MKCC','mk','cl-mkc553','Milton Kenyes','bletchley cc','Bletchley Town Cricket','st marys and newport','St. Mary’s','Oxford Cricket Club','The Milton Keynes Cricket Club','cricket club'])")
    want=['MKCC']*9+['BTCC']*2+['SMN']*2+['','MKCC','MKCC,BTCC,SMN'];check('club search finds a club however it is typed',[h[1] for h in hits]==want,hits)
    # 13. on a developer's preview: only the test area can be joined, the Dev club is never written, no endless reload
    src=open('index.html').read();open('pv_signup.html','w').write(src.replace('<head>','<head><script>window.PREVIEW_CLUB="test-ah";window.PREVIEW_WHO="Ahsan"</script>',1))
    PV=U.replace('index.html','pv_signup.html');assert PV!=U and 'PREVIEW_CLUB="test-ah"' in open('pv_signup.html').read()
    async def pv():
      g=await out();g.loads=0
      await g.evaluate("()=>{const d=JSON.parse(localStorage.mockdb);d.clubIndex['test-ah']={name:'Test area Ahsan',short:'MKCC',by:'uM',status:'active',test:true,at:1};d.clubs['test-ah']={roles:d.clubs.mkcc.roles,club:d.clubs.mkcc.club};localStorage.mockdb=JSON.stringify(d)}")
      def n(_):g.loads+=1
      await g.goto('about:blank')
      g.on('load',n);return g
    g=await pv();await g.goto(PV+'?join=mkcc#signup-join');await g.wait_for_selector('#sf');await fill(g,'t@x.org');await send(g);await g.wait_for_selector('#evpage');await confirm(g);await done(g);await g.wait_for_selector('#jncard')
    check('preview: club from the link is picked, and it says where the request goes','Milton Keynes CC' in await g.inner_text('.jns') and 'test area' in await g.inner_text('#pvnote'))
    await g.click('[data-a=clubunpick]');await g.fill('#jn_q','Milton Keynes Cricket Club');await g.click('[data-a=clubpick][data-v=mkcc]')
    await g.click('[data-a=clubask]');await g.wait_for_selector('[data-a=rolerecheck]');d=await db(g);check('preview request stays in the test area',d['members']['u9']['c']=='test-ah' and 'u9' in d['clubs']['test-ah']['users'] and 'u9' not in d['clubs']['mkcc']['users'])
    g.loads=0;await g.reload();await g.wait_for_timeout(1200);check('preview: still waiting after a reload, no loop',g.loads==1 and await g.query_selector('[data-a=rolerecheck]'),g.loads)
    await g.evaluate("(()=>{const d=JSON.parse(localStorage.mockdb);d.members.u9={c:'mkcc'};d.clubs.mkcc.users.u9={email:'t@x.org',r:'player'};localStorage.mockdb=JSON.stringify(d)})()")
    g.loads=0;await g.reload();await g.wait_for_timeout(1200);check('preview: a Dev club member is told, no loop',g.loads==1 and await g.query_selector('#pvother'),g.loads)
    await g.evaluate("(()=>{const d=JSON.parse(localStorage.mockdb);d.members.u9={c:'btcc'};d.clubIndex.btcc={name:'Bletchley Town CC',short:'BTCC',by:'u9',status:'pending',at:1};d.clubs.btcc={roles:d.clubs.mkcc.roles,users:{u9:{email:'t@x.org',r:'admin',owner:true}},club:{main:{name:'Bletchley Town CC',short:'BTCC',teams:['1st XI'],members:[]}}};localStorage.mockdb=JSON.stringify(d)})()")
    g.loads=0;await g.reload();await g.wait_for_timeout(1200);check('preview: a club registered there opens, no loop',g.loads==1 and (await g.evaluate("clubParam()")).endswith("btcc") and await g.query_selector(".appnav"),g.loads)
    # 14. looks: every signed-out page, then the new signed-in ones, four sizes, light and dark
    bad={}
    async def looks(mode):
      g=await out(color_scheme=mode)
      for w,h in ((320,568),(390,844),(844,390),(768,1024),(1024,768),(1440,900)):
        await g.set_viewport_size({'width':w,'height':h})
        for v in ('signin','signup','signup-join','signup-club','signup-junior','signup-join-email','signup-join-password'):
          await g.goto(U+'#'+v.replace('-email','').replace('-password',''));await g.wait_for_selector('.ovb h1');await g.wait_for_timeout(360)
          if v=='signup-join':await g.evaluate("SUD.ad=false");await send(g);await g.wait_for_timeout(150)
          if v.count('-')==2:
            await g.fill('#lfn','Bartholomew');await g.check('#ladult');await g.check('#lterms');await send(g)
            if 'pass' in v:await g.fill('#le','bartholomew.featherstonehaugh@example.com');await send(g)
            await send(g);await g.wait_for_timeout(360)
          for k,t in await g.evaluate(CHECK,{'tap':24,'contrast':True,'end':True}):bad.setdefault(f'{k} {v}: {t}',[]).append(f'{w} {mode}')
          for t in await g.evaluate("(()=>{const o=[...document.querySelectorAll('.supg .evbt')].filter(x=>x.offsetWidth);const s=o.flatMap(x=>[...x.children].map(b=>[Math.round(b.getBoundingClientRect().width-x.getBoundingClientRect().width),Math.round(b.getBoundingClientRect().height)].join()));return new Set(s).size>1||s.some(x=>+x.split(',')[1]<44)?[s.join(' ')]:[]})()"):bad.setdefault(f'uneven buttons {v}: {t}',[]).append(f'{w} {mode}')
          if SHOTS:await g.screenshot(path=os.path.join(SHOTS,f'{v}_{w}_{mode}.png'),full_page=True)
      await g.goto(U+'#signup-club');await g.wait_for_selector('#sf');await fill(g,'looks@x.org');await send(g);await g.wait_for_selector('#evpage')
      async def look(n):
        for w,h in ((320,568),(390,844),(844,390),(768,1024),(1024,768)):
          await g.set_viewport_size({'width':w,'height':h});await g.wait_for_timeout(120)
          for k,t in await g.evaluate(CHECK,{'tap':24,'contrast':True,'end':True}):bad.setdefault(f'{k} {n}: {t}',[]).append(f'{w} {mode}')
          for t in await g.evaluate("(()=>{const o=[...document.querySelectorAll('.supg .evbt')].filter(x=>x.offsetWidth);const s=o.flatMap(x=>[...x.children].map(b=>[Math.round(b.getBoundingClientRect().width-x.getBoundingClientRect().width),Math.round(b.getBoundingClientRect().height)].join()));return new Set(s).size>1||s.some(x=>+x.split(',')[1]<44)?[s.join(' ')]:[]})()"):bad.setdefault(f'uneven buttons {n}: {t}',[]).append(f'{w} {mode}')
          if SHOTS:await g.screenshot(path=os.path.join(SHOTS,f'{n}_{w}_{mode}.png'),full_page=True)
      f=await out('#signup-join',color_scheme=mode);await fill(f,'fail@x.org');await f.evaluate("sessionStorage.setItem('mockmailfail','1')");await send(f);await f.wait_for_selector('.evic.bad');g2,g=g,f;await look('verify-fail');g=g2
      await look('verify');await confirm(g);await done(g);await g.wait_for_selector('#regcard');await g.fill('#rname','Milton Keynes');await g.evaluate("document.querySelectorAll('details').forEach(d=>d.open=true)");await look('register')
      await pick(g);await g.click('[data-a=clubask]');await g.wait_for_selector('[data-a=rolerecheck]');await look('waiting')
    await asyncio.gather(looks('light'),looks('dark'))
    # 15. the picture and the page are two rounded tiles that fill any screen; side by side on wide ones (1.32.1-ah37)
    g=await out()
    for w,h in ((320,568),(390,844),(844,390),(768,1024),(820,1180),(1024,768),(1366,1024),(1920,1080)):
      await g.set_viewport_size({'width':w,'height':h});await g.wait_for_timeout(600)
      r=await g.evaluate("(()=>{const a=document.querySelector('.ovh').getBoundingClientRect(),b=document.querySelector('.ovb').getBoundingClientRect(),s=document.querySelector('.stage').getBoundingClientRect(),W=document.documentElement.clientWidth;return {l:a.left,r:W-b.right,side:b.left>=a.right&&Math.abs(a.top-b.top)<2,under:b.top>=a.bottom&&a.width===b.width,cover:s.left<=a.left+1&&s.right>=a.right-1&&s.top<=a.top+1,rad:parseFloat(getComputedStyle(document.querySelector('.ovh')).borderRadius)}})()")
      if not(abs(r['l']-r['r'])<1 and r['l']<=14 and r['cover'] and r['rad']>=20 and r['side' if w>=900 or h<520 else 'under']):bad.setdefault('tiles do not fill the screen',[]).append((w,h,r))
    # 16. missing pictures, no WebGL, less motion: every page still works
    c=await b.new_context(viewport={'width':390,'height':844},reduced_motion='reduce');g=await c.new_page();g.on('pageerror',lambda e:errs.append(str(e)))
    await g.add_init_script("HTMLCanvasElement.prototype.getContext=(o=>function(t,...a){return t==='webgl'?null:o.call(this,t,...a)})(HTMLCanvasElement.prototype.getContext)")
    await g.route('**/signin-*',lambda r:r.abort());await g.goto(U+'#privacy');await g.evaluate("sessionStorage.setItem('mockout','1')");await g.goto('about:blank');await g.goto(U+'#signin');await g.wait_for_selector('#lf');await g.wait_for_timeout(300)
    check('without the pictures: badge still there, no broken images',await g.evaluate("!document.querySelector('.stage')&&getComputedStyle(document.querySelector('.bdg .face')).backgroundImage.startsWith('url')&&![...document.images].some(i=>i.src&&i.alt&&!i.naturalWidth)"))
    await g.click('a[href="#signup"]');await g.wait_for_selector('.suopt');check('and signing up goes on',await g.inner_text('.step')=='Ball 1 of 6')
    # 17. the picture stays put from page to page (the balls carry on), and is gone once the app opens
    g=await out();await g.evaluate("document.querySelector('.ovh').dataset.x=1");await g.click('a[href="#signup"]');await g.wait_for_timeout(1500)
    check('the picture stays from page to page',await g.evaluate("document.querySelector('.ovh').dataset.x")=='1' and await ball(g)==['Ball 1 of 6',1],await ball(g))
    check('the ball photo is credited',await g.is_visible('.crd') and 'Ryan Dickey' in await g.inner_text('.crd') and 'CC BY 2.0' in await g.inner_text('.crd'))
    await g.goto(U+'#help');await g.wait_for_timeout(300);await g.goto(U+'#signin');await g.wait_for_selector('#lf');check('back from Help the picture is there again',await g.query_selector('.ovh'))
    for k,v in bad.items():print(k,v)
    check('layout, tap size, contrast and even buttons',not bad)
    await b.close()
  f=[n for n,c in ok if not c];print('passed',len(ok)-len(f),'of',len(ok));print('FAILED:',', '.join(f) if f else 'none');print('page errors',errs)
asyncio.run(main())

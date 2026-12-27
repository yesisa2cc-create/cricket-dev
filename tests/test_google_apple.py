"""Sign in with Google and Apple (1.32.1-ah42), with a pretend window: a provider's button shows only when it is switched on; signing up keeps the
name and 18-or-over questions and skips the password and the confirmation email; a new login from the sign-in page is asked both first; the club's
admin still approves; members go straight in; every refusal has plain words. Google's and Apple's own windows can't be tested here."""
import asyncio,json,os,pathlib,sys
from playwright.async_api import async_playwright
U='file://'+str(pathlib.Path(__file__).parent/'_build'/'index.html');CHROME=os.environ.get('CHROME','/usr/bin/google-chrome');SHOTS=os.environ.get('SHOTS','')
DB={'clubIndex':{'mkcc':{'name':'Milton Keynes CC','short':'MKCC','by':'u1','status':'active'}},'members':{'u5':{'c':'mkcc'}},
 'clubs':{'mkcc':{'club':{'main':{'name':'Milton Keynes CC','short':'MKCC','teams':['1st XI'],'members':[]}},'roles':{'player':{'name':'Player','o':3,'p':{}}},'users':{'u5':{'email':'g@x.org','r':'player','at':1}}}}}
async def main():
  fails=[];errs=[]
  def check(n,c,x=''):
    print(('PASS ' if c else 'FAIL ')+n,'' if c else x)
    if not c:fails.append(n)
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=CHROME)
    async def out(h='#signin',on=('google','apple'),uid='u9',**oa):
      c=await b.new_context(viewport={'width':390,'height':664});g=await c.new_page();g.set_default_timeout(8000);g.on('pageerror',lambda e:errs.append(str(e)))
      if on is not None:await g.add_init_script('window.OA_TEST='+json.dumps(list(on)))
      await g.goto(U+'#privacy');await g.evaluate("([d,u,o])=>{localStorage.clear();sessionStorage.clear();localStorage.setItem('mockclubs','1');localStorage.setItem('mockdb',d);localStorage.setItem('mockrole','x');localStorage.setItem('mockoa',o);sessionStorage.setItem('mockout','1');sessionStorage.setItem('mockuid',u)}",[json.dumps(DB),uid,json.dumps(oa)])
      await g.goto('about:blank');await g.goto(U+h);await g.wait_for_selector('.ovb h1');await g.wait_for_timeout(200);return g
    btns=lambda g:g.evaluate("[...document.querySelectorAll('.oa')].filter(x=>x.offsetWidth).map(x=>x.dataset.v).join()")
    txt=lambda g:g.evaluate("document.querySelector('#app').innerText")
    db=lambda g:g.evaluate("JSON.parse(localStorage.getItem('mockdb'))")
    shot=lambda g,n:g.screenshot(path=os.path.join(SHOTS,n+'.png')) if SHOTS else asyncio.sleep(0)
    # 1. which buttons show
    g=await out(on=['google']);check('Apple stays hidden until it is switched on',await btns(g)=='google' and 'Apple' not in await txt(g));check('on its own, the button says Continue with Google','Continue with Google' in await g.inner_text('.oa'));await shot(g,'oa_google')
    g=await out(on=[]);check('nothing switched on: no buttons, no "or"',await btns(g)=='' and not await g.query_selector('.oor'))
    g=await out();r=await g.evaluate("[...document.querySelectorAll('.oa')].map(x=>{const b=x.getBoundingClientRect();return [b.width,b.height].map(Math.round).join()+'|'+x.getAttribute('aria-label')})")
    check('both on: same size, each with its full name',len(r)==2 and r[0].split('|')[0]==r[1].split('|')[0] and [x.split('|')[1] for x in r]==['Continue with Google','Continue with Apple'],r);await shot(g,'oa_both')
    # 2. the check that switches them on: this address must be allowed, and the provider set up
    for home,okd,want in ((True,['google.com','apple.com'],'google,apple'),(True,['google.com'],'google'),(False,['google.com','apple.com'],'')):
      c=await b.new_context();g=await c.new_page();g.on('pageerror',lambda e:errs.append(str(e)))
      await g.add_init_script("sessionStorage.setItem('mockout','1');window.fetch=(u,o)=>{u=String(u);if(u.includes('/projects?'))return Promise.resolve({ok:true,json:()=>Promise.resolve({authorizedDomains:%s?[location.hostname]:['x.test']})});if(u.includes('createAuthUri')){const ok=%s.includes(JSON.parse(o.body).providerId);return Promise.resolve({ok,json:()=>Promise.resolve({})})}return Promise.reject(new Error('off'))}"%('true' if home else 'false',json.dumps(okd)))
      await g.goto(U+'#signin');await g.wait_for_selector('#lf');await g.evaluate("window.FIREBASE_CONFIG=Object.assign({},window.FIREBASE_CONFIG,{apiKey:'k',authDomain:'a.test'});oaCheck()");await g.wait_for_timeout(300)
      got=await g.evaluate("localStorage.getItem('pcs_oa')");check(f'switched on by itself: {okd} {"allowed" if home else "not an allowed"} address',got==json.dumps(want.split(',') if want else []).replace(' ',''),got);await c.close()
    # 3. sign up to join a club: name and 18 or over first, then Google, no password, no email to confirm, the admin approves
    g=await out('#signup-join',email='zara@gmail.com',name='Zed From Google');check('not offered before the name and 18 or over',await btns(g)=='')
    await g.fill('#lfn','Zara');await g.fill('#lln','Patel');await g.check('#ladult');await g.check('#lterms');await g.click('#sf button[type=submit]');check('offered on the email question',await btns(g)=='google,apple');await shot(g,'oa_signup')
    await g.click('.oa[data-v=google]');await g.wait_for_selector('#jn_q');check('straight to finding the club, no name page, password or email',not await g.query_selector('#oan,#evpage'))
    await g.fill('#jn_q','milton');await g.click('[data-a=clubpick]');await g.click('[data-a=clubask]');await g.wait_for_selector('[data-a=rolerecheck]');u=(await db(g))['clubs']['mkcc']['users']['u9']
    check('the request has the typed name and waits for the admin',u['name']=='Zara Patel' and u['email']=='zara@gmail.com' and u.get('req') and not u.get('r'),u)
    # 4. new from the sign-in page: name and 18 or over first, also after a reload; Apple with a hidden email works the same
    g=await out(email='ab12@privaterelay.appleid.com',name='Sam Jones');await g.click('.oa[data-v=apple]');await g.wait_for_selector('#oan');check('new login: name is filled in, 18 or over is not',await g.input_value('#lfn')=='Sam' and await g.input_value('#lln')=='Jones' and not await g.is_checked('#ladult'));await shot(g,'oa_new')
    await g.click('#oan button[type=submit]');check('18 or over is needed','18 or over' in await g.inner_text('#ladult_e'));await g.reload();await g.wait_for_selector('#oan');check('still asked after a reload',not await g.query_selector('#jn_q'))
    await g.evaluate("location.hash='#tjoin-t1'");await g.wait_for_timeout(200);check('a tournament link does not get round it',bool(await g.query_selector('#oan')))
    await g.evaluate("location.hash='#home'");await g.fill('#lfn','Samir');await g.check('#ladult');await g.check('#lterms');await g.click('#oan button[type=submit]');await g.wait_for_selector('#jn_q');check('then on to finding the club',await g.evaluate('window.__pop===undefined'))
    # 5. an approved member goes straight in, and has no password card
    g=await out(uid='u5',email='g@x.org',isNew=False);await g.click('.oa[data-v=google]');await g.wait_for_selector('nav a');check('a member goes straight in',not await g.query_selector('#oan,#jn_q'))
    await g.evaluate("location.hash='#account'");await g.wait_for_selector('#account');t=await txt(g);check('Account Settings: signs in with Google, no password link','You sign in with Google' in t and not await g.query_selector('[data-a=acpw]'))
    # 6. refusals
    for code,want in (('auth/popup-closed-by-user',''),('auth/popup-blocked','Allow pop-ups'),('auth/operation-not-allowed',"isn't switched on"),('auth/unauthorized-domain',"isn't switched on"),('auth/account-exists-with-different-credential','already has an account'),('auth/network-request-failed','No connection'),('auth/internal-error','Could not sign in with Google')):
      g=await out(code=code);await g.click('.oa[data-v=google]');await g.wait_for_timeout(120);m=await g.inner_text('#lmsg');check(code,(want in m) if want else m=='',m)
    check('a failed try leaves nothing behind',await g.evaluate("['pcs_su','pcs_go','pcs_oan'].every(k=>sessionStorage.getItem(k)===null)&&!localStorage.getItem('pcs_18')"))
    await b.close()
  print('FAILED:',fails or 'none');print('page errors',errs);sys.exit(1 if fails or errs else 0)
asyncio.run(main())

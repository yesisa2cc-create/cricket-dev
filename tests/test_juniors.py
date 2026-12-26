"""Juniors (1.32.1-ah11): a parent or guardian adds an under-18 player, chooses consents (all off by default),
the club links the junior to a squad name, public match names are shortened without name consent, the scorer is warned
about juniors without stream consent, under-18s can't create their own account, and the guardian can delete the record."""
import asyncio,json,os,pathlib,re
from playwright.async_api import async_playwright
HERE=pathlib.Path(__file__).resolve().parent
U=(HERE/'_build'/'index.html').as_uri()
CHROME=os.environ.get('CHROME','/usr/bin/google-chrome')
os.chdir(HERE/'_build')
mem=[{'id':'m%d'%i,'name':n,'role':'Batter','team':'0'} for i,n in enumerate(['Ali Khan','Ben Ford','Cal Dunn','Sam Khan'])]
PK=['score','stream','squad','fixtures','media','settings','finesSee','finesEdit','availAll','users','clear','juniors']
base={'club':{'main':{'name':'Milton Keynes CC','short':'MKCC','teams':['1st XI','2nd XI'],'members':mem}},
 'roles':{'admin':{'name':'Admin','o':1,'p':{k:True for k in PK}},'captain':{'name':'Captain','o':2,'p':dict({k:True for k in PK},users=False,clear=False,juniors=False)},'player':{'name':'Player','o':3,'p':dict({k:False for k in PK},score=True,stream=True,finesSee=True)}},
 'users':{'ua':{'email':'adm@test.com','r':'admin'},'u1':{'email':'pat@test.com','r':'player','name':'Pat Khan','at':1734500000000},'u4':{'email':'cap@test.com','r':'captain'}},
 'profiles':{'u1':{'first':'Pat','last':'Khan','pid':'pc-pat123'}},'pids':{'pc-pat123':{'u':'u1','at':1}}}
def ymd(years_ago):
  import datetime;d=datetime.date.today();return '%04d-%02d-%02d'%(d.year-years_ago,d.month,min(d.day,28))
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=CHROME)
    pg=await b.new_page(viewport={'width':400,'height':900});errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    dbv=lambda: pg.evaluate("JSON.parse(localStorage.getItem('mockdb'))")
    async def boot(d,uid='u1',email='pat@test.com',h='#myjuniors'):
      await pg.goto(U+'#home');await pg.evaluate("localStorage.clear();sessionStorage.clear()")
      await pg.evaluate("localStorage.setItem('mockdb',%s);localStorage.setItem('mockrole','x');sessionStorage.setItem('mockuid',%s);sessionStorage.setItem('mockemail',%s)"%(json.dumps(json.dumps(d)),json.dumps(uid),json.dumps(email)))
      await pg.goto(U+h);await pg.reload();await pg.wait_for_timeout(900)
    body=lambda: pg.evaluate("document.body.innerText")
    # 1. parent opens My Juniors from Home
    await boot(base,h='#home')
    print('home has Juniors tile',await pg.evaluate("!!document.querySelector('a.hubt[href=\"#myjuniors\"]')"))
    await pg.goto(U+'#myjuniors');await pg.wait_for_timeout(400)
    print('intro',('don\'t have their own login' in await body()))
    await pg.click('[data-a=jredit][data-v=new]');await pg.wait_for_timeout(200)
    print('consents off by default',await pg.evaluate("['name','stream','photo'].map(k=>document.querySelector('#jr_c_'+k).checked)"),'| guardian name filled',await pg.input_value('#jr_gname'))
    await pg.click('[data-a=jrsave]');await pg.wait_for_timeout(200);print('needs name:',await pg.inner_text('#jr_msg'))
    await pg.fill('#jr_first','Sam');await pg.fill('#jr_last','Khan');await pg.fill('#jr_dob',ymd(20))
    await pg.select_option('#jr_rel','parent');await pg.fill('#jr_phone','07700 900123');await pg.check('#jr_ok')
    await pg.click('[data-a=jrsave]');await pg.wait_for_timeout(200);print('adult refused:',await pg.inner_text('#jr_msg'))
    await pg.fill('#jr_dob',ymd(12));await pg.uncheck('#jr_ok');await pg.click('[data-a=jrsave]');await pg.wait_for_timeout(200);print('needs declaration:',await pg.inner_text('#jr_msg'))
    await pg.check('#jr_ok');await pg.click('[data-a=jrsave]');await pg.wait_for_timeout(800)
    d=await dbv();J=d.get('juniors',{}).get('u1',{});jid=list(J)[0] if J else '';j=J.get(jid,{})
    print('saved junior',{k:j.get(k) for k in ['first','last','rel','gname','phone','c']},'| keys',sorted(j))
    print('profile id',j.get('pid'),bool(re.fullmatch(r'pc-sam\d{3}',j.get('pid',''))),'| reserved to parent',d.get('pids',{}).get(j.get('pid'),{}).get('u'))
    print('flags',d.get('jflags',{}).get(jid))
    t=await body();print('card shows age 12, turns 18, not linked, No x3',all(x in t for x in ['Age 12','Turns 18 on','Not linked']),t.count('No')>=3)
    await pg.screenshot(path='juniors_parent.png',full_page=True)
    # edit: give stream consent
    await pg.click('[data-a=jredit][data-v="%s"]'%jid);await pg.wait_for_timeout(200);await pg.check('#jr_c_stream');await pg.click('[data-a=jrsave]');await pg.wait_for_timeout(600)
    d=await dbv();print('stream consent saved',d['juniors']['u1'][jid]['c'],d['jflags'][jid].get('stream'),'| consent date set',bool(d['juniors']['u1'][jid].get('cat')))
    # 2. captain can't see the club list
    await boot(d,uid='u4',email='cap@test.com',h='#juniors')
    print('captain blocked',('Not part of your role' in await body()))
    # 3. admin sees the junior, guardian contact and consents; links squad name
    await boot(d,uid='ua',email='adm@test.com',h='#juniors');await pg.wait_for_timeout(500)
    t=await body();print('admin list',all(x in t for x in ['Sam Khan','Pat Khan','07700 900123','pat@test.com','Juniors and Safeguarding']))
    print('admin menu has Juniors',await pg.evaluate("[...document.querySelectorAll('.subnav a')].some(a=>a.getAttribute('href')==='#juniors')"))
    await pg.select_option('[data-jrmid="%s"]'%jid,'m3');await pg.wait_for_timeout(500)
    d=await dbv();print('linked',d['jflags'][jid])
    await pg.screenshot(path='juniors_admin.png',full_page=True)
    # public match name: first name + last initial without name consent; pids keep the stats link
    print('masked',await pg.evaluate("JSON.stringify(jrMaskTeams([{players:['Ali Khan','Sam Khan'],pids:['m0','m3']},{players:['Opp One']}]))"))
    w=await pg.evaluate("jrStreamWarn({teams:[{players:['Ali Khan','Sam K'],pids:['m0','m3']}]})");print('no stream warning (consent given)',w=='')
    # parent takes stream consent away -> warning
    d['jflags'][jid]['stream']=False;await boot(d,uid='ua',email='adm@test.com',h='#juniors');await pg.wait_for_timeout(400)
    w=await pg.evaluate("jrStreamWarn({teams:[{players:['Ali Khan','Sam K'],pids:['m0','m3']}]})");print('stream warning',bool(re.search('No consent to be filmed: Sam K',w)))
    import base64;PNG=base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAIAAAACCAIAAAD91JpzAAAAFklEQVR4nGP8z8DAwMDAxMDAwMDAAAANHQEDasKb6QAAAABJRU5ErkJggg==')
    await pg.evaluate("document.body.insertAdjacentHTML('beforeend','<input type=file id=tcp data-cphoto=m3>')")
    await pg.set_input_files('#tcp',files=[{'name':'s.png','mimeType':'image/png','buffer':PNG}]);await pg.wait_for_timeout(800)
    d=await dbv();print('card photo blocked (no photo consent)',not (d.get('cards',{}).get('m3',{}) or {}).get('photo'),('hasn\'t agreed to a photo' in await body()))
    # under-18 flag on Users page from an adult login's own date of birth
    d['users']['u7']={'email':'kid@test.com','r':'player'};d['profiles']['u7']={'first':'Kid','dob':ymd(15)}
    await boot(d,uid='ua',email='adm@test.com',h='#users');await pg.wait_for_timeout(400)
    print('users page flags under 18',('Under 18 by their date of birth' in await body()))
    # 4. sign-up asks 18 or over
    await pg.evaluate("sessionStorage.setItem('mockout','1')");await pg.goto('about:blank');await pg.goto(U+'#signup-join');await pg.wait_for_selector('#sf');await pg.fill('#le','kid2@test.com');await pg.fill('#lp','secret99')
    await pg.fill('#lfn','Kid');await pg.click('#sf button[type=submit]');await pg.wait_for_timeout(300)
    print('sign-up needs 18+:',await pg.inner_text('#ladult_e'));await pg.evaluate("sessionStorage.removeItem('mockout')")
    # 5. a login can't save an under-18 date of birth on their own profile
    await boot(d,h='#profile');await pg.click('[data-a=pftab][data-v=ed]');await pg.wait_for_timeout(200)
    await pg.fill('#pf_dob',ymd(16));await pg.click('[data-a=profsave]');await pg.wait_for_timeout(300);print('profile under 18:',await pg.inner_text('#pf_msg'))
    # 6. parent deletes the junior (two taps)
    await pg.goto(U+'#myjuniors');await pg.wait_for_timeout(400)
    await pg.click('[data-a=jredit][data-v="%s"]'%jid);await pg.wait_for_timeout(200);await pg.click('[data-a=jrdel]');await pg.wait_for_timeout(200)
    print('asks again',await pg.inner_text('[data-a=jrdel]'));await pg.click('[data-a=jrdel]');await pg.wait_for_timeout(600)
    d=await dbv();print('deleted',not d.get('juniors',{}).get('u1',{}).get(jid),not d.get('jflags',{}).get(jid),not d.get('pids',{}).get(j.get('pid')))
    # 7. privacy notice: linked from sign-in, sign-up, Home and My Juniors; covers juniors, rights and the ICO
    await pg.goto(U+'#privacy');await pg.wait_for_timeout(400);t=await body()
    print('privacy page',all(x in t for x in ['Privacy Notice','Players under 18','off until the parent or guardian','Your rights','ico.org.uk','For young players','Google Firebase']))
    await pg.screenshot(path='privacy.png',full_page=True)
    d=await dbv();d.setdefault('profile',{})['pub']={'email':'hello@mkcc.test'};await boot(d,h='#privacy');await pg.wait_for_timeout(400)
    print('privacy shows club email',await pg.evaluate("!!document.querySelector('#privacy a[href=\"mailto:hello@mkcc.test\"]')"))
    await pg.goto(U+'#home');await pg.wait_for_timeout(300);print('home links privacy',await pg.evaluate("!!document.querySelector('a[href=\"#privacy\"]')"))
    await pg.goto(U+'#myjuniors');await pg.wait_for_timeout(300);print('my juniors links privacy',await pg.evaluate("!!document.querySelector('a[href=\"#privacy\"]')"))
    await pg.evaluate("rLogin()");print('sign-in links privacy',await pg.evaluate("document.querySelectorAll('a[href=\"#privacy\"]').length"))
    print('errors',errs)
    await b.close()
asyncio.run(main())

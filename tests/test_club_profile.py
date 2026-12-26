"""Club profile and registration (1.32.1-ah10): 2-step club registration (basics, then teams), club ID cl-<3 letters><3 digits>,
profile completeness checklist, public vs admin-only contacts, players see the club on their profile, join link with the club picked."""
import asyncio,json,os,pathlib,re,base64
from playwright.async_api import async_playwright
HERE=pathlib.Path(__file__).resolve().parent
U=(HERE/'_build'/'index.html').as_uri()
CHROME=os.environ.get('CHROME','/usr/bin/google-chrome')
os.chdir(HERE/'_build')
PK=['score','stream','squad','fixtures','media','settings','finesSee','finesEdit','availAll','users','clear']
ROLES={'admin':{'name':'Admin','o':1,'p':{k:True for k in PK}},'captain':{'name':'Captain','o':2,'p':dict({k:True for k in PK},users=False,clear=False)},
       'player':{'name':'Player','o':3,'p':dict({k:False for k in PK},score=True,stream=True,finesSee=True)}}
# 2x2 PNG with a transparent pixel, for the crest
PNG=base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAIAAAACCAYAAABytg0kAAAAFklEQVR4nGP8z8DwnwEIGBkZGRgZGRkAJBQEA0t3YasAAAAASUVORK5CYII=')
ok=[]
def check(name,cond,extra=''):ok.append((name,bool(cond)));print(('PASS ' if cond else 'FAIL ')+name+(' | '+str(extra) if extra else ''))
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=CHROME)
    pg=await b.new_page(viewport={'width':400,'height':900});errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    dbv=lambda: pg.evaluate("JSON.parse(localStorage.getItem('mockdb'))")
    txt=lambda: pg.evaluate("document.body.innerText")
    async def boot(d,uid,email,h='#home',clubs=True):
      await pg.goto(U+'#home');await pg.evaluate("localStorage.clear();sessionStorage.clear()")
      await pg.evaluate("localStorage.setItem('mockdb',%s);localStorage.setItem('mockrole','x');%ssessionStorage.setItem('mockuid',%s);sessionStorage.setItem('mockemail',%s)"%(
        json.dumps(json.dumps(d)),"localStorage.setItem('mockclubs','1');" if clubs else '',json.dumps(uid),json.dumps(email)))
      await pg.goto(U+h);await pg.reload();await pg.wait_for_timeout(1000)

    # 1. Step 1: a new account registers a club with the basics
    await boot({'settings':{'master':True}},'uN','sec@btcc.org')
    await pg.evaluate("document.querySelector('#regcard').closest('details').open=true")
    check('choose-club screen shows step 1','Step 1 of 2' in await txt())
    await pg.set_input_files('[data-regcrest]',files=[{'name':'crest.png','mimeType':'image/png','buffer':PNG}]);await pg.wait_for_timeout(500)
    check('crest preview shown',await pg.evaluate("!!document.querySelector('img[src^=\"data:image/png\"]')"))
    await pg.fill('#rname','Bletchley Town Cricket Club');await pg.fill('#rshort','bt');await pg.select_option('#rpos','Club Secretary');await pg.check('#rauth');await pg.fill('#rgname','Manor Fields');await pg.fill('#rgpost','mk22hb')
    await pg.click('[data-a=clubreg]');await pg.wait_for_timeout(400)
    check('short name must be 3 or 4 characters','3 or 4' in await pg.inner_text('#rmsg'))
    await pg.fill('#rshort','btcc');await pg.fill('#rgpost','zz');await pg.click('[data-a=clubreg]');await pg.wait_for_timeout(400)
    check('ground postcode checked','postcode' in await pg.inner_text('#rmsg'))
    await pg.fill('#rgpost','mk22hb');await pg.fill('#rphone','07700 900123');await pg.click('[data-a=clubreg]')
    try:await pg.wait_for_function("location.hash==='#clubsetup'&&document.body.innerText.includes('Step 2 of 2')",timeout=8000)
    except Exception:print('timeout waiting for step 2')
    d=await dbv();ci=d.get('clubIndex',{}).get('btcc',{});cid=ci.get('cid','')
    check('club gets a club ID like a profile ID',re.fullmatch(r'cl-btc\d{3}',cid),cid)
    check('club ID reserved for the club',d.get('cids',{}).get(cid,{}).get('c')=='btcc')
    pub=d['clubs']['btcc'].get('profile',{}).get('pub',{});priv=d['clubs']['btcc'].get('profile',{}).get('priv',{})
    check('home ground and crest saved',pub.get('grounds',[{}])[0]=={'n':'Manor Fields','post':'MK2 2HB'} and pub.get('crest','').startswith('data:image/'),pub.get('grounds'))
    check('admin email and phone are admin-only (not in the public page)',priv.get('sec',{}).get('e')=='sec@btcc.org' and priv['sec'].get('p')=='07700 900123' and 'sec@btcc.org' not in json.dumps(pub))
    check('lands on step 2 (teams)','Step 2 of 2' in await txt(),await pg.evaluate('location.hash'))
    # 2. Step 2: teams
    await pg.click('[data-a=cpchip][data-v="1st XI"]');await pg.click('[data-a=cpchip][data-v="2nd XI"]');await pg.click('[data-a=cpchip][data-v="U13"]')
    await pg.fill('#cpt_s0','BT1');await pg.click('[data-a=cpadd][data-v=teams]');await pg.fill('#cpt_n3','Ladies Softball');await pg.select_option('[data-cp="pub.teams.3.cat"]','wom')
    await pg.click('[data-a=cpsave]');await pg.wait_for_timeout(900)
    d=await dbv();T=d['clubs']['btcc']['profile']['pub'].get('teams',[])
    check('teams saved with category, short name and home ground',[(t['n'],t.get('cat'),t.get('s'),t.get('g')) for t in T]==[('1st XI','sen','BT1',0),('2nd XI','sen',None,0),('U13','jun',None,0),('Ladies Softball','wom',None,None)],T)
    check('new teams added to the squad teams',set(['1st XI','2nd XI','U13','Ladies Softball'])<=set(d['clubs']['btcc']['club']['main']['teams']))
    check('after step 2: club profile page',await pg.evaluate('location.hash')=='#clubprofile')
    t=await txt();m=re.search(r'Profile (\d+)% complete',t)
    check('completeness bar shown',m and 0<int(m.group(1))<100,m and m.group(0))
    check('checklist lists what is missing',all(x in t for x in ['Club colours','Key officials','County board','Website or social links','Sponsors']))
    check('club ID on the club page',cid in await pg.inner_text('#cp_cid'))
    # 3. Contacts: public vs admin-only toggle
    await pg.click('[data-a=cptab][data-v=ct]');await pg.wait_for_timeout(200)
    await pg.fill('[data-cp="priv.sec.n"]','Sam Secretary')
    await pg.click('[data-a=cpadd][data-v=offs]');await pg.select_option('[data-cp="priv.offs.0.t"]','Safeguarding / Welfare Officer')
    await pg.fill('[data-cp="priv.offs.0.n"]','Wendy Welfare');await pg.fill('[data-cp="priv.offs.0.e"]','welfare@btcc.org');await pg.check('[data-cp="priv.offs.0.pub"]')
    await pg.click('[data-a=cpadd][data-v=offs]');await pg.fill('[data-cp="priv.offs.1.n"]','Tom Treasurer');await pg.fill('[data-cp="priv.offs.1.p"]','07700 900456')
    await pg.fill('#cp_email','join@btcc.org')
    # switching tab keeps what was typed
    await pg.click('[data-a=cptab][data-v=af]');await pg.fill('#cp_county','Buckinghamshire Cricket Board');await pg.fill('#cp_lg','Cherwell Cricket League, MK Sunday League')
    await pg.fill('#cpl_ig','@btcc');await pg.fill('#cpl_web','btcc.org.uk')
    await pg.click('[data-a=cptab][data-v=id]');await pg.fill('#cp_bio','Friendly club in Bletchley.');await pg.fill('#cp_c1','#7a1f2b')
    await pg.click('[data-a=cptab][data-v=gr]');await pg.check('[data-cpfac="0"][value=park]');await pg.check('[data-cpfac="0"][value=tea]');await pg.fill('#cpg_w0','///index.home.raft')
    await pg.click('[data-a=cpadd][data-v=grounds]');await pg.fill('#cpg_n1','Second Ground');await pg.fill('#cpg_m1','javascript:alert(1)')
    await pg.click('[data-a=cpsave]');await pg.wait_for_timeout(400)
    check('unsafe map link refused','map link' in await pg.inner_text('#cp_msg'))
    await pg.fill('#cpg_m1','');await pg.click('[data-a=cpsave]');await pg.wait_for_timeout(900)
    d=await dbv();pub=d['clubs']['btcc']['profile']['pub'];priv=d['clubs']['btcc']['profile']['priv']
    check('officials kept in the admin-only part',[o.get('n') for o in priv.get('offs',[])]==['Wendy Welfare','Tom Treasurer'] and priv['sec'].get('n')=='Sam Secretary')
    check('only contacts ticked public are on the public page',pub.get('contacts')==[{'t':'Safeguarding / Welfare Officer','n':'Wendy Welfare','e':'welfare@btcc.org'}],pub.get('contacts'))
    check('public contact email, county, leagues',pub.get('email')=='join@btcc.org' and pub.get('county')=='Buckinghamshire Cricket Board' and pub.get('leagues')==['Cherwell Cricket League','MK Sunday League'])
    check('links tidied to https',pub.get('links')=={'ig':'https://www.instagram.com/btcc','web':'https://btcc.org.uk/'},pub.get('links'))
    check('identity and grounds kept across tabs',pub.get('bio')=='Friendly club in Bletchley.' and pub.get('c1')=='#7a1f2b' and pub['grounds'][0].get('fac')==['park','tea'] and pub['grounds'][0].get('w3w')=='index.home.raft' and pub['grounds'][1]['n']=='Second Ground')
    check('club colour sets the top bar',await pg.evaluate("getComputedStyle(document.documentElement).getPropertyValue('--top').trim()")=='#7a1f2b')
    await pg.screenshot(path='club_profile_overview.png',full_page=True)
    # 4. A player of that club: sees the public page, not the admin-only details; profile shows the club
    d['clubs']['btcc']['users']['uP']={'email':'p@btcc.org','r':'player','at':1}
    d['members']['uP']={'c':'btcc'};d['clubIndex']['btcc']['status']='active'
    await boot(d,'uP','p@btcc.org','#clubprofile')
    t=await txt()
    check('player sees public club page',all(x in t for x in ['Manor Fields','Wendy Welfare','join@btcc.org','Ladies Softball','Instagram']))
    check('player does not see admin-only contacts or edit tabs',not any(x in t for x in ['Tom Treasurer','Sam Secretary','07700 900123','Profile ']) and not await pg.query_selector('[data-a=cptab]'))
    check('no Admin section for players',not await pg.evaluate("[...document.querySelectorAll('nav a')].some(a=>a.textContent==='Admin')"))
    await pg.goto(U+'#profile');await pg.wait_for_timeout(900)
    t=await txt();check('player profile shows club name and club ID','Bletchley Town Cricket Club' in t and cid in t)
    check('home has Our club tile',(await pg.goto(U+'#home')) is None and await pg.wait_for_timeout(300) is None and await pg.query_selector('a.hubt[href="#clubprofile"]') is not None)
    await pg.screenshot(path='club_profile_player_home.png')
    # 5. MKCC (registered before this version) gets a club ID when an admin opens it; sign-up link
    mk={'settings':{'master':True},'clubIndex':{'mkcc':{'name':'Milton Keynes CC','short':'MKCC','by':'uO','status':'active','at':1}},'members':{'ua':{'c':'mkcc'}},
        'clubs':{'mkcc':{'roles':ROLES,'users':{'ua':{'email':'adm@test.com','r':'admin'}},'settings':{'join':{'code':'MKCCAB12CD34'}},'club':{'main':{'name':'Milton Keynes CC','short':'MKCC','teams':['1st XI'],'members':[]}}}}}
    await boot(mk,'ua','adm@test.com','#clubprofile')
    await pg.wait_for_timeout(600);d=await dbv();mc=d['clubIndex']['mkcc'].get('cid','')
    check('existing club gets its ID when an admin opens it',re.fullmatch(r'cl-mkc\d{3}',mc) and d['cids'][mc]['c']=='mkcc',mc)
    t=await txt();check('admin sees the join link to share, no code','MKCCAB12CD34' not in t and await pg.query_selector('[data-a=joinshare]') is not None)
    await pg.evaluate("navigator.clipboard.writeText=t=>{window.__clip=t;return Promise.resolve()}");await pg.click('[data-a=joinshare]');await pg.wait_for_timeout(300)
    lk=await pg.evaluate("window.__clip||''");check('join link carries the club','?join=mkcc' in lk,lk)
    # opening the link signed out opens the sign-up page with the club picked
    await pg.goto(U+'?join=mkcc#home');await pg.wait_for_timeout(700);await pg.evaluate("sessionStorage.setItem('mockout','1');window.__authcb&&window.__authcb(null)");await pg.wait_for_timeout(400)
    check('join link names the club','Milton Keynes CC' in await pg.inner_text('#jcnote') and await pg.evaluate("location.hash")=='#signup-join')
    # 6. Captain (settings, no users): can edit the public page but not the contacts
    mk['clubs']['mkcc']['users']['uc']={'email':'cap@test.com','r':'captain'};mk['members']['uc']={'c':'mkcc'}
    mk['clubs']['mkcc']['profile']={'pub':{'grounds':[{'n':'Campbell Park','post':'MK9 4AD'}],'contacts':[{'t':'Chair','n':'Pub Chair'}]},'priv':{'sec':{'n':'Hidden Sec','e':'h@x.org'}}}
    await boot(mk,'uc','cap@test.com','#clubprofile')
    tabs=await pg.evaluate("[...document.querySelectorAll('[data-a=cptab]')].map(b=>b.dataset.v)")
    check('captain gets edit tabs but no Contacts tab','id' in tabs and 'ct' not in tabs,tabs)
    await pg.click('[data-a=cptab][data-v=id]');await pg.fill('#cp_bio','Big club in MK.');await pg.click('[data-a=cpsave]');await pg.wait_for_timeout(700)
    d=await dbv();pb=d['clubs']['mkcc']['profile']['pub']
    check('captain save keeps public contacts and admin-only part',pb.get('bio')=='Big club in MK.' and pb.get('contacts')==[{'t':'Chair','n':'Pub Chair'}] and d['clubs']['mkcc']['profile']['priv']['sec']['n']=='Hidden Sec')
    check('captain cannot change the club name',await pg.evaluate("document.querySelector('#cp_name').disabled"))
    await b.close()
  bad=[n for n,c in ok if not c]
  print('passed',len(ok)-len(bad),'of',len(ok));print('FAILED:',', '.join(bad) if bad else 'none')
  print(errs)
asyncio.run(main())

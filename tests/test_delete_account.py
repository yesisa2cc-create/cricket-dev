"""Delete my account (1.32.1-ah41): the page signed in and out, wrong password, what goes and what stays, keeping the name, juniors, handing a
club over, people with no club or no access, a lost signal, Google and Apple sign-in, the Masters' login. Then every write
the app made is replayed against database.rules.json by tests/delete_rules.js."""
import asyncio,json,os,subprocess
from applib import CHROME,HERE,U
from playwright.async_api import async_playwright
os.chdir(HERE/'_build')
SHOTS=os.environ.get('SHOTS','')
R=lambda n,o,*p:{'name':n,'o':o,'p':{k:True for k in p}}
ME='pat@x.org'
def base():
  m=lambda **k:dict({'title':'MKCC v Olney','created':1,'overs':20,'toss':{'w':0,'el':'bat'},'ev':[]},**k)
  T=lambda pl,pids,opp=('Pat Hill','Z Opp'):[dict({'name':'Milton Keynes CC 1st XI','short':'MKCC','club':True,'players':pl},**({'pids':pids} if pids else {})),{'name':'Olney','short':'OLN','players':list(opp)}]
  return {'clubIndex':{'mkcc':{'name':'Milton Keynes CC','short':'MKCC','by':'uO','email':'o@x.org','status':'active','at':1},'oth':{'name':'Other CC','short':'OTH','by':'uZ','email':'z@x.org','status':'active','at':1}},
   'members':{'uP':{'c':'mkcc','at':1},'uO':{'c':'mkcc','at':1},'uR':{'c':'mkcc','at':1}},'prefs':{'uP':{'favs':'[]','tabs':'[]','at':1}},
   'pids':{'pc-pat123':{'u':'uP','c':'mkcc','at':1},'pc-sam123':{'u':'uP','c':'mkcc','j':True,'at':1},'pc-own123':{'u':'uO','c':'mkcc','at':1}},
   'clubs':{'oth':{'tournaments':{'tt01':{'name':'Other Cup','at':1,'admins':{'uP':{'name':'Pat','at':1},'uQ':{'name':'Q','at':1}}}},'treq':{'tt01':{'uP':{'olney':{'team':'Olney','email':ME,'status':'pending','at':1}}}}},
    'mkcc':{'roles':{'admin':R('Admin',1,'users','score','squad'),'player':R('Player',3,'score','stream')},
     'users':{'uO':{'email':'o@x.org','name':'Olive Own','r':'admin','owner':True,'at':1},'uA':{'email':'a@x.org','name':'Ann Admin','r':'admin','at':1},'uP':{'email':ME,'name':'Pat Hill','r':'player','mid':'m2','at':1},'uR':{'email':'r@x.org','r':'removed','ok':False,'at':1},'uB':{'email':'b@x.org','r':'player','at':1}},
     'exlinks':{'uR':{'m':'m4','at':1},'uG':{'m':'m6','at':1}},
     'club':{'main':{'name':'Milton Keynes CC','short':'MKCC','teams':['1st XI'],'members':[{'id':'m1','name':'Olive Own'},{'id':'m2','name':'Pat Hill'},{'id':'m3','name':'Sam Hill'},{'id':'m4','name':'Rob Gone'},{'id':'m5','name':'Tia Two'},{'id':'m6','name':'Gus Gone'},{'id':'m7','name':'Kid Gone'}]}},
     'profiles':{'uP':{'first':'Pat','last':'Hill','dob':'1990-01-01','pid':'pc-pat123','at':1},'uG':{'first':'Gus','last':'Gone','dob':'1980-02-02','post':'MK1 1AA','at':1}},
     'juniors':{'uP':{'j1':{'first':'Sam','last':'Hill','dob':'2014-01-01','rel':'parent','c':{'name':False,'stream':False,'photo':False},'pid':'pc-sam123','at':1},'j2':{'first':'Tia','last':'Two','dob':'2014-01-01','rel':'parent','c':{'name':True,'stream':False,'photo':False},'at':1}},'uB':{'j3':{'first':'Tia','last':'Two','dob':'2014-01-01','rel':'parent','c':{'name':True,'stream':False,'photo':False},'at':1}},'uG':{'j6':{'first':'Kid','last':'Gone','dob':'2014-01-01','rel':'parent','c':{'name':True,'stream':False,'photo':False},'at':1},'j7':{'first':'Tia','last':'Two','dob':'2014-01-01','rel':'parent','c':{'name':True,'stream':False,'photo':False},'at':1}}},
     'jflags':{'j6':{'g':'uG','mid':'m7','name':True,'stream':False,'photo':False},'j7':{'g':'uG','mid':'m5','name':True,'stream':False,'photo':False},'j1':{'g':'uP','mid':'m3','name':False,'stream':False,'photo':False},'j2':{'g':'uP','mid':'m5','name':True,'stream':False,'photo':False},'j3':{'g':'uB','mid':'m5','name':True,'stream':False,'photo':False}},
     'scorers':{'a1':{'pc-pat123':1,'pc-own123':2}},
     'matches':{'a1':m(id='a1',teams=T(['Olive Own','Pat Hill','Sam H'],['m1','m2','m3']),rep={'potm':'Pat Hill','notes':'Pat Hill was superb'},by=ME),
       'a2':m(id='a2',teams=T(['Pat Hill','Former player 4'],None)),'a3':m(id='a3',teams=T(['Olive Own','Rob Gone','Gus Gone','Kid Gone'],['m1','m4','m6','m7']),by='r@x.org')},
     'locks':{'a2':{'uid':'uP','name':'Pat Hill','email':ME,'at':1}},
     'nets':{'n1':{'id':'n1','created':1,'ev':[{'k':'bat','name':'Pat Hill','t':1},{'k':'ball','r':4,'t':2},{'k':'bat','name':'Olive Own','t':3}]}},
     'cards':{'m1':{'photo':'data:image/png;base64,AA'},'m2':{'photo':'data:image/png;base64,AA','m':{'name':'Pat Hill'}},'m3':{'m':{'name':'Sam Hill'}}},
     'fixtures':{'f1':{'date':'2030-01-01','team':'1st XI','opp':'Olney'}},'avail':{'f1':{'m1':{'v':'yes','at':1,'by':ME},'m2':{'v':'no','at':1,'by':ME},'m3':{'v':'yes','at':1,'by':ME},'m4':{'v':'yes','at':1,'by':'r@x.org'},'m5':{'v':'no','at':1,'by':'r@x.org'}}},
     'events':{'e1':{'k':'nets','title':'Nets','date':'2030-01-02','who':'all','at':1,'by':'pc-own123'}},'cals':{'uP':{'k':'a'*32,'at':1}},**{x:{'f1':{'p':{'m1':{'o':1},'m2':{'o':2},'m3':{'o':3}},'at':1,'by':'pc-own123'}} for x in ('xi','xid')},
     'attend':{'e1':{k:{'v':'y','at':1,'by':'pc-own123'} for k in ('m1','m2','m3','m4')}},'away':{k:{'w1':{'f':'2030-01-01','t':'2030-01-05','at':1,'by':'pc-own123'}} for k in ('m1','m2','m4')},
     'fines':{'x1':{'mid':'m2','name':'Pat Hill','amt':5,'why':'Late','by':'o@x.org','at':1},'x2':{'mid':'m1','name':'Olive Own','amt':2,'by':'o@x.org','at':1},'x3':{'mid':'m4','name':'Rob Gone','amt':3,'by':'o@x.org','at':1},'x4':{'mid':'m1','name':'Olive Own','amt':1,'by':'r@x.org','at':1}},
     'memb':{'2026':{'m1':{'paid':10,'at':1,'by':'uO'},'m2':{'paid':20,'at':1,'by':'uO'}}},
     'ytnets':{'y1':{'date':'2030-01-01','time':'18:00','ch':2,'priv':'public','at':1,'by':ME}},'settings':{'ytsb':{'p1':'public','at':1,'by':ME}},
     'tournaments':{'tm01':{'name':'Our Cup','by':ME,'uid':'uP','at':1,'adj':{'q1':{'pts':1,'by':ME}}}},
     'profile':{'pub':{'bio':'Hi','contacts':[{'t':'Chair','n':'Olive','e':'o@x.org'},{'t':'Coach','n':'Pat','e':ME}]},'priv':{'sec':{'n':'Olive','e':'o@x.org'},'offs':[{'t':'Coach','n':'Pat','e':ME}]}}}}}
async def main():
  ok=[];errs=[];runs=[]
  def check(n,c,x=''):ok.append((n,bool(c)));print(('PASS ' if c else 'FAIL ')+n,'' if c else str(x)[:600])
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=CHROME)
    async def page(uid='uP',em=ME,h='#delete',d=None,out=False,role='x',w=390,**ss):
      c=await b.new_context(viewport={'width':w,'height':844});g=await c.new_page();g.set_default_timeout(8000);g.on('pageerror',lambda e:errs.append(str(e)))
      await g.goto(U+'#privacy')
      await g.evaluate("([d,s,r,n])=>{localStorage.clear();sessionStorage.clear();localStorage.setItem('mockclubs','1');localStorage.setItem('mockdb',d);localStorage.setItem('mockrole',r);localStorage.setItem('mocklog','[]');if(n==='NONE'&&r==='x')localStorage.setItem('mockowner','1');localStorage.setItem('mockdenyread',n);for(const k in s)sessionStorage.setItem(k,s[k])}",[json.dumps(d or base()),dict({'mockuid':uid,'mockemail':em},**({'mockout':'1'} if out else {}),**ss),role,('profile/priv$|/users$|/juniors$|mkcc/fines$'+('|/exlinks$|/starters$|/avail$|/locks$|/ytnets$|/ytsb$|/jflags$|/club/main/members$' if uid in ('uR','uG') else '')) if role=='x' and uid!='uO' else 'NONE'])
      await g.goto('about:blank');await g.goto(U+h);await g.wait_for_timeout(700);g.who=(uid,em,d or base());return g
    def prune(v):# like Firebase: nothing is stored for null or an empty list
      if isinstance(v,dict):v={k:prune(x) for k,x in v.items()};return {k:x for k,x in v.items() if x not in (None,{},[])}
      if isinstance(v,list):v=[prune(x) for x in v];return v if any(x not in (None,{},[]) for x in v) else None
      return v
    async def db(g):return prune(await g.evaluate("JSON.parse(localStorage.getItem('mockdb'))"))
    txt=lambda g:g.evaluate("document.querySelector('#app').innerText")
    async def shot(g,n):
      if SHOTS:await g.screenshot(path=f'{SHOTS}/{n}.png',full_page=True)
    async def go(g,pw='right',done=True):
      await g.wait_for_selector('#delgo')
      if await g.query_selector('#lp'):await g.fill('#lp',pw)
      await g.click('#delgo')
      if done:await g.wait_for_selector('#deldone');runs.append({'uid':g.who[0],'email':g.who[1],'db':g.who[2],'writes':json.loads(await g.evaluate("localStorage.getItem('mocklog')"))})
    # 1. found in Account Settings
    g=await page(h='#account');check('Account Settings has the button',await g.is_visible('#delcard a[href="#delete"]'));await shot(g,'account')
    await g.click('#delcard a');await g.wait_for_selector('#delgo');t=await txt(g)
    check('says what goes and what stays',all(x in t for x in ('What we delete','What the club keeps','2 juniors','Former player','Leave my name')),t);await shot(g,'delete')
    check('fits a phone, no sideways scroll',await g.evaluate('document.documentElement.scrollWidth<=innerWidth'))
    await g.click('#delgo');check('asks for the password first','Type your password' in await g.inner_text('#delmsg'))
    await go(g,'wrong',False);await g.wait_for_timeout(300);d=await db(g)
    check('wrong password: nothing deleted',"isn't right" in await g.inner_text('#delmsg') and d==prune(base()))
    await g.fill('#lp','half typed');await g.evaluate("location.hash='#delete'");await g.evaluate("dispatchEvent(new HashChangeEvent('hashchange'))");check('a late update keeps what is typed',await g.input_value('#lp')=='half typed')
    # 2. a player with two juniors
    await g.evaluate("localStorage.setItem('mockdenywrite','priv/(sec|offs/[1-9])')");await go(g);d=await db(g);k=d['clubs']['mkcc'];await shot(g,'done')
    check('says it is done, signed out, login deleted','Your account is deleted' in await txt(g) and await g.evaluate("localStorage.getItem('mockdeleted')")=='uP')
    gone=d['pids'].pop('pc-pat123');check('their ID stays on the match they scored, with nobody behind it, and stays taken; the junior\'s goes',gone.get('gone') is True and 'u' not in gone and 'c' not in gone and k.pop('scorers')['a1']=={'pc-pat123':1,'pc-own123':2},gone)
    raw=json.dumps(d).replace('["Pat Hill", "Z Opp"]','')# the opponent of the same name
    left=[x for x in (ME,'"uP"','Pat Hill','Sam H','pc-pat123','pc-sam123','1990-01-01') if x in raw]
    check('nothing left of them anywhere',not left,left)
    n=[k['matches']['a1']['teams'][0]['players'],k['matches']['a2']['teams'][0]['players'],k['matches']['a3']['teams'][0]['players']]
    check('scorecards: a number of their own each, figures and others untouched',n[0][0]=='Olive Own' and n[0][1]==n[1][0] and n[0][1]!=n[0][2] and all(x.startswith('Former player ') for x in n[0][1:]) and n[1][1]=='Former player 4' and n[0][1] not in ('Former player 4',) and n[2][0]=='Olive Own' and n[2][1]=='Rob Gone',n)
    check('matches they started no longer carry their email, others keep theirs',k['matches']['a1'].get('by','')=='' and k['matches']['a3']['by']=='r@x.org')
    check('an opponent with the same name is left alone',k['matches']['a1']['teams'][1]['players']==['Pat Hill','Z Opp'])
    check('picked teams, attendance, away dates and calendar link go, other people\'s stay',all(set(k[x]['f1']['p'])=={'m1'} for x in ('xi','xid')) and set(k['attend']['e1'])=={'m1','m4'} and set(k['away'])=={'m1','m4'} and 'cals' not in k,[k.get(x) for x in ('xi','attend','away','cals')])
    check('match report too',k['matches']['a1']['rep']=={'potm':'Former player','notes':'Former player was superb'},k['matches']['a1']['rep'])
    check('nets',k['nets']['n1']['ev'][0]['name']==n[0][1] and k['nets']['n1']['ev'][2]['name']=='Olive Own')
    ids=[x['id'] for x in k['club']['main']['members'] if x];check('squad: they and their junior are out, a child another parent also added stays',ids==['m1','m4','m5','m6','m7'] and 'j3' in k['jflags'] and 'j2' not in k['jflags'],ids)
    check('availability, card, membership gone; others stay',k['avail']['f1']['m1']=={'v':'yes','at':1,'by':''} and list(k['avail']['f1'])==['m1','m4','m5'] and list(k['cards'])==['m1'] and list(k['memb']['2026'])==['m1'],[k['avail'],k['cards'].keys()])
    check('fine stays without a name',k['fines']['x1']['name']=='Former member' and k['fines']['x1']['amt']==5 and k['fines']['x2']['name']=='Olive Own')
    check('contact page: only their own entry goes',[x['n'] for x in k['profile']['pub']['contacts'] if x]==['Olive'] and k['profile']['priv']['sec']['n']=='Olive' and not [x for x in k['profile']['priv'].get('offs',[]) if x])
    check('tournaments stay, without them',d['clubs']['oth']['tournaments']['tt01']['admins']=={'uQ':{'name':'Q','at':1}} and k['tournaments']['tm01']['by']=='' and k['tournaments']['tm01']['uid']=='')
    check('no other member touched',d['members']=={x:base()['members'][x] for x in ('uO','uR')} and all(x in k['users'] for x in ('uO','uA','uR','uB')))
    # 3. keeping the name
    g=await page();await g.wait_for_selector('#delkeep');await g.check('#delkeep');await go(g);k=(await db(g))['clubs']['mkcc']
    check('name kept on scorecards when asked, junior still taken out',k['matches']['a1']['teams'][0]['players'][:2]==['Olive Own','Pat Hill'] and k['matches']['a1']['teams'][0]['players'][2].startswith('Former') and k['nets']['n1']['ev'][0]['name']=='Pat Hill' and 'uP' not in k['users'] and 'm2' not in [x['id'] for x in k['club']['main']['members'] if x])
    # 4. the owner hands the club over, or leaves it to the team
    for to in ('uA',''):
      g=await page('uO','o@x.org');await g.wait_for_selector('[data-delheir]');o=await g.evaluate("[...document.querySelectorAll('[data-delheir] option')].map(x=>x.textContent)")
      if to:check('owner picks from the Admins or the team',o==['Ann Admin','The Pitch Comedians team'],o);await shot(g,'owner')
      await g.select_option('[data-delheir]',to);await go(g);d=await db(g);ix=d['clubIndex']['mkcc']
      check('club handed over'+(' to an Admin' if to else ' to the team'),ix['by']==to and 'email' not in ix and ix['status']=='active' and 'uO' not in d['clubs']['mkcc']['users'],ix)
    # 5. no club, access removed, waiting
    g=await page('uN','n@x.org');await go(g);check('works with no club',await g.evaluate("localStorage.getItem('mockdeleted')")=='uN')
    g=await page('uN','n@x.org',h='#home');check('and is linked from there',await g.query_selector('.sufoot a[href="#delete"]'))
    g=await page('uR','r@x.org');await go(g);d=await db(g);check('works when access was removed','uR' not in d['clubs']['mkcc']['users'] and 'uR' not in d['members'] and 'm4' not in [x['id'] for x in d['clubs']['mkcc']['club']['main']['members'] if x])
    k=d['clubs']['mkcc'];raw=json.dumps(d);check('and everything of theirs goes: name, email, availability, fine, link',not [x for x in ('Rob Gone','r@x.org','"uR"','"m4": {') if x in raw] and k['matches']['a3']['teams'][0]['players'][1].startswith('Former player') and k['fines']['x3']['name']=='Former member' and 'm4' not in k['avail']['f1'] and k['fines']['x4']['name']=='Olive Own',[x for x in ('Rob Gone','r@x.org','"uR"','"m4": {') if x in raw])
    # 5b. the admin deleted the login as well: no account record and no club, but their details are still found (1.32.1-ah50)
    g=await page('uG','g@x.org');await go(g);d=await db(g);raw=json.dumps(d);k=d['clubs']['mkcc'];check('login deleted by an admin: profile, junior, squad names and links all go',not [x for x in ('Gus Gone','Kid Gone','1980-02-02','MK1 1AA','"uG"') if x in raw],[x for x in ('Gus Gone','Kid Gone','1980-02-02','MK1 1AA','"uG"') if x in raw])
    check('a child another parent also added stays','m5' in [x['id'] for x in k['club']['main']['members'] if x] and 'j3' in k['jflags'])
    d=base();del d['clubs']['mkcc']['exlinks'];g=await page('uR','r@x.org',d=d);await g.wait_for_selector('#delgo');check('removed before this build: says the squad name needs a club admin','your access was removed' in await txt(g),await txt(g))
    # 6. more than one club (1.32.1-ah40) and its follow and public player records
    d=base();d['members']['uP']['l']={'mkcc':1,'oth':2};d['clubs']['oth'].update(users={'uP':{'email':ME,'r':'player','at':1}},roles=d['clubs']['mkcc']['roles'],profiles={'uP':{'first':'Pat'}});d['clubs']['oth']['push']={'uP':{'t':{'x':'token'}}};d.update(terms={'uP':{'v':1}},blocks={'uP':{'mkcc~m1':{'n':'x'}}},follows={'uP':{'c':{'oth':1}},'uQ':{'c':{'oth':1}}},people={'uP':{'first':'Pat','pid':'pc-pat123'}},players={'pc-pat123':{'n':'Pat'}},playerpics={'pc-pat123':'x'})
    g=await page(d=d);await go(g);d=await db(g);check('every club, follows and public page too',not d['clubs']['oth'].get('users') and not d['clubs']['oth'].get('push') and not d.get('people') and not d.get('terms') and not d.get('blocks') and not d.get('players') and not d.get('playerpics') and list(d['follows'])==['uQ'])
    # 7. the last step fails: say so, and tapping again finishes
    g=await page();await g.evaluate("localStorage.setItem('mockdelfail','1')");await go(g,done=False);await g.wait_for_timeout(1500);check('signal lost at the end: says so','your sign-in is not yet' in await g.inner_text('#delmsg'),await g.inner_text('#delmsg'))
    await g.click('#delgo');await g.wait_for_selector('#deldone');check('and tapping again finishes',await g.evaluate("localStorage.getItem('mockdeleted')")=='uP')
    g=await page();await g.evaluate("localStorage.setItem('mockdenywrite','^leaving')");await go(g,done=False);await g.wait_for_timeout(500);d=await db(g)
    check('refused by the database: nothing lost, still signed in',d==prune(base()) and 'stopped' in await g.inner_text('#delmsg') and not await g.evaluate("localStorage.getItem('mockdeleted')"))
    # 8. Google and Apple logins have no password
    for pv,nm in (('google.com','Google'),('apple.com','Apple')):
      g=await page(mockprov=pv);await g.wait_for_selector('#delgo');nopw=not await g.query_selector('#lp') and nm in await txt(g);await go(g);check(nm+': signs in again with '+nm+', no password',nopw)
    check('Apple\'s sign-in token is cancelled',await g.evaluate("localStorage.getItem('mockrevoked')")=='apple-token')
    # 9. the web link, signed out
    g=await page(out=True);t=await txt(g);check('the link works signed out: what goes, and signing in',await g.query_selector('#lf') and 'What we delete' in t and 'What the club keeps' in t);await shot(g,'signedout')
    await g.fill('#le',ME);await g.fill('#lp','password');await g.click('#lf button[type=submit]');await g.wait_for_selector('#delgo');check('signing in carries straight on',True)
    # 10. the Masters' login can't go
    g=await page('u1','me@test.com',role='master');check('the Masters\' login is refused',await g.query_selector('#delmaster') and not await g.query_selector('#delgo'))
    g=await page('u1','me@test.com',role='master',h='#account');check('and not offered',not await g.query_selector('#delcard'))
    g=await page(w=1366);await g.wait_for_selector('#delgo');await shot(g,'desktop')
    await b.close()
  json.dump(runs,open('delete_runs.json','w'))
  r=subprocess.run(['node',str(HERE/'delete_rules.js'),str(HERE.parent/'database.rules.json'),'delete_runs.json'],capture_output=True,text=True);print(r.stdout+r.stderr);check('the database rules allow every step, and only for their own details',r.returncode==0)
  f=[n for n,c in ok if not c];print('passed',len(ok)-len(f),'of',len(ok));print('FAILED:',', '.join(f) if f else 'none');print('page errors',errs)
asyncio.run(main())

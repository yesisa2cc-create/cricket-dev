"""IDs instead of emails (1.32.1-ah52): an ID as soon as there is an account, and it comes along into a club; everyone who scores a match is
listed in it by ID; matches and tournaments show their own ID; Look Up an ID for user managers; no email in anything the public can read."""
import asyncio,json,os
from applib import A,B,CHROME,HERE,NOW,U,overs
from playwright.async_api import async_playwright
os.chdir(HERE/'_build')
SHOTS=os.environ.get('SHOTS','')
P=lambda n,o,*p:{'name':n,'o':o,'p':{k:True for k in p}}
def mt(id,done=True,**k):
  ev=overs(12,[1])+([{'k':'inn'}]+overs(12,[0]) if done else [])
  for e in ev:e['t']=NOW
  return dict({'id':id,'title':'Sunday game','created':NOW-9e6,'overs':2 if done else 20,'batFirst':0,'wdR':1,'nbR':1,'freeHit':True,'ch':2,'toss':{'w':0,'el':'bat'},'ev':ev,'teams':[{'name':'Milton Keynes CC','short':'MKCC','players':A,'club':True},{'name':'Olney','short':'OLN','players':B}]},**k)
def base():
  return {'clubIndex':{'mkcc':{'name':'Milton Keynes CC','short':'MKCC','by':'uA','status':'active','cid':'cl-mkc123','at':NOW},'oth':{'name':'Other CC','short':'OTH','by':'uZ','status':'active','at':NOW}},
   'cids':{'cl-mkc123':{'c':'mkcc','at':NOW}},'members':{u:{'c':'mkcc'} for u in ('uA','uP','uV')},
   'pids':{'pc-ann123':{'u':'uA','c':'mkcc','at':NOW},'pc-pat123':{'u':'uP','c':'mkcc','at':NOW},'pc-old123':{'gone':True,'at':NOW}},
   'clubs':{'oth':{'matches':{'ox':mt('ox')},'scorers':{'ox':{'pc-pat123':NOW}}},'mkcc':{'roles':{'admin':P('Admin',1,'users','score','squad','settings','fixtures'),'player':P('Player',3,'score')},
     'users':{'uA':{'email':'a@x.org','name':'Ann Admin','r':'admin','at':NOW},'uP':{'email':'p@x.org','name':'Pat Hill','r':'player','mid':'m1','at':NOW},'uV':{'email':'v@x.org','name':'Vic Lane','r':'player','at':NOW}},
     'profiles':{'uA':{'first':'Ann','last':'Admin','pid':'pc-ann123','at':NOW},'uP':{'first':'Pat','last':'Hill','pid':'pc-pat123','at':NOW}},
     'club':{'main':{'name':'Milton Keynes CC','short':'MKCC','teams':['1st XI'],'members':[{'id':'m1','name':'Pat Hill','team':'0'}]}},
     'tournaments':{'cup1':{'name':'Summer Cup','by':'pc-ann123','uid':'uA','at':NOW,'host':'mkcc','teams':[],'stages':[]}},
     'scorers':{'lv':{'pc-ann123':NOW-5e6},'dn':{'pc-pat123':NOW-8e6}},
     'live':{'ch2':{'matchId':'lv'}},'matches':{'lv':mt('lv',False),'dn':mt('dn'),'ol':mt('ol')}}}}
async def main():
  ok=[];errs=[]
  def check(n,c,x=''):ok.append((n,bool(c)));print(('PASS ' if c else 'FAIL ')+n,'' if c else str(x)[:600])
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=CHROME)
    async def page(uid,h='#home',d=None,role='x',w=390):
      c=await b.new_context(viewport={'width':w,'height':844});g=await c.new_page();g.set_default_timeout(8000);g.on('pageerror',lambda e:errs.append(str(e)))
      await g.goto(U+'#privacy')
      await g.evaluate("""([d,u,r])=>{localStorage.clear();sessionStorage.clear();localStorage.setItem('mockclubs','1');localStorage.setItem('mockdb',d);localStorage.setItem('mockrole',r);sessionStorage.setItem('mockuid',u);sessionStorage.setItem('mockemail',u.slice(1).toLowerCase()+'@x.org')}""",[json.dumps(d or base()),uid,role])
      await g.goto('about:blank');await g.goto(U+h);await g.wait_for_timeout(1500);return g
    txt=lambda g:g.evaluate("document.querySelector('#app').innerText")
    db=lambda g:g.evaluate("JSON.parse(localStorage.getItem('mockdb'))")
    async def shot(g,n):
      if SHOTS:await g.screenshot(path=SHOTS+'/'+n+'.png',full_page=True)
    async def look(g,q):
      await g.fill('#idq',q);await g.click('#idf button');await g.wait_for_timeout(700);return await txt(g)
    # 1. an ID with the account, before any club
    g=await page('uN');d=await db(g);me=(d.get('people') or {}).get('uN') or {};pid=me.get('pid','')
    check('a new account has an ID straight away',d['pids'].get(pid,{}).get('u')=='uN' and 'x.org' not in json.dumps(me),me)
    check('and is still asked to choose a club',await g.query_selector('[data-a=foready],#fo_mq,[data-a=jcpick],#jc_q,#ncq') is not None or 'club' in (await txt(g)).lower(),await txt(g))
    # joins a club: the same ID comes along, with their name
    d['members']['uN']={'c':'mkcc'};d['clubs']['mkcc']['users']['uN']={'email':'n@x.org','name':'Nia New','r':'player','at':NOW};n0=len(d['pids'])
    g=await page('uN',d=d);d=await db(g);pr=d['clubs']['mkcc']['profiles'].get('uN',{})
    check('the same ID once in a club',pr.get('pid')==pid and pr.get('first')=='Nia' and len(d['pids'])==n0,pr)
    g=await page('uM',role='master');d=await db(g);m=[k for k,x in d['pids'].items() if x.get('u')=='uM']
    check('the Masters\' login gets one ID',len(m)==1 and d['people']['uM']['pid']==m[0],m)
    d['clubs']['mkcc']['profiles'].pop('uM');g=await page('uM',role='master',d=d);d=await db(g);check('and the same one in another club',d['clubs']['mkcc']['profiles']['uM']['pid']==m[0] and len([1 for x in d['pids'].values() if x.get('u')=='uM'])==1)
    # 2. scoring lists you in the match, next to whoever scored before
    g=await page('uP','#score');await g.evaluate("push({k:'ball',x:'',r:1,t:Date.now()})");await g.wait_for_timeout(900);d=await db(g);k=d['clubs']['mkcc']
    check('a second scorer is added, the first stays',sorted(k['scorers']['lv'])==['pc-ann123','pc-pat123'] and 'scorers' not in k['matches']['lv'],k['scorers'])
    check('who holds the scoring lock: ID, no email',k['locks']['lv'].get('id')=='pc-pat123' and 'x.org' not in json.dumps(k['locks']),k['locks'])
    d=base();n=len(d['clubs']['mkcc']['matches']['lv']['ev']);g=await page('uP','#home',d=d);await g.wait_for_timeout(400);check('only looking adds nobody',list((await db(g))['clubs']['mkcc']['scorers']['lv'])==['pc-ann123'])
    # no signal, and the profile never loaded since: the ID kept on the phone is used
    await g.evaluate("location.hash='#score'");await g.wait_for_timeout(300);await g.evaluate("__net(false)");await g.wait_for_timeout(400);await g.evaluate("push({k:'ball',x:'',r:2,t:Date.now()})");await g.wait_for_timeout(300)
    d=await db(g);d['clubs']['mkcc']['scorers']['lv']['pc-vic123']=5;await g.evaluate("d=>localStorage.setItem('mockdb',d)",json.dumps(d));await g.evaluate("__net(true)");await g.wait_for_timeout(1500)
    s=(await db(g))['clubs']['mkcc'];s=dict(s['matches']['lv'],scorers=s['scorers']['lv']);check('scored with no signal: added when it sends, nobody else lost',sorted(s['scorers'])==['pc-ann123','pc-pat123','pc-vic123'] and len(s['ev'])==n+1,s['scorers'])
    # noted when a ball is not saved after all: nobody listed. Correcting an old match: listed (1.32.1-ah58)
    d=base();d['clubs']['mkcc']['scorers']={};d['clubs']['mkcc']['matches']['ol']['ev'][:]=overs(12,[1],(5,))+[{'k':'inn'}]+overs(12,[0]);g=await page('uP','#past-ol',d=d)
    await g.click('[data-a=scinn][data-v="0"]');await g.wait_for_timeout(200);await g.locator('[data-a=editdis]').first.click();await g.wait_for_timeout(200);await g.click('[data-a=edhow][data-v=lbw]');await g.click('[data-a=edsave]');await g.wait_for_timeout(600);k=(await db(g))['clubs']['mkcc']
    check('correcting a past match lists who did it',list(k.get('scorers',{}).get('ol',{}))==['pc-pat123'] and k['matches']['ol']['ev'][-1]['k']=='fix',k.get('scorers'))
    check('and the match page shows it',(await g.wait_for_timeout(300)) or 'pc-pat123' in await g.inner_text('#idmatch'),await g.inner_text('#idmatch'))
    d=base();g=await page('uP','#score',d=d);await g.evaluate("localStorage.setItem('mockdenywrite','matches/lv')");await g.evaluate("push({k:'ball',x:'',r:1,t:Date.now()})");await g.wait_for_timeout(900)
    check('a ball that was refused lists nobody',list((await db(g))['clubs']['mkcc']['scorers']['lv'])==['pc-ann123'])
    # 3. shown under the scorecard
    g=await page('uV','#past-dn');t=await txt(g);check('a player sees the match ID and the scorer\'s ID, not whose it is','ma-dn' in t and 'pc-pat123' in t and not await g.query_selector('#idmatch a') and 'Pat Hill' not in await g.inner_text('#idmatch'),t[-400:]);await shot(g,'match-player')
    await g.evaluate("location.hash='#past-ol'");await g.wait_for_timeout(500);check('an older match says not recorded','not recorded' in await g.inner_text('#idmatch'))
    await g.evaluate("location.hash='#idlook'");await g.wait_for_timeout(400);check('a player can\'t look IDs up',not await g.query_selector('#idq'))
    g=await page('uA','#past-dn');t=await g.inner_text('#idmatch');check('an admin sees whose it is','Pat Hill' in t,t)
    await g.click('#idmatch a[href="#idlook-ma-dn"]');await g.wait_for_timeout(900);t=await txt(g);check('and can open the match by its ID','Sunday game' in t and 'pc-pat123' in t and 'Pat Hill' in t,t);await shot(g,'look-match')
    # 4. look up
    t=await look(g,' PC-PAT123 ');check('a person: name, matches scored in this club only','Pat Hill' in t and 'MATCHES SCORED (1)' in t.upper() and 'ma-dn' in t and 'ma-ox' not in t,t);await shot(g,'look-person')
    check('fits a phone, no sideways scroll',await g.evaluate('document.documentElement.scrollWidth<=innerWidth'))
    t=await look(g,'to-cup1');check('a tournament: who created it','Summer Cup' in t and 'pc-ann123' in t and 'Ann Admin' in t,t)
    t=await look(g,'cl-mkc123');check('a club: its owner','Milton Keynes CC' in t and 'pc-ann123' in t,t)
    t=await look(g,'ma-ox');check('another club\'s match is not found','Nothing found' in t,t)
    t=await look(g,'pc-old123');check('a deleted account\'s ID says so','has been deleted' in t,t)
    await g.fill('#idq','hello');await g.click('#idf button');check('not an ID','not an ID' in await g.inner_text('#idmsg'))
    g=await page('uM','#idlook-ma-ox',role='master');t=await txt(g);check('a Master looks in every club','Other CC' in t and 'Sunday game' in t,t)
    g=await page('uA','#tour-cup1');t=await txt(g);check('the tournament page shows its ID','to-cup1' in t and 'pc-ann123' in t,t[-300:])
    # 5. nothing public gets an email
    g=await page('uN');await g.evaluate("clubRegister('Brand New Cricket Club','BNCC',{gname:'Rec',gpost:'MK9 3EP',email:'club@x.org',phone:'',pos:'Chairman'})");await g.wait_for_timeout(900);d=await db(g)
    check('a new club\'s public record has no email','bncc' in d['clubIndex'] and '@' not in json.dumps(d['clubIndex']) and '@' not in json.dumps(d['clubs']['bncc']['profile']['pub']),d['clubIndex'])
    g=await page('uM','#users',role='master',w=1200);await g.wait_for_timeout(600);check('the Masters still see who owns each club','a@x.org' in await txt(g) and '@' not in json.dumps((await db(g))['clubIndex']))
    await b.close()
  f=[n for n,c in ok if not c];print('passed',len(ok)-len(f),'of',len(ok));print('FAILED:',', '.join(f) if f else 'none');print('page errors',errs)
asyncio.run(main())

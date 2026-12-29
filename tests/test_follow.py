"""Following (1.32.1-ah40): an account without a club sets up its profile, follows clubs and players; a club shows only once its admins
open it; a player only once they switch sharing on, and only at 18 or over; nobody else is named; more than one club; layout on
phone, iPad and computer, light and dark."""
import asyncio,json,os
from applib import A,B,CHECK,CHROME,HERE,NOW,U,overs
from playwright.async_api import async_playwright
os.chdir(HERE/'_build')
SHOTS=os.environ.get('SHOTS','')
P=lambda *a:{'name':a[0],'o':a[1],'p':{k:True for k in a[2:]}}
ROLES={'admin':P('Admin',1,'users','score','settings'),'captain':P('Captain',2,'score'),'player':P('Player',3,'score')}
def mt(id,ago,ours,opp,first,second,**k):
  """A finished 2-over match: ours bat first"""
  m={'id':id,'title':'','created':NOW-int(ago*864e5),'overs':2,'batFirst':0,'wdR':1,'nbR':1,'freeHit':True,'ev':overs(12,first)+[{'k':'inn'}]+overs(12,second),
     'teams':[{'name':ours,'short':'MKCC','col':'#0b4169','players':A,'pids':['m%d'%i for i in range(1,12)],'club':True},{'name':opp,'short':'OPP','col':'#7a1f2b','players':B}]}
  m.update(k);return m
def base(fol=True,share=True):
  d={'clubIndex':{'mkcc':{'name':'Milton Keynes CC','short':'MKCC','by':'uO','status':'active','at':1},'bcc':{'name':'Bletchley Town CC','short':'BTCC','by':'uB','status':'active','at':1},'pcc':{'name':'Waiting CC','short':'WCC','by':'uX','status':'pending','at':1,'fol':True}},
   'pids':{'pc-akh123':{'u':'uP','at':1},'pc-adm111':{'u':'uO','at':1}},
   'clubs':{'mkcc':{'roles':ROLES,'users':{'uO':{'email':'o@x.org','r':'admin','name':'Olive Owen'},'uP':{'email':'p@x.org','r':'player','mid':'m1','name':'A Khan'}},
      'club':{'main':{'name':'Milton Keynes CC','short':'MKCC','teams':['1st XI','2nd XI'],'members':[{'id':'m%d'%i,'name':n,'team':'0'} for i,n in enumerate(A,1)]}},
      'profiles':{'uP':{'first':'Adeel','last':'Khan','dob':'1990-05-01','prole':'bat','bat':'rhb','pid':'pc-akh123','bio':'Opening bat.'},'uO':{'first':'Olive','last':'Owen','pid':'pc-adm111'}},
      'profile':{'pub':{'bio':'Friendly club at Milton Keynes.'}},
      'league':{'data':{'at':NOW,'divs':{'d1':{'name':'6 East','team':'1st XI','table':[{'pos':1,'name':'Milton Keynes CC','P':10,'W':7,'D':0,'L':3,'T':0,'Tot':180},{'pos':2,'name':'Banbury CC','P':10,'W':6,'D':0,'L':4,'T':0,'Tot':160}]}}}},
      'matches':{'w':mt('w',3,'Milton Keynes CC 1st XI','Banbury 1st XI',[4,1],[1,0]),'l':mt('l',10,'Milton Keynes CC 2nd XI','Oxford 2nd XI',[1,0],[4,4]),
        'j':mt('j',5,'Milton Keynes CC U13','Junior Side U13',[1,1],[0,0]),'q':mt('q',6,'Milton Keynes CC 1st XI','Hidden Test Side',[1,1],[0,0],noStats=True),
        'u':dict(mt('u',1,'Milton Keynes CC 1st XI','Unfinished CC',[1,1],[0,0]),ev=overs(5,[1]))}},
     'bcc':{'roles':ROLES,'users':{'uB':{'email':'b@x.org','r':'admin'}},'club':{'main':{'name':'Bletchley Town CC','short':'BTCC','teams':[],'members':[]}}}},
   'members':{'uO':{'c':'mkcc'},'uP':{'c':'mkcc'},'uB':{'c':'bcc'}}}
  if fol:d['clubIndex']['mkcc']['fol']=True
  if share:d['players']={'pc-akh123':{'n':'Adeel Khan','adult':True,'prole':'bat','bat':'rhb','bio':'Opening bat.','clubs':{'mkcc':'m1'},'at':1}}
  return d
async def main():
  ok=[];errs=[]
  def check(n,c,x=''):ok.append((n,bool(c)));print(('PASS ' if c else 'FAIL ')+n,'' if c else x)
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=CHROME)
    async def go(uid,em,h='#home',d=None,vp=(390,844),mode='light',pre='',out=False):
      """A fresh phone signed in as uid (or signed out), at this page"""
      c=await b.new_context(viewport={'width':vp[0],'height':vp[1]});g=await c.new_page();g.set_default_timeout(8000);g.on('pageerror',lambda e:errs.append(str(e)))
      await g.goto(U+'#privacy')
      await g.evaluate("""([d,u,e,m,o])=>{localStorage.clear();sessionStorage.clear();localStorage.setItem('mockclubs','1');localStorage.setItem('mockdb',d);localStorage.setItem('mockrole','x');
        localStorage.setItem('pcs_theme',JSON.stringify({mode:m}));sessionStorage.setItem('mockuid',u);sessionStorage.setItem('mockemail',e);if(o)sessionStorage.setItem('mockout','1')}""",[json.dumps(d or base()),uid,em,mode,out])
      if pre:await g.evaluate(pre)
      await g.goto('about:blank');await g.goto(U+h);await g.wait_for_timeout(1300);return g
    txt=lambda g:g.evaluate("document.querySelector('#app').innerText")
    db=lambda g:g.evaluate("JSON.parse(localStorage.getItem('mockdb'))")
    async def at(g,h,ms=900):await g.evaluate("h=>{location.hash=h}",h);await g.wait_for_timeout(ms)
    async def shot(g,n):
      if SHOTS:await g.screenshot(path=f'{SHOTS}/{n}.png',full_page=True)
    # 1. a new login without a club can look around first
    g=await go('u9','zara@x.org',pre="sessionStorage.setItem('mockname','Zara Patel')")
    check('no club: the join page offers to skip',await g.query_selector('[data-a=fango]'))
    await g.click('[data-a=fango]');await g.wait_for_timeout(600);t=await txt(g)
    check('Following is their home, with the next steps','Welcome. Start here' in t and "don't follow anyone yet" in t,t[:300])
    check('menu has Following, Find, Join a Club and Me',await g.evaluate("[...document.querySelectorAll('.appnav .lb')].map(x=>x.textContent).slice(0,3).join()")=='Following,Find,Join a Club',await g.evaluate("document.querySelector('.appnav').innerText"))
    await shot(g,'01-start')
    # 2. own profile, playing style and bio, no club needed
    await g.click('#fostart a[href="#profile"]');await g.wait_for_timeout(700)
    check('profile form opens with their name',await g.input_value('#pf_first')=='Zara' and await g.input_value('#pf_last')=='Patel')
    await g.fill('#pf_bio','Left-arm seamer looking for a side');await g.select_option('#pf_prole','bowl')
    await g.click('[data-a=profsave]');await g.wait_for_timeout(900);d=await db(g);q=d.get('people',{}).get('u9',{})
    check('profile saved to the login, not to any club',q.get('first')=='Zara' and q.get('bio','').startswith('Left-arm') and str(q.get('pid','')).startswith('pc-') and 'u9' not in d['clubs']['mkcc'].get('profiles',{}),q)
    await at(g,'#profile');t=await txt(g);check('profile shows bio and no club','Left-arm seamer' in t and 'No club yet' in t and 'Milton Keynes' not in t,t[:300]);await shot(g,'02-profile')
    await g.click('#pfshb');await g.wait_for_selector('#pfshare');check('sharing asks for a missing date of birth',await g.query_selector('#sh_dob'));await g.click('#pfshare [data-a=rbx]')
    # 3. find and follow
    await at(g,'#find');t=await txt(g)
    check('only clubs that are open show, and players who share','Milton Keynes CC' in t and 'Bletchley' not in t and 'Waiting CC' not in t and 'Adeel Khan' in t and 'Olive' not in t,t)
    await g.type('#fo_q','adee');t=await txt(g);check('search narrows both lists and keeps typing','Adeel Khan' in t and 'No club with that name' in t and await g.evaluate("document.activeElement.id")=='fo_q',t)
    await g.click('#fo_p [data-a=fotog]');await g.fill('#fo_q','');await g.click('#fo_c [data-a=fotog]');await g.wait_for_timeout(300);d=await db(g)
    check('follows saved for this login only',list(d['follows'])==['u9'] and 'mkcc' in d['follows']['u9']['c'] and 'pc-akh123' in d['follows']['u9']['p'],d.get('follows'));await shot(g,'03-find')
    await at(g,'#home',1200);t=await txt(g)
    check('home lists both with results and figures','won 1, lost 1 of 2' in t and 'Banbury 1st XI' in t and 'Last match' in t,t);await shot(g,'04-following')
    # 4. club page
    await at(g,'#fc-mkcc',1200);t=await txt(g);await shot(g,'05-club')
    check('club page: record, results, table, bio',all(x in t for x in ['Record','50%','Results','Oxford 2nd XI','6 EAST','180','Friendly club']),t)
    check('junior, unfinished and test matches are left out',not any(x in t for x in ['Junior Side','Unfinished','Hidden Test']),t)
    check('no player is named except the one who shares','Adeel Khan' in t and not any(n in t for n in A[1:]),t)
    y=await g.evaluate("localStorage.getItem('pcs_foc_mkcc')");check('the copy on the phone names nobody',not any(n in y for n in A),y[:300])
    await g.select_option('[data-fosel=t]','Milton Keynes CC 2nd XI');await g.wait_for_timeout(200);t=await txt(g);check('team filter works','Oxford 2nd XI' in t and 'Banbury 1st XI' not in t and '0%' in t,t)
    # 5. player page
    await at(g,'#fp-pc-akh123',900);t=await txt(g);await shot(g,'06-player')
    want=await g.evaluate("(()=>{const r=foSum('mkcc',Object.entries(JSON.parse(localStorage.getItem('mockdb')).clubs.mkcc.matches).map(([k,m])=>m),['m1']).recs.m1;return r.reduce((a,x)=>a+(x.bat?x.bat.r:0),0)})()")
    check('player page: name, style, bio and career figures from scored matches','Adeel Khan' in t and 'Opening bat.' in t and str(want) in t and want>0,(want,t[:400]))
    check('no date of birth, email or squad data','1990' not in t and 'p@x.org' not in t)
    await at(g,'#fp-pc-adm111');check('a player who has not switched sharing on has no page','does not share' in await txt(g))
    await at(g,'#fc-bcc');check('a club that is not open has no page','not open to the public' in await txt(g))
    for h in ['#score','#users','#membership','#avail','#players','#matches','#club','#fines','#admin']:
      await at(g,h,250);t=await txt(g)
      if any(n in t for n in A) or 'o@x.org' in t:check('club pages stay shut without a club '+h,False,t[:200])
    check('club pages stay shut without a club',True)
    # 6. ask to join later, then a second club
    await at(g,'#joinclub');check('Join a Club opens the choose-a-club page',await g.query_selector('#jnpick'),(await txt(g))[:200])
    # 7. a member: following from the Me menu, sharing, second club
    m=await go('uP','p@x.org','#following',base(share=False));t=await txt(m);check('members have Following too','Following' in t and "don't follow anyone" in t and 'Start here' not in t,t[:300])
    await at(m,'#profile');await m.click('#pfshb');await m.click('[data-a=foshare][data-v="1"]');await m.wait_for_timeout(700);d=await db(m);q=d.get('players',{}).get('pc-akh123',{})
    check('sharing on: only the public fields',q.get('n')=='Adeel Khan' and q.get('clubs')=={'mkcc':'m1'} and not {'dob','post','email','gender'}&set(q),q)
    await m.click('[data-a=foshare]');await m.wait_for_timeout(700);d=await db(m);check('sharing off takes it down',not d.get('players',{}).get('pc-akh123'),d.get('players'))
    y=base(share=False);y['clubs']['mkcc']['profiles']['uP']['dob']='2012-01-01';k=await go('uP','p@x.org','#profile',y);await k.click('#pfshb');await k.wait_for_selector('#pfshare');check('under 18: no way to share','aged 18 or over' in await k.inner_text('#pfshare') and not await k.query_selector('[data-a=foshare]'))
    y=base();y['clubs']['mkcc']['profiles']['uP']['dob']='2012-01-01';k=await go('uP','p@x.org','#profile',y);d=await db(k);check('a date of birth under 18 takes the public page down',not d.get('players',{}).get('pc-akh123'))
    await at(m,'#myclubs');await m.fill('#fo_mq','bletch');await m.wait_for_timeout(100);await m.click('[data-a=clubmore]');await m.wait_for_timeout(900);d=await db(m);t=await txt(m);await shot(m,'07-myclubs')
    check('asking a second club keeps the first open',d['members']['uP']['c']=='mkcc' and set(d['members']['uP']['l'])=={'mkcc','bcc'} and d['clubs']['bcc']['users']['uP'].get('want') and not d['clubs']['bcc']['users']['uP'].get('r') and 'Waiting for the admin' in t and 'Open now' in t,(d['members'],t))
    await m.click('[data-a=clucancel]');await m.click('[data-a=clucancel]');await m.wait_for_timeout(700);d=await db(m);check('the second request can be cancelled',not d['clubs']['bcc']['users'].get('uP') and 'bcc' not in d['members']['uP'].get('l',{}),d['members'])
    y=base();y['clubs']['bcc']['users']['uP']={'email':'p@x.org','r':'player'};y['members']['uP']={'c':'mkcc','l':{'mkcc':1,'bcc':1}}
    m=await go('uP','p@x.org','#myclubs',y);await m.click('[data-a=cluopen][data-v=bcc]');await m.wait_for_timeout(1800);d=await db(m);check('switching opens the other club',d['members']['uP']['c']=='bcc' and 'Bletchley Town CC\nOpen now' in await txt(m),d['members'])
    y['clubs']['mkcc']['users']['uP']['r']='removed';m=await go('uP','p@x.org','#home',y);await m.wait_for_timeout(1200);check('removed from one club: the other one opens',await m.evaluate("localStorage.getItem('pcs_club')")=='bcc' and 'Bletchley' in await txt(m),await txt(m))
    # 8. waiting for approval, then let in: the profile comes along
    y=base();y['clubs']['mkcc']['users']['u9']={'email':'zara@x.org','name':'Zara Patel','want':'player','req':True};y['members']['u9']={'c':'mkcc'};y['pids']['pc-zar111']={'u':'u9','at':1};y['people']={'u9':{'first':'Zara','last':'Patel','bio':'Seamer','pid':'pc-zar111','at':1,'by':'u9'}}
    w=await go('u9','zara@x.org','#home',y);t=await txt(w);check('waiting page links to following','Follow clubs while you wait' in t,t[:300])
    await at(w,'#following');t=await txt(w);check('can follow while waiting','Your account' in t and 'has your request' in t,t[:300])
    y['clubs']['mkcc']['users']['u9']['r']='player';w=await go('u9','zara@x.org','#profile',y);await w.wait_for_timeout(500);d=await db(w);check('once let in, the profile and its ID come along',d['clubs']['mkcc']['profiles'].get('u9',{}).get('pid')=='pc-zar111' and d['clubs']['mkcc']['profiles']['u9']['bio']=='Seamer',d['clubs']['mkcc']['profiles'])
    # 9. the club's switch, and an admin unlinking a login
    a=await go('uO','o@x.org','#clubprofile',base(fol=False));check('clubs start closed',"Off. Anyone" in await txt(a));await a.click('[data-a=foclub]');await a.wait_for_timeout(500);d=await db(a);check('admin opens the club',d['clubIndex']['mkcc'].get('fol') is True and d['clubIndex']['mkcc']['status']=='active',d['clubIndex'])
    await shot(a,'08-switch');await a.click('[data-a=foclub]');await a.wait_for_timeout(500);d=await db(a);check('and closes it again','fol' not in d['clubIndex']['mkcc'])
    await at(a,'#users');await a.evaluate("foUnlink('uP')");await a.wait_for_timeout(200);d=await db(a);check('unlinking takes the club off the public page',not d['players']['pc-akh123'].get('clubs',{}).get('mkcc'),d['players'])
    # 10. rules not published yet: kept on the phone, then sent up
    r=await go('u9','zara@x.org','#find',pre="localStorage.setItem('mockdenywrite','^(follows|people)/')");
    if await r.query_selector('[data-a=fango]'):await r.click('[data-a=fango]');await at(r,'#find')
    await r.click('#fo_c [data-a=fotog]');await r.wait_for_timeout(300);await at(r,'#following');check('refused by the database: says it is on this phone only',await r.query_selector('#folocal') and 'Milton Keynes CC' in await txt(r))
    await r.evaluate("localStorage.removeItem('mockdenywrite')");await r.reload();await r.wait_for_timeout(1300);d=await db(r);check('sent up when the database accepts it','mkcc' in d.get('follows',{}).get('u9',{}).get('c',{}),d.get('follows'))
    # 11. sign-up has the choice
    # a new account made from a shared player link opens that player's page (1.32.1-ah62)
    s=await go('u7','new@x.org','#fp-pc-akh123',out=True);await s.evaluate("location.hash='signup-follow'");await s.wait_for_selector('#lfn')
    await s.fill('#lfn','Nia');await s.fill('#lln','Patel');await s.check('#ladult');await s.check('#lterms');await s.click('#sf button[type=submit]');await s.fill('#le','new@x.org');await s.click('#sf button[type=submit]');await s.fill('#lp','a-long-Pass-91');await s.click('#sf button[type=submit]');await s.wait_for_timeout(1800)
    await s.evaluate("sessionStorage.removeItem('mockunver')");await s.click("text=I've confirmed my email");await s.wait_for_timeout(1500)
    check('sign up from a shared link: that player opens','fp-pc-akh123' in await s.evaluate("location.hash") and 'Adeel Khan' in await txt(s),[await s.evaluate("location.hash"),(await txt(s))[:200]])
    s=await go('u8','x@x.org','#signup',out=True);check('sign-up offers following without a club',await s.query_selector('.suopt[href="#signup-follow"]'));await shot(s,'09-signup')
    # 12. layout
    y=base();y['follows']={'u9':{'c':{'mkcc':1},'p':{'pc-akh123':1}}};y['people']={'u9':{'first':'Zara','last':'Patel','pid':'pc-zar111','bio':'Left-arm seamer looking for a Saturday side near Milton Keynes'}};y['pids']['pc-zar111']={'u':'u9','at':1};bad=[]
    for vp in [(360,740),(820,1180),(1440,900)]:
      for mode in ['light','dark']:
        g=await go('u9','zara@x.org','#home',y,vp,mode)
        for h in ['#home','#find','#fc-mkcc','#fp-pc-akh123','#profile','#account','#joinclub','#help','#privacy']:
          await at(g,h,500)
          for x in await g.evaluate(CHECK,{'tap':24,'contrast':True,'end':True}):bad.append((vp[0],mode,h,x))
          if mode=='light' and vp[0]>400:await shot(g,f'l-{vp[0]}-{h[1:]}')
        await g.context.close()
    check('layout, tap size and contrast on every size',not bad,'\n'+'\n'.join(map(str,bad[:40])))
    await b.close()
  print(sum(c for _,c in ok),'of',len(ok),'passed');print(errs)
  assert all(c for _,c in ok) and not errs
asyncio.run(main())

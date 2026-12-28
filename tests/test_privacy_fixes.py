"""Privacy fixes from the review of PRs 70 to 86 (1.32.1-ah50): a team marked Junior in Club Profile stays out of signed-out pages whatever its
name; a block made before someone joined a club still holds in it; signing out clears every club's saved role; letting people follow you asks for
the terms; a new match keeps who started it out of the public record; removing access keeps the squad link for Delete my account; juniors' consents are kept on the phone without the parent."""
import asyncio,json,os
from applib import A,B,CHROME,HERE,NOW,U,day,overs
from playwright.async_api import async_playwright
os.chdir(HERE/'_build')
P=lambda n,o,*p:{'name':n,'o':o,'p':{k:True for k in p}}
def mt(id,ours,opp,live=False):
  ev=overs(9,[1]) if live else overs(12,[1])+[{'k':'inn'}]+overs(12,[0])
  for e in ev:e['t']=NOW
  return {'id':id,'title':'','created':NOW,'overs':2,'batFirst':0,'wdR':1,'nbR':1,'freeHit':True,'ev':ev,'teams':[{'name':ours,'short':'MKCC','players':A,'club':True},{'name':opp,'short':'OPP','players':B}]}
def base():
  fx=lambda n,t,o:{'date':day(n),'time':'13:00','team':t,'venue':'Home','opp':o,'overs':40}
  return {'clubIndex':{'mkcc':{'name':'Milton Keynes CC','short':'MKCC','by':'uO','status':'active','fol':True,'at':1}},'members':{u:{'c':'mkcc'} for u in ('uA','uP','uV')},
   'pids':{'pc-vic123':{'u':'uV','at':1},'pc-pat123':{'u':'uP','at':1}},'players':{'pc-vic123':{'n':'Vic Lane','adult':True,'clubs':{'mkcc':'m2'},'at':1}},
   'clubs':{'mkcc':{'roles':{'admin':P('Admin',1,'users','score','squad'),'player':P('Player',3,'score')},
     'users':{'uA':{'email':'a@x.org','name':'Ann','r':'admin','at':1},'uP':{'email':'p@x.org','name':'Pat','r':'player','mid':'m1','at':1},'uV':{'email':'v@x.org','name':'Vic','r':'player','mid':'m2','at':1}},
     'profiles':{'uP':{'first':'Pat','last':'Hill','dob':'1990-01-01','pid':'pc-pat123','at':1}},
     'club':{'main':{'name':'Milton Keynes CC','short':'MKCC','teams':['1st XI','Academy'],'members':[{'id':'m1','name':'Pat Hill','team':'0'},{'id':'m2','name':'Vic Lane','team':'0'},{'id':'m3','name':'Sam Kid','team':'1'}]}},
     'jflags':{'j1':{'g':'uGUARD','mid':'m3','name':False,'stream':False,'photo':False,'at':1}},
     'profile':{'pub':{'bio':'Hi','teams':[{'n':'1st XI','cat':'men'},{'n':'Academy','cat':'junior'}]}},'live':{'current':{'matchId':'ac'},'ch2':{'matchId':'sr'}},
     'fixtures':{'f1':fx(3,'Academy','Hidden Fixture CC'),'f2':fx(4,'1st XI','Shown Fixture CC')},
     'matches':{'ac':mt('ac','Milton Keynes CC Academy','Hidden Live CC',True),'sr':mt('sr','Milton Keynes CC 1st XI','Shown Live CC',True),'ar':mt('ar','Academy','Hidden Result CC'),'sd':mt('sd','Milton Keynes CC 1st XI','Shown Result CC')}}}}
async def main():
  ok=[];errs=[]
  def check(n,c,x=''):ok.append((n,bool(c)));print(('PASS ' if c else 'FAIL ')+n,'' if c else str(x)[:500])
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=CHROME)
    async def page(uid='',h='#home',d=None,ls=None):
      c=await b.new_context(viewport={'width':390,'height':844});g=await c.new_page();g.set_default_timeout(8000);g.on('pageerror',lambda e:errs.append(str(e)))
      await g.goto(U+'#privacy')
      await g.evaluate("""([d,u,l])=>{localStorage.clear();sessionStorage.clear();localStorage.setItem('mockclubs','1');localStorage.setItem('mockdb',d);localStorage.setItem('mockrole','x');for(const k in l)localStorage.setItem(k,l[k]);
        if(u){sessionStorage.setItem('mockuid',u);sessionStorage.setItem('mockemail',u.slice(1).toLowerCase()+'@x.org')}else sessionStorage.setItem('mockout','1')}""",[json.dumps(d or base()),uid,ls or {}])
      await g.goto('about:blank');await g.goto(U+h);await g.wait_for_timeout(1300);return g
    txt=lambda g:g.evaluate("document.querySelector('#app').innerText")
    db=lambda g:g.evaluate("JSON.parse(localStorage.getItem('mockdb'))")
    async def at(g,h,ms=900):await g.evaluate("h=>{location.hash=h}",h);await g.wait_for_timeout(ms)
    # 1. junior by the club's own list, not only by words such as U13
    g=await page();t=await txt(g);check('signed out: senior match, fixture and result show',all(x in t for x in ('Shown Live','Shown Fixture','Shown Result')),t)
    check('a team marked Junior is left out of all three','Hidden' not in t and 'Academy' not in t,t)
    await at(g,'#pm-mkcc.ac');t=await txt(g);check('its match page says it is not public','not public' in t and 'Hidden Live' not in t,t)
    await at(g,'#pm-mkcc.sr');check('a senior match page opens','Shown Live' in await txt(g),await txt(g))
    await at(g,'#fc-mkcc',1300);t=await txt(g);check('and it is not in the club page figures','Shown Result' in t and 'Hidden' not in t,t)
    # 2. blocked by profile id before they joined
    d=base();d['blocks']={'uP':{'_~pc-vic123':{'n':'Vic Lane','at':1}}}
    g=await page('uP','#player-m2',d);check('blocked before they had a club: still blocked on the club page',await g.query_selector('#blcard'),await txt(g))
    await at(g,'#fp-pc-vic123');check('and on the page people follow',await g.query_selector('#blcard'),await txt(g))
    await g.click('[data-a=blun]');await g.wait_for_timeout(500);check('Unblock takes the old block off',not any(((await db(g)).get('blocks',{}).get('uP') or {}).values()) and not await g.query_selector('#blcard'))
    await at(g,'#player-m2');check('everywhere',not await g.query_selector('#blcard') and await g.query_selector('.rbbar'))
    # 3. signing out clears every club from the phone
    g=await page('uP');await g.evaluate("localStorage.setItem('pcs_who|/x/|other|',JSON.stringify({u:'uP',rec:{email:'p@x.org'}}))")
    n=await g.evaluate("Object.keys(localStorage).filter(k=>k.startsWith('pcs_who|')).length");await g.evaluate("acctReset()")
    check('signing out clears the saved role of every club',n==2 and await g.evaluate("Object.keys(localStorage).filter(k=>k.startsWith('pcs_who|')).length")==0,n)
    # 4. terms before letting people follow me
    g=await page('uP','#profile',ls={'mockterms':'1'});await g.click('#pfshb');await g.click('[data-a=foshare]');await g.wait_for_selector('[data-a=tmok]')
    check('letting people follow me asks for the terms first','pc-pat123' not in (await db(g))['players']);await g.click('.rbdlg button[data-a=rbx]');await g.wait_for_timeout(400);check('not accepted: still off','pc-pat123' not in (await db(g))['players'])
    await g.click('#pfshb');await g.click('[data-a=foshare]');await g.click('[data-a=tmok]');await g.wait_for_timeout(900);d=await db(g);check('accepted: it carries on','pc-pat123' in d['players'] and d['terms']['uP']['v']==1)
    # 5. removing access keeps the squad link apart; linking that name to someone again forgets it
    g=await page('uA','#users');await g.wait_for_timeout(500);await g.evaluate("userSetRole('uV','off')");await g.wait_for_timeout(500);k=(await db(g))['clubs']['mkcc']
    check('Remove access: the link leaves the login and is kept for deletion',k['users']['uV']['r']=='removed' and 'mid' not in k['users']['uV'] and k['exlinks']['uV']['m']=='m2',k.get('exlinks'))
    await g.evaluate("exFree('uNEW','m2')");await g.wait_for_timeout(300);check('linked to someone again: the old link goes',not any(((await db(g))['clubs']['mkcc'].get('exlinks') or {}).values()))
    # 6. what the phone keeps about juniors with no signal
    g=await page('uP');await g.evaluate("keepFlush(true)");await g.wait_for_timeout(500)
    v=await g.evaluate("keepGet('jflags').then(r=>r&&r.v)");check('juniors: only the squad link and the yes or no choices are kept',v=={'j1':{'mid':'m3','name':False,'stream':False,'photo':False}},v)
    # 7. a new match lists who scored it by ID, never by email or login, with signal and without (1.32.1-ah52)
    for net in (True,False):
      g=await page('uP','#new');await g.wait_for_selector('#title');old=set((await db(g))['clubs']['mkcc']['matches'])
      if not net:await g.evaluate('__net(false)');await g.wait_for_timeout(400)
      await g.evaluate("document.querySelector('#nf button[type=submit]').click()");await g.wait_for_timeout(300)
      if await g.evaluate("(document.querySelector('#chwarn')||{style:{}}).style.display==='block'"):print('  (channel is showing a live match: tapped again to take over)');await g.evaluate("document.querySelector('#nf button[type=submit]').click()");
      await g.wait_for_timeout(700)
      if not net:await g.evaluate('__net(true)');await g.wait_for_timeout(1500)
      k=(await db(g))['clubs']['mkcc'];new=[x for x in k['matches'] if x not in old]
      check(('with' if net else 'started with no')+' signal: the scorer is in the match by ID, no email or login',len(new)==1 and 'p@x.org' not in json.dumps(k['matches'][new[0]]) and '"uP"' not in json.dumps(k['matches'][new[0]]) and list(k.get('scorers',{}).get(new[0],{}))==['pc-pat123'] and 'starters' not in k and 'scorers' not in k['matches'][new[0]],(new,k.get('scorers')))
    await b.close()
  f=[n for n,c in ok if not c];print('passed',len(ok)-len(f),'of',len(ok));print('FAILED:',', '.join(f) if f else 'none');print('page errors',errs)
asyncio.run(main())

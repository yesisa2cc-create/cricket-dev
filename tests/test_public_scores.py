"""Live scores without signing in (1.32.1-ah46): the first page for anyone who isn't signed in, the public club page and match page;
only open clubs, no junior matches, nothing private asked for, no live database connection used; balls arrive by themselves;
layout on phone, iPad and computer, light and dark."""
import asyncio,copy,json,os,re
from applib import A,B,CHECK,CHROME,HERE,NOW,U,day,overs
from playwright.async_api import async_playwright
os.chdir(HERE/'_build')
SHOTS=os.environ.get('SHOTS','')
T=lambda n,s,c,p,club=False:dict({'name':n,'short':s,'col':c,'players':p},**({'club':True} if club else {}))
def mt(id,ago,ours,opp,ev,**k):
  return dict({'id':id,'title':'','created':NOW-int(ago*864e5),'overs':2,'batFirst':0,'wdR':1,'nbR':1,'freeHit':True,'ev':ev,'teams':[T(ours,'MKCC','#0b4169',A,True),T(opp,'OPP','#7a1f2b',B)]},**k)
def done(f,s,ago=0):
  ev=overs(12,f)+[{'k':'inn'}]+overs(12,s)
  for e in ev:e['t']=NOW-int(ago*864e5)
  return ev
def base(fol=True):
  fx=lambda n,t,o,**k:dict({'date':day(n),'time':'13:00','team':t,'venue':'Home','opp':o,'overs':40},**k)
  old=overs(30,[1,0])
  for e in old:e['t']=NOW-3*864e5
  d={'clubIndex':{'mkcc':{'name':'Milton Keynes CC','short':'MKCC','by':'uO','status':'active','at':1},'bcc':{'name':'Bletchley Town CC','short':'BTCC','by':'uB','status':'active','at':1},
      'scc':{'name':'Suspended CC','short':'SUS','by':'uS','status':'suspended','fol':True,'at':1}},
   'players':{'pc-akh123':{'n':'Shared Player','adult':True,'clubs':{'mkcc':'m1'},'at':1}},
   'clubs':{'mkcc':{'users':{'uP':{'email':'p@x.org','r':'player','name':'Private Person'}},'live':{'current':{'matchId':'lv'},'ch2':{'matchId':'jr'}},
      'profile':{'pub':{'bio':'Friendly club at Milton Keynes.'}},'avail':{'f1':{'m1':{'v':'yes'}}},
      'fixtures':{'f1':fx(3,'1st XI','Banbury CC',comp='League'),'f2':fx(4,'Under 13s','Junior Opponents'),'f3':fx(-4,'2nd XI','Past Opponents'),'f4':fx(9,'2nd XI','Bicester and North Oxford 2nd XI')},
      'matches':{'lv':mt('lv',0,'Milton Keynes CC 2nd XI','Oxford 2nd XI',overs(21,[1,0,4]),overs=20,title='2nd XI v Oxford',yt='https://youtu.be/abcdefghijk'),
        'jr':mt('jr',0,'Milton Keynes CC U13','Live Juniors U13',overs(9,[1])),'w':mt('w',3,'Milton Keynes CC 1st XI','Banbury 1st XI',done([4,1],[1,0],3)),
        'j':mt('j',5,'Milton Keynes CC U13','Junior Side U13',done([1],[0],5)),'q':mt('q',6,'Milton Keynes CC 1st XI','Hidden Test Side',done([1],[0],6),noStats=True)}},
     'bcc':{'live':{'current':{'matchId':'b1'}},'fixtures':{'b':fx(2,'1st XI','Closed Club Opponent')},'matches':{'b1':mt('b1',0,'Bletchley Town CC','Closed Club Opponent',overs(9,[1]))}},
     'scc':{'live':{'current':{'matchId':'s1'}},'matches':{'s1':mt('s1',0,'Suspended CC','Suspended Opponent',overs(9,[1]))}}}}
  if fol:d['clubIndex']['mkcc']['fol']=True
  return d
async def main():
  ok=[];errs=[]
  def check(n,c,x=''):ok.append((n,bool(c)));print(('PASS ' if c else 'FAIL ')+n,'' if c else x)
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=CHROME)
    async def go(h='#home',d=None,vp=(390,844),mode='light',pre='',q='',uid=''):
      c=await b.new_context(viewport={'width':vp[0],'height':vp[1]});g=await c.new_page();g.set_default_timeout(8000);g.on('pageerror',lambda e:errs.append(str(e)))
      await g.goto(U+'#privacy')
      await g.evaluate("""([d,m,u])=>{localStorage.clear();sessionStorage.clear();localStorage.setItem('mockclubs','1');localStorage.setItem('mockdb',d);localStorage.setItem('mockrole','x');
        localStorage.setItem('pcs_theme',JSON.stringify({mode:m}));if(u)sessionStorage.setItem('mockuid',u);else sessionStorage.setItem('mockout','1')}""",[json.dumps(d or base()),mode,uid])
      if pre:await g.evaluate(pre)
      await g.goto('about:blank');await g.goto(U+q+h);await g.wait_for_timeout(900);return g
    txt=lambda g:g.evaluate("document.querySelector('#app').innerText")
    async def at(g,h,ms=700):await g.evaluate("h=>{location.hash=h}",h);await g.wait_for_timeout(ms)
    async def shot(g,n):
      if SHOTS:await g.screenshot(path=f'{SHOTS}/{n}.png',full_page=True)
    async def add(g,ev):await g.evaluate("ev=>{const d=JSON.parse(localStorage.getItem('mockdb'));d.clubs.mkcc.matches.lv.ev=ev;localStorage.setItem('mockdb',JSON.stringify(d))}",ev)
    # 1. the first page
    g=await go();t=await txt(g);await shot(g,'01-home')
    check('opens on live scores, not on sign-in','Live Now' in t and 'Oxford 2nd XI' in t and 'LIVE' in t and not await g.query_selector('#lf'),t[:300])
    check('fixtures and results show','Banbury CC' in t and 'Bicester and North Oxford' in t and 'Banbury 1st XI' in t,t)
    check('a past fixture is not coming up','Past Opponents' not in t,t)
    check('Sign in is at the top and Create an account below',await g.evaluate("!!document.querySelector('.abar.out a[href=\"#signin\"]')&&!!document.querySelector('#pubjoin a[href=\"#signup\"]')"))
    check('the card at the bottom says what signing in is for',await g.evaluate("(()=>{const c=document.querySelector('#pubjoin');return c.querySelector('b').textContent==='Play, Score or Manage a Cricket Club?'&&c.querySelector('p').textContent==='Sign in to create fixtures and tournaments, score matches, manage your club and more.'})()"))
    check('junior matches and fixtures are left out',not any(x in t for x in ['U13','Junior','Under 13']),t)
    check('clubs that are not open, and suspended clubs, are left out',not any(x in t for x in ['Bletchley','Closed Club','Suspended']),t)
    check('test matches are left out','Hidden Test' not in t)
    check('no player is named on the first page',not any(n in t for n in A+B+['Shared Player','Private Person']),t)
    src=(HERE.parent/'index.html').read_text(encoding='utf-8');src=src[src.index('const TH_PRESETS='):];src=src[:src.index('];')]
    PR=[dict(id=i,top=t,tile=c,icon=k) for i,t,c,k in re.findall(r"id:'(\w+)'.*?top:'(#\w+)',tile:'(#\w+)',icon:'(#\w+)'",src)];check('all ten themes found',len(PR)==10,PR)
    TH=await g.evaluate("""P=>{const out=[],rel=h=>[1,3,5].map(i=>parseInt(h.slice(i,i+2),16)/255).map(v=>v<=.03928?v/12.92:((v+.055)/1.055)**2.4).reduce((a,v,i)=>a+v*[.2126,.7152,.0722][i],0);
      for(const mode of ['light','dark'])for(const p of [{id:'default'},...P,{id:'white',top:'#ffffff',tile:'#ffffff',icon:'#1565c0'}]){localStorage.setItem('pcs_theme',JSON.stringify(p.top?{mode,top:p.top,tile:p.tile,icon:p.icon}:{mode}));applyTheme();
        const c=document.querySelector('[data-p=live] .pbc'),v=getComputedStyle(document.documentElement).getPropertyValue('--lvc').trim()||'#0f3d2b',bg=getComputedStyle(c).backgroundImage;
        if(1.05/(rel(v)+.05)<7||!bg.includes('gradient')||getComputedStyle(c).color!=='rgb(255, 255, 255)')out.push([mode,p.id,v,bg])}
      localStorage.removeItem('pcs_theme');applyTheme();return out}""",PR)
    check('live cards are a dark theme colour with white writing in every theme, light and dark',TH==[],TH)
    check('only live cards are',await g.evaluate("!document.querySelector('[data-p=res] .lv,[data-p=fx] .lv')&&[...document.querySelectorAll('[data-p=live] .pbc')].every(e=>e.classList.contains('lv'))"))
    R=await g.evaluate('window.__rest')
    check('nothing private is asked for',R and all(x=='clubIndex' or x.startswith('clubs/mkcc/live') or x.startswith('clubs/mkcc/matches') or x in ('clubs/mkcc/fixtures','clubs/mkcc/profile/pub/teams') for x in R),R)
    check('no live database connection is used',await g.evaluate('window.__rtdb')is False)
    keep=await g.evaluate("Object.keys(localStorage).filter(k=>k.startsWith('pcs_pub_')).map(k=>localStorage.getItem(k)).join()");check('the copy on the phone names nobody',keep and not any(n in keep for n in A+B),keep[:200])
    # 2. balls arrive by themselves, and only the last few are fetched
    ev=base()['clubs']['mkcc']['matches']['lv']['ev'];score=lambda:g.evaluate("document.querySelector('[data-p=live] .pbs b').textContent");s0=await score()
    await add(g,ev+[{'k':'ball','r':6,'t':NOW}]);await g.evaluate('__rest.length=0;pubTick()');await g.wait_for_timeout(300);s1=await score()
    check('a new ball shows without reloading',int(s1.split('/')[0])==int(s0.split('/')[0])+6,(s0,s1));R=await g.evaluate('__rest')
    check('only the last few balls were fetched',any('lv/ev?' in x and 'startAt' in x for x in R) and 'clubs/mkcc/matches/lv' not in R,R)
    await add(g,ev);await g.evaluate('pubTick()');await g.wait_for_timeout(300);check('an undone ball goes again',await score()==s0)
    await add(g,ev[:6]);await g.evaluate('pubTick()');await g.wait_for_timeout(300);w=await score();check('a long undo fetches the match again',int(w.split('/')[0])<int(s0.split('/')[0]),(s0,w))
    await add(g,ev);await g.evaluate('PB.m={};pubTick()');await g.wait_for_timeout(300)
    # 3. one match
    await g.click('[data-p=live] a.pbc');await g.wait_for_timeout(600);t=await txt(g);await shot(g,'02-match')
    check('match page opens with the live figures','Oxford 2nd XI' in t and 'Scorecard' in t and await g.query_selector('[data-a=pmtab].on[data-v=live]'),t[:300])
    check('no scoring buttons on it',not await g.query_selector('#wbody [data-a]'),await g.inner_html('#wbody'))
    await g.click('[data-a=pmtab][data-v=card]');t=await txt(g);check('scorecard names the players, as the scorecard always has',A[0].split()[1].upper() in t.upper(),t[:400]);await shot(g,'03-card')
    check('nothing to edit on it',not await g.query_selector('#wbody input,#wbody [data-a^=fix],#wbody [data-a=ed]'))
    for v in ['summary','hl']:await g.click(f'[data-a=pmtab][data-v={v}]');check('tab opens: '+v,len(await g.inner_text('#wbody'))>20)
    await g.route('**/youtube.com/**',lambda r:r.abort());await g.click('[data-a=pmvid]');await g.evaluate("document.querySelector('#pmvid iframe').dataset.same='1'")
    await add(g,ev+[{'k':'ball','r':4,'t':NOW}]);await g.evaluate('pubTick()');await g.wait_for_timeout(300)
    check('a new ball does not restart the video',await g.evaluate("!!document.querySelector('#pmvid iframe[data-same]')") and int((await g.inner_text('#pmsc .ws b')).split('-')[0])==int(s0.split('/')[0])+4)
    await g.click('[data-a=navback]');await g.wait_for_timeout(300);check('Back goes to the scores',await g.query_selector('[data-p=live] .pbc'))
    for h,n in [('#pm-mkcc.jr','a junior match'),('#pm-bcc.b1','a match of a club that is not open'),('#pm-scc.s1','a match of a suspended club'),('#pm-mkcc.nope','a match that does not exist')]:
      await at(g,h);t=await txt(g);check('not shown: '+n,'not public' in t and not await g.query_selector('#pubm'),t[:200])
    # 4. the club page
    await at(g,'#fc-mkcc',900);t=await txt(g);await shot(g,'04-club')
    check('club page: record, results, bio','Record' in t and 'Banbury 1st XI' in t and 'Friendly club' in t,t[:400])
    check('Follow asks to sign in, and no player is listed','Shared Player' not in t and await g.evaluate("document.querySelector('.fob').getAttribute('href')")=='#signin' and not await g.query_selector('[data-a=fotog]'))
    check('players were never asked for',not any(x.startswith('player') for x in await g.evaluate('__rest')))
    await g.click('#foclubpg a.fors');await g.wait_for_timeout(600);check('a result opens its scorecard',await g.query_selector('#pubm'))
    await at(g,'#fc-bcc');check('a club that is not open has no page','Closed Club' not in await txt(g))
    # 5. everything else still asks to sign in
    for h in ['#score','#users','#avail','#fines','#membership','#club','#profile','#following','#find','#fp-pc-akh123','#past-lv']:
      await at(g,h,150);t=await txt(g)
      if not await g.query_selector('#lf') or any(n in t for n in A+['Private Person']):check('sign-in needed for '+h,False,t[:200])
    check('sign-in needed for every other page',True)
    # 6. sign-in and sign-up
    await at(g,'#home');await g.click('.abar.out a[href="#signin"]');await g.wait_for_timeout(300);check('sign-in opens, with a way back',await g.query_selector('#lf') and await g.evaluate("document.querySelector('.ovh .bk').getAttribute('href')")=='#home')
    await g.fill('#le','p@x.org');await g.fill('#lp','secret1');await g.evaluate("sessionStorage.setItem('mockuid','uP')");await g.click('#lf button[type=submit]');await g.wait_for_timeout(1200)
    check('signing in turns the live connection on and leaves the public page',await g.evaluate('window.__rtdb')is True and not await g.query_selector('#pub'))
    g=await go('#signup');check('sign-up has the live connection',await g.evaluate('window.__rtdb')is True and await g.query_selector('.suopt'))
    g=await go(q='?join=mkcc');check('a join link still opens sign-up',await g.query_selector('#sf'))
    g=await go('#pm-mkcc.w',uid='uP');await g.wait_for_timeout(500);t=await txt(g);check('a shared match link works signed in','Banbury 1st XI' in t and not await g.query_selector('.outh'),t[:200])
    # 7. nothing to show, no signal
    g=await go(d=base(False));t=await txt(g);await shot(g,'05-none');check('no club open: says so and offers sign-in','No scores to show yet' in t and 'Create an account' in t and 'Milton Keynes' not in t,t[:300])
    g=await go(pre="localStorage.setItem('mockrestfail','1')");t=await txt(g);await shot(g,'06-offline');check('no signal: says so','Could not load the scores' in t,t[:300])
    await g.evaluate("localStorage.removeItem('mockrestfail')");await g.click('[data-a=pubref]');await g.wait_for_timeout(500);check('Try again works','Oxford 2nd XI' in await txt(g))
    d=base();lv=d['clubs']['mkcc']['matches']['lv']
    for e in lv['ev']:e['t']=NOW-2*864e5
    lv['created']=NOW-2*864e5;g=await go(d=d);check('a match left open days ago is not live','No match is live right now' in await txt(g))
    d=base();d['clubs']['mkcc']['live']['current']['matchId']='w';d['clubs']['mkcc']['matches']['w']['ev']=done([4,1],[1,0]);g=await go(d=d);t=await txt(g);check('a finished match moves to the results, once','No match is live' in t and t.count('Banbury 1st XI')==1,t)
    # the live connection is off on purpose here, which must not look like a lost signal (ah43's strip)
    g=await go();await g.wait_for_timeout(3600);check('no false "No signal" strip when signed out',await g.evaluate('window.__rtdb')is False and not await g.query_selector('#offn'))
    await g.evaluate('__net(false)');await g.wait_for_timeout(300);check('a real lost signal is still said',await g.query_selector('#offn'))
    await g.evaluate("__net(true);dispatchEvent(new Event('online'))");await g.wait_for_timeout(300);check('and the strip goes when the signal is back',not await g.query_selector('#offn'))
    # the swipe cards (1.32.1-ah54): rows, filters, a redraw that leaves the row where it is, innings break, winner, phone and mouse
    def many():
      d=base();c=d['clubs']['mkcc'];m=c['matches'];d['clubIndex']['bcc']['fol']=True;del m['q']
      for i,(o,f,s) in enumerate([('Oxford 1st XI',[1],[4,1]),('Bicester and North Oxford 2nd XI',[2,1],[1]),('Brackley 1st XI',[2],[1])]):m[f'w{i}']=mt(f'w{i}',9+7*i,'Milton Keynes CC 1st XI',o,done(f,s,9+7*i))
      for i in range(6):c['fixtures'][f'x{i}']=dict(c['fixtures']['f1'],date=day(10+i),opp=f'Opponent {i}')
      c['fixtures']['f1']['date']=day(0)
      c['live']['ch2']={'matchId':'l2'};m['l2']=mt('l2',0,'Milton Keynes CC 1st XI','Brackley 1st XI',overs(12,[4,1])+[{'k':'inn','t':NOW}]);return d
    left="k=>document.querySelector(`[data-p=${k}] .pbrow`).scrollLeft"
    g=await go(d=many());t=await txt(g);await shot(g,'07-cards')
    n=await g.evaluate("['live','res','fx'].map(k=>document.querySelectorAll(`[data-p=${k}] .pbrow>.pbc`).length)");check('live, results and fixtures are each a row of cards',n==[3,4,9],n)
    sz=await g.evaluate("['live','res','fx'].map(k=>new Set([...document.querySelectorAll(`[data-p=${k}] .pbc`)].map(e=>Math.round(e.offsetWidth)+'x'+Math.round(e.offsetHeight))).size)");check('cards in a row are the same size',sz==[1,1,1],sz)
    check('innings break says what is needed','Innings break' in t and 'Brackley 1st XI need 31 to win' in t,t[:600]);check('a match today says Today','Today' in t)
    w=await g.evaluate("[...document.querySelectorAll('[data-p=res] .pbc')].map(c=>[c.querySelector('.pbl:not(.dim)>span:nth-child(2)').textContent,c.querySelectorAll('.dim').length,c.querySelector('.pbf').textContent])");check('the winner stands out on every result',all(x[1]==1 and x[2].startswith(x[0]) for x in w),w)
    check('a mouse gets arrows, no dots',await g.is_visible('[data-p=res] .pbar') and not await g.is_visible('[data-p=res] .pbdots'))
    await g.click('[data-p=res] .pbar[data-v="1"]');await g.wait_for_timeout(900);x0=await g.evaluate(left,'res');check('the arrow moves the row',x0>100,x0)
    d=many();d['clubs']['mkcc']['matches']['lv']['ev'].append({'k':'ball','r':6,'t':NOW});await g.evaluate("k=>{document.querySelector(`[data-p=${k}] .pbrow`).scrollLeft=330}",'live');await g.wait_for_timeout(500);y0=await g.evaluate(left,'live')
    await g.evaluate("d=>localStorage.setItem('mockdb',d)",json.dumps(d));await g.evaluate('pubTick()');await g.wait_for_timeout(500);t2=await txt(g);y1=await g.evaluate(left,'live')
    check('a new ball leaves both rows where they were',t2!=t and y0>100 and abs(y1-y0)<3 and abs(await g.evaluate(left,'res')-x0)<3,(y0,y1,x0))
    await g.click('.pbchips [data-v=res]');t=await txt(g);check('Results shows only results, as a grid',await g.query_selector('[data-p=res] .pbgrid') and 'Live Now' not in t and 'Coming Up' not in t and 'Brackley' in t,t[:300])
    await g.click('.pbchips [data-v="c:bcc"]');t=await txt(g);check('a club shows only its own matches','Closed Club' in t and 'Oxford' not in t and 'Banbury' not in t,t[:400])
    await g.click('.pbchips [data-v=""]');await g.click('[data-p=fx] [data-a=pubf]');n=await g.evaluate("document.querySelectorAll('[data-p=fx] .pbgrid>.pbc').length");check('See all shows every fixture',n==9,n)
    c=await b.new_context(viewport={'width':390,'height':844},has_touch=True,is_mobile=True);g=await c.new_page();g.on('pageerror',lambda e:errs.append(str(e)));await g.goto(U+'#privacy')
    await g.evaluate("d=>{localStorage.setItem('mockclubs','1');localStorage.setItem('mockdb',d);localStorage.setItem('mockrole','x');sessionStorage.setItem('mockout','1')}",json.dumps(many()));await g.goto('about:blank');await g.goto(U+'#home');await g.wait_for_timeout(900)
    dots="[...document.querySelectorAll('[data-p=res] .pbdots i')].map(x=>+x.classList.contains('on'))";d0=await g.evaluate(dots);await g.evaluate("document.querySelector('[data-p=res] .pbrow').scrollLeft=9999");await g.wait_for_timeout(600);d1=await g.evaluate(dots)
    check('a phone gets dots that follow the swipe, no arrows',d0==[1,0,0,0] and d1==[0,0,0,1] and not await g.is_visible('[data-p=res] .pbar'),(d0,d1));await c.close()
    # 8. layout
    bad=[]
    for vp in [(360,740),(820,1180),(1440,900)]:
      for mode in ['light','dark']:
        g=await go(vp=vp,mode=mode,d=many())
        for x in await g.evaluate(CHECK,{'tap':40,'contrast':True}):bad.append((vp[0],mode,'#home, many cards',x))
        g=await go(vp=vp,mode=mode)
        for h in ['#home','#pm-mkcc.lv','#pm-mkcc.w','#fc-mkcc']:
          await at(g,h,600)
          for x in await g.evaluate(CHECK,{'tap':40,'contrast':True}):bad.append((vp[0],mode,h,x))
          if (mode=='light')==(vp[0]!=820):await shot(g,f'l-{vp[0]}-{h[1:]}')
        await g.context.close()
    check('layout, tap size and contrast on every size',not bad,'\n'+'\n'.join(map(str,bad[:40])))
    await b.close()
  print(sum(c for _,c in ok),'of',len(ok),'passed');print(errs)
  assert all(c for _,c in ok) and not errs
asyncio.run(main())

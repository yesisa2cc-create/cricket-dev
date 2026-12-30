"""Home tiles (1.32.1-ah26): slim greeting; one full-colour tile (live match with score ring, else countdown with availability);
scoring lock respected; tiles added, swapped, moved, resized and removed, saved to prefs/<uid>.htiles; old-Safari colour fallback."""
import asyncio,json,os,pathlib,datetime
from playwright.async_api import async_playwright
HERE=pathlib.Path(__file__).resolve().parent
U=(HERE/'_build'/'index.html').as_uri()
CHROME=os.environ.get('CHROME','/usr/bin/google-chrome')
os.chdir(HERE/'_build')
fails=[]
def chk(n,ok,extra=''):
  print(n,bool(ok),extra)
  if not ok:fails.append(n)
PK=['score','stream','squad','fixtures','media','settings','finesSee','finesEdit','availAll','users','clear']
day=lambda n:(datetime.date.today()+datetime.timedelta(days=n)).isoformat()
NOW=int(datetime.datetime.now().timestamp()*1000)
A=['A Khan','B Ford','C Shah','D Lee','E Cole','F Roy','G Nash','H Bell','I Dar','J King','K Moss']
B=['L Hunt','M Webb','N Price','O Grant','P Stone','Q Ali','R Tate','S Holt','T Lane','U Beck','J Carter']
def overs(n,runs,out=()):
  """n balls: runs cycles through the list; the bowler changes every over; out = balls that are wickets"""
  ev=[{'k':'bat','s':'st','p':0},{'k':'bat','s':'ns','p':1}];nxt=2;st,ns=0,1
  for i in range(n):
    if i%6==0:ev.append({'k':'bowl','p':10 if (i//6)%2==0 else 9})
    if i in out:ev.append({'k':'ball','r':0,'w':{'p':st,'how':'bowled'}});ev.append({'k':'bat','s':'st' ,'p':nxt});st=nxt;nxt+=1
    else:
      r=runs[i%len(runs)];ev.append({'k':'ball','r':r})
      if r%2:st,ns=ns,st
    if i%6==5:st,ns=ns,st
  for e in ev:e['t']=NOW
  return ev
def match(id,o,ev,**k):
  return dict({'id':id,'title':k.pop('title','2nd XI v Banbury'),'created':NOW-k.pop('ago',0),'overs':o,'batFirst':1,'wdR':1,'nbR':1,'freeHit':True,'ev':ev,
   'teams':[{'name':'Milton Keynes CC 2nd XI','short':'MKCC','col':'#0b4169','players':A},{'name':'Banbury 2nd XI','short':'BAN','col':'#7a1f2b','players':B}]},**k)
LIVE=match('ml',10,overs(60,[1,0,2,1,0,4])+[{'k':'inn'}]+overs(39,[1,2,0,1,4,0],(8,20)))
DONE=match('md',2,overs(12,[1,0,0,1])+[{'k':'inn'}]+overs(12,[4,1]),title='2nd XI v Bicester',ago=864e5*7)
BASE={'club':{'main':{'name':'Milton Keynes CC','short':'MKCC','teams':['1st XI','2nd XI'],'members':[{'id':'m1','name':'Ahsan Rana','team':'0'},{'id':'m2','name':'Ben Ford','team':'1'}]}},
 'roles':{'admin':{'name':'Admin','o':1,'p':{k:True for k in PK}},'player':{'name':'Player','o':3,'p':{k:False for k in PK}}},
 'users':{'u1':{'email':'me@test.com','r':'admin','mid':'m1'},'u2':{'email':'pl@test.com','r':'player','mid':'m2'}},
 'fixtures':{'f%d'%i:{'date':day(d),'time':'13:00','team':t,'venue':v,'opp':o} for i,(d,t,v,o) in enumerate([(114,'2nd XI','Home','Bicester'),(121,'1st XI','Away','Banbury'),(128,'2nd XI','Home','Oxford')])}}
def db(live=False,done=False,lock=None,**k):
  d=json.loads(json.dumps(BASE));d.update(k);ms={}
  if done:ms['md']=DONE
  if live:ms['ml']=LIVE;d['live']={'current':{'matchId':'ml'},'ch2':{'matchId':'ml'}}
  if ms:d['matches']=ms
  if lock:d['locks']={'ml':lock}
  return d
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=CHROME);errs=[]
    async def pg(d,w=1024,h=768,mode='dark',role=None,force=False):
      if role=='master-self':role=None
      c=await b.new_context(viewport={'width':w,'height':h});g=await c.new_page();g.on('pageerror',lambda e:errs.append(str(e)))
      if force:await g.add_init_script('window.__FORCE_CSSFIX__=1')
      await g.goto(U+'#home')
      await g.evaluate("([d,m,r])=>{localStorage.clear();sessionStorage.clear();localStorage.setItem('mockdb',d);localStorage.setItem('pcs_theme',JSON.stringify({mode:m}));if(r){sessionStorage.setItem('mockuid','u2');sessionStorage.setItem('mockemail','pl@test.com');localStorage.setItem('mockrole',r)}sessionStorage.setItem('pcs_wx',JSON.stringify({t:12,c:3,w:15,day:true,src:'ground',at:Date.now()}))}",[json.dumps(d),mode,role])
      await g.reload();await g.wait_for_timeout(900);return g
    tiles="[...document.querySelectorAll('[data-tile]')].map(x=>x.dataset.tile+(x.classList.contains('full')?'*':'')).join(',')"
    txt=lambda g,s:g.evaluate("s=>{const e=document.querySelector(s);return e?e.innerText||e.textContent:''}",s)
    over="document.documentElement.scrollWidth-innerWidth"
    # no match on
    g=await pg(db())
    t=await txt(g,'#dlive')
    chk('no match: countdown with availability',all(x in t for x in ['114','days','Bicester','Yes (H)','Back-up','New Match']),t[:120])
    chk('empty Recent Results is hidden, Next Fixture is the big tile',await g.evaluate(tiles)=='favs*,soon*,glance*,more*',await g.evaluate(tiles))
    await g.click('#dnext [data-a=dav][data-v=yes]');await g.wait_for_timeout(400)
    chk('Yes on the big tile saves',(await g.evaluate("JSON.parse(localStorage.getItem('mockdb')).avail.f0.m1.v"))=='yes')
    # change tiles
    await g.click('[data-a=hted] >> nth=-1');await g.wait_for_timeout(300)
    chk('the tile editor opens',await g.evaluate("document.querySelectorAll('#htedit .htrow').length")==7)
    await g.select_option('#htswap5','who');await g.wait_for_timeout(300)
    chk('swap At a Glance for Who\'s Available',await g.evaluate(tiles)=='favs*,soon*,who*,more*',await g.evaluate(tiles))
    await g.click('[data-a=htadd][data-v=glance]');await g.wait_for_timeout(300)
    chk('Who\'s Available counts the answers',(await txt(g,'#dwho')).replace('\n',' ').find('1 Yes')>=0,await txt(g,'#dwho'))
    await g.click('[data-a=htmv][data-v="7"][data-d="-1"]');await g.wait_for_timeout(300)
    await g.click('[data-a=htdel][data-v="7"]');await g.wait_for_timeout(300)
    await g.click('[data-a=htsz][data-v="5"]');await g.wait_for_timeout(300)
    chk('move, remove and wide work',await g.evaluate(tiles)=='favs*,soon,who,glance*',await g.evaluate(tiles))
    pr=await g.evaluate("JSON.parse(localStorage.getItem('mockdb')).prefs.u1")
    chk('saved to the account',json.loads(pr['htiles'])==['next:h','favs:f','res:h','soon:h','news:f','who:h','glance:h'],pr)
    chk('untouched favourites stay the suggestions',pr['favs']=='null' and 'New Match' in await txt(g,'#homefavs'),pr['favs'])
    await g.screenshot(path='home_edit.png',full_page=True)
    await g.evaluate("Object.keys(localStorage).filter(k=>k.startsWith('pcs_favs')).forEach(k=>localStorage.removeItem(k))")
    await g.reload();await g.wait_for_timeout(900)
    chk('still there on another phone',await g.evaluate(tiles)=='favs*,soon,who,glance*' and 'Fixtures' in await txt(g,'#homefavs'),await g.evaluate(tiles))
    await g.click('[data-a=hted] >> nth=-1');await g.click('[data-a=htdef]');await g.wait_for_timeout(300)
    chk('back to the usual tiles',await g.evaluate(tiles)=='favs*,soon*,glance*,more*');await g.context.close()
    # the order Ahsan asked for (24 Dec): countdown with availability, favourites, results beside what's coming up, the club lower down
    g=await pg(db(done=True))
    chk('results and availability sit side by side above At a Glance',await g.evaluate(tiles)=='favs*,res,soon,glance*,more*',await g.evaluate(tiles))
    chk('Coming Up leaves out the match in the big tile','Bicester' not in await txt(g,'#dsoon') and 'Banbury' in await txt(g,'#dsoon'),await txt(g,'#dsoon'))
    chk('At a Glance is four figures',await g.evaluate("document.querySelectorAll('#dglance .dkp>div').length")==4);await g.context.close()
    # nobody linked to the squad yet
    d=db();del d['users']['u1']['mid'];d['settings']={'master':{'ok':1}}
    g=await pg(d,role='master-self')
    chk('Master not linked yet: asked to pick their name in the big tile',await g.evaluate("document.querySelectorAll('#dnext #davme option').length")==3,await txt(g,'#dlive'))
    await g.screenshot(path='home_unlinked.png')
    await g.select_option('#davme','m1');await g.wait_for_timeout(500)
    chk('then the four answers appear',await g.evaluate("document.querySelectorAll('#dnext [data-a=dav]').length")==4,await txt(g,'#dlive'));await g.context.close()
    # live match
    g=await pg(db(live=True,done=True));t=await txt(g,'#dlive')
    st=await g.evaluate("(()=>{const m=JSON.parse(localStorage.getItem('mockdb')).matches.ml,s=compute(m),I=s.cur;return {r:I.runs,w:I.w,t:s.target,l:I.maxOv*6-I.lb,b:[I.st,I.ns].map(p=>m.teams[0].players[p])}})()")
    tx=await g.evaluate("document.querySelector('#dlive').textContent")
    chk('live: score, runs needed, both batters, bowler, this over',all(x in tx for x in [f"{st['r']}/{st['w']}",str(st['t']-st['r']),f"from {st['l']} balls",*st['b'],'J Carter','This over']),st)
    chk('live: next fixture and results sit beside the score',await g.evaluate("[...document.querySelectorAll('.hmside [data-tile]')].map(x=>x.dataset.tile).join()")=='next,res',await g.evaluate(tiles))
    chk('result marked as a win',await g.evaluate("document.querySelector('#dres .hrs i').className")=='w',await txt(g,'#dres'))
    chk('only the stage with the live match has the full colour',await g.evaluate("(()=>{const c=s=>getComputedStyle(document.querySelector(s));return !!document.querySelector('.hst>#dlive')&&c('.hst').backgroundImage.includes('linear')&&c('#dres').backgroundImage==='none'&&c('#dglance').backgroundImage==='none'})()"))
    chk('no lock: Resume scoring','Resume scoring' in t);await g.context.close()
    L={'uid':'u9','name':'Hassan','email':'h@x','at':NOW}
    g=await pg(db(live=True,lock=L));t=await txt(g,'#dlive')
    chk('someone else scoring: says who, no Resume scoring','Being scored on another phone by Hassan' in t and 'Follow scoring' in t and 'Take over scoring' in t and 'Resume' not in t,t[-90:])
    await g.click('#dlive .go');await g.wait_for_timeout(500)
    chk('it opens the existing locked view with Take over',await g.evaluate("!!document.querySelector('[data-a=locktake]')"));await g.context.close()
    g=await pg(db(live=True,lock=dict(L,at=NOW-46*60000)));chk('stale lock (45 min) frees scoring','Resume scoring' in await txt(g,'#dlive'));await g.context.close()
    g=await pg(db(live=True,lock=L),role='player');t=await txt(g,'#dlive')
    chk('player: no scoring button or lock note','scoring' not in t and 'Being scored' not in t and 'Scorecard' in t,t[-60:]);await g.context.close()
    # sizes, light and dark, and the older-Safari fallback
    for w,h in [(360,740),(390,844),(768,1024),(1024,768),(1440,900)]:
      for mode in ['dark','light']:
        for live in [True,False]:
          g=await pg(db(live=live,done=True),w,h,mode)
          bad=await g.evaluate("[...document.querySelectorAll('.dash *')].filter(e=>!e.closest('svg')&&e.clientWidth&&e.scrollWidth>e.clientWidth+2&&getComputedStyle(e).display!=='inline').map(e=>e.className+':'+e.textContent.slice(0,30))")
          chk(f'{w} {mode} {"live" if live else "idle"}: fits',await g.evaluate(over)<=0 and not bad,bad)
          await g.screenshot(path=f'home_{w}_{mode}_{"live" if live else "idle"}.png',full_page=True)
          if w==1024:
            q="['#dlive','#dlive .go','#homefavs','#dglance','.hello','.hring .fg'].map(s=>{const e=document.querySelector(s);if(!e)return '';const c=getComputedStyle(e);return [c.color,c.backgroundColor,c.stroke].join()})"
            a=await g.evaluate(q);f=await pg(db(live=live,done=True),w,h,mode,force=True);z=await f.evaluate(q)
            import re
            num=lambda L:[float(x) for x in re.findall(r'[\d.]+',' '.join(L).replace('color(srgb','('))]
            chk('older Safari fallback: same colours (%s)'%mode,len(num(a))==len(num(z)) and all(abs(x-y)<=3 for x,y in zip(num(a),num(z))),(a,z) if a!=z else '')
            await f.context.close()
          await g.context.close()
    print('FAILED:',', '.join(fails) or 'none')
    print('page errors',errs);await b.close()
asyncio.run(main())

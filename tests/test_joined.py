"""The pieces built apart on 27 December, working together (1.32.1-ah48): one service worker, no late notices for balls scored with no signal,
a notice from another of my clubs, signing out of notifications in every club, both cards in Account Settings, and the Gmail never on Live."""
import asyncio,functools,http.server,json,os,pathlib,threading,time
from playwright.async_api import async_playwright
HERE=pathlib.Path(__file__).resolve().parent;B=HERE/'_build'
CHROME=os.environ.get('CHROME','/usr/bin/google-chrome')
class H(http.server.SimpleHTTPRequestHandler):
  def log_message(self,*a):pass
  def translate_path(self,p):  # privacy.html comes from the repository, at a Dev-like and a Live-like address
    return str(HERE.parent/'privacy.html') if p.endswith('/privacy.html') else super().translate_path(p)
srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(H,directory=str(B)));threading.Thread(target=srv.serve_forever,daemon=True).start()
O='http://127.0.0.1:%d'%srv.server_port;U=O+'/index.html'
NOW=int(time.time()*1000);fails=[]
def chk(n,ok,x=''):
  print('PASS' if ok else 'FAIL',n,'' if ok else x)
  if not ok:fails.append(n)
R={'admin':{'name':'Admin','o':1,'p':{'users':True,'score':True,'fixtures':True}},'player':{'name':'Player','o':3,'p':{'score':True}}}
N1=['A Khan','B Ford','C Shah','D Lee'];N2=['L Hunt','M Webb','N Price','O Grant']
def mt(i,t):return {'id':i,'title':'','created':NOW-1000,'overs':20,'batFirst':0,'wdR':1,'nbR':1,'freeHit':True,'pn':True,'ev':[{'k':'bat','s':'st','p':0},{'k':'bat','s':'ns','p':1},{'k':'bowl','p':3}],
  'teams':[{'name':t,'short':'US','col':'#0b4169','players':N1},{'name':'Banbury','short':'BAN','col':'#7a1f2b','players':N2}]}
def club(n,mid,dev):return {'roles':R,'users':{'uP':{'email':'p@x.org','r':'player','mid':'m1','name':'A Khan'}},'club':{'main':{'name':n,'short':n[:4],'teams':['1st XI'],'members':[{'id':'m1','name':'A Khan','team':'0'}]}},
  'matches':{mid:mt(mid,n+' 1st XI')},'live':{'current':{'matchId':mid},'ch2':{'matchId':mid}},'push':{'uP':{'start':True,'wkt':True,'res':True,'avail':True,'d':{dev:{'t':'x'*30,'k':'web','at':1},'tablet':{'t':'y'*30,'k':'web','at':1}}}}}
def base():return {'pushinfo':{'at':NOW},'clubIndex':{c:{'name':n,'short':n[:4],'by':'uO','status':'active','at':1} for c,n in (('mkcc','Milton Keynes CC'),('bcc','Bletchley Town CC'))},
  'clubs':{'mkcc':club('Milton Keynes CC','mm','phone1'),'bcc':club('Bletchley Town CC','bb','phone1')},'members':{'uP':{'c':'mkcc','l':{'mkcc':1,'bcc':1},'at':1}}}
# Firebase's own messaging part can't run on the made-up database, so it is made up too, as in test_notifications.py
FAKE="firebase.messaging=()=>({getToken:async()=>'fake-address-of-this-phone-0001'})"
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=CHROME);errs=[]
    async def go(h='#home',d=None,extra=''):
      c=await b.new_context(viewport={'width':390,'height':844});await c.route('**/firebase-messaging-compat.js',lambda r:r.fulfill(body=FAKE,content_type='text/javascript'));g=await c.new_page();g.set_default_timeout(8000);g.on('pageerror',lambda e:errs.append(str(e)))
      await g.goto(U+'#privacy')
      await g.evaluate("""([d,x])=>{localStorage.clear();sessionStorage.clear();localStorage.setItem('mockclubs','1');localStorage.setItem('mockdb',d);localStorage.setItem('mockrole','x');localStorage.setItem('pcs_pn_dev','phone1');
        localStorage.setItem('pcs_pn_day','x');sessionStorage.setItem('mockuid','uP');sessionStorage.setItem('mockemail','p@x.org');if(x)eval(x)}""",[json.dumps(d or base()),extra])
      await g.goto('about:blank');await g.goto(U+h);await g.wait_for_timeout(1500);return g
    DB=lambda g,q:g.evaluate("p=>p.split('/').reduce((o,k)=>o==null?null:o[k]??null,JSON.parse(localStorage.getItem('mockdb')))",q)
    txt=lambda g:g.evaluate("document.querySelector('#app').innerText")
    push=lambda g,e:g.evaluate("async e=>{push(e);await new Promise(r=>setTimeout(r,400))}",e)
    W=lambda n:{'k':'ball','r':0,'w':{'p':n,'how':'bowled'}}
    # one service worker, with both jobs
    g=await go('#account');t=await txt(g);chk('Account Settings has notifications, blocked people and Delete my account',await g.query_selector('#pncard') and await g.query_selector('#delcard') and 'lock' in t,t[-900:])
    r=await g.evaluate("(async()=>{const a=await swReg(),b=await swReg(),L=await navigator.serviceWorker.getRegistrations();return {n:L.length,same:a===b,url:a.active&&a.active.scriptURL}})()")
    chk('one service worker, and notifications use it',r['n']==1 and r['same'] and r['url'].endswith('/sw.js'),r)
    c=await g.context.new_cdp_session(g);ids=[];c.on('ServiceWorker.workerRegistrationUpdated',lambda e:ids.extend(x['registrationId'] for x in e['registrations']));await c.send('ServiceWorker.enable');await g.wait_for_timeout(500)
    await g.context.grant_permissions(['notifications'],origin=O)
    await c.send('ServiceWorker.deliverPushMessage',{'origin':O,'registrationId':ids[-1],'data':json.dumps({'data':{'t':'Wicket!','b':'40-3','u':'#pn-bcc__past-bb','g':'m-bb'}})});await g.wait_for_timeout(600)
    L=await g.evaluate("navigator.serviceWorker.ready.then(r=>r.getNotifications()).then(L=>L.map(n=>n.title+' '+n.data.u))");chk('sw.js shows a notice, with the page of the club it came from',L==['Wicket! #pn-bcc__past-bb'],L)
    chk('and keeps the page for no signal',await g.evaluate("(async()=>{for(const k of await caches.keys())if(k.startsWith('pavilion|'))return (await (await caches.open(k)).keys()).length>0;return false})()"))
    # tapping a notice from my other club, and from this one
    await g.evaluate("location.hash='#pn-bcc__past-bb'");await g.wait_for_timeout(3000)
    chk('a notice from my other club opens that club, at the match',await g.evaluate("location.hash")=='#past-bb' and 'Bletchley Town CC 1st XI' in await txt(g),await g.evaluate("location.hash")+(await txt(g))[:200]);chk('and that is now my open club',await DB(g,'members/uP/c')=='bcc')
    await g.evaluate("location.hash='#pn-bcc__past-bb'");await g.wait_for_timeout(700);chk('from this club: straight there',await g.evaluate("location.hash")=='#past-bb')
    for h in ['#pn-nope__past-x','#pn-%3Cb%3E']:
      await g.evaluate("h=>{location.hash=h}",h);await g.wait_for_timeout(600);chk('a notice that is not from my clubs goes Home '+h,await g.evaluate("location.hash")=='#home',await g.evaluate("location.hash"))
    # no signal: nothing late, and no club switch while balls wait
    g=await go('#score');await push(g,{'k':'ball','r':1});q=await DB(g,'pushq') or {};chk('with signal: match started goes out',list(q)==['mm-s'] and q['mm-s']['c']=='mkcc',q)
    await g.evaluate("__net(false)");await g.wait_for_timeout(3600);await push(g,W(0));chk('no signal: the ball is kept',await g.evaluate("outCount()")==1)
    await g.evaluate("location.hash='#pn-bcc__past-bb'");await g.wait_for_timeout(500);chk('no signal: a notice from another club waits',await g.evaluate("location.hash")=='#home')
    await g.evaluate("__net(true)");await g.wait_for_timeout(2500);ev=await DB(g,'clubs/mkcc/matches/mm/ev');q=await DB(g,'pushq') or {}
    chk('back online: the ball is in, once',len([e for e in ev if e['k']=='ball'])==2 and await g.evaluate("outCount()")==0,ev);chk('and no late notice for that wicket',list(q)==['mm-s'],q)
    await g.evaluate("location.hash='#score'");await g.wait_for_timeout(500);await push(g,{'k':'bat','s':'st','p':2});await push(g,W(2));q=await DB(g,'pushq') or {};chk('the next wicket goes out as usual','mm-w0-2' in q,q)
    # signing out: this phone goes in both clubs, my tablet stays
    g=await go('#account');await g.click('#account [data-a=signout]');await g.wait_for_timeout(900)
    d=[[k for k,v in (await DB(g,f'clubs/{x}/push/uP/d') or {}).items() if v] for x in ('mkcc','bcc')];chk('signing out turns this phone off in every club',d==[['tablet'],['tablet']],d)
    # privacy.html: the Gmail on Dev only
    g=await (await b.new_context()).new_page()
    await g.goto(O+'/cricket-dev/privacy.html');chk('privacy.html on Dev has the address',await g.locator('a[href^=mailto]').count()==2)
    for x in ['/cricket/privacy.html','/privacy.html']:
      await g.goto(O+x);t=await g.evaluate("document.body.innerText");chk('never at '+x,'@' not in t and "Contact: your club's admins" in t,t)
    await b.close();print('FAILED:',', '.join(fails) or 'none');print(errs)
asyncio.run(main())

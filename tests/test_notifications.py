"""Phone notifications (1.32.1-ah45): turning them on and off, the four switches, what the scorer's phone leaves for the sender after each ball,
undo, the captain's Ask button, and the service worker showing a notice and opening the right page. Firebase's messaging part is made up."""
import asyncio,datetime,functools,http.server,json,os,pathlib,threading
from playwright.async_api import async_playwright
HERE=pathlib.Path(__file__).resolve().parent;B=HERE/'_build'
CHROME=os.environ.get('CHROME','/usr/bin/google-chrome')
class H(http.server.SimpleHTTPRequestHandler):
  def log_message(self,*a):pass
srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(H,directory=str(B)));threading.Thread(target=srv.serve_forever,daemon=True).start()
U='http://127.0.0.1:%d/index.html'%srv.server_port
fails=[]
def chk(n,ok,extra=''):
  print(n,bool(ok),extra)
  if not ok:fails.append(n)
day=lambda n:(datetime.date.today()+datetime.timedelta(days=n)).isoformat()
A=['A Khan','B Ford','C Shah','D Lee'];BB=['L Hunt','M Webb','N Price','O Grant']
def db(info=True,r='admin',**m):
  d={'club':{'main':{'name':'Milton Keynes CC','short':'MKCC','teams':['1st XI','2nd XI'],'members':[{'id':'m%d'%i,'name':'Player %s'%chr(64+i),'team':'0'} for i in range(1,6)]}},
   'users':{'u1':{'email':'me@test.com','r':r,'mid':'m1'}},'avail':{'f1':{'m2':{'v':'yes','at':1}}},
   'fixtures':{'f1':{'date':day(0),'time':'13:00','team':'1st XI','venue':'Home','opp':'Banbury'}},
   'matches':{'mm':dict({'id':'mm','title':'','created':int(datetime.datetime.now().timestamp()*1000),'overs':20,'batFirst':0,'wdR':1,'nbR':1,'freeHit':True,'pn':True,'ev':[{'k':'bat','s':'st','p':0},{'k':'bat','s':'ns','p':1},{'k':'bowl','p':3}],
     'teams':[{'name':'MKCC 1st XI','short':'MKCC','col':'#0b4169','players':A},{'name':'Banbury','short':'BAN','col':'#7a1f2b','players':BB}]},**m)},
   'live':{'current':{'matchId':'mm'},'ch2':{'matchId':'mm'}}}
  if info:d['pushinfo']={'at':1}
  return d
FAKE="""firebase.messaging=()=>({getToken:async o=>{window.__reg=!!(o.serviceWorkerRegistration&&o.serviceWorkerRegistration.active!==undefined);return localStorage.getItem('faketok')||'fake-address-of-this-phone-0001'}})"""
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=CHROME);errs=[]
    ctx=await b.new_context(viewport={'width':400,'height':860},permissions=['notifications']);await ctx.grant_permissions(['notifications'],origin=U.rsplit('/',1)[0])
    await ctx.route('**/firebase-messaging-compat.js',lambda r:r.fulfill(body=FAKE,content_type='text/javascript'))
    pg=await ctx.new_page();pg.on('pageerror',lambda e:errs.append(str(e)))
    DB=lambda path:pg.evaluate("p=>p.split('/').reduce((o,k)=>o==null?null:o[k]??null,JSON.parse(localStorage.getItem('mockdb'),(k,v)=>v===null?undefined:v))",path)
    async def start(d,h='#account',role=None):
      await pg.goto(U+'#home')
      await pg.evaluate("([d,r])=>{const v=localStorage.getItem('pcs_dev');localStorage.clear();sessionStorage.clear();if(v)localStorage.setItem('pcs_dev',v);localStorage.setItem('mockdb',d);if(r)localStorage.setItem('mockrole',r)}",[json.dumps(d),role])
      await pg.goto(U+h);await pg.reload();await pg.wait_for_timeout(1200)
    card=lambda:pg.evaluate("(document.querySelector('#pncard')||{innerText:''}).innerText")
    await start(db(info=False));t=await card();chk('no sender yet: a Master is told, with no button',"hasn't been set up" in t and not await pg.query_selector('[data-a=pnon]'))
    await start(db(info=False,r='player'),role='x');chk('no sender yet: a player sees nothing',not await card())
    await start(db(r='player'),role='x');t=await card();chk('offered, and no switches before it is on','Turn on for this device' in t and not await pg.query_selector('[data-pn]'))
    chk("Firebase's messaging part isn't fetched until asked for",not await pg.evaluate("!!firebase.messaging"))
    await pg.click('[data-a=pnon]');await pg.wait_for_timeout(1200)
    me=await DB('push/u1');dv=list(me['d'].values());chk('turned on: four switches on, one device',me['start'] and me['wkt'] and me['res'] and me['avail'] and len(dv)==1 and dv[0]['k']=='web' and 'm' not in me,json.dumps(me));chk('through the app\'s own service worker',await pg.evaluate("window.__reg===true"))
    await pg.click('[data-pn=wkt]');await pg.wait_for_timeout(200);chk('one switch off, the rest stay',(await DB('push/u1/wkt')) is False and (await DB('push/u1/res')) is True)
    await pg.reload();await pg.wait_for_timeout(1200);chk('remembered',await pg.evaluate("[...document.querySelectorAll('[data-pn]')].map(x=>+x.checked).join('')")=='10111')
    await pg.click('[data-a=pntest]');await pg.wait_for_timeout(200);q=await DB('pushq/test-u1');chk('a test goes in the queue, to me',q and q['by']=='u1' and q['c']=='mkcc',json.dumps(q))
    w=await pg.evaluate("[...document.querySelectorAll('#pncard button,#pncard label')].every(e=>e.getBoundingClientRect().height>=44&&e.getBoundingClientRect().right<=innerWidth)");chk('big enough to tap, inside the screen',w)
    await pg.screenshot(path=str(B/'notifications.png'),full_page=True)
    # a new address is picked up the next day
    await pg.evaluate("localStorage.setItem('faketok','a-new-address-of-this-phone-0002');localStorage.setItem('pcs_pn_day','2020-01-01')");await pg.reload();await pg.wait_for_timeout(1500)
    chk('a changed address is updated',list((await DB('push/u1/d')).values())[0]['t'].startswith('a-new'))
    await pg.evaluate("(async()=>{const d=JSON.parse(localStorage.getItem('mockdb'));d.push.u1.d.other={t:'another-phone-of-mine-000003',k:'web',at:1};localStorage.setItem('mockdb',JSON.stringify(d))})()");await pg.reload();await pg.wait_for_timeout(1000)
    chk('says another device is on too','and 1 more' in await card());await pg.click('[data-a=pnoff]');await pg.wait_for_timeout(500)
    d=await DB('push/u1');chk('off here: only this device goes',list(d['d'])==['other'] and 'not this one' in await card())
    await pg.click('[data-a=pnon]');await pg.wait_for_timeout(800);chk('on again keeps my switches',(await DB('push/u1/wkt')) is False and len(await DB('push/u1/d'))==2)
    await pg.click('#account [data-a=signout]');await pg.wait_for_timeout(700);chk('signing out turns this device off',list((await DB('push/u1/d')))==['other'])
    # iPhone in Safari
    ip=await b.new_context(user_agent='Mozilla/5.0 (iPhone; CPU iPhone OS 26_0 like Mac OS X) AppleWebKit/605 Safari/604',viewport={'width':390,'height':800});g=await ip.new_page();await g.goto(U)
    await g.evaluate("d=>{localStorage.setItem('mockdb',d);localStorage.setItem('mockrole','x')}",json.dumps(db(r='player')));await g.goto(U+'#account');await g.reload();await g.wait_for_timeout(1200)
    chk('iPhone in Safari: told to add it to the Home Screen',await g.evaluate("/Add to Home Screen/.test(document.querySelector('#pncard').innerText)&&!document.querySelector('[data-a=pnon]')"));await ip.close()
    # the scorer's phone
    push=lambda e:pg.evaluate("e=>push(e)",e)
    async def bowl(e):await push(e);await pg.wait_for_timeout(120)
    async def Q():return await DB('pushq') or {}
    await start(db(),'#score');chk('scoring page is up',await pg.evaluate("typeof push==='function'"))
    await bowl({'k':'ball','r':1});q=await Q();chk('first ball: match started',list(q)==['mm-s'] and q['mm-s']['t']=='MKCC 1st XI v Banbury' and 'MKCC 1st XI are batting' in q['mm-s']['b'],json.dumps(q))
    await bowl({'k':'ball','r':1});chk('second ball: nothing new',len(await Q())==1)
    await bowl({'k':'ball','r':0,'w':{'p':0,'how':'bowled'}});q=await Q();x=q.get('mm-w0-1',{});chk('a wicket, with name, figures and score',x.get('t')=='Wicket! A Khan b O Grant 1 (2)' and x.get('b','').startswith('MKCC 2-1 after 0.3 overs'),json.dumps(x))
    await pg.click('[data-a=undo]');await pg.wait_for_timeout(300);chk('undo takes the wicket back',list(await Q())==['mm-s'])
    await bowl({'k':'ball','r':0,'w':{'p':0,'how':'bowled'}});chk('and it can fall again','mm-w0-1' in await Q())
    await start(db(overs=1,ev=db()['matches']['mm']['ev']+[{'k':'ball','r':0}]*6+[{'k':'inn'},{'k':'bat','s':'st','p':0},{'k':'bat','s':'ns','p':1},{'k':'bowl','p':3}]),'#score')
    await bowl({'k':'ball','r':4});q=await Q();chk('the winning runs: the result, once, and no second start',list(q)==['mm-r'] and 'Banbury won' in q['mm-r']['b'],json.dumps(q))
    await start(db(pn=False),'#score');await bowl({'k':'ball','r':0,'w':{'p':0,'how':'bowled'}});chk('a match with notifications off leaves nothing',not await Q())
    await start(db(info=False),'#score');await bowl({'k':'ball','r':1});chk('no sender: nothing piles up',not await Q())
    # New Match: ticked for a fixture, not for a friendly
    await start(db(),'#new');chk('a match that is not a fixture starts unticked',await pg.evaluate("document.querySelector('#pnm').checked")==False)
    await pg.goto(U+'#fixtures');await pg.wait_for_timeout(500);await pg.click('[data-a=fxstart][data-v=f1]');await pg.wait_for_timeout(500);chk('one from a fixture starts ticked',await pg.evaluate("document.querySelector('#pnm').checked")==True)
    # the captain asks
    await start(db(),'#availweek');t=await pg.evaluate("document.querySelector('[data-a=pnask]').innerText.trim()");chk('Ask button counts who has not answered',t=="Ask the 4 who haven't answered",t)
    await pg.screenshot(path=str(B/'notifications-ask.png'),full_page=True)
    await pg.click('[data-a=pnask]');await pg.wait_for_timeout(300);q=await Q();x=q.get('ask-mkcc-f1',{});chk('asked through the queue',x.get('fx')=='f1' and x.get('k')=='avail' and '1st XI v Banbury' in x.get('b',''),json.dumps(x))
    await pg.evaluate("(()=>{const d=JSON.parse(localStorage.getItem('mockdb'));d.asked={f1:{at:Date.now(),n:3}};localStorage.setItem('mockdb',JSON.stringify(d))})()");await pg.reload();await pg.wait_for_timeout(1000)
    t=await pg.evaluate("document.querySelector('[data-a=pnask]').disabled+document.querySelector('#app').innerText");chk('says how many were notified, and waits','true' in t and '3 people were notified' in t)
    await start(db(r='player'),'#availweek','x');chk('a player has no Ask button',not await pg.query_selector('[data-a=pnask]'));await pg.goto(U+'#avail');await pg.wait_for_timeout(400);chk('but a way to turn notifications on',await pg.query_selector('#pnhint'))
    # the service worker itself, given a real push by the browser
    await pg.goto(U+'#home');await pg.evaluate("navigator.serviceWorker.register('sw.js').then(()=>navigator.serviceWorker.ready).then(()=>1)")
    c=await ctx.new_cdp_session(pg);ids=[]
    c.on('ServiceWorker.workerRegistrationUpdated',lambda e:ids.extend(r['registrationId'] for r in e['registrations']));await c.send('ServiceWorker.enable');await pg.wait_for_timeout(500)
    N="navigator.serviceWorker.ready.then(r=>r.getNotifications()).then(L=>L.map(n=>({t:n.title,b:n.body,g:n.tag,u:n.data.u})))"
    async def deliver(x):await c.send('ServiceWorker.deliverPushMessage',{'origin':U.rsplit('/',1)[0],'registrationId':ids[-1],'data':x});await pg.wait_for_timeout(500);return await pg.evaluate(N)
    L=await deliver(json.dumps({'data':{'t':'Wicket!','b':'MKCC 40-3','u':'#past-mm','g':'m-mm'}}));chk('a notice shows',L==[{'t':'Wicket!','b':'MKCC 40-3','g':'m-mm','u':'#past-mm'}],json.dumps(L))
    L=await deliver(json.dumps({'data':{'t':'Result','b':'MKCC won','u':'https://evil.example/','g':'m-mm'}}));chk('the next one for that match takes its place, and links stay inside the app',len(L)==1 and L[0]['t']=='Result' and L[0]['u']=='#home',json.dumps(L))
    L=await deliver('not json');chk('an unreadable one still shows something',len(L)==2)
    await b.close();print('fails',fails);print(errs+fails)
    if fails:raise SystemExit(1)
asyncio.run(main())

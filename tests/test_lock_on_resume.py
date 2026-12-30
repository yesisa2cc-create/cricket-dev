"""Opening Score holds the scoring lock, so two people who both press Resume scoring can't both score (1.32.1-ah70)."""
import asyncio,functools,http.server,json,os,pathlib,threading
from playwright.async_api import async_playwright
HERE=pathlib.Path(__file__).resolve().parent;B=HERE/'_build'
CHROME=os.environ.get('CHROME','/usr/bin/google-chrome')
class H(http.server.SimpleHTTPRequestHandler):
  def log_message(self,*a):pass
srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(H,directory=str(B)));threading.Thread(target=srv.serve_forever,daemon=True).start()
U='http://127.0.0.1:%d/'%srv.server_port
mem=[{'id':'m%d'%i,'name':'Player%d Smith'%i,'role':'Batter','team':'0'} for i in range(12)]
XI=['Player%d Smith'%i for i in range(11)];OP=['Opp %d'%i for i in range(11)]
ball=lambda r,i:{'k':'ball','r':r,'t':1000+i}
M={'id':'mt1','title':'League game','created':1790000000000,'overs':20,'maxBo':4,'wdR':1,'nbR':1,'freeHit':True,'ball':'leather','toss':{'w':0,'el':'bat'},'batFirst':0,'ch':2,'by':'ali@x',
 'teams':[{'name':'MKCC 1st XI','short':'MKCC','col':'#0b4169','players':XI},{'name':'Chinnor 1','short':'CHI','col':'#a00','players':OP}],
 'ev':[{'k':'bat','s':'st','p':0},{'k':'bat','s':'ns','p':1},{'k':'bowl','p':3},ball(1,0),ball(4,1)]}
base={'club':{'main':{'name':'Milton Keynes CC','short':'MKCC','teams':['1st XI','2nd XI'],'members':mem}},'matches':{'mt1':M},'live':{'ch2':{'matchId':'mt1','pcMode':'score'}},
 'fixtures':{'f1':{'date':'2099-05-01','time':'13:00','team':'1st XI','venue':'Home','opp':'Westcott'}},
 'users':{'uA':{'email':'ali@x','r':'player','mid':'m0'},'uB':{'email':'ben@x','r':'player','mid':'m1'}}}
FAIL=[]
def ok(n,c,x=''):
  print(('ok   ' if c else 'FAIL ')+n,x if not c else '')
  if not c:FAIL.append(n)
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=CHROME);errs=[]
    ctx=await b.new_context(viewport={'width':400,'height':860})   # one browser, so both pages share the made-up database
    async def device(dev,uid='uA',email='ali@x',first=False):
      """A page that sees its own device number in localStorage, as a second phone or iPad would. dev None = the browser's own."""
      pg=await ctx.new_page();pg.set_default_timeout(6000);pg.on('pageerror',lambda e:errs.append(str(e)))
      if dev:await pg.add_init_script("{const g=Storage.prototype.getItem;Storage.prototype.getItem=function(k){return k==='pcs_dev'?%s:g.call(this,k)}}"%json.dumps(dev))
      await pg.goto(U+'privacy-none');await pg.evaluate("([d,u,e])=>{if(d){localStorage.clear();localStorage.setItem('mockdb',d);localStorage.setItem('mockrole','x')}sessionStorage.setItem('mockuid',u);sessionStorage.setItem('mockemail',e)}",[json.dumps(base) if first else '',uid,email])
      await pg.goto(U+'#score');await pg.wait_for_timeout(900);return pg
    db=lambda pg,e:pg.evaluate("e=>{const d=JSON.parse(localStorage.getItem('mockdb'));return eval(e)}",e)
    txt=lambda pg:pg.evaluate("document.body.innerText")
    async def runs(pg,v):
      for _ in range(3):   # a new over asks for the bowler first
        if await pg.query_selector('.pad'):break
        await pg.evaluate("document.querySelector('[data-a=pick]').click()");await pg.wait_for_timeout(120)
      await pg.click(f'.pad [data-a=run][data-v="{v}"]')
    edit=lambda pg,js:pg.evaluate("js=>{const d=JSON.parse(localStorage.getItem('mockdb'));eval(js);localStorage.setItem('mockdb',JSON.stringify(d))}",js)
    pad=lambda pg:pg.evaluate("!!document.querySelector('.pad,[data-a=pick]')")
    btn=lambda pg:pg.evaluate("(document.querySelector('[data-a=othopen]')||{}).innerText||''")
    async def go(pg,h):await pg.evaluate("h=>{location.hash=h}",h);await pg.wait_for_timeout(700)
    YOU='Being scored on another phone by'
    take=lambda pg:pg.evaluate("!!document.querySelector('[data-a=locktake]')")
    async def home(*L):
      for g in L:await g.evaluate("location.hash='home'")
      await L[0].wait_for_timeout(500)
    resume=lambda pg:pg.evaluate("document.querySelector('#dlive .go').click()")
    word=lambda pg:pg.evaluate("document.querySelector('#dlive .go').innerText")
    N='d.matches.mt1.ev.filter(e=>e.k==="ball").length'
    a=await device('phone-a',first=True);b2=await device('pc-b','uB','ben@x')
    await home(a,b2);await edit(a,"delete d.locks");await a.reload();await b2.reload();await a.wait_for_timeout(1000)
    ok('nobody holds it: both can resume',await word(a)=='Resume scoring' and await word(b2)=='Resume scoring',[await word(a),await word(b2)])
    await resume(a);await a.wait_for_timeout(600)
    ok('Resume locks it before any ball',await pad(a) and await db(a,'d.locks.mt1.uid')=='uA' and await db(a,N)==2)
    ok('Home on the other device changes at once',await word(b2)=='Follow scoring' and await take(b2))
    await resume(b2);await a.wait_for_timeout(600);t=await txt(b2)
    ok('the second person sees who, and Take over',YOU in t and await take(b2) and not await pad(b2),t[:300])
    # at the same moment
    for k in range(4):
      await home(a,b2);await edit(a,"delete d.locks");await a.reload();await b2.reload();await a.wait_for_timeout(900)
      await asyncio.gather(resume(a),resume(b2));await a.wait_for_timeout(700)
      A,B2=await pad(a),await pad(b2);ok('same moment %d: one gets the keys'%(k+1),A!=B2 and await db(a,'d.locks.mt1.uid')==('uA' if A else 'uB'),[A,B2])
    # a device watching doesn't take a match that goes quiet
    w,h=(b2,a) if await pad(a) else (a,b2);wu='uB' if w is b2 else 'uA'
    await home(h);await edit(h,"d.locks.mt1.at=Date.now()-46*60000;d.matches.mt1.title='League game 2'");await h.evaluate("__net(true)");await w.evaluate("__net(true)");await w.wait_for_timeout(900);t=await txt(w)
    ok('a watching device asks when the scorer goes quiet','Nobody is scoring this match now' in t and not await pad(w) and await db(w,'d.locks.mt1.uid')!=wu,t[:300])
    await w.click('[data-a=lockask]');await w.wait_for_timeout(600);ok('and Resume scoring there takes it',await pad(w) and await db(w,'d.locks.mt1.uid')==wu)
    # a quiet lock goes to the next person who opens Score, not to both
    await home(a,b2);await edit(a,"d.locks.mt1={uid:'uA',name:'x',dev:'phone-a',at:Date.now()-46*60000}");await a.reload();await b2.reload();await a.wait_for_timeout(900)
    await resume(b2);await b2.wait_for_timeout(500);await resume(a);await a.wait_for_timeout(600)
    ok('after 45 quiet minutes the first to open it has it',await pad(b2) and not await pad(a) and await db(a,'d.locks.mt1.uid')=='uB')
    # Score open on the screen keeps it fresh
    await home(b2);await edit(b2,"d.locks.mt1.at=Date.now()-6*60000");await b2.reload();await b2.wait_for_timeout(900);await resume(b2);await b2.wait_for_timeout(500)
    ok('opening Score again makes it fresh',await db(b2,'Date.now()-d.locks.mt1.at')<60000)
    # a slow answer, then someone else has it
    await home(a,b2);await edit(a,"delete d.locks");await a.reload();await a.wait_for_timeout(900)
    await a.evaluate("window.__slowlock=8000");await resume(a);await a.wait_for_timeout(700);t=await txt(a)
    ok('a slow answer says it is checking, with no keys','Checking who is scoring' in t and not await pad(a),t[:300])
    await a.wait_for_timeout(4900);ok('after five seconds the scorer may start',await pad(a))
    n=await db(a,N);await edit(a,"d.locks={mt1:{uid:'uB',name:'Player1 Smith',dev:'pc-b',at:Date.now()}}")
    await a.wait_for_timeout(3500);ok('if it turns out to be taken, the keys go',YOU in await txt(a) and not await pad(a) and await db(a,N)==n)
    await a.evaluate("window.__slowlock=0")
    # the database will not say
    await a.evaluate("localStorage.setItem('mockdenywrite','locks/')");await home(a);await edit(a,"delete d.locks");await a.reload();await a.wait_for_timeout(900)
    await resume(a);await a.wait_for_timeout(700);t=await txt(a)
    ok('an error does not count as free','Could not check who is scoring' in t and not await pad(a) and await take(a),t[:300])
    await a.evaluate("localStorage.removeItem('mockdenywrite')");await a.click('[data-a=lockask]');await a.wait_for_timeout(600);ok('Try again',await pad(a) and await db(a,'d.locks.mt1.uid')=='uA')
    # no signal: scoring can start, and the others are told once it is back
    await home(a);await edit(a,"delete d.locks");await a.reload();await a.wait_for_timeout(900);await a.evaluate('__net(false)');await a.wait_for_timeout(500)
    await resume(a);await a.wait_for_timeout(500);ok('no signal: the keys show',await pad(a) and not await db(a,'!!(d.locks&&d.locks.mt1)'))
    await a.evaluate('__net(true)');await a.wait_for_timeout(900);ok('back online: the lock goes in',await db(a,'(d.locks&&d.locks.mt1||{}).uid')=='uA' and await pad(a))
    print('FAILED:','; '.join(FAIL) or 'none');print('page errors',errs);await b.close()
asyncio.run(main())

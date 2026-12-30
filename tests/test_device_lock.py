"""One device scores at a time, even with the same login on both (1.32.1-ah59)."""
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
      for _ in range(4):   # End Over, then a new over asks for the bowler first
        if await pg.query_selector('.pad'):break
        await pg.evaluate("document.querySelector('[data-a=pick],[data-a=overok]').click()");await pg.wait_for_timeout(120)
      await pg.click(f'.pad [data-a=run][data-v="{v}"]')
    N='d.matches.mt1.ev.filter(e=>e.k==="ball").length'
    edit=lambda pg,js:pg.evaluate("js=>{const d=JSON.parse(localStorage.getItem('mockdb'));eval(js);localStorage.setItem('mockdb',JSON.stringify(d))}",js)
    async def reopen(pg):await pg.reload();await pg.wait_for_timeout(1200)

    pad=lambda pg:pg.evaluate("!!document.querySelector('.pad,[data-a=pick],[data-a=overok]')")   # the keys, or the next bowler at the end of an over
    YOU='You are scoring this match on another device'
    a=await device(None,first=True);own=await a.evaluate("localStorage.getItem('pcs_dev')")
    ok('a device makes its own number',bool(own) and len(own)==16,own)
    await runs(a,1);await a.wait_for_timeout(400);ok('lock holds the login and the device',await db(a,'d.locks.mt1.uid+d.locks.mt1.dev')=='uA'+own)
    # same login, second device
    c=await device('ipad-0000');t=await txt(c)
    ok('second device is told, and has no keys',YOU in t and not await pad(c),t[:300]);ok('and is offered Take over',await c.evaluate("!!document.querySelector('[data-a=locktake]')"))
    n=await db(a,N);await runs(a,2);await a.wait_for_timeout(400);ok('first device goes on scoring',await db(a,N)==n+1 and await db(a,'d.locks.mt1.dev')==own)
    # the first device can close and reopen the page, and a second tab on it still counts as that device
    await a.reload();await a.wait_for_timeout(1000);ok('reopening keeps the lock',await pad(a))
    a2=await device(None);ok('another tab on the same device may score',await pad(a2));await a2.close()
    # take over
    await c.click('[data-a=locktake]');await c.wait_for_timeout(150);await c.click('[data-a=locktake]');await c.wait_for_timeout(900)
    ok('second device now scores',await pad(c) and await db(c,'d.locks.mt1.dev')=='ipad-0000');ok('first device has stopped',YOU in await txt(a) and not await pad(a))
    n=await db(a,N);await runs(c,3);await c.wait_for_timeout(400);ok('the ball from the second device is saved once',await db(c,N)==n+1)
    # someone else still sees the scorer's name
    o=await device('ben-phone','uB','ben@x');t=await txt(o);ok('another person sees who is scoring','Being scored on another phone by' in t and YOU not in t and not await pad(o),t[:300]);await o.close()
    # balls scored with no signal, while the other device took over
    await c.evaluate('__net(false)');await c.wait_for_timeout(500);await runs(c,1)
    await edit(a,"d.locks.mt1={uid:'uA',name:'Player0 Smith',dev:'%s',at:Date.now()};d.matches.mt1.ev.push({k:'ball',r:2,t:7000})"%own)
    await c.evaluate('__net(true)');await c.wait_for_timeout(1200);t=await txt(c)
    ok('no signal: the other device\'s balls are not overwritten',await db(a,'d.matches.mt1.ev.at(-1).t')==7000 and await db(a,'d.locks.mt1.dev')==own);ok('and the choice is offered','Which score is right?' in t and 'You took over scoring on another device' in t,t[:400])
    await c.click('[data-a=outonline]');await c.click('[data-a=outonline]');await c.wait_for_timeout(300);await c.close()   # one browser: the first page would show the same question
    # 45 minutes quiet, and a lock from an older version
    await edit(a,"d.locks.mt1={uid:'uA',name:'x',dev:'gone',at:Date.now()-46*60000}");await a.reload();await a.wait_for_timeout(1000);ok('a quiet device loses the lock',await pad(a))
    await edit(a,"d.locks.mt1={uid:'uA',name:'x',at:Date.now()}");await a.reload();await a.wait_for_timeout(1000);ok('an older lock goes by login',await pad(a))
    await runs(a,1);await a.wait_for_timeout(500)
    print('FAILED:','; '.join(FAIL) or 'none');print('page errors',errs);await b.close()
asyncio.run(main())

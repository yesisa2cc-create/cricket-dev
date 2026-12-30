"""Take over scoring from the live match tile on Home, and a match scored on one channel can be found and taken over from a device on the other (1.32.1-ah65)."""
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
    # each page keeps its own channel, as separate devices do
    async def chan(pg,c):
      await pg.add_init_script("{const g=Storage.prototype.getItem,s=Storage.prototype.setItem;if(!sessionStorage.getItem('tch'))sessionStorage.setItem('tch','%d');Storage.prototype.getItem=function(k){return k==='pcs_ch'?g.call(sessionStorage,'tch'):g.call(this,k)};Storage.prototype.setItem=function(k,v){return k==='pcs_ch'?s.call(sessionStorage,'tch',v):s.call(this,k,v)}}"%c)
      await pg.reload();await pg.wait_for_timeout(1000)
    a=await device(None,first=True);await chan(a,2);await runs(a,1);await a.wait_for_timeout(400)
    ok('the phone scores and sees no card',await pad(a) and await btn(a)=='')
    c=await device('pc-0001');await chan(c,1);t=await txt(c)
    ok('Score on the other channel shows the match','No live match' in t and 'You are scoring a match on another device' in t and 'MKCC 1st XI v Chinnor 1' in t and 'MKCC 6/0' in t,t[:500])
    ok('with a button',await btn(c)=='Open to follow or take over',await btn(c));await c.screenshot(path=str(B/'other_channel_score.png'))
    await runs(a,2);await a.wait_for_timeout(600);ok('the score there keeps up',"MKCC 8/0" in await txt(c),(await txt(c))[:400])
    await go(c,'home');ok('Home shows it too',await btn(c)!='');await c.screenshot(path=str(B/'other_channel_home.png'))
    ok('nothing wider than the phone',await c.evaluate("document.documentElement.scrollWidth<=innerWidth"))
    await c.click('[data-a=othopen]');await c.wait_for_timeout(1500);t=await txt(c)
    ok('the button opens it with Take over','You are scoring this match on another device' in t and await c.evaluate("!!document.querySelector('[data-a=locktake]')") and await btn(c)=='',t[:400])
    await go(c,'home');ok('Home says Follow scoring and Take over scoring','Follow scoring' in await txt(c) and await c.evaluate("!!document.querySelector('#dlive [data-a=locktake]')"));await c.screenshot(path=str(B/'take_over_home.png'))
    await c.set_viewport_size({'width':1280,'height':800});await c.wait_for_timeout(300);await c.screenshot(path=str(B/'take_over_home_wide.png'));await c.set_viewport_size({'width':400,'height':860})
    await c.click('[data-a=locktake]');await c.wait_for_timeout(150);ok('one tap only asks again','Tap again to take over' in await txt(c) and await pad(a));await c.click('[data-a=locktake]');await c.wait_for_timeout(900)
    ok('Home then opens Score',await c.evaluate('location.hash')=='#score')
    ok('the computer scores and the phone stops',await pad(c) and not await pad(a))
    await go(c,'home');ok('no Take over on the device that is scoring',not await c.evaluate("!!document.querySelector('[data-a=locktake]')"))
    # another scorer's name, a player without the permission, a quiet match, an old one, a finished one, nets
    ok('the live channel was not changed',await a.evaluate("JSON.stringify(JSON.parse(localStorage.getItem('mockdb')).live)")=='{"ch2":{"matchId":"mt1","pcMode":"score"}}')
    o=await device('ben-pc','uB','ben@x');await chan(o,1);ok('someone else sees who is scoring','being scored on another phone by' in await txt(o),(await txt(o))[:300])
    await a.close();await c.close()   # Score open on a screen would keep the lock fresh
    async def again(js):await edit(o,js);await o.reload();await o.wait_for_timeout(1000);return await btn(o)
    ok('a quiet match from today can be opened',await again("d.locks.mt1.at=Date.now()-46*60000;d.matches.mt1.created=Date.now()-36e5")=='Open this match')
    ok('an old quiet one is left out',await again("d.matches.mt1.created=Date.now()-864e5")=='')
    ok('an old one still being scored shows',await again("d.locks.mt1.at=Date.now()")!='')
    ok('nets are left out',await again("d.live.ch2.mode='nets'")=='')
    ok('a finished match is left out',await again("d.live.ch2.mode=null;d.matches.mt1.ev.push({k:'end',res:'Abandoned'})")=='')
    ok('back when it goes on',await again("d.matches.mt1.ev.pop()")!='')
    ok('not without the score permission',await again("d.roles={player:{name:'Player',o:3,p:{}}}")=='')
    print('FAILED:','; '.join(FAIL) or 'none');print('page errors',errs);await b.close()
asyncio.run(main())

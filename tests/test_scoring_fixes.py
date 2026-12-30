"""Fixes from the review of ah59 to ah63 (1.32.1-ah64): the lock on Undo and Change Name, a ball in the moment the signal drops, corrections to
another match, byes off a no-ball, the partnership after a retirement, and My Profile with no signal."""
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


    YOU='You are scoring this match on another device';MT='d.matches.mt1.'
    click=lambda pg,q:pg.evaluate("q=>{const e=[...document.querySelectorAll(q)].pop();if(!e)throw new Error('no '+q);e.click()}",q)
    TAKE="d.locks={mt1:{uid:'uA',name:'Player0 Smith',dev:'ipad',at:Date.now()}};"
    blip="window.__net(false);window.__net(true)"   # makes this page read the made-up database again
    # --- Undo and Change Name after another device took over, with the cursor in a box so the page is not redrawn
    a=await device(None,first=True);await runs(a,1);await a.wait_for_timeout(400)
    await a.focus('#sc_yt');await edit(a,TAKE+"d.matches.mt1.ev.push({k:'ball',r:4,t:7001})");await a.evaluate(blip);await a.wait_for_timeout(900)
    ok('the keys are still there (the case being tested)',await a.evaluate("!!document.querySelector('[data-a=undo]')"))
    n=await db(a,N);await click(a,'[data-a=undo]');await a.wait_for_timeout(500)
    ok('Undo leaves the other device\'s ball alone',await db(a,N)==n and await db(a,MT+'ev.at(-1).t')==7001);ok('and the page says who is scoring',YOU in await txt(a) and not await a.query_selector('[data-a=undo]'))
    await edit(a,'d.locks={}');await reopen(a);await click(a,'[data-a=batmenu]');await a.wait_for_timeout(200);await a.fill('#bm_name','Changed Name')
    await edit(a,TAKE);await a.evaluate(blip);await a.wait_for_timeout(900);await click(a,'[data-a=bmname]');await a.wait_for_timeout(500)
    ok('Change Name is refused too',not await db(a,MT+"teams[0].players.includes('Changed Name')"))
    await edit(a,'d.locks={}');await reopen(a);n=await db(a,N);await click(a,'[data-a=undo]');await a.wait_for_timeout(500);ok('Undo still works for the scorer',await db(a,N)==n-1)
    # --- a ball in the 3 seconds before the app knows the signal has gone (the phone itself says nothing)
    await runs(a,1);await a.wait_for_timeout(400);n=await db(a,N)
    await a.evaluate("Object.defineProperty(navigator,'onLine',{get:()=>true,configurable:true});__net(false)");await runs(a,2);await a.wait_for_timeout(3500)
    await edit(a,TAKE);await a.evaluate('__net(true)');await a.wait_for_timeout(1300)
    ok('a ball from that moment is not slipped in after a takeover',await db(a,N)==n,await db(a,N));ok('and the choice is offered','Which score is right?' in await txt(a))
    for _ in (1,2):await click(a,'[data-a=outonline]')
    await a.wait_for_timeout(300);await edit(a,'d.locks={}');await reopen(a)
    # the same with nobody taking over: it goes in once
    await a.evaluate("Object.defineProperty(navigator,'onLine',{get:()=>true,configurable:true});__net(false)");await runs(a,2);await a.wait_for_timeout(300);await a.evaluate('__net(true)');await a.wait_for_timeout(1300)
    ok('with no takeover it goes in, once',await db(a,N)==n+1,await db(a,N))
    # --- correcting a dismissal in another match
    M2="const m=JSON.parse(JSON.stringify(d.matches.mt1));m.id='mt2';m.title='Other game';m.created+=5;m.ev=m.ev.slice(0,5).concat([{k:'ball',r:0,w:{how:'bowled',p:0,f:null},t:9}]);d.matches.mt2=m;"
    await edit(a,M2+"d.locks={mt2:{uid:'uA',name:'Player0 Smith',dev:'ipad',at:Date.now()}}");await a.evaluate("location.hash='#past-mt2'");await reopen(a)
    LAST='d.matches.mt2.ev.at(-1)'
    async def fix(how):
      await click(a,'[data-a=editdis]');await a.wait_for_timeout(150);await click(a,f'[data-a=edhow][data-v="{how}"]');await a.wait_for_timeout(150);await click(a,'[data-a=edsave]');await a.wait_for_timeout(600)
    await fix('lbw');ok('refused while another device scores it',await db(a,LAST+'.k')=='ball')
    await edit(a,'d.locks={}');await reopen(a);await fix('lbw');ok('saved when nobody is',await db(a,LAST+'.how')=='lbw');ok('without becoming its scorer',await db(a,'!(d.locks&&d.locks.mt2)'))
    await a.evaluate('__net(false)');await a.wait_for_timeout(500);await fix('hit wicket');ok('no signal: shown on this phone','hit wicket' in (await txt(a)).lower());ok('and not online yet',await db(a,LAST+'.how')=='lbw')
    await reopen(a);await a.evaluate('__net(true)');await a.wait_for_timeout(1600);ok('sent after the app was closed and opened again',await db(a,LAST+'.how')=='hit wicket',await db(a,'JSON.stringify(%s)'%LAST))
    # --- byes and leg byes off a no-ball, 5 byes, and the partnership
    await edit(a,"d.locks={};d.matches.mt1.ev=d.matches.mt1.ev.slice(0,5)");await a.evaluate("location.hash='#score'");await reopen(a)
    async def extra(x,n,nx=None):
      await click(a,f'[data-a=x][data-v={x}]');await a.wait_for_timeout(120)
      if nx:await click(a,f'[data-a=nbx][data-v={nx}]');await a.wait_for_timeout(120)
      await a.screenshot(path=str(B/f'fixes_{x}.png'));await click(a,f'[data-a=xr][data-v="{n}"]');await a.wait_for_timeout(300)
    await extra('nb',2,'lb');e=await db(a,MT+'ev.at(-1)');ok('leg byes off a no-ball are saved',(e['x'],e['nx'],e['xr'],e['r'])==('nb','lb',2,0),e)
    await extra('b',5);await extra('nb',5)
    await a.evaluate("location.hash='#card'");await a.wait_for_timeout(500);t=await txt(a)
    # 1 and 4, nb + 2 leg byes, 5 byes, nb with 5 off the bat = 5+3+5+6 = 19; the bowler gives away 5 + 1 + 6 = 12
    ok('extras on the scorecard','(b 5, lb 2, nb 2, w 0)' in t,t[:700])
    r=await a.evaluate("[...document.querySelectorAll('tr')].map(r=>[...r.cells].map(c=>c.innerText.trim())).filter(r=>/^Opp 3/.test(r[0]||''))");ok('the bowler is charged for the no-balls and the bat, not the byes',any('12' in x for x in r),r)
    ok('total','19' in t)
    await a.evaluate("location.hash='#score'");await a.wait_for_timeout(400);P="(document.body.innerText.match(/Partnership:?\\s*(\\d+)/)||[])[1]"
    ok('partnership before',await a.evaluate(P)=='19',await a.evaluate(P))
    await click(a,'[data-a=batmenu]');await a.wait_for_timeout(200);await click(a,'[data-a=bmret][data-v="retired out"]');await a.wait_for_timeout(300);await click(a,'[data-a=pick]');await a.wait_for_timeout(300)
    ok('and after Retired Out it starts again',await a.evaluate(P)=='0',await a.evaluate(P))
    # --- My Profile with no signal
    await edit(a,"d.memb={[new Date().getFullYear()]:{m0:{type:'x',due:50,paid:0}}}");await a.evaluate("location.hash='#home'");await reopen(a);await a.evaluate('__net(false)');await a.wait_for_timeout(500);await a.evaluate("location.hash='#profile'");await a.wait_for_timeout(600)
    t=await txt(a);ok('the figures say there is no signal','No signal. The figures show here' in t and 'Working out the stats' not in t,t[:400])
    await a.evaluate('__net(true)');await a.wait_for_timeout(1300);ok('and load when it is back','£50 to pay' in await txt(a))
    await a.evaluate("location.hash='#home'");await reopen(a);await a.evaluate("location.hash='#players'");await a.wait_for_timeout(1000);await a.evaluate('__net(false)');await a.wait_for_timeout(400);await a.evaluate("location.hash='#profile'");await a.wait_for_timeout(500)
    t=await a.evaluate("(document.querySelector('#pfmemb')||{}).innerText||''");ok('Membership says there is no signal','No signal' in t and 'Loading' not in t,t)
    await a.evaluate('__net(true)');await a.wait_for_timeout(800);ok('and shows when it is back','£50 to pay' in await a.evaluate("(document.querySelector('#pfmemb')||{}).innerText||''"))
    print('FAILED:','; '.join(FAIL) or 'none');print('page errors',errs);await b.close()
asyncio.run(main())

"""No signal (1.32.1-ah43): balls survive a lost signal and a closed app, nobody's newer score is overwritten, a match can be
started with no signal, and the page itself opens from the phone (sw.js)."""
import asyncio,functools,http.server,json,os,pathlib,shutil,threading
from playwright.async_api import async_playwright
HERE=pathlib.Path(__file__).resolve().parent;B=HERE/'_build'
CHROME=os.environ.get('CHROME','/usr/bin/google-chrome')
shutil.copy(HERE.parent/'sw.js',B/'sw.js')
(B/'config.js').write_text('')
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
    async def phone(uid='uA',email='ali@x',seed=base,role='x'):
      ctx=await b.new_context(viewport={'width':400,'height':860});pg=await ctx.new_page();pg.set_default_timeout(6000);pg.on('pageerror',lambda e:errs.append(str(e)))
      await pg.goto(U+'privacy-none');await pg.evaluate("([d,u,e,r])=>{localStorage.setItem('mockdb',d);if(r)localStorage.setItem('mockrole',r);sessionStorage.setItem('mockuid',u);sessionStorage.setItem('mockemail',e)}",[json.dumps(seed),uid,email,role])
      await pg.goto(U+'#score');await pg.wait_for_timeout(900);return ctx,pg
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

    # 1. online: every ball goes straight in and nothing is shown
    ctx,g=await phone();await runs(g,1);await g.wait_for_timeout(300)
    ok('online ball is saved',await db(g,N)==3);ok('no strip when online',not await g.evaluate("!!document.getElementById('offn')"));ok('nothing waiting',await g.evaluate('outCount()')==0)
    lock=await db(g,'d.locks.mt1.uid');ok('lock taken',lock=='uA',lock)
    # 2. the signal drops: balls kept, shown, and safe when the app is closed and opened with no signal
    await g.evaluate('__net(false)');await g.wait_for_timeout(500)
    for v in (4,2,6):await runs(g,v);await g.wait_for_timeout(80)
    t=await txt(g);ok('strip counts the kept balls','3 balls kept on this phone' in t,t[:300]);ok('not online yet',await db(g,N)==3)
    await g.screenshot(path=str(B/'nosignal_score.png'),full_page=False)
    await g.wait_for_timeout(1500)
    await reopen(g);await g.wait_for_timeout(500)
    t=await txt(g);ok('opens with no signal, still scoring',await g.evaluate("!!document.querySelector('.pad,[data-a=pick],[data-a=overok]')"),t[:300]);ok('balls still there after closing','3 balls kept on this phone' in t and '18/0' in t.replace('-','/'),t[:400])
    await runs(g,1);await g.wait_for_timeout(200);await g.click('.pad [data-a=undo]');await runs(g,2);await g.wait_for_timeout(200)
    await g.evaluate("location.hash='home'");await g.wait_for_timeout(400);t=await txt(g);ok('Home opens with no signal','4 balls kept' in t and 'Resume scoring' in t,t[:400]);await g.screenshot(path=str(B/'nosignal_home.png'))
    await g.evaluate("location.hash='fixtures'");await g.wait_for_timeout(400);ok('fixtures from the phone','Westcott' in await txt(g))
    await g.evaluate("location.hash='score'");await g.wait_for_timeout(300)
    # 3. the signal is back
    await g.evaluate('__net(true)');await g.wait_for_timeout(1200)
    r=await db(g,'d.matches.mt1.ev.filter(e=>e.k==="ball").map(e=>e.r).join()');ok('all balls sent in order',r=='1,4,1,4,2,6,2',r);ok('strip gone',not await g.evaluate("!!document.getElementById('offn')"));ok("says so",'everything is sent' in await txt(g))
    ok('lock kept',await db(g,'d.locks.mt1.uid')=='uA')
    # 4. the reply is lost after the balls went in: no clash with ourselves, even after an undo
    await g.evaluate('window.__txlost=1');await runs(g,3);await g.wait_for_timeout(200);await g.click('.pad [data-a=undo]');await runs(g,4);await g.wait_for_timeout(200);await g.evaluate('window.__txlost=0');await g.wait_for_timeout(2500)
    r=await db(g,'d.matches.mt1.ev.filter(e=>e.k==="ball").map(e=>e.r).join()');ok('lost reply: sent once, undo respected',r=='1,4,1,4,2,6,2,4',r);ok('no clash shown',not await g.evaluate("!!document.querySelector('.outc')"))
    # 4b. undo back to the start after a lost reply
    await g.evaluate('window.__txlost=1');await runs(g,3);await g.wait_for_timeout(200);await g.click('.pad [data-a=undo]');await g.wait_for_timeout(100);await g.evaluate('window.__txlost=0');await g.wait_for_timeout(2500)
    r=await db(g,'d.matches.mt1.ev.filter(e=>e.k==="ball").map(e=>e.r).join()');ok('lost reply then undo: ball is gone online too',r=='1,4,1,4,2,6,2,4',r)
    # 5. someone else took over and scored on: theirs stays, ours is set aside and offered
    await g.evaluate('__net(false)');await g.wait_for_timeout(500);await runs(g,6);await runs(g,6);await g.wait_for_timeout(200);await reopen(g)
    await edit(g,"d.locks.mt1={uid:'uB',name:'Ben',at:Date.now()};d.matches.mt1.ev.push({k:'ball',r:1,t:5000});d.matches.mt1.yt='https://youtu.be/abcdefghijk'")
    await g.wait_for_timeout(500);await g.evaluate('__net(true)');await g.wait_for_timeout(1500)
    t=await txt(g);ok('the other phone\'s score is untouched',(await db(g,'d.matches.mt1.ev.at(-1).t'))==5000);ok('asks which score is right','Which score is right?' in t and 'Ben took over' in t and '2 balls' in t,t[:500]);ok('lock not stolen',await db(g,'d.locks.mt1.uid')=='uB')
    await g.screenshot(path=str(B/'nosignal_choice.png'))
    await reopen(g);ok('choice survives closing the app','Which score is right?' in await txt(g))
    await g.click('[data-a=outmine]');await g.click('[data-a=outmine]');await g.wait_for_timeout(800)
    r=await db(g,'d.matches.mt1.ev.slice(-2).map(e=>e.r).join()+d.matches.mt1.yt');ok('using this phone\'s score replaces it and keeps the YouTube link',r=='6,6https://youtu.be/abcdefghijk',r);ok('card gone',not await g.evaluate("!!document.querySelector('.outc')"));ok('and scoring goes on',await g.evaluate("!!document.querySelector('.pad,[data-a=pick],[data-a=overok]')"))
    # 6. a ball from the same login, with the lock unchanged (an older version on the other phone): still not overwritten
    await g.evaluate('__net(false)');await g.wait_for_timeout(500);await runs(g,1);await edit(g,"d.matches.mt1.ev.push({k:'ball',r:2,t:6000})");await g.evaluate('__net(true)');await g.wait_for_timeout(1000)
    ok('same login elsewhere: not overwritten',await db(g,'d.matches.mt1.ev.at(-1).t')==6000);await g.click('[data-a=outonline]');await g.click('[data-a=outonline]');await g.wait_for_timeout(300);ok('keep online clears it',not await g.evaluate("!!document.querySelector('.outc')") and await g.evaluate("Object.keys(localStorage).filter(k=>k.startsWith('pcs_held')).length")==0)
    # 7. a YouTube link added elsewhere meanwhile is kept
    await g.evaluate('__net(false)');await g.wait_for_timeout(500);await runs(g,1);await edit(g,"d.matches.mt1.yt='https://youtu.be/zzzzzzzzzzz'");await g.evaluate('__net(true)');await g.wait_for_timeout(1000)
    ok('other changes are merged',await db(g,'d.matches.mt1.yt.slice(-3)+d.matches.mt1.ev.at(-1).r')=='zzz1')
    # 8. deleted online: not brought back by itself
    await g.evaluate('__net(false)');await g.wait_for_timeout(500);await runs(g,1);await edit(g,"delete d.matches.mt1");await g.evaluate('__net(true)');await g.wait_for_timeout(1000)
    ok('a deleted match stays deleted, balls offered',await db(g,'!d.matches.mt1') and 'deleted online' in await txt(g));await ctx.close()

    # 9. start a match with no signal, close the app, then send
    ctx,g=await phone(seed={**base,'live':{'ch2':{'matchId':'old1','pcMode':'score'}}});await g.wait_for_timeout(4500)
    await g.evaluate('__net(false)');await reopen(g);await g.wait_for_timeout(500)
    await g.evaluate("location.hash='fixtures'");await g.wait_for_timeout(300);await g.evaluate("location.hash='new'");await g.wait_for_timeout(500)
    await g.fill('#aname','MKCC 2nd XI');await g.fill('#bname','Westcott 2');await g.click('button[type=submit]');await g.wait_for_timeout(700)
    ok('match starts with no signal',await g.evaluate("location.hash=='#score'") and 'Westcott 2' in await txt(g),(await txt(g))[:300])
    for _ in range(3):
      e=await g.query_selector('[data-a=pick]')
      if e:await e.click();await g.wait_for_timeout(150)
    await runs(g,4);await g.wait_for_timeout(200);await reopen(g);await g.wait_for_timeout(500);ok('new match is there after closing','1 ball kept' in await txt(g),(await txt(g))[:300])
    await g.evaluate('__net(true)');await g.wait_for_timeout(1500)
    id=await db(g,"Object.keys(d.matches).find(k=>k!='mt1')");ok('new match sent',bool(id) and await db(g,f"d.matches['{id}'].ev.at(-1).r")==4,id);ok('and on the channel',await db(g,'d.live.ch2.matchId')==id);ok('lock and squad too',await db(g,f"d.locks['{id}'].uid")=='uA' and await db(g,"!!d.teams['westcott-2']"));ok('still on it','Westcott 2' in await txt(g));await ctx.close()
    # 10. same, but the channel was given to another match meanwhile
    ctx,g=await phone();await g.wait_for_timeout(4500);await g.evaluate('__net(false)');await reopen(g);await g.wait_for_timeout(500);await g.evaluate("location.hash='new'");await g.wait_for_timeout(500)
    await g.fill('#aname','A');await g.fill('#bname','Bee');await g.click('button[type=submit]');await g.wait_for_timeout(500);await edit(g,"d.matches.zz=Object.assign({},d.matches.mt1,{id:'zz'});d.live.ch2={matchId:'zz'}");await g.evaluate('__net(true)');await g.wait_for_timeout(1500);await g.evaluate("location.hash='home'");await g.wait_for_timeout(400)
    ok('channel not taken over',await db(g,'d.live.ch2.matchId')=='zz' and 'not on the stream' in await txt(g),(await txt(g))[:300]);ok('match is saved',await db(g,"Object.values(d.matches).some(m=>m.teams[1].name=='Bee')"));await ctx.close()
    # 11. old copy on screen is never saved over the online one
    ctx,g=await phone(role='master');await g.wait_for_timeout(4500);await g.evaluate('__net(false)');await reopen(g);await g.wait_for_timeout(500)
    r=await g.evaluate("mkDb(firebase.database()).doc('club/main').set({name:'X'}).then(()=>'saved',e=>e.code)");ok('edits refused when opened with no signal',r=='no-signal',r)
    # 12. sign-out removes the copies, but not unsent balls
    await g.evaluate("location.hash='score'");await g.wait_for_timeout(300);await runs(g,1);await g.wait_for_timeout(100)
    k=await g.evaluate("(async()=>{acctReset();await new Promise(r=>setTimeout(r,500));const n=await new Promise(r=>{const o=indexedDB.open('pcs_keep',1);o.onsuccess=()=>{const q=o.result.transaction('h').objectStore('h').count();q.onsuccess=()=>r(q.result)}});return [n,Object.keys(localStorage).filter(k=>/^pcs_(out|who)/.test(k)).map(k=>k.split('|')[0]).join()]})()") if await g.evaluate("typeof acctReset")=='function' else None
    ok('sign-out clears the copies, keeps unsent balls',k==[0,'pcs_out'],k)
    await ctx.close()

    # 13. the page itself opens with the server gone; overlay and supporters' page are left alone
    ctx,g=await phone();await g.evaluate("navigator.serviceWorker.ready.then(()=>1)");await g.wait_for_timeout(3500)
    keys=await g.evaluate("caches.keys().then(async k=>(await (await caches.open(k[0])).keys()).map(r=>new URL(r.url).pathname))");ok('page and config kept','/' in keys and '/config.js' in keys,keys)
    await ctx.set_offline(True);srv_down=True
    await g.evaluate("localStorage.setItem('mockoffline','1')");await g.goto(U+'#score');await g.reload();await g.wait_for_timeout(4500)
    ok('page opens with no network',await g.evaluate("!!document.querySelector('.pad')"),(await txt(g))[:200])
    q=await ctx.new_page()
    try:await q.goto(U+'?ov=1');r='served'
    except Exception:r='network'
    ok('overlay never comes from the phone\'s copy',r=='network');await ctx.close()
    print('FAILED:','; '.join(FAIL) or 'none');print('page errors',errs);await b.close()
asyncio.run(main())

"""FIFA game night (1.32.1-ai14, Masters only): start a session, play 2v2 matches with changing partners,
enter scores (penalties when level), and see team and individual leaderboards. The FIFA overlay (?ov=1&fifa=1)
shows only the 3D match intro, the victory result and the leaderboards."""
import asyncio,json,os,pathlib
from playwright.async_api import async_playwright
HERE=pathlib.Path(__file__).resolve().parent
U=(HERE/'_build'/'index.html').as_uri()
CHROME=os.environ.get('CHROME','/usr/bin/google-chrome')
os.chdir(HERE/'_build')
PK=['score','stream','squad','fixtures','media','settings','finesSee','finesEdit','availAll','users','clear','juniors','members']
base={'club':{'main':{'name':'Milton Keynes CC','short':'MKCC','teams':['1st XI'],'members':[]}},
 'roles':{'player':{'name':'Player','o':3,'p':{k:False for k in PK}}},'users':{'u9':{'email':'pl@test.com','r':'player'}}}
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=CHROME)
    ctx=await b.new_context(viewport={'width':400,'height':900});pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    await pg.goto(U+'#home');await pg.evaluate("localStorage.clear();sessionStorage.clear();localStorage.setItem('mockdb',%s)"%json.dumps(json.dumps(base)))
    await pg.reload();await pg.wait_for_timeout(900)
    print('Master sees a FIFA tab',await pg.evaluate("[...document.querySelectorAll('nav a')].some(a=>a.textContent==='FIFA')"))
    await pg.goto(U+'#fifa');await pg.wait_for_timeout(400)
    print('FIFA section',await pg.evaluate("[...document.querySelectorAll('.hubt b')].map(x=>x.textContent).join(', ')"))
    o=await ctx.new_page();await o.set_viewport_size({'width':1280,'height':590});o.on('pageerror',lambda e:errs.append('ov:'+str(e)))
    await o.goto(U.replace('index.html','index.html?ov=1&fifa=1')+'#overlay');await o.wait_for_timeout(1200)
    ovs=lambda: o.evaluate("(()=>{const w=document.getElementById('fw');return w?w.innerText.replace(/\\s+/g,' ').trim():'NO FW'})()")
    print('overlay empty before anything',repr(await ovs()))
    await pg.goto(U+'#fifanight');await pg.wait_for_timeout(500)
    await pg.click('[data-a=ffstartsess]');await pg.wait_for_timeout(500)
    async def start(a1,a2,b1,b2):
      for k,v in [('a1',a1),('a2',a2),('b1',b1),('b2',b2)]:await pg.fill('#ff_'+k,v)
      await pg.click('[data-a=ffstart]');await pg.wait_for_timeout(700)
    async def end(ga,gb,pen=''):
      await pg.fill('#ff_ga',str(ga));await pg.fill('#ff_gb',str(gb))
      if pen:await pg.select_option('#ff_pen',pen)
      await pg.click('[data-a=ffend]');await pg.wait_for_timeout(700)
    # match 1: Aamir & Ahsan beat Ali & Hassan 3-1
    await start('Aamir','Ahsan','Ali','Hassan');await o.wait_for_timeout(1600)
    t=await ovs();print('3D intro on the overlay',t);await o.screenshot(path='fifa_start.png')
    print('intro has match number, teams and players','MATCH 1' in t and 'TEAM A' in t.upper() and 'AAMIR' in t.upper() and 'HASSAN' in t.upper() and 'VS' in t)
    await o.wait_for_timeout(10500);print('intro goes away by itself',repr(await ovs()))
    await end(3,1);await o.wait_for_timeout(1600)
    t=await ovs();print('result on the overlay',t);await o.screenshot(path='fifa_result.png')
    print('VICTORY for Team A with the score','VICTORY' in t and 'TEAM A' in t.upper() and '3 – 1' in t)
    # match 2: swap partners -> Aamir & Ali v Hassan & Ahsan; level 2-2, Team B win on penalties
    await pg.click('[data-a=ffswap]');await pg.wait_for_timeout(300)
    print('swap partners',[await pg.input_value('#ff_'+k) for k in ['a1','a2','b1','b2']])
    await pg.click('[data-a=ffstart]');await pg.wait_for_timeout(700)
    await pg.fill('#ff_ga','2');await pg.fill('#ff_gb','2');await pg.click('[data-a=ffend]');await pg.wait_for_timeout(400)
    print('level score needs a penalty winner',await pg.evaluate("!!document.querySelector('[data-a=ffend]')"))
    await end(2,2,'b')
    # match 3: Aamir & Hassan beat Ahsan & Ali 2-0
    await start('Aamir','Hassan','Ahsan','Ali');await end(2,0)
    # same player twice is refused
    await start('Aamir','Aamir','Ali','Hassan');print('same player twice refused',await pg.evaluate("!!document.querySelector('[data-a=ffstart]')"))
    # leaderboard on the stream
    await pg.click('[data-a=ffboard][data-v=session]');await o.wait_for_timeout(1500)
    t=await ovs();await o.screenshot(path='fifa_board.png')
    print('leaderboard on the overlay',t[:200])
    rows=await o.evaluate("[...document.querySelectorAll('.fx-panel')].map(p=>[...p.querySelectorAll('tbody tr')].map(r=>[...r.cells].map(c=>c.innerText.trim())))")
    print('team rankings left',rows[0][:3]);print('individual rankings right',rows[1])
    aamir=[r for r in rows[1] if 'Aamir' in r[1]]
    print('Aamir: W2 L1 6 pts, ranked first',aamir and aamir[0][2:]==['2','1','6'] and 'Aamir' in rows[1][0][1])
    print('6 partnerships ranked',len(rows[0])==6,'| 4 players',len(rows[1])==4)
    await o.wait_for_timeout(13000);print('leaderboard stays on screen','LEADERBOARD' in await ovs())
    # in-app leaderboards: tonight and all time
    await pg.goto(U+'#fifaboard');await pg.wait_for_timeout(500)
    print('in-app leaderboard',await pg.evaluate("[...document.querySelectorAll('table.lt')].length")==2)
    await pg.click('[data-a=fflb][data-v=all]');await pg.wait_for_timeout(300)
    # next match clears the leaderboard and shows the intro
    await pg.goto(U+'#fifanight');await pg.wait_for_timeout(500);await start('Ali','Hassan','Aamir','Ahsan');await o.wait_for_timeout(1500)
    t=await ovs();print('next match replaces the leaderboard','LEADERBOARD' not in t and 'MATCH 4' in t)
    # stream setup page: separate overlay link
    await pg.goto(U+'#fifastream');await pg.wait_for_timeout(400)
    print('FIFA overlay link (no & in it, for PRISM)',(await pg.input_value('#ff_link')).endswith('?ov=fifa#overlay'))
    await pg.screenshot(path='fifa_night.png',full_page=True)
    # players don't see any of it
    d=json.loads(await pg.evaluate("localStorage.getItem('mockdb')"))
    await pg.evaluate("localStorage.setItem('mockrole','x');sessionStorage.setItem('mockuid','u9');sessionStorage.setItem('mockemail','pl@test.com')")
    await pg.goto(U+'#home');await pg.reload();await pg.wait_for_timeout(1000)
    print('player: no FIFA tab',not await pg.evaluate("[...document.querySelectorAll('nav a')].some(a=>a.textContent==='FIFA')"))
    await pg.goto(U+'#fifanight');await pg.wait_for_timeout(500);print('player: no Game night page','Game night' not in await pg.evaluate("document.querySelector('h1').innerText"))
    print('page errors',errs)
    await b.close()
asyncio.run(main())

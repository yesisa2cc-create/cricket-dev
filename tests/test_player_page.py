"""Player pages (1.32.1-ah24): with the made-up club history saved, an admin links squad members to their
Play-Cricket players (exact-name suggestions only), Analytics > Players lists everyone with All / Current / Ex
and a search, a player page shows career figures (plus matches scored in the app for a linked member, each
counted once), shape chart, form, positions and milestones, a junior with no senior figures gets an empty state,
two players compare side by side, and every page fits 360, 768 and 1280 px."""
import asyncio,json,os,pathlib,glob,random
from playwright.async_api import async_playwright
HERE=pathlib.Path(__file__).resolve().parent
U=(HERE/'_build'/'index.html').as_uri()
CHROME=os.environ.get('CHROME','/usr/bin/google-chrome')
os.chdir(HERE/'_build')
FILES=sorted(glob.glob(str(HERE/'fixtures_hist'/'*.csv')))
random.seed(7)
A=['Alan Brook','Sam One','Sam Two','Sam Three','Sam Four','Sam Five']
B=['Opp A','Opp B','Opp C','Opp D','Opp E','Opp F']
fails=[]
def check(name,ok):
  print(name,ok)
  if not ok: fails.append(name)
async def score(pg):
    await pg.goto(U+'#new');await pg.wait_for_timeout(500)
    await pg.fill('#title','Friendly');await pg.fill('#overs','2')
    await pg.fill('#aname','Milton Keynes CC 1st XI');await pg.fill('#apl','\n'.join(A))
    await pg.fill('#bname','Chinnor');await pg.fill('#bpl','\n'.join(B))
    await pg.click('button[type=submit]');await pg.wait_for_timeout(600)
    for step in range(200):
      if await pg.query_selector('[data-a=nextinn]'):
        await pg.click('[data-a=nextinn]');await pg.wait_for_timeout(120);continue
      if await pg.query_selector('a[href="#report"]'):break
      picks=await pg.query_selector_all('[data-a=pick]:not([disabled])')
      if picks:
        c=picks[0];sel='[data-a=pick][data-s="%s"][data-v="%s"]'%(await c.get_attribute('data-s'),await c.get_attribute('data-v'))
        await pg.click(sel);await pg.wait_for_timeout(30);continue
      await pg.click('[data-a=run][data-v="%s"] >> nth=0'%random.choice(['0','1','4']));await pg.wait_for_timeout(20)
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=CHROME)
    pg=await b.new_page(viewport={'width':400,'height':900});errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    await pg.add_init_script('window.__RKMIN__={inns:1,overs:0,games:0}')  # the made-up players have few innings
    body=lambda: pg.evaluate("document.body.innerText")
    await pg.goto(U+'#home');await pg.evaluate("localStorage.clear();sessionStorage.clear()")
    mem=[{'id':'m%d'%i,'name':n,'role':'All-rounder','team':'0'} for i,n in enumerate(A)]+[{'id':'z1','name':'Bill Carter','role':'Bowler','team':'0'}]
    await pg.evaluate("localStorage.setItem('mockdb',%s)"%json.dumps(json.dumps({'club':{'main':{'name':'Milton Keynes CC','short':'MKCC','teams':['1st XI','2nd XI'],'members':mem}},'users':{'u9':{'email':'alan@test.com','r':'player','mid':'m0','name':'Alan Brook'}}})))
    await pg.reload();await pg.wait_for_timeout(600)
    # 1. one match scored in the app, with Alan Brook batting
    await score(pg)
    # 2. load the made-up history
    await pg.goto(U+'#histimport');await pg.wait_for_timeout(600)
    await pg.set_input_files('input[data-histf]:not([webkitdirectory])',FILES);await pg.wait_for_timeout(900)
    await pg.click('[data-a=histsave]');await pg.wait_for_timeout(900)
    await pg.goto(U+'#home');await pg.goto(U+'#histimport');await pg.wait_for_timeout(1200)
    # 3. link the squad: exact-name suggestions only
    check('link card shown',await pg.evaluate("!!document.getElementById('hilink')"))
    sg=await pg.evaluate("[...document.querySelectorAll('[data-a=pclink]')].map(x=>x.innerText)")
    check('suggests only exact names (Alan Brook, Bill Carter)',sg==['Link Alan Brook · 101','Link Bill Carter · 102'])
    await pg.click('[data-a=pclinkall]');await pg.wait_for_timeout(800)
    ms=await pg.evaluate("JSON.parse(localStorage.getItem('mockdb')).club.main.members.filter(m=>m.pc).map(m=>m.name+'='+m.pc)")
    check('linked and saved on the squad',ms==['Alan Brook=101','Bill Carter=102'])
    await pg.fill('[data-pclink="6"]','Alan Brook · 101');await pg.dispatch_event('[data-pclink="6"]','change');await pg.wait_for_timeout(400)
    check('one squad member per Play-Cricket player',(await pg.evaluate("JSON.parse(localStorage.getItem('mockdb')).club.main.members[6].pc"))=='102')
    # 4. the finder
    await pg.goto(U+'#pl');await pg.wait_for_timeout(1500)
    check('Players lists all 6',await pg.evaluate("document.querySelectorAll('.plist li').length")>=6)
    await pg.click('[data-a=plst][data-v=ex]');await pg.wait_for_timeout(400)
    check('Ex-players: Chris Dale and Ed Foster',await pg.evaluate("[...document.querySelector('.plist').querySelectorAll('li b')].map(x=>x.innerText)")==['Chris Dale','Ed Foster'])
    await pg.click('[data-a=plst][data-v=all]');await pg.wait_for_timeout(400)
    await pg.click('[data-a=plaz][data-v=E]');await pg.wait_for_timeout(300)
    check('A-Z: E jumps to Ed Foster',(await pg.evaluate("(document.querySelector('#plmain li.plhit')||{}).innerText||''")).startswith('Ed Foster'))
    check('A-Z: letters with nobody are not links',await pg.evaluate("!document.querySelector('[data-a=plaz][data-v=F]')&&!!document.querySelector('[data-a=plaz][data-v=G]')"))
    await pg.click('[data-a=plst][data-v=cur]');await pg.wait_for_timeout(400)
    check('A-Z on Current: no E (Ed Foster is an ex-player)',await pg.evaluate("!document.querySelector('[data-a=plaz][data-v=E]')"))
    await pg.click('[data-a=plaz][data-v=G]');await pg.wait_for_timeout(700)
    _g=await pg.evaluate("(document.querySelector('#plmain li.plhit')||{}).innerText||''")
    check('A-Z on Current: G jumps to Gus H',_g.startswith('Gus H'))
    check('tapped letter uses the button colour',await pg.evaluate("(()=>{const b=document.querySelector('.plaz button.on'),h=document.querySelector('.hseg button.on');return !!b&&!!h&&getComputedStyle(b).backgroundColor===getComputedStyle(h).backgroundColor})()"))
    await pg.click('[data-a=plst][data-v=all]');await pg.wait_for_timeout(400)
    await pg.fill('[data-plq]','alan');await pg.wait_for_timeout(500)
    sr=await pg.evaluate("[...document.querySelectorAll('.plist li:not([hidden]) b')].map(x=>x.innerText)");check('search narrows the list',sr==['Alan Brook'])
    # 5. a player page with an app match added
    await pg.goto(U+'#pl-101');await pg.wait_for_timeout(1500)
    t=await body()
    check('player page: name',all(x in t for x in ['Alan Brook','Current player']))
    tips=await pg.evaluate("[...document.querySelectorAll('.plhd .plic')].map(x=>x.title)")
    check('status and rank shown as icons with a description',tips[0].startswith('Current player') and '1st of 5 all players for runs (top 20%)' in tips and await pg.evaluate("[...document.querySelectorAll('.plhd .plic')].every(x=>x.innerText.trim()===''&&x.getAttribute('aria-label'))"))
    await pg.click('.plhd .plic.top >> nth=0');await pg.wait_for_timeout(300)
    check('tapping an icon shows its description',(await pg.evaluate("(document.querySelector('.toast')||document.body).innerText")).find('(top 20%)')>=0)
    check('includes the app-scored match',' includes 1 match scored in the app' in t)
    g=await pg.evaluate("[...document.querySelectorAll('.plk .ankpi')].map(x=>x.innerText.split('\\n').reverse())")
    check('games = 5 on Play-Cricket + 1 in the app',['Games','6'] in g)
    check('charts and cards drawn',await pg.evaluate("!!document.querySelector('svg.chr')&&!!document.querySelector('.plform')&&!!document.querySelector('.plheat')&&!!document.querySelector('.plms')"))
    check('app insights link',await pg.evaluate("!!document.querySelector('a[href=\"#player-m0\"]')"))
    # 5b. the same icons on the player's personal profile
    await pg.goto(U+'#profile-u9');await pg.wait_for_timeout(1500)
    pt=await pg.evaluate("[...document.querySelectorAll('.pfbdg .plic')].map(x=>x.title)")
    check('profile shows the status and rank icons',len(pt)>=2 and pt[0].startswith('Current player') and '1st of 5 all players for runs (top 20%)' in pt)
    check('profile links to the whole career',await pg.evaluate("!!document.querySelector('.pfbdg a[href=\"#pl-101\"]')"))
    await pg.screenshot(path='player_profile_icons.png')
    # 6. junior with no senior figures
    await pg.goto(U+'#pl-106');await pg.wait_for_timeout(800)
    check('junior: empty state','No senior figures yet' in await body())
    # 7. compare
    await pg.goto(U+'#pl-101');await pg.wait_for_timeout(800)
    await pg.fill('[data-plcmp]','Bill Carter · 102');await pg.dispatch_event('[data-plcmp]','change');await pg.wait_for_timeout(900)
    check('compare opens',await pg.evaluate("location.hash")=='#pl-101~102')
    check('compare rows and two shapes',await pg.evaluate("document.querySelectorAll('.plcr').length===10&&document.querySelectorAll('.chrp').length===2"))
    check('compare charts: runs and wickets by season, how out, positions, last 10',await pg.evaluate("['Runs by Season','Wickets by Season','How They Got Out','Batting Positions','Last 10 Innings'].every(t=>document.body.innerText.includes(t))&&document.querySelectorAll('.card .ch .ln').length>=4"))
    yrs=await pg.evaluate("[...document.querySelectorAll('#plcs option')].map(o=>o.value).filter(Boolean)")
    check('compare: season list '+str(yrs),len(yrs)>=1)
    car=await pg.evaluate("document.querySelector('.plcr span').innerText")
    await pg.select_option('#plcs',yrs[-1]);await pg.wait_for_timeout(600)
    check('compare: one season changes the figures and says so',await pg.evaluate("document.querySelector('#plcs').value")==yrs[-1] and (yrs[-1]+' only') in await body())
    await pg.select_option('#plcs','');await pg.wait_for_timeout(400)
    # 7a. Compare Players in the menu: pick any two from the history
    await pg.goto(U+'#compare');await pg.wait_for_timeout(900)
    check('Compare Players menu opens the history picker',await pg.evaluate("!!document.querySelector('#cmpa')&&!!document.querySelector('a[href=\"#compareapp\"]')"))
    await pg.fill('#cmpa','Alan Brook · 101');await pg.fill('#cmpb','Bill Carter · 102');await pg.click('[data-a=plcmpgo]');await pg.wait_for_timeout(800)
    check('...and compares them',await pg.evaluate("location.hash")=='#pl-101~102')
    await pg.goto(U+'#compareapp');await pg.wait_for_timeout(900)
    check('app-scored compare still there',await pg.evaluate("location.hash")=='#compareapp' and 'Compare' in await body())
    # 7b. same button colours as Club Analytics
    await pg.goto(U+'#analytics');await pg.wait_for_timeout(900)
    an=await pg.evaluate("(()=>{const b=document.querySelector('.anst button.on'),o=document.querySelector('.anst button:not(.on)');return [getComputedStyle(b).backgroundColor,getComputedStyle(b).color,getComputedStyle(o).backgroundColor,getComputedStyle(b.parentNode).backgroundColor]})()")
    await pg.goto(U+'#pl');await pg.wait_for_timeout(900)
    pl=await pg.evaluate("(()=>{const b=document.querySelector('.anst button.on'),o=document.querySelector('.anst button:not(.on)');return [getComputedStyle(b).backgroundColor,getComputedStyle(b).color,getComputedStyle(o).backgroundColor,getComputedStyle(b.parentNode).backgroundColor]})()")
    check('All / Current / Ex buttons look the same as on Club Analytics',an==pl)
    # 8. widths
    await pg.set_viewport_size({'width':430,'height':900});await pg.goto(U+'#pl-101');await pg.wait_for_timeout(700)
    cls=await pg.evaluate("[...document.querySelectorAll('.plform span')].map(s=>s.className)")
    check('last 10 innings coloured by score band',bool(cls) and all(c in ('pf0','pf1','pf11','pf25','pf50','pf100','') for c in cls) and any(cls))
    check('score band key shown',await pg.locator('.pfkey').count()>=1)
    t=await pg.inner_text('#app')
    check('best partnerships with partner',"Best Partnerships" in t and 'with Bill Carter' in t and '120*' in t)
    await pg.goto(U+'#pl-102');await pg.wait_for_timeout(700);t2=await pg.inner_text('#app')
    await pg.goto(U+'#pl-101');await pg.wait_for_timeout(700)
    ax=await pg.evaluate("[...document.querySelectorAll('.ch .axt')].map(e=>e.textContent)")
    print(ax);check('career arc axes labelled','Season' in ax and 'Runs' in ax)
    ms=await pg.evaluate("[...document.querySelectorAll('.plms')].map(e=>[e.innerText,e.querySelector('.plbar i').style.width])")
    print(ms);check('milestone bar = total of milestone (730 of 1,000 = 73%)',any('730' in t and w=='73%' for t,w in ms))
    await pg.goto(U+'#pl-102');await pg.wait_for_timeout(700)
    await pg.goto(U+'#pl-101');await pg.wait_for_timeout(700)
    check('player shape: table closed by default, web and legend showing',await pg.evaluate("!document.querySelector('#plshpd').open&&!!document.querySelector('.chr .chrp')&&!!document.querySelector('.chdots')"))
    await pg.click('#plshpd summary');await pg.click('[data-a=plst][data-v=cur]');await pg.wait_for_timeout(500)
    check('player shape: opened table stays open after changing tab',await pg.evaluate("document.querySelector('#plshpd').open&&/of /.test(document.querySelector('.plshp').innerText)"))
    await pg.click('[data-a=plst][data-v=all]');await pg.wait_for_timeout(300)
    check('no photo: none shown',await pg.evaluate("!document.querySelector('.plph')"))
    await pg.evaluate("(()=>{const d=JSON.parse(localStorage.getItem('mockdb'));const m=d.club.main.members.find(x=>String(x.pc)==='101');d.cards=d.cards||{};d.cards[m.id]=Object.assign({},d.cards[m.id],{photo:'data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=='});localStorage.setItem('mockdb',JSON.stringify(d))})()")
    await pg.reload();await pg.wait_for_timeout(1200)
    check('profile photo shown on the player page',await pg.evaluate("!!document.querySelector('.plhd img.plph[src^=\"data:image/\"]')"))
    t=await pg.inner_text('#app')
    await pg.click('[data-a=plbt][data-v=bowl]');await pg.wait_for_timeout(300);t=await pg.inner_text('#app')
    check('by team: bowling tab','Overs' in t and '3/20' in t)
    await pg.click('[data-a=plbt][data-v=field]');await pg.wait_for_timeout(300);t=await pg.inner_text('#app')
    check('by team: fielding tab','Victims' in t)
    await pg.select_option('#plbts','2025');await pg.wait_for_timeout(400);t=await pg.inner_text('#app')
    check('by team: one season shows all teams together','All teams, 2025' in t)
    await pg.select_option('#plbts','');await pg.click('[data-a=plbt][data-v=bat]');await pg.wait_for_timeout(300)
    check('career average points labelled',await pg.evaluate("[...document.querySelectorAll('svg.ch text.axn')].length")>0)
    t=await pg.inner_text('#app')
    check('runs tile and wickets tile for a player who bowls','Where the Runs Came From' in t and 'How the Wickets Came' in t)
    await pg.evaluate("(()=>{const d=JSON.parse(localStorage.getItem('mockdb'));const m=d.club.main.members.find(x=>String(x.pc)==='101');m.role='Batter';localStorage.setItem('mockdb',JSON.stringify(d))})()")
    await pg.reload();await pg.wait_for_timeout(1200);t=await pg.inner_text('#app')
    check('squad role Batter: no wickets tile, runs tile kept','How the Wickets Came' not in t and 'Where the Runs Came From' in t)
    await pg.evaluate("(()=>{const d=JSON.parse(localStorage.getItem('mockdb'));const m=d.club.main.members.find(x=>String(x.pc)==='101');delete m.role;localStorage.setItem('mockdb',JSON.stringify(d))})()")
    await pg.reload();await pg.wait_for_timeout(1200)
    check('player best bowling figures','Best Bowling Figures' in t2 and '5/21' in t2 and '2 maidens' in t2)
    await pg.goto(U+'#pl-101');await pg.wait_for_timeout(700)
    check('most often out to (short name)','Most Often Out To' in t and 'Xavier Q' in t and 'Xavier Quinn' not in t)
    el=pg.locator('.plform').first;await el.scroll_into_view_if_needed();bx=await el.bounding_box()
    await pg.screenshot(path='last10-colours.png',clip={'x':0,'y':max(bx['y']-50,0),'width':430,'height':bx['height']+110})
    for w,h in [(360,800),(768,1024),(1280,900)]:
      await pg.set_viewport_size({'width':w,'height':h})
      for v in ['#pl','#pl-101','#pl-101~102']:
        await pg.goto(U+v);await pg.wait_for_timeout(700)
        check(f'{w} px {v}: no sideways scrolling',not await pg.evaluate("document.documentElement.scrollWidth>innerWidth"))
      await pg.goto(U+'#pl-101');await pg.wait_for_timeout(700);await pg.screenshot(path=f'player_page_{w}.png',full_page=True)
    await b.close()
    print('FAILED:',', '.join(fails) if fails else 'none')
    print(errs)
asyncio.run(main())

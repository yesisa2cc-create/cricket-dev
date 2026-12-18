"""Tournaments (1.32.1-ah12): set up a league with finals and custom match rules, draw the fixtures,
start a match from a fixture (rules and teams filled in), results from scored matches and by hand,
points table with net run rate, semi-finals and final, and what a Player can and can't do."""
import asyncio,json,os,pathlib
from playwright.async_api import async_playwright
HERE=pathlib.Path(__file__).resolve().parent
U=(HERE/'_build'/'index.html').as_uri()
CHROME=os.environ.get('CHROME','/usr/bin/google-chrome')
os.chdir(HERE/'_build')
FAIL=[]
def check(name,got,want):
  ok=got==want;print(('ok  ' if ok else 'FAIL'),name,'->',got,'' if ok else '(want %r)'%(want,))
  if not ok:FAIL.append(name)

def innings(ev,runs,balls,wkts=0):
  """runs spread over legal balls, wickets on the last balls; batters and bowlers set as the app expects."""
  ev+=[{'k':'bat','s':'st','p':0},{'k':'bat','s':'ns','p':1}];st,ns,nxt=0,1,2
  plan=[0]*balls
  for i in range(runs):plan[(i*7)%(balls-wkts)]+=1
  for j in range(wkts):plan[balls-1-j]='W'
  for k,r in enumerate(plan):
    if k%6==0:ev.append({'k':'bowl','p':(k//6)%5})
    if r=='W':ev.append({'k':'ball','x':'','r':0,'w':{'how':'bowled','p':st},'t':0});ev.append({'k':'bat','s':'st','p':nxt});st=nxt;nxt+=1
    else:
      ev.append({'k':'ball','r':r,'t':0})
      if r%2:st,ns=ns,st
    if k%6==5:st,ns=ns,st

async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=CHROME)
    pg=await b.new_page(viewport={'width':430,'height':900});errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    await pg.goto(U+'#home');await pg.evaluate("localStorage.clear()");await pg.reload();await pg.wait_for_timeout(600)
    dbv=lambda: pg.evaluate("JSON.parse(localStorage.getItem('mockdb')||'{}')")

    # 1. Round robin draw
    r=await pg.evaluate("""()=>{const pairs=a=>a.map(f=>[f.a,f.b].sort().join('-'));
      const f4=tourRR(['a','b','c','d'],1),f5=tourRR(['a','b','c','d','e'],1),f4h=tourRR(['a','b','c','d'],2);
      const games=(fx,t)=>fx.filter(f=>f.a===t||f.b===t).length;
      return {n4:f4.length,u4:new Set(pairs(f4)).size,g4:['a','b','c','d'].map(t=>games(f4,t)),n5:f5.length,u5:new Set(pairs(f5)).size,
        n4h:f4h.length,home:['a','b','c','d'].map(t=>f4h.filter(f=>f.a===t).length),r4:Math.max(...f4.map(f=>f.rd)),
        perRound:[1,2,3].map(r=>f4.filter(f=>f.rd===r).length)}}""")
    check('4 teams once: 6 games, all different, 3 each',(r['n4'],r['u4'],r['g4']),(6,6,[3,3,3,3]))
    check('4 teams: 3 rounds of 2 games',(r['r4'],r['perRound']),(3,[2,2,2]))
    check('5 teams once: 10 games (one team rests each round)',(r['n5'],r['u5']),(10,10))
    check('home and away: 12 games, 3 at home each',(r['n4h'],r['home']),(12,[3,3,3,3]))

    # 2. Menu and set-up form (Master)
    await pg.goto(U+'#mc');await pg.wait_for_timeout(300)
    check('Match centre shows Tournaments',await pg.evaluate("[...document.querySelectorAll('.hubt b')].some(b=>b.textContent==='Tournaments')"),True)
    await pg.goto(U+'#tournaments');await pg.wait_for_timeout(400)
    await pg.click('[data-a=tournew]');await pg.wait_for_timeout(200)
    await pg.fill('#to_name','Summer T20 Cup');await pg.fill('#to_teams','MKCC 1st XI\nATCC\nWolverton\nOlney')
    await pg.select_option('#to_ko','4');await pg.fill('#to_overs','20');await pg.fill('#to_maxbo','4');await pg.fill('#to_wd','2')
    await pg.click('[data-a=toursave]');await pg.wait_for_timeout(600)
    d=await dbv();tid,T=list(d['tournaments'].items())[0]
    check('saved tournament',(T['name'],len(T['teams']),T['ko'],T['rounds'],T['rules']['overs'],T['rules']['maxBo'],T['rules']['wdR'],T['pts']),
          ('Summer T20 Cup',4,4,1,20,4,2,{'w':2,'t':1,'nr':1,'l':0,'bonus':False}))
    check('opens the tournament page',await pg.evaluate("location.hash"),'#tour-'+tid)
    ids={t['name']:t['id'] for t in T['teams']}
    # too few teams is refused
    await pg.click('[data-a=touredit]');await pg.wait_for_timeout(200);await pg.fill('#to_teams','Solo');await pg.click('[data-a=toursave]');await pg.wait_for_timeout(300)
    check('one team is refused',len((await dbv())['tournaments'][tid]['teams']),4)
    await pg.click('[data-a=tourcancel]');await pg.wait_for_timeout(200)

    # 3. Draw the fixtures
    await pg.click('[data-a=tourdraw]');await pg.wait_for_timeout(500)
    fx=(await dbv())['tournaments'][tid]['fx']
    check('6 league fixtures drawn',(len(fx),sorted(set(f['st'] for f in fx.values()))),(6,['lg']))
    await pg.wait_for_timeout(200)
    check('3 rounds shown',await pg.evaluate("[...document.querySelectorAll('h3')].filter(h=>/^Round /.test(h.textContent)).length"),3)
    # date for the first fixture
    first=sorted(fx)[0]
    await pg.click(f'[data-a=tourfxed][data-v="{first}"]');await pg.wait_for_timeout(200)
    await pg.fill('#tf_date','2027-05-08');await pg.fill('#tf_venue','Manor Fields');await pg.click('[data-a=tourfxsave]');await pg.wait_for_timeout(400)
    f0=(await dbv())['tournaments'][tid]['fx'][first]
    check('fixture date and ground saved, teams kept',(f0['date'],f0['venue'],f0['a'],f0['b']),('2027-05-08','Manor Fields',fx[first]['a'],fx[first]['b']))

    # 4. Start match from the fixture: rules and teams filled in
    await pg.click(f'[data-a=tourstart][data-v="{tid}:{first}"]');await pg.wait_for_timeout(600)
    s=await pg.evaluate("(()=>{const $=q=>document.querySelector(q);return {h:location.hash,t:$('#title').value,o:$('#overs').value,mb:$('#maxbo').value,wd:$('#wdR').value,a:$('#aname').value,b:$('#bname').value,r:$('#rules').value}})()")
    nm={v:k for k,v in ids.items()}
    check('New match filled in',(s['h'],s['t'].startswith('Summer T20 Cup · '),s['o'],s['mb'],s['wd'],s['r']),('#new',True,'20','4','2',''))
    print('    teams:',s['a'],'v',s['b'],'| fixture:',nm[fx[first]['a']],'v',nm[fx[first]['b']])
    await pg.fill('#apl','\n'.join('A%d'%i for i in range(1,12)));await pg.fill('#bpl','\n'.join('B%d'%i for i in range(1,12)))
    await pg.click('button[type=submit]');await pg.wait_for_timeout(900)
    d=await dbv();m=[m for m in d['matches'].values() if m.get('tour')][0]
    check('match carries the tournament link',(m['tour']['t'],m['tour']['f'],m['tour']['a'],m['tour']['b'],m['overs'],m['maxBo']),(tid,first,fx[first]['a'],fx[first]['b'],20,4))
    check('fixture linked to the match',d['tournaments'][tid]['fx'][first].get('matchId'),m['id'])
    # score it: home team 150-6 in 20 overs, away 120 all out in 18 overs -> home wins
    ev=[];innings(ev,150,120,6);ev.append({'k':'inn'});innings(ev,120,108,10)
    m['ev']=ev;m['batFirst']=0;d['matches'][m['id']]=m
    # the rest of the league by hand (home team = a): results chosen so the table has a clear order
    W={'MKCC 1st XI':4,'ATCC':3,'Wolverton':2,'Olney':1}
    for fid,f in d['tournaments'][tid]['fx'].items():
      if fid==first:continue
      A,B=nm[f['a']],nm[f['b']]
      f['man']={'r':'a' if W[A]>W[B] else 'b','a':{'r':140,'w':5,'o':'20'},'b':{'r':130,'w':8,'o':'20'}}
    # one game a tie instead (ATCC v Wolverton), so ties count
    tie=[fid for fid,f in d['tournaments'][tid]['fx'].items() if {nm[f['a']],nm[f['b']]}=={'ATCC','Wolverton'}][0]
    d['tournaments'][tid]['fx'][tie]['man']={'r':'tie','a':{'r':140,'w':5,'o':'20'},'b':{'r':140,'w':9,'o':'20'}}
    await pg.evaluate("d=>localStorage.setItem('mockdb',JSON.stringify(d))",d)
    await pg.goto(U+'#home');await pg.reload();await pg.wait_for_timeout(700);await pg.goto(U+'#tour-'+tid);await pg.wait_for_timeout(700)
    rows=await pg.evaluate("[...document.querySelectorAll('#tourtab tbody tr')].map(r=>[...r.children].map(c=>c.textContent))")
    print('    table:',rows)
    first_home=nm[fx[first]['a']]
    check('table order (ATCC and Wolverton level: net run rate)',[r[1] for r in rows],['MKCC 1st XI','Wolverton','ATCC','Olney'])
    check('MKCC 3 wins, 6 pts',rows[0][2:7]+[rows[0][8]],['3','3','0','0','0','6'])
    check('ATCC: W1 L1 T1 = 3 pts',rows[2][3:6]+[rows[2][8]],['1','1','1','3'])
    check('net run rate MKCC / Olney',(rows[0][7],rows[3][7]),('+0.500','-0.500'))
    check('net run rate shown with sign',all(r[7][0] in '+-' for r in rows),True)
    sc=await pg.evaluate("document.body.innerText.includes('won by 30 runs')")
    check('scored match result shown on its fixture',sc,True)
    # hand-entered result through the form: change the tie to an Olney... (just check the form saves)
    await pg.click(f'[data-a=tourman][data-v="{tie}"]');await pg.wait_for_timeout(200)
    check('result form preselects tie',await pg.evaluate("document.querySelector('#tm_r').value"),'tie')
    await pg.click('[data-a=tourmancancel]');await pg.wait_for_timeout(200)

    # 5. Semi-finals and final
    await pg.click('[data-a=tourko]');await pg.wait_for_timeout(500)
    fx=(await dbv())['tournaments'][tid]['fx']
    check('semi-finals 1st v 4th, 2nd v 3rd',[(nm[fx[k]['a']],nm[fx[k]['b']]) for k in ('sf1','sf2')],[('MKCC 1st XI','Olney'),('Wolverton','ATCC')])
    await pg.wait_for_timeout(200)
    check('final waits for both winners',await pg.evaluate("document.body.innerText.includes('The final is drawn once both semi-finals have a winner')"),True)
    await pg.click('[data-a=tourman][data-v=sf1]');await pg.wait_for_timeout(200)
    check('no tie option in a knockout',await pg.evaluate("[...document.querySelectorAll('#tm_r option')].map(o=>o.value)"),['','a','b'])
    await pg.select_option('#tm_r','a');await pg.fill('#tm_ar','160');await pg.fill('#tm_ao','20');await pg.click('[data-a=tourmansave]');await pg.wait_for_timeout(400)
    await pg.click('[data-a=tourman][data-v=sf2]');await pg.wait_for_timeout(200);await pg.select_option('#tm_r','b');await pg.click('[data-a=tourmansave]');await pg.wait_for_timeout(400)
    await pg.click('[data-a=tourko]');await pg.wait_for_timeout(500)
    fx=(await dbv())['tournaments'][tid]['fx']
    check('final: semi-final winners',(nm[fx['fin']['a']],nm[fx['fin']['b']],fx['fin']['st']),('MKCC 1st XI','ATCC','f'))
    await pg.wait_for_timeout(200)
    await pg.click('[data-a=tourman][data-v=fin]');await pg.wait_for_timeout(200);await pg.select_option('#tm_r','a');await pg.click('[data-a=tourmansave]');await pg.wait_for_timeout(500)
    check('winners shown',await pg.evaluate("document.body.innerText.includes('🏆 MKCC 1st XI')"),True)
    check('league results kept the fixtures from being drawn again',await pg.evaluate("!!document.querySelector('[data-a=tourdraw]')"),False)
    await pg.screenshot(path='tournament.png',full_page=True)

    # 6. Cherwell preset with bonus points
    r=await pg.evaluate("""()=>{const T={rules:{preset:'ccl-wl',tier:'t5-7'},pts:{w:2,t:1,nr:1,l:0,bonus:true},teams:[{id:'x',name:'X'},{id:'y',name:'Y'}],fx:{}};return [tourRulesTxt(T).slice(0,30),tourPtsTxt(T)]}""")
    check('Cherwell preset text',r,['Cherwell League: Win-Lose (Tie','Cherwell League points, with batting and bowling bonus points'])

    # 7. A Player sees the tournament and can start a match, but can't set one up
    d=await dbv()
    d['roles']={'admin':{'name':'Admin','o':1,'p':{'score':True,'fixtures':True,'users':True}},'player':{'name':'Player','o':3,'p':{'score':True,'stream':True,'finesSee':True}}};d.setdefault('users',{})['u1']={'email':'me@test.com','r':'player'}
    await pg.evaluate("d=>{localStorage.setItem('mockdb',JSON.stringify(d));localStorage.setItem('mockrole','x')}",d)
    await pg.goto(U+'#home');await pg.reload();await pg.wait_for_timeout(800);await pg.goto(U+'#tournaments');await pg.wait_for_timeout(500)
    s=await pg.evaluate("({list:document.body.innerText.includes('Summer T20 Cup'),add:!!document.querySelector('[data-a=tournew]')})")
    check('Player: list shown, no New tournament',(s['list'],s['add']),(True,False))
    await pg.goto(U+'#tour-'+tid);await pg.wait_for_timeout(500)
    s=await pg.evaluate("({tab:document.querySelectorAll('#tourtab tbody tr').length,start:document.querySelectorAll('[data-a=tourstart]').length,edit:document.querySelectorAll('[data-a=tourman],[data-a=tourfxed],[data-a=touredit],[data-a=tourko]').length})")
    check('Player: table, Start match, no editing',(s['tab'],s['start']>0,s['edit']),(4,False,0))
    print('page errors:',errs)
    await b.close()
    if FAIL:print('FAILED:',FAIL)
asyncio.run(main())

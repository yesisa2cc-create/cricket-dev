"""Tournaments (1.32.1-ah12): 3-step set-up wizard, cached rules and points, stages and groups, fixtures with officials,
starting a match from a fixture, results (scored and by hand), points table with NRR, adjustments, knockouts, leaderboards,
share pictures, join link with requests, withdrawn teams, co-admins, the public page and ball-type separation."""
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
  ev+=[{'k':'bat','s':'st','p':0},{'k':'bat','s':'ns','p':1}];st,ns,nxt=0,1,2
  plan=[0]*balls
  for i in range(runs):plan[(i*7)%(balls-wkts)]+=1
  for j in range(wkts):plan[balls-1-j]='W'
  for k,r in enumerate(plan):
    if k%6==0:ev.append({'k':'bowl','p':(k//6)%5})
    if r=='W':ev.append({'k':'ball','x':'','r':0,'w':{'how':'caught','p':st,'f':3},'t':0});ev.append({'k':'bat','s':'st','p':nxt});st=nxt;nxt+=1
    else:
      ev.append({'k':'ball','r':r,'t':0})
      if r%2:st,ns=ns,st
    if k%6==5:st,ns=ns,st

async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=CHROME)
    pg=await b.new_page(viewport={'width':430,'height':900});errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    await pg.goto(U+'#home');await pg.evaluate("localStorage.clear();sessionStorage.clear()");await pg.reload();await pg.wait_for_timeout(600)
    dbv=lambda: pg.evaluate("JSON.parse(localStorage.getItem('mockdb')||'{}')")
    async def go(h,t=500):await pg.goto(U+h);await pg.wait_for_timeout(t)
    async def click(sel,t=350):await pg.click(sel);await pg.wait_for_timeout(t)
    async def save(d):await pg.evaluate("d=>localStorage.setItem('mockdb',JSON.stringify(d))",d)

    # 1. Round robin with byes
    r=await pg.evaluate("""()=>{const pairs=a=>a.map(f=>[f.a,f.b].sort().join('-'));
      const f4=tourRR(['a','b','c','d'],1),f5=tourRR(['a','b','c','d','e'],1),f4h=tourRR(['a','b','c','d'],2);
      const games=(fx,t)=>fx.filter(f=>f.a===t||f.b===t).length;
      return {n4:f4.length,u4:new Set(pairs(f4)).size,g4:['a','b','c','d'].map(t=>games(f4,t)),n5:f5.length,u5:new Set(pairs(f5)).size,r5:Math.max(...f5.map(f=>f.rd)),
        n4h:f4h.length,home:['a','b','c','d'].map(t=>f4h.filter(f=>f.a===t).length)}}""")
    check('4 teams once: 6 games, all different, 3 each',(r['n4'],r['u4'],r['g4']),(6,6,[3,3,3,3]))
    check('5 teams: 10 games over 5 rounds (one rests each round)',(r['n5'],r['u5'],r['r5']),(10,10,5))
    check('home and away: 12 games, 3 at home each',(r['n4h'],r['home']),(12,[3,3,3,3]))

    # 2. Wizard (Master)
    await go('#mc',300)
    check('Match centre shows Tournaments',await pg.evaluate("[...document.querySelectorAll('.hubt b')].some(b=>b.textContent==='Tournaments')"),True)
    await go('#tournaments',400);await click('[data-a=tournew]')
    await pg.fill('#tw_name','Summer T20 Cup');await pg.fill('#tw_short','X');await click('[data-a=twgo][data-v="2"]')
    check('short name must be 2-6',await pg.evaluate("!!document.querySelector('#tw_name')"),True)
    await pg.fill('#tw_short','mkt20');await pg.fill('#tw_start','2027-06-01');await pg.fill('#tw_end','2027-05-01');await click('[data-a=twgo][data-v="2"]')
    check('end before start refused',await pg.evaluate("!!document.querySelector('#tw_name')"),True)
    await pg.fill('#tw_end','2027-08-31');await pg.select_option('#tw_ball','tennis');await pg.select_option('#tw_age','u17');await pg.select_option('#tw_gen','boys')
    await pg.select_option('#tw_own','solo');await click('[data-a=twgo][data-v="1"]')   # re-render step 1 with the branding fields
    check('standalone shows branding fields',await pg.evaluate("['#tw_f_logo','#tw_f_banner','#tw_sponname','#tw_c1'].every(q=>!!document.querySelector(q))"),True)
    await pg.fill('#tw_sponname','Acme Kits');await pg.fill('#tw_sponurl','https://example.com')
    await click('[data-a=twgo][data-v="2"]')
    await pg.fill('#tw_overs','20');await pg.fill('#tw_wk','8');await pg.fill('#tw_maxbo','4');await pg.fill('#tw_wd','2');await pg.fill('#tw_pp','6');await pg.select_option('#tw_bpo','8');await pg.check('#tw_lms')
    await pg.select_option('#tw_pp_preset','custom');await click('[data-a=twgo][data-v="2"]')
    await pg.fill('#tw_pw','3');await pg.fill('#tw_pt','1.5');await pg.fill('#tw_pnr','1');await pg.fill('#tw_pl','0')
    await click('[data-a=twgo][data-v="3"]')
    await click('[data-a=twsave]')
    check('publish needs two teams',await pg.evaluate("!!document.querySelector('#tourwiz')"),True)
    await click('[data-a=twadd][data-v="club|MKCC 1st XI"]')
    for n in ['ATCC','Wolverton']:
      await pg.fill('#tw_new',n);await click('[data-a=twaddname]')
    await click('[data-a=twph]')
    check('placeholder added',await pg.evaluate("document.querySelector('#tw_tm_3').value"),'Team 1')
    await pg.fill('#tw_tm_3','Olney');await click('[data-a=twsave]',700)
    d=await dbv();tid,T=list(d['tournaments'].items())[0]
    check('saved basics',(T['name'],T['short'],T['own'],T['ball'],T['cat'],T['start'],T['end'],T['spon']['name'],T['host']),('Summer T20 Cup','MKT20','solo','tennis',{'age':'u17','gen':'boys'},'2027-06-01','2027-08-31','Acme Kits','mkcc'))
    R=T['rules'];check('saved rules',(R['overs'],R['wk'],R['maxBo'],R['wdR'],R['pp'],R['bpo'],R['lms']),(20,8,4,2,6,8,True))
    check('custom decimal points',{k:T['pts'][k] for k in 'w t nr l'.split()},{'w':3,'t':1.5,'nr':1,'l':0})
    check('teams and default league stage',([t['name'] for t in T['teams']],len(T['stages']),len(T['stages'][0]['groups'][0]['teams'])),(['MKCC 1st XI','ATCC','Wolverton','Olney'],1,4))
    check('opens on Set-up',(await pg.evaluate("location.hash"),await pg.evaluate("document.body.innerText.includes('Set-up checklist')")),('#tour-'+tid,True))
    ids={t['name']:t['id'] for t in T['teams']};nm={v:k for k,v in ids.items()}

    # 3. Draw fixtures, edit one with officials
    await click('[data-a=tourdraw]',600)
    fx=(await dbv())['tournaments'][tid]['fx'];check('6 fixtures drawn',len(fx),6)
    first=sorted(fx,key=lambda k:fx[k]['n'])[0]
    await click('[data-a=tourtab][data-v=fx]')
    await click(f'[data-a=tourfxed][data-v="{first}"]')
    await pg.fill('#tf_date','2027-06-05');await pg.fill('#tf_venue','Manor Fields');await pg.fill('#tf_sc','Sam Scorer');await pg.fill('#tf_ump','A Ump, B Ump');await click('[data-a=tourfxsave]',500)
    f0=(await dbv())['tournaments'][tid]['fx'][first]
    check('fixture date, ground, officials saved',(f0['date'],f0['venue'],f0['off']['sc'],f0['off']['ump']),('2027-06-05','Manor Fields','Sam Scorer','A Ump, B Ump'))
    check('officials shown on the fixture',await pg.evaluate("document.body.innerText.includes('Scorer: Sam Scorer')"),True)

    # 4. Start match: rules filled in, scorer can override
    await click(f'[data-a=tourstart][data-v="{tid}:{first}"]',700)
    s=await pg.evaluate("(()=>{const $=q=>document.querySelector(q);return {h:location.hash,t:$('#title').value,o:$('#overs').value,mb:$('#maxbo').value,wd:$('#wdR').value,wk:$('#maxwk').value,ball:$('#ballt').value,note:$('#tournote').textContent}})()")
    check('New match filled in from the tournament',(s['h'],s['t'].startswith('MKT20 · '),s['o'],s['mb'],s['wd'],s['wk'],s['ball'],'changes this match only' in s['note']),('#new',True,'20','4','2','8','tennis',True))
    await pg.fill('#overs','18')  # rain: this match only
    await pg.fill('#apl','\n'.join('A%d'%i for i in range(1,12)));await pg.fill('#bpl','\n'.join('B%d'%i for i in range(1,12)))
    await click('button[type=submit]',900)
    d=await dbv();m=[m for m in d['matches'].values() if m.get('tour')][0]
    check('match carries tournament link, ball, wickets; override kept to the match',(m['tour']['t'],m['tour']['f'],m['ball'],m['maxWk'],m['overs'],d['tournaments'][tid]['rules']['overs']),(tid,first,'tennis',8,18,20))
    check('fixture linked to the match',d['tournaments'][tid]['fx'][first].get('matchId'),m['id'])
    ev=[];innings(ev,150,108,6);ev.append({'k':'inn'});innings(ev,120,96,8)
    m['ev']=ev;m['batFirst']=0;d['matches'][m['id']]=m
    W={'MKCC 1st XI':4,'ATCC':3,'Wolverton':2,'Olney':1}
    for fid,f in d['tournaments'][tid]['fx'].items():
      if fid==first:continue
      f['man']={'r':'a' if W[nm[f['a']]]>W[nm[f['b']]] else 'b','a':{'r':140,'w':5,'o':'20'},'b':{'r':130,'w':7,'o':'20'}}
    tie=[fid for fid,f in d['tournaments'][tid]['fx'].items() if {nm[f['a']],nm[f['b']]}=={'ATCC','Wolverton'}][0]
    d['tournaments'][tid]['fx'][tie]['man']={'r':'tie','a':{'r':140,'w':5,'o':'20'},'b':{'r':140,'w':6,'o':'20'}}
    await save(d)
    await go('#home',300);await pg.reload();await pg.wait_for_timeout(700);await go('#tour-'+tid,700)
    await click('[data-a=tourtab][data-v=fx]',400)
    check('8 wickets ends the innings: scored match result',await pg.evaluate("document.body.innerText.includes('won by 30 runs')"),True)
    await click('[data-a=tourtab][data-v=table]',400)
    rows=await pg.evaluate("[...document.querySelectorAll('.tourtab tbody tr')].map(r=>[...r.children].map(c=>c.textContent))")
    print('    table:',rows)
    check('table order',[r[1] for r in rows],['MKCC 1st XI','Wolverton','ATCC','Olney'])
    check('MKCC 3 wins x 3 pts',rows[0][2:7]+[rows[0][8]],['3','3','0','0','0','9'])
    check('ATCC: W1 L1 T1 = 4.5 pts (decimals)',rows[2][3:6]+[rows[2][8]],['1','1','1','4.5'])
    check('standalone: own colour, no host club name in header',await pg.evaluate("[getComputedStyle(document.querySelector('.top')).backgroundColor,document.querySelector('.top').innerText.includes('Milton Keynes')]"),['rgb(11, 59, 44)',False])
    check('title sponsor shown',await pg.evaluate("document.querySelector('.top').innerText.includes('Acme Kits')"),True)

    # 5. Adjustments stay when results change
    await click('[data-a=tourtab][data-v=setup]')
    await pg.select_option('#ta_team',ids['Olney']);await pg.fill('#ta_pts','0.5');await pg.fill('#ta_note','Fair play award');await click('[data-a=touradj]',500)
    await pg.select_option('#ta_team',ids['ATCC']);await pg.fill('#ta_pts','-2');await pg.fill('#ta_note','Slow over rate');await click('[data-a=touradj]',500)
    await click('[data-a=tourtab][data-v=fx]')
    await click(f'[data-a=tourman][data-v="{tie}"]');await pg.fill('#tm_ar','150');await click('[data-a=tourmansave]',500)
    await click('[data-a=tourtab][data-v=table]')
    rows=await pg.evaluate("[...document.querySelectorAll('.tourtab tbody tr')].map(r=>[r.children[1].textContent,r.children[8].textContent])")
    check('adjustments kept after a result changed',dict(rows),{'MKCC 1st XI':'9','Wolverton':'4.5','ATCC':'2.5*','Olney':'0.5*'})
    check('reasons shown',await pg.evaluate("document.body.innerText.includes('Slow over rate')&&document.body.innerText.includes('Fair play award')"),True)

    # 6. Share pictures
    await click('[data-a=tourshare]',800)
    check('table picture made',await pg.evaluate("(window.__tourLastImg||'').startsWith('data:image/png')&&window.__tourLastImg.length>5000"),True)
    await pg.evaluate("window.__tourLastImg=''");await click('[data-a=tourtab][data-v=fx]')
    await click(f'[data-a=tourshare][data-v="{tid}:fx:{first}"]',800)
    check('match summary picture made',await pg.evaluate("(window.__tourLastImg||'').startsWith('data:image/png')"),True)

    # 7. Leaderboards
    await click('[data-a=tourtab][data-v=stats]')
    lb=await pg.evaluate("[...document.querySelectorAll('#tourlead tbody tr')].slice(0,2).map(r=>r.children[0].textContent)")
    check('batting leaderboard from the scored match',len(lb)==2 and all(x[0] in 'AB' for x in lb),True)
    for k in ['bowl','field','mvp']:
      await click(f'[data-a=tourstab][data-v={k}]',200)
      check(k+' leaderboard has rows',await pg.evaluate("document.querySelectorAll('#tourlead tbody tr').length>0"),True)

    # 8. Stages: semi-finals from the top 4, then a final
    await click('[data-a=tourtab][data-v=setup]')
    await pg.fill('#ts_q_0','4');await click('[data-a=tourstsave][data-v="%s:0"]'%tid,500)
    await click(f'[data-a=tourstadd][data-v="{tid}:ko"]',500);await click(f'[data-a=tourstfill][data-v="{tid}:1"]',600)
    d=await dbv();T=d['tournaments'][tid];sf=[f for f in T['fx'].values() if f['sg']=='s2']
    check('semi-finals 1v4, 2v3',sorted((nm[f['a']],nm[f['b']]) for f in sf),sorted([('MKCC 1st XI','Olney'),('Wolverton','ATCC')]))
    for fid,f in T['fx'].items():
      if f['sg']=='s2':f['man']={'r':'a'}
    await save(d);await pg.wait_for_timeout(300)
    await click(f'[data-a=tourstadd][data-v="{tid}:ko"]',500);await click(f'[data-a=tourstfill][data-v="{tid}:2"]',600)
    d=await dbv();T=d['tournaments'][tid];fin=[(k,f) for k,f in T['fx'].items() if f['sg']=='s3']
    check('final from the semi-final winners',sorted([nm[fin[0][1]['a']],nm[fin[0][1]['b']]]),['MKCC 1st XI','Wolverton'])
    T['fx'][fin[0][0]]['man']={'r':'b'};await save(d);await pg.reload();await pg.wait_for_timeout(900)
    await click('[data-a=tourtab][data-v=table]')
    check('winners shown',await pg.evaluate("document.body.innerText.includes('🏆 '+%s)"%json.dumps(nm[fin[0][1]['b']])),True)
    r=await pg.evaluate("""()=>{const T={teams:'abcdef'.split('').map(x=>({id:x,name:x.toUpperCase()})),pts:{preset:'std'},stages:[{id:'s1',type:'league',q:2,groups:[{id:'g1',name:'Group A',teams:['a','b','c']},{id:'g2',name:'Group B',teams:['d','e','f']}]},{id:'s2',type:'ko',groups:[]}],fx:{}};
      let n=0;[['a','b','a'],['a','c','a'],['b','c','b'],['d','e','d'],['d','f','d'],['e','f','e']].forEach(([x,y,w])=>{n++;T.fx['f'+n]={n,sg:'s1',gp:x<'d'?'g1':'g2',a:x,b:y,man:{r:w===x?'a':'b'}}});
      const ko=tourFill(T,1).pairs.map(p=>p.join('v'));T.stages[1]={id:'s2',type:'league',q:2,groups:[{id:'g1',name:'',teams:[]}]};
      return [ko,tourFill(T,1).teams]}""")
    check('two groups: A1 v B2, A2 v B1',r[0],['ave','bvd'])
    check('Super stage gets the top 2 of each group',r[1],['a','d','b','e'])

    # 9. Join link: another club's user asks to enter a team
    code=(await dbv())['tournaments'][tid]['join']
    await pg.evaluate("sessionStorage.setItem('mockuid','u9');sessionStorage.setItem('mockemail','cap@olney.test')")
    await go('#tjoin-%s.%s'%(tid,code),300);await pg.reload();await pg.wait_for_timeout(900)
    check('join page shows the form',await pg.evaluate("!!document.querySelector('#tj_team')"),True)
    async def ask():
      await pg.select_option('#tj_pick','');await pg.fill('#tj_team','Olney Town 2nd XI');await pg.fill('#tj_cname','Chris Captain');await pg.fill('#tj_note','Saturday side');await click('[data-a=tjsend]',600)
    await ask()
    rq=(await dbv())['treq'][tid]['u9']
    check('request saved as pending',[(k,v['status'],v['cname']) for k,v in rq.items()],[('olney-town-2nd-xi','pending','Chris Captain')])
    await ask()
    check('same team twice is blocked',(len((await dbv())['treq'][tid]['u9']),await pg.evaluate("document.querySelectorAll('[data-a=tjwd]').length")),(1,1))
    await click('[data-a=tjwd]',500)
    check('own request withdrawn',(await dbv())['treq'][tid]['u9']['olney-town-2nd-xi']['status'],'withdrawn')
    await ask()
    check('can ask again after withdrawing',(await dbv())['treq'][tid]['u9']['olney-town-2nd-xi']['status'],'pending')
    await pg.evaluate("sessionStorage.clear()");await go('#tour-'+tid,300);await pg.reload();await pg.wait_for_timeout(900)
    await click('[data-a=tourtab][data-v=teams]',600)
    check('pending badge on Teams',await pg.evaluate("[...document.querySelectorAll('[data-a=tourtab]')].map(b=>b.textContent).includes('Teams (1)')"),True)
    check('contact details shown to admins',await pg.evaluate("document.body.innerText.includes('Chris Captain')&&document.body.innerText.includes('Saturday side')"),True)
    await click('[data-a=tourreq][data-v$=":ok"]',700)
    d=await dbv();T=d['tournaments'][tid]
    check('approved team added to the roster and first group',('Olney Town 2nd XI' in [t['name'] for t in T['teams']],len(T['stages'][0]['groups'][0]['teams']),d['treq'][tid]['u9']['olney-town-2nd-xi']['status']),(True,5,'approved'))
    await click(f'[data-a=tourjoff][data-v="{tid}"]',400);check('applications paused',(await dbv())['tournaments'][tid].get('joinOff'),True)
    await click(f'[data-a=tourwd][data-v="{tid}:{ids["Olney"]}"]',500)
    d=await dbv();ol=[t for t in d['tournaments'][tid]['teams'] if t['id']==ids['Olney']][0]
    check('withdrawn team kept and marked',(bool(ol.get('wd')),await pg.evaluate("document.body.innerText.includes('WITHDRAWN')")),(True,True))
    await click('[data-a=tourtab][data-v=table]')
    await pg.screenshot(path='tournament.png',full_page=True)

    # 10. Co-admin (a Player here) runs the tournament; a Player who isn't sees no Set-up
    d=await dbv();d['roles']={'admin':{'name':'Admin','o':1,'p':{'score':True,'fixtures':True,'users':True}},'player':{'name':'Player','o':3,'p':{'score':True,'stream':True,'finesSee':True}}}
    d.setdefault('users',{})['u1']={'email':'me@test.com','r':'player'}
    await save(d);await pg.evaluate("localStorage.setItem('mockrole','x')")
    await go('#tour-'+tid,300);await pg.reload();await pg.wait_for_timeout(900)
    check('Player: no Set-up tab',await pg.evaluate("[...document.querySelectorAll('[data-a=tourtab]')].map(b=>b.dataset.v)"),['table','fx','teams','stats'])
    d['tournaments'][tid]['admins']={'u1':{'name':'Me'}};await save(d);await pg.reload();await pg.wait_for_timeout(900)
    check('co-admin: Set-up tab',await pg.evaluate("[...document.querySelectorAll('[data-a=tourtab]')].map(b=>b.dataset.v).includes('setup')"),True)
    await go('#tournaments',400);check('co-admin still can\'t create tournaments',await pg.evaluate("!!document.querySelector('[data-a=tournew]')"),False)

    # 11. Public page: no sign-in, no editing
    await pg.evaluate("localStorage.removeItem('mockrole')")
    await pg.goto(U+'?tour='+tid);await pg.wait_for_timeout(1000)
    s=await pg.evaluate("({rows:document.querySelectorAll('.tourtab tbody tr').length,edit:document.querySelectorAll('[data-a=tourman],[data-a=tourfxed],[data-a=tourstart],[data-a=tourshare]').length,t:document.title})")
    check('public page: table, no editing',(s['rows']>0,s['edit'],s['t'].startswith('Summer T20 Cup')),(True,0,True))

    # 12. Ball types never mix in player insights
    await pg.goto(U+'#players');await pg.wait_for_timeout(1200)
    check('insights ball filter (leather by default)',await pg.evaluate("(()=>{const s=document.querySelector('[data-ins=ball]');return s?[s.value,s.options.length]:null})()"),['leather',4])
    print('page errors',errs)
    await b.close()
    print('FAILED:',', '.join(FAIL) or 'none')
asyncio.run(main())

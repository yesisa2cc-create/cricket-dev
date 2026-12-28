"""Club Analytics from matches scored in the app (1.32.1-ah33). Random matches with their own book (as in test_app_scoring.py),
opened by an ordinary player: totals, leaders, records, results, how out and season figures must equal the book. Also: it starts
with the 2027 season, everyone can open it, nothing is read from hist, filters, teams, club-v-club games, names of juniors,
soft-ball and left-out matches, links, and the old statistics / app matches switch on Ahsan's preview."""
import asyncio,collections,copy,json,os,re
import test_app_scoring as T
from applib import *
from playwright.async_api import async_playwright
N=14;fails=[]
def chk(n,ok,extra=''):
  print(n,bool(ok),extra if not ok else '')
  if not ok:fails.append(n)
NOT_BOWL='run out'
def book(M):
  """Every player's figures over the matches, from the book only."""
  P={n:collections.Counter() for n in T.OWN};hs={};bb={};how=collections.Counter();wt=collections.Counter();res=collections.Counter();vic=collections.Counter()
  for m,(a,b),first in M:
    us,them=(a,b) if first==0 else (b,a);res['won' if us['runs']>them['runs'] else 'lost' if us['runs']<them['runs'] else 'tied']+=1
    for q,z in us['bat'].items():
      n=T.OWN[q];P[n]['runs']+=z['r'];P[n]['inns']+=1;P[n]['six']+=z['s'];P[n]['balls']+=z['b'];out=z['how']!='not out';P[n]['outs']+=out;P[n]['ducks']+=out and z['r']==0
      hs[n]=max(hs.get(n,(-1,0)),(z['r'],not out))
      if out:how[('caught and bowled' if z['how'][0]=='caught' and z['how'][1]==z['how'][2] else z['how'][0])]+=1
    for q,w in them['bowl'].items():
      n=T.OWN[q];P[n]['wkts']+=w['w']
      if w['w']:bb[n]=max(bb.get(n,(-1,0)),(w['w'],-w['r']))
    for z in them['bat'].values():
      if z['how']!='not out':
        wt[z['how'][0]]+=1
        if z['how'][1] is not None:P[T.OWN[z['how'][1]]]['vic']+=1
  return P,hs,bb,how,wt,res
async def main():
  M=[T.make(i) for i in range(N)];P,hs,bb,how,wt,res=book(M)
  mem=[{'id':'p%d'%k,'name':n,'team':'0'} for k,n in enumerate(T.OWN)]
  def db(ms,**k):
    d=club_db(False);d['matches']={m['id']:m for m in ms};d['club']['main']['members']=mem;d['fixtures']={};d['users']['u2']['mid']='p0';d['hist']={'pub':{'meta':{'hash':'x','at':1},'d':{'players':'{}'}}};d.update(k);return d
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=CHROME);errs=[]
    async def start(d,role='x',uid='u2',frm=None,h='#analytics',**ls):
      c=await b.new_context(viewport={'width':1280,'height':900});g=await c.new_page();g.on('pageerror',lambda e:errs.append(str(e)))
      await g.add_init_script("""(()=>{let v;window.__reads=[];Object.defineProperty(window,'firebase',{configurable:true,get:()=>v,set(x){const D=x.database;x.database=()=>{const o=D();return{ref:p=>{window.__reads.push(p);return o.ref(p)}}};v=x}})})()"""+('' if frm is None else ';window.AN_FROM=%d'%frm))
      await g.goto(U+'#help');await g.evaluate("([d,r,u,ls])=>{localStorage.clear();sessionStorage.clear();localStorage.setItem('mockdb',d);if(r){localStorage.setItem('mockrole',r);sessionStorage.setItem('mockuid',u)}Object.entries(ls).forEach(([k,v])=>localStorage.setItem(k,v))}",[json.dumps(d),role,uid,ls])
      await g.goto(U+h);await g.reload();await g.wait_for_timeout(1500);return g
    num=lambda s:int(s.replace(',',''))
    kpi="Object.fromEntries([...document.querySelectorAll('.ankpis .ankpi')].filter(x=>x.querySelector('b')).map(x=>[x.querySelectorAll('span')[0].innerText,x.querySelector('b').innerText]))"
    # 1. starts with the 2027 season
    ms=[copy.deepcopy(m) for m,_,_ in M];g=await start(db(ms),mocknohist='1');t=await g.inner_text('#app')
    early=datetime.date.today().year<2027
    if early:chk('older matches do not count: says it starts with the 2027 season','Starts with the 2027 season' in t and not await g.query_selector('.ankpi'),t[-300:])
    m27=copy.deepcopy(ms[0]);m27['created']=int(datetime.datetime(2027,5,8,12).timestamp()*1000)
    if early:
      g=await start(db(ms[1:]+[m27]),mocknohist='1');k=await g.evaluate(kpi)
      one=book(M[:1])[0];chk('a 2027 match counts, and only that one',num(k['Runs'])==sum(x['runs'] for x in one.values()) and '1 match scored in the app' in await g.inner_text('#app'),k)
    # 2. against the book, as an ordinary player
    g=await start(db(ms),frm=0,mocknohist='1');k=await g.evaluate(kpi);t=await g.inner_text('#app')
    want=dict(Runs=sum(x['runs'] for x in P.values()),Wickets=sum(x['wkts'] for x in P.values()),Players=11);want['Fielding victims']=sum(x['vic'] for x in P.values())
    chk('totals equal the book',{a:num(v) for a,v in k.items()}==want,(k,want))
    lead="[...document.querySelectorAll('ol.anlb')][0].innerText"
    for v,c in [('runs','runs'),('wkts','wkts'),('vic','vic'),('sixes','six')]:
      await g.click(f'[data-a=anlb][data-v={v}]');await g.wait_for_timeout(150)
      rows=await g.evaluate("[...document.querySelectorAll('ol.anlb')[0].querySelectorAll('li')].map(l=>[l.querySelector('.ann2').innerText.trim(),l.querySelector('b').innerText])")
      w=sorted([(-x[c],n) for n,x in P.items() if x[c]])[:10];chk('leaders: '+v,[(-num(q),n) for n,q in rows]==w,(rows,w))
    await g.click('[data-a=anlb][data-v=avg]');await g.wait_for_timeout(150)
    rows=await g.evaluate("[...document.querySelectorAll('ol.anlb')[0].querySelectorAll('li')].map(l=>l.querySelector('b').innerText)")
    chk('leaders: average',[float(x) for x in rows]==[float('%.2f'%x) for x in sorted([x['runs']/x['outs'] for x in P.values() if x['outs'] and x['inns']>=5],reverse=True)[:10]] ,rows)
    H=max(hs.values());B=max(bb.values());chk('records: highest score and best bowling',f"{H[0]}{'*' if H[1] else ''}" in t and f'{B[0]}/{-B[1]}' in t,(H,B))
    D=await g.evaluate("(()=>{const D=anD(),f={st:'all',era:'',sea:'',team:'',cat:'',gt:''};return{how:HIST.dismissals(D,f),wt:HIST.wicketTypes(D,f),res:HIST.results(D,f).tot,ducks:HIST.leaders(D,f,'ducks',20).rows.map(r=>[r.name,r.v]),keys:Object.keys(D.bat.sea),sea:Object.values(D.bat.sea).reduce((a,s)=>a+Object.values(s).reduce((x,v)=>x+v[HIST.COLS.bat.indexOf('runs')],0),0),games:HIST.records(D,f).games.v,opp:D.scw.rows.map(r=>r[7])}})()")
    ky=lambda o:{re.sub(' ','_',a):v for a,v in o.items()};chk('how our batters were out',D['how']==ky(how),(D['how'],how))
    w2=dict(D['wt']);w2['caught']=w2.get('caught',0)+w2.pop('caught_and_bowled',0);chk('how our bowlers took wickets',w2==ky(wt),(w2,wt))
    chk('results',{x:D['res'][y] for x,y in [('won','w'),('lost','l'),('tied','t')]}=={x:res[x] for x in ('won','lost','tied')} and D['res']['p']==N,(D['res'],res))
    chk('ducks',dict(D['ducks'])=={n:x['ducks'] for n,x in P.items() if x['ducks']},D['ducks']);chk('seasons add up to the total',D['sea']==want['Runs']);chk('games',D['games']==N,D['games'])
    chk('opposition kept as first name and last initial',set(D['opp'])<={HN.split()[0]+' P' for HN in T.OPP},set(D['opp']))
    chk('names link to App Match Insights',await g.evaluate("!document.querySelector('#app .band a[href^=\"#pl-\"]')&&!!document.querySelector('#app .band a[href^=\"#player-p\"]')"))
    chk('no wording about Play-Cricket or old statistics',not re.search('Play-Cricket|Old statistics|Eras|Ex-players|Club History|undefined|NaN',await g.evaluate("document.getElementById('app').textContent")))
    chk('nothing read from hist',not [r for r in await g.evaluate('window.__reads') if re.search(r'(^|/)hist(/|$)',r)])
    chk('in the Analytics menu for a player',await g.evaluate("(location.hash='#stats',new Promise(r=>setTimeout(()=>r(!!document.querySelector('a[href=\"#analytics\"]')),400)))"))
    for w,hh in [(360,800),(820,1180),(1280,900)]:
      await g.set_viewport_size({'width':w,'height':hh});await g.evaluate("location.hash='#analytics'");await g.wait_for_timeout(500)
      chk(f'fits {w}px',await g.evaluate("document.documentElement.scrollWidth<=innerWidth+1"));await g.screenshot(path=f'analytics_app_{w}.png',full_page=True)
    # 3. teams, club-v-club, juniors, unlinked players, matches that don't count
    X=[copy.deepcopy(ms[i]) for i in range(6)]
    X[1]['teams'][0]['name']='MKCC 1st XI'                                  # the same team, written another way
    X[2]['teams'][0]['name']='MKCC 2nd XI'
    X[3]['ball']='tennis';X[4]['noStats']=True
    X[5]['teams'][1]['name']='MKCC 3rd XI'                                  # club against club: both sides are ours
    X[0]['teams'][0]['players'][3]='Guest Player';X[0]['teams'][0]['pids'][3]=''
    g=await start(db(X,jflags={'j1':{'g':'u9','mid':'p1','name':False}}),frm=0,mocknohist='1')
    R=await g.evaluate("(()=>{const D=anD(),f={st:'all',era:'',sea:'',team:'',cat:'',gt:''},z=HIST.results(D,Object.assign({},f)),q=t=>HIST.kpis(D,Object.assign({},f,{team:t})).runs;return{teams:Object.keys(D.teams).sort(),n:D.matches,p1:D.players.p1,ids:Object.entries(D.players).slice(0,14),g:D.players['x~guest-player'],all:HIST.kpis(D,f).runs,by:['1st XI','2nd XI','3rd XI'].map(q),res:z.tot}})()")
    one=lambda i,side:(lambda a,b,f:(a if (f==0)==(side==0) else b)['bat'].values())(*M[i][1],M[i][2]);s=lambda i,side:sum(z['r'] for z in one(i,side))
    chk('two spellings of a team are one team',R['teams']==['1st XI','2nd XI','3rd XI'],R['teams'])
    chk('soft-ball and left-out matches do not count',R['n']==4,R['n'])
    chk('each team has its own runs, also when two of ours play each other',R['by']==[s(0,0)+s(1,0)+s(5,0),s(2,0),s(5,1)] and R['all']==sum(R['by']),(R['by'],[s(0,0)+s(1,0)+s(5,0),s(2,0),s(5,1)]))
    chk('a junior without consent is first name and last initial',(R['p1'] or [''])[0]=='Bo B',(R['p1'],R['ids']));chk('someone not in the squad still counts',R['g'][0]=='Guest Player',R['g'])
    chk('club-v-club: one win and one defeat',R['res']['p']==5 and R['res']['w']+R['res']['l']+2*0+R['res']['t']==5,R['res'])
    await g.select_option('[data-anf=team]','2nd XI');await g.wait_for_timeout(300);k=await g.evaluate(kpi);chk('team filter on the page',num(k['Runs'])==s(2,0),k)
    # juniors: in a junior match, or in the squad for a junior team, a name is shortened unless a guardian agreed to the full one (1.32.1-ah35)
    Y=[copy.deepcopy(ms[i]) for i in range(2)];Y[0]['teams'][0]['name']='MKCC U13';Y[0]['teams'][0]['players'][3]='Guest Player';Y[0]['teams'][0]['pids'][3]=''
    d=db(Y,jflags={'j1':{'g':'u9','mid':'p1','name':True},'j2':{'g':'u9','mid':'p2','name':False}});j=await start(d,frm=0,mocknohist='1');Q=await j.evaluate("anD().players");sh=lambda n:n.split()[0]+' '+n.split()[-1][0]
    chk('junior match: no guardian record means a short name, in senior matches too',Q['p0'][0]==sh(T.OWN[0]) and Q['p2'][0]==sh(T.OWN[2]) and Q['x~guest-player'][0]=='Guest P',Q)
    chk('a guardian who agreed keeps the full name',Q['p1'][0]==T.OWN[1],Q['p1']);t=await j.inner_text('#app');chk('no full name on the page',T.OWN[0] not in t and 'Guest Player' not in t)
    d=db([copy.deepcopy(ms[1])]);d['club']['main']['teams']=['1st XI','Under 15s'];d['club']['main']['members']=[dict(m,team='1' if m['id']=='p4' else '0') for m in mem];j=await start(d,frm=0,mocknohist='1');Q=await j.evaluate("anD().players")
    chk('a junior-team squad member playing for the 1st XI is short, adults are not',Q['p4'][0]==sh(T.OWN[4]) and Q['p5'][0]==T.OWN[5],(Q['p4'],Q['p5']))
    # 4. filters left over from other figures don't empty the page
    await g.evaluate("sessionStorage.setItem('pcs_anf',JSON.stringify({st:'ex',era:'1978-1999',sea:'1985',team:'Old XI',cat:'',gt:''}))");await g.reload();await g.wait_for_timeout(1500);k=await g.evaluate(kpi);chk('old filters are ignored',num(k['Runs'])==R['all'],k)
    # 5. Ahsan's preview: a Master can switch between the old statistics and the app
    F=await g.evaluate('F=>{const r=HIST.build(F,{at:1,by:"u1"});return{pub:r.pub,club:r.club}}',files())
    g=await start(db(ms,hist=F),role='',frm=0);t=await g.inner_text('#app');chk('preview, Master: opens on the old statistics','Old statistics (test only)' in t and await g.evaluate("document.querySelector('[data-a=ansrc].on').dataset.v")=='hist')
    await g.click('[data-a=ansrc][data-v=app]');await g.wait_for_timeout(1500);k=await g.evaluate(kpi);chk('and can switch to the app matches',num(k['Runs'])==want['Runs'],k)
    await b.close()
  print('FAILED:','; '.join(fails) if fails else 'none');print(errs)
asyncio.run(main())

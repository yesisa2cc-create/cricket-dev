"""Figures on Club Analytics, player pages, Compare and Home against a separate count (1.32.1-ah27).
Python reads the Play-Cricket files itself (no app code), works each figure out, and compares it with what the page SHOWS.
CI uses the made-up club; HIST_DIR=<folder> checks the club's real files (every player). Test case numbers: FIG-02 to FIG-09."""
import asyncio,collections,csv,glob,os,re
from applib import *
from playwright.async_api import async_playwright
os.chdir(HERE/'_build')
fails=[];count=collections.Counter()
def chk(case,what,got,want):
  count[case]+=1
  if got!=want:fails.append(f'{case} {what}: page shows {got}, files give {want}')
num=lambda s:int(m.group(0)) if (m:=re.match(r'-?\d+',str(s or ''))) else 0
paths=sorted(glob.glob(os.path.join(REAL,'data','*.csv'))) if REAL else sorted(glob.glob(str(HERE/'fixtures_hist'/'*.csv')))
RAW=collections.defaultdict(list)   # (kind, season) -> rows exactly as Play-Cricket lists them
for f in paths:
  m=re.fullmatch(r'(\d{4}|all-seasons)-standard-(batting|bowling|fielding)\.csv',os.path.basename(f))
  if m:RAW[m[2],m[1]]+=list(csv.DictReader(open(f,encoding='utf-8-sig')))
reg={}
for f in ([os.path.join(REAL,'combined','mkcc-current-registered-players.csv')] if REAL else [str(HERE/'fixtures_hist'/'registered-players.csv')]):
  for r in csv.DictReader(open(f,encoding='utf-8-sig')):reg[r['play_cricket_player_id']]=r['player_name']
seasons=sorted({s for _,s in RAW if s!='all-seasons'})
hs=lambda s:(num(s),str(s).endswith('*')) if re.match(r'\d',str(s or '')) else (-1,False)
def bb(s):
  m=re.fullmatch(r'(\d+)/(\d+)',str(s or ''));return (int(m[1]),-int(m[2])) if m else None
def tally(kind,season,st='all'):
  """{player: totals} for one table; a player listed twice is added up"""
  T={}
  for r in RAW[kind,season]:
    pid=r['player_id'] or 'n:'+r['player_name'].lower()
    if st=='cur' and pid not in reg or st=='ex' and pid in reg:continue
    t=T.setdefault(pid,collections.Counter())
    for k,v in r.items():
      if k in ('player_id','player_name','rank','season','rule_type'):continue
      if k=='high_score':t[k]=max(t.get(k,(-1,False)),hs(v))
      elif k=='best_bowling':
        b=bb(v)
        if b and (not t.get(k) or b>t[k]):t[k]=b
      elif k not in ('average','strike_rate','economy_rate','overs'):t[k]+=num(v)
      elif k not in t:t[k]=v
  return T
KPI="[...document.querySelectorAll('.ankpis')[0].querySelectorAll('.ankpi b')].map(x=>+x.innerText.replace(/,/g,''))"
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=CHROME);errs=[]
    c=await b.new_context(viewport={'width':1280,'height':900});g=await c.new_page();g.on('pageerror',lambda e:errs.append(str(e)))
    bad=await seed(g);chk('FIG-02','checks when the files are read',bad,[])
    async def view(st='all',sea=''):
      await g.evaluate("f=>{sessionStorage.setItem('pcs_anf',JSON.stringify(f));location.hash='#home'}",{'st':st,'sea':sea})
      await g.wait_for_timeout(40);await g.evaluate("location.hash='#analytics'");await g.wait_for_selector('.anlb li, .anlb+p, .ankpi')
      await g.wait_for_timeout(40)
    # FIG-03 headline figures: All / Current / Ex, all time and every season
    for sea in ['']+seasons:
      for st in ('all','cur','ex'):
        await view(st,sea);k=await g.evaluate(KPI);s=sea or 'all-seasons'
        want=[sum(t['runs'] for t in tally('batting',s,st).values()),sum(t['wickets'] for t in tally('bowling',s,st).values()),sum(t['total_victims'] for t in tally('fielding',s,st).values())]
        chk('FIG-03',f'headline runs, wickets, victims ({st}, {sea or "all time"})',k[:3],want)
        # FIG-04 record book
        R=await g.evaluate("Object.fromEntries([...document.querySelectorAll('.anrecs')[0].querySelectorAll('.anrec')].map(e=>[e.querySelector('.sm').innerText,e.querySelector('b').innerText.replace(/,/g,'')]))")
        B,W,F=tally('batting',s,st),tally('bowling',s,st),tally('fielding',s,st);top=lambda T,k:str(max([t[k] for t in T.values()] or [0]) or '–')
        chk('FIG-04',f'record book ({st}, {sea or "all time"})',[R.get(x) for x in ('Most runs','Most wickets','Most games','Most fielding victims')],[top(B,'runs'),top(W,'wickets'),top(B,'games'),top(F,'total_victims')])
        h=max([t.get('high_score',(-1,0))[0] for t in B.values()] or [-1]);chk('FIG-04',f'highest score ({st}, {sea or "all time"})',num(R.get('Highest score')) if R.get('Highest score')!='–' else -1,h)
        w=max([t['best_bowling'] for t in W.values() if t.get('best_bowling')] or [None]);chk('FIG-04',f'best bowling ({st}, {sea or "all time"})',R.get('Best bowling'),f'{w[0]}/{-w[1]}' if w else '–')
    # FIG-05 leaders: every tab, every player group, all time and the last five seasons
    TAB={'runs':('batting','runs'),'wkts':('bowling','wickets'),'vic':('fielding','total_victims'),'sixes':('batting','sixes'),'games':('batting','games')}
    for sea in ['']+seasons[-5:]:
      for st in ('all','cur','ex'):
        await view(st,sea);s=sea or 'all-seasons'
        for tab in ['runs','wkts','vic','sixes','games','avg']:
          await g.click(f'[data-a=anlb][data-v={tab}]');got=await g.evaluate("(()=>{const o=document.querySelector('.anlbt').parentElement.querySelector('ol.anlb');return o?[...o.querySelectorAll('li>b')].map(x=>x.innerText.replace(/,/g,'')):[]})()")
          if tab=='avg':
            mi=5 if sea else 20;v=sorted([t['runs']/(t['innings']-t['not_outs']) for t in tally('batting',s,st).values() if t['innings']>=mi and t['innings']>t['not_outs']],reverse=True);want=[x for x in v if x>0][:10];ok=len(got)==len(want) and all(abs(float(a)-w)<.0051 for a,w in zip(got,want));chk('FIG-05',f'leaders avg ({st}, {sea or "all time"}) {got} {want}',ok,True)
          else:
            k,col=TAB[tab];chk('FIG-05',f'leaders {tab} ({st}, {sea or "all time"})',got,[str(x) for x in sorted([t[col] for t in tally(k,s,st).values() if t[col]>0],reverse=True)[:10]])
    # FIG-06 every player page: the ten career tiles
    B,W,F=[tally(k,'all-seasons') for k in ('batting','bowling','fielding')]
    ids=[i for i in {*B,*W,*F} if not i.startswith('n:')]
    P=await g.evaluate("""async ids=>{const o={};for(const i of ids){const t=new Promise(r=>addEventListener('hashchange',()=>setTimeout(r,0),{once:true}));location.hash='#pl-'+i;await t;
      const k=document.querySelector('.plk');o[i]=k?Object.fromEntries([...k.querySelectorAll('.ankpi')].map(e=>[e.querySelector('span').innerText,e.querySelector('b').innerText.replace(/,/g,'')])):null}return o}""",ids)
    Z=collections.Counter()
    for i in ids:
      t,w,f,x=B.get(i,Z),W.get(i,Z),F.get(i,Z),P[i]
      if not x:chk('FIG-06',f'player {i} page',None,'career figures');continue
      n=t['innings']-t['not_outs'];av=t['runs']/n if n>0 else None
      chk('FIG-06',f'player {i} career',[x['Games'],x['Innings'],x['Runs'],x['50s / 100s'],x['Wickets'],x['Fielding victims'],x['Sixes']],[str(t['games']),str(t['innings']),str(t['runs']),f"{t['fifties']} / {t['hundreds']}",str(w['wickets']),str(f['total_victims']),str(t['sixes'])])
      chk('FIG-06',f'player {i} average {x["Average"]} v {av}',x['Average']=='–' if av is None else x['Average']!='–' and abs(float(x['Average'])-av)<.0051,True)
      h=t.get('high_score',(-1,False)) or (-1,False);chk('FIG-06',f'player {i} highest',x['Highest'].rstrip('*') if x['Highest']!='–' else '-1',str(h[0]))
      if t.get('high_score') and h[0]>=0:chk('FIG-06',f'player {i} highest not out',x['Highest'].endswith('*'),h[1])
      bw=w.get('best_bowling');chk('FIG-06',f'player {i} best bowling',x['Best bowling'],f'{bw[0]}/{-bw[1]}' if bw else '–')
    # FIG-07 Home at a Glance
    await g.evaluate("location.hash='#home'");await g.wait_for_timeout(300);t=(await g.inner_text('#dglance')).replace(',','')
    for k,v in [('runs',sum(x['runs'] for x in B.values())),('wickets',sum(x['wickets'] for x in W.values()))]:chk('FIG-07','Home at a Glance '+k,str(v) in t,True)
    print({k:count[k] for k in sorted(count)});print('\n'.join(fails[:60]));print(len(fails),'differences')
    print('FAILED:','; '.join(fails[:5]) if fails else 'none');print('page errors',errs);await b.close()
asyncio.run(main())

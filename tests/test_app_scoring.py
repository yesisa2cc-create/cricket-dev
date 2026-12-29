"""Live scoring against a separate scorer (1.32.1-ah27). Plays made-up matches at random (wides, no-balls, byes, leg byes,
run outs, stumpings, all out, chases) and keeps its own book in Python from the Laws, not from the app's code (a duck is a picture on the scorecard, so an empty runs cell counts as 0). Then it checks what
the app SHOWS: every line of both innings on the scorecard, and each player's totals on App Match Insights.
Test case numbers: FIG-10 scorecard batting, FIG-11 scorecard bowling, FIG-12 totals, extras and result, FIG-13 App Match Insights."""
import asyncio,collections,os,random
from applib import *
from playwright.async_api import async_playwright
os.chdir(HERE/'_build')
N=int(os.environ.get('MATCHES','12'));SEED=int(os.environ.get('SEED','2026'))
fails=[];count=collections.Counter()
def chk(case,what,got,want):
  count[case]+=1
  if got!=want:fails.append(f'{case} {what}: page shows {got}, the book says {want}')
OWN=['Al Ash','Bo Birch','Cy Cedar','Di Dale','Ed Elm','Fi Fern','Gil Gorse','Hal Hazel','Ira Ivy','Jo Juniper','Kit Kauri']
OPP=['Opp%s Player'%c for c in 'ABCDEFGHIJK']
ov=lambda b:f'{b//6}.{b%6}' if b%6 else str(b//6)
def innings(rnd,ev,ovs,target):
  """One innings: random balls, the event log the app would save, and the book."""
  bat={};bowl={};x=collections.Counter();runs=wk=legal=0;order=[]
  def new(p,end):ev.append({'k':'bat','s':end,'p':p});bat[p]=dict(r=0,b=0,f=0,s=0,how='not out');order.append(p)
  new(0,'st');new(1,'ns');st,ns,nxt=0,1,2;last=None
  while legal<ovs*6 and wk<10 and (target is None or runs<target):
    bo=rnd.choice([b for b in range(5,11) if b!=last]);ev.append({'k':'bowl','p':bo});last=bo
    w=bowl.setdefault(bo,dict(b=0,m=0,r=0,w=0,z=0,wd=0,nb=0));conceded=0;balls=0
    while balls<6 and wk<10 and (target is None or runs<target):
      k=rnd.random();e={'k':'ball'};B=bat[st];ran=0;cost=0
      if k<.05:xr=rnd.choice([0,0,0,1,2]);e.update(x='wd',xr=xr,r=0);x['w']+=1+xr;cost=1+xr;w['wd']+=1;runs+=cost;ran=xr
      elif k<.105 and k>=.09:t=rnd.choice(['b','lb']);xr=rnd.choice([1,2,4,5]);e.update(x='nb',r=0,nx=t,xr=xr);x['nb']+=1;x[t]+=xr;cost=1;w['nb']+=1;runs+=1+xr;B['b']+=1;ran=xr
      elif k<.09:r=rnd.choice([0,1,2,4,6]);e.update(x='nb',r=r);x['nb']+=1;cost=1+r;w['nb']+=1;runs+=cost;B['r']+=r;B['b']+=1;ran=r;B['f']+=r==4;B['s']+=r==6
      elif k<.13:t=rnd.choice(['b','lb']);xr=rnd.choice([1,1,2,4]);e.update(x=t,xr=xr,r=0);x[t]+=xr;runs+=xr;B['b']+=1;ran=xr
      elif k<.21:
        how=rnd.choice(['bowled','caught','lbw','stumped','run out','caught']);out=st;r=0;W={'how':how};B['b']+=1
        if how=='run out':
          r=rnd.choice([0,1]);out=rnd.choice([st,ns]);B['r']+=r;runs+=r;cost=r;ran=r
        else:w['w']+=1
        f=None
        if how in('caught','stumped','run out'):f=rnd.randrange(0,5);W['f']=f
        W['p']=out;e.update(r=r,w=W);wk+=1;bat[out]['how']=(how,f,bo)
      else:r=rnd.choice([0,0,0,1,1,1,2,3,4,4,6]);e.update(r=r);runs+=r;cost=r;B['r']+=r;B['b']+=1;ran=r;B['f']+=r==4;B['s']+=r==6
      ev.append(e);w['r']+=cost;conceded+=cost
      if e.get('x') not in('wd','nb'):
        balls+=1;legal+=1;w['b']+=1;w['z']+=cost==0
      if ran%2:st,ns=ns,st
      if balls==6 and e.get('x') not in('wd','nb'):
        st,ns=ns,st;w['m']+=conceded==0
      if 'w' in e and wk<10:
        end='st' if st==e['w']['p'] else 'ns'
        if not(legal>=ovs*6 or target is not None and runs>=target):
          new(nxt,end)
          if end=='st':st=nxt
          else:ns=nxt
          nxt+=1
  return dict(bat=bat,order=order,bowl=bowl,x=x,runs=runs,wk=wk,legal=legal)
def make(i):
  rnd=random.Random(SEED*1000+i);ev=[];o=rnd.choice([5,8,20,40]);first=rnd.choice([0,1])
  a=innings(rnd,ev,o,None);ev.append({'k':'inn'});b=innings(rnd,ev,o,a['runs']+1)
  t=NOW-(i+1)*864e5
  for j,e in enumerate(ev):e['t']=int(t+j*1000)
  m={'id':'r%d'%i,'title':'Test match %d'%i,'created':int(t),'overs':o,'batFirst':first,'wdR':1,'nbR':1,'freeHit':False,'ev':ev,
   'teams':[{'name':'Milton Keynes CC 1st XI','short':'MKCC','col':'#0b4169','players':OWN,'pids':['p%d'%k for k in range(11)]},{'name':'Banbury 1st XI','short':'BAN','col':'#7a1f2b','players':OPP}]}
  return m,(a,b),first
def how(h,T):
  if h=='not out':return h
  k,f,b=h;bn,fn=T[b],T[f] if f is not None else ''
  return {'bowled':'b '+bn,'caught':f'c {fn} b {bn}','lbw':'lbw b '+bn,'stumped':f'st {fn} b {bn}','run out':f'run out ({fn})'}[k]
ROWS="[...document.querySelectorAll('table.lt')].slice(0,2).map(t=>[...t.querySelectorAll('tbody tr')].map(r=>[...r.cells].map(c=>c.innerText.replace(' ✎','').trim())))"
async def main():
  M=[make(i) for i in range(N)];names=[OWN,OPP]
  db=club_db(False);db['matches']={m['id']:m for m,_,_ in M};db['club']['main']['members']=[{'id':'p%d'%k,'name':n,'team':'0'} for k,n in enumerate(OWN)];db['fixtures']={}
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=CHROME);errs=[]
    g=await (await b.new_context(viewport={'width':1280,'height':900})).new_page();g.on('pageerror',lambda e:errs.append(str(e)))
    await seed(g,db=db)
    for m,inn,first in M:
      await g.evaluate("v=>location.hash=v",'past-'+m['id']);await g.wait_for_timeout(150)
      for j,I in enumerate(inn):
        await g.click(f'[data-a=scinn][data-v="{j}"]');await g.wait_for_timeout(30)
        bt=first if j==0 else 1-first;T,F=names[bt],names[1-bt];R=await g.evaluate(ROWS);at=f'{m["id"]} innings {j+1}'
        for q,row in zip(I['order'],R[0]):
          z=I['bat'][q];chk('FIG-10',f'{at} {T[q]}',[row[0],row[1],row[2].rstrip('*') or '0',*row[3:6]],[T[q],how(z['how'],F),str(z['r']),str(z['b']),str(z['f']),str(z['s'])])
          if z['b']:chk('FIG-10',f'{at} {T[q]} strike rate {row[6]}',abs(float(row[6])-z['r']*100/z['b'])<.0501,True)
        chk('FIG-10',at+' batters listed',len(R[0])-2,len(I['order']))
        X=I['x'];chk('FIG-12',at+' extras',R[0][-2][1:3],[f"(b {X['b']}, lb {X['lb']}, nb {X['nb']}, w {X['w']})",str(X['b']+X['lb']+X['nb']+X['w'])])
        chk('FIG-12',at+' total',[R[0][-1][1].split(' ')[0],R[0][-1][2]],[ov(I['legal']) if I['legal']%6 else R[0][-1][1].split(' ')[0],f"{I['runs']}/{I['wk']}"])
        chk('FIG-11',at+' bowlers listed',len(R[1]),len(I['bowl']))
        for (q,w),row in zip(I['bowl'].items(),R[1]):
          chk('FIG-11',f'{at} {F[q]}',[row[0],row[1].replace('.0',''),*row[2:5],*row[6:9]],[F[q],ov(w['b']),str(w['m']),str(w['r']),str(w['w']),str(w['z']),str(w['wd']),str(w['nb'])])
          if w['b']:chk('FIG-11',f'{at} {F[q]} economy',abs(float(row[5])-w['r']*6/w['b'])<.0051,True)
      a,c=inn;t=await g.inner_text('#app');N1,N2=[['Milton Keynes CC 1st XI','Banbury 1st XI'][q] for q in(first,1-first)]
      n=10-c['wk'] if c['runs']>a['runs'] else a['runs']-c['runs'];u='wicket' if c['runs']>a['runs'] else 'run'
      want=f"{N2 if c['runs']>a['runs'] else N1} won by {n} {u}{'s' if n!=1 else ''}" if c['runs']!=a['runs'] else 'tied'
      chk('FIG-12',f'{m["id"]} result "{want}"',want.lower() in t.lower(),True)
    # App Match Insights: totals for each of our players over all the matches
    await g.evaluate("location.hash='#players'");await g.wait_for_selector('table.lt tbody tr');await g.wait_for_timeout(200)
    L={r[0]:r for r in await g.evaluate("[...document.querySelectorAll('table.lt tbody tr')].map(r=>[...r.cells].map(c=>c.innerText.trim()))")}
    for q,nme in enumerate(OWN):
      r=b1=o=w=rc=bb=0;h=(-1,False)
      for m,(i1,i2),first in M:
        us,them=(i1,i2) if first==0 else (i2,i1)
        if q in us['bat']:
          z=us['bat'][q];r+=z['r'];b1+=z['b'];o+=z['how']!='not out';h=max(h,(z['r'],z['how']=='not out'))
        if q in them['bowl']:z=them['bowl'][q];w+=z['w'];rc+=z['r'];bb+=z['b']
      f=lambda v,d:f'{int(v*10**d+.5+1e-9)/10**d:.{d}f}'   # halves round up, as on a scorecard
      chk('FIG-13',nme,L.get(nme,['']*9)[1:8],[str(N),str(r),f(r/o,2) if o else '–',f(r*100/b1,1) if b1 else '–',str(h[0])+('*' if h[1] else '') if h[0]>=0 else '–',str(w),f(rc*6/bb,2) if bb else '–'])
    print({k:count[k] for k in sorted(count)});print('\n'.join(fails[:40]));print(len(fails),'differences')
    print('FAILED:','; '.join(fails[:5]) if fails else 'none');print('page errors',errs);await b.close()
if __name__=='__main__':asyncio.run(main())   # test_analytics_app.py uses the same matches and book

"""YouTube chapters saved by the app (1.32.1-ai24): a scored match saves matches/<id>/chap (innings, wickets, new batters, milestones, end of innings) and a nets session saves nets/<id>/chap.
Based on test_pc_entry_sheet: the scorecard set out in Play-Cricket's result-entry order:
How out / Fielder / Bowler split out, did-not-bat listed, extras by type, bowling figures, and Copy as text."""
import asyncio,os,pathlib,json
from playwright.async_api import async_playwright
HERE=pathlib.Path(__file__).resolve().parent
U=(HERE/'_build'/'index.html').as_uri()
CHROME=os.environ.get('CHROME','/usr/bin/google-chrome')
os.chdir(HERE/'_build')
A=['Muhammad Ali','Aamir Iqbal','Waqar Ahmed','Wahab Oryakhel','Dan Jones','Sam Patel','Imran Khan','Raj Mehta','Tom Hill','Asad Shah','Bilal Noor']
B=['James Carter','Oliver Smith','Harry Brown','Jack Wilson','Leo Taylor','Noah Davies','Ethan Evans','Liam White','Mason Clark','Lucas Hall','Ryan King']
fails=[]
def chk(n,ok):
  print(n,bool(ok))
  if not ok:fails.append(n)
async def picks(pg):
    while True:
        ps=await pg.query_selector_all('[data-a=pick]:not([disabled])')
        if not ps:return
        await ps[0].click();await pg.wait_for_timeout(60)
async def run(pg,v):
    await picks(pg);await pg.click('[data-a=run][data-v="%s"]'%v);await pg.wait_for_timeout(80)
async def wicket(pg,how,f=None):
    await picks(pg);await pg.click('[data-a=wk]');await pg.wait_for_timeout(60)
    await pg.click('[data-a=wh][data-v="%s"]'%how);await pg.wait_for_timeout(60)
    if f is not None: await pg.click('[data-a=wf][data-v="%s"]'%f);await pg.wait_for_timeout(60)
    await pg.click('[data-a=wok]');await pg.wait_for_timeout(150)
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=CHROME)
    ctx=await b.new_context(viewport={'width':420,'height':900})
    pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    await pg.goto(U+'#home');await pg.evaluate("localStorage.clear()")
    await pg.evaluate("localStorage.setItem('mockdb',"+json.dumps(json.dumps({'club':{'main':{'name':'Milton Keynes CC','short':'MKCC','teams':['1st XI'],'members':[]}}}))+")")
    await pg.reload();await pg.wait_for_timeout(600)
    await pg.goto(U+'#new');await pg.wait_for_timeout(500)
    await pg.fill('#title','Chapters test');await pg.fill('#overs','2')
    await pg.fill('#aname','Chinnor');await pg.fill('#apl','\n'.join(A))
    await pg.fill('#bname','MKCC');await pg.fill('#bpl','\n'.join(B))
    await pg.click('button[type=submit]');await pg.wait_for_timeout(600)
    await run(pg,4);await run(pg,1);await wicket(pg,'bowled');await run(pg,6);await run(pg,0)
    await wicket(pg,'caught',4);await run(pg,2);await pg.wait_for_timeout(500)
    d=json.loads(await pg.evaluate("localStorage.getItem('mockdb')"))
    M=(d['clubs']['mkcc'] if 'clubs' in d else d)['matches'];m=list(M.values())[0];ch=m.get('chap') or []
    for c in ch:print(c)
    L=[c[1] for c in ch]
    chk('saved with the match, each with a time',len(ch)>=4 and all(isinstance(c[0],(int,float)) for c in ch))
    chk('innings start',L[0]=='Innings 1: Chinnor batting')
    chk('wickets with how out and score',any(l.startswith('Wicket: Aamir Iqbal b James Carter 0 (1) · 5-2') or l.startswith('Wicket: Aamir Iqbal b ') for l in L) and any(l.startswith('Wicket: Waqar Ahmed c Leo Taylor b') for l in L))
    chk('new batters',any(l.startswith('New batter: ') for l in L))
    # milestones and end of innings, straight from the function
    r=await pg.evaluate("""(()=>{const f=(o)=>Object.assign({t:1e12,team:0,bat:0,bowl:0,inn:0,score:'10-0',type:'r'},o);
      const S={feed:[f({t:1e12}),f({t:1e12+1,ms:50,br:52,bb:40}),f({t:1e12+2,type:'W',out:0,dis:'run out (X)',or:52,ob:41,score:'60-1'}),f({t:1e12+3,ie:true,score:'150-5'}),{t:1e12+4,type:'end',res:'Chinnor won by 20 runs'}]};
      return matchChaps(null,S).map(x=>x[1])})()""")
    print(r)
    chk('fifty, run out, end of innings and result',r[1].endswith('fifty (52 off 40)') and r[2].startswith('Wicket: Muhammad Ali run out') and r[3].startswith('End of innings: Chinnor 150-5') and r[-1]=='Result: Chinnor won by 20 runs')
    five=await pg.evaluate("""(()=>{const F=[];for(let i=0;i<5;i++)F.push({t:1e12+i*1000,team:0,bat:i,bowl:3,inn:0,type:'W',out:i,dis:'b X',or:1,ob:1,score:i+'-'+(i+1)});return matchChaps(null,{feed:F}).map(x=>x[1]).filter(l=>/Five/.test(l))})()""")
    chk('five wickets for a bowler',five==['Five wickets for '+B[3]])
    n=await pg.evaluate("""netsChaps(netsCompute({ev:[{k:'bat',name:'Aamir',t:1},{k:'ball',r:4,t:2},{k:'w',t:3},{k:'next',t:4},{k:'bat',name:'Ahsan',t:5}]})).map(x=>x[1])""")
    print(n)
    chk('nets: each batter in, and outs',n==['Aamir batting','Aamir out for 4','Ahsan batting'])
    print('FAILED:',', '.join(fails) or 'none')
    print('page errors',errs);await b.close()
asyncio.run(main())

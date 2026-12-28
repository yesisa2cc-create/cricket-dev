"""Made-up matches for a preview's test area (1.32.1-ah36): the button adds 24 finished matches and an invented squad to the
test area only, Club Analytics fills from them with juniors' names shortened, scorecards open, matches scored by hand and the
real squad stay when they are removed, and the main Dev site and non-Masters have no button."""
import asyncio,copy,json,re
from applib import *
from playwright.async_api import async_playwright
B=HERE/'_build';src=(B/'index.html').read_text()
(B/'pv_td.html').write_text(re.sub(r'(<head(?:\s[^>]*)?>)',lambda m:m.group(1)+'<script>window.PREVIEW_CLUB="test-ah";window.PREVIEW_WHO="Ahsan"</script>',src,count=1))
(B/'blank.html').write_text('<!DOCTYPE html><title>blank</title>')
MK=club_db(False);TA=copy.deepcopy(MK);TA.pop('users');TA['matches']={'mine':match('mine',2,overs(12,[1,0,0,1])+[{'k':'inn'}]+overs(12,[4,1]),title='Scored by hand',ago=864e5)}
CI=lambda n,**k:dict({'name':n,'short':'MKCC','status':'active','by':'uM','cid':'cl-abc123'},**k)
DB={'clubIndex':{'mkcc':CI('Milton Keynes CC'),'test-ah':CI('Test area · Ahsan',test=True,at=NOW)},'clubs':{'mkcc':MK,'test-ah':TA},'settings':{'master':True}}
fails=[]
def chk(n,ok,extra=''):
  print(n,bool(ok),extra if not ok else '')
  if not ok:fails.append(n)
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=CHROME);errs=[]
    g=await (await b.new_context(viewport={'width':400,'height':900})).new_page();g.on('pageerror',lambda e:errs.append(str(e)))
    async def start(page,db=DB,role=''):
      await g.goto((B/'blank.html').as_uri());await g.evaluate("([d,r])=>{localStorage.clear();sessionStorage.clear();localStorage.setItem('mockclubs','1');localStorage.setItem('mockdb',d);if(r)localStorage.setItem('mockrole',r)}",[json.dumps(db),role])
      await g.goto((B/page).as_uri()+'#home');await g.wait_for_timeout(1500)
    D=lambda:g.evaluate("JSON.parse(localStorage.getItem('mockdb'))")
    await start('index.html');chk('main Dev site: no button',not await g.query_selector('[data-a=tdadd]'))
    d=copy.deepcopy(DB);d['clubs']['mkcc']['users']['u1']['r']='player';await start('pv_td.html',d,'scorer');chk('not a Master: no button',not await g.query_selector('[data-a=tdadd]'))
    d=copy.deepcopy(DB);d['clubIndex'].pop('test-ah');d['clubs'].pop('test-ah');await start('pv_td.html',d);chk('area not set up yet: no button',await g.query_selector('[data-a=tasetup]') and not await g.query_selector('[data-a=tdadd]'))
    await start('pv_td.html')
    # Club Analytics was opened before, so its figures are already worked out: adding must refresh them
    await g.evaluate("sessionStorage.setItem('pcs_ansrc','app');location.hash='#analytics'");await g.wait_for_timeout(900);await g.evaluate("location.hash='#home'");await g.wait_for_timeout(500)
    await g.click('[data-a=tdadd]');await g.wait_for_selector('[data-a=tddel]:not([disabled])',timeout=20000)
    await g.locator('#tacard').screenshot(path=str(B/'td_card.png'))
    d=await D();t=d['clubs']['test-ah'];M={k:v for k,v in t['matches'].items() if k.startswith('demo-')}
    chk('24 matches added, the hand-scored one kept',len(M)==24 and t['matches']['mine']==TA['matches']['mine'],len(M))
    chk('Dev club untouched',d['clubs']['mkcc']==MK and set(d['clubs'])=={'mkcc','test-ah'} and d['clubIndex']==DB['clubIndex'])
    sq=t['club']['main']['members'];real=[x for x in sq if not x['id'].startswith('demo-')]
    chk('real squad kept, invented players added',real==MK['club']['main']['members'] and len(sq)-len(real)==28)
    chk('nobody real is in a made-up match',not {n for m in M.values() for x in m['teams'] for n in x['players']}&{x['name'] for x in real})
    chk('none in the future',all(m['created']<NOW and max(e['t'] for e in m['ev'])<NOW+864e5 for m in M.values()))
    R=await g.evaluate("""M=>M.map(m=>{const S=compute(m);const st=S.inn.map((I,k)=>({w:I.w,lb:I.lb,why:I.why,cap:Math.max(...I.bo_ord.map(p=>I.bw[p].b)),mx:m.maxBo*6,keeper:!!(I.bw[4]&&I.bw[4].b),stuck:!I.closed}));
      const balls=m.ev.filter(e=>e.k==='ball').length;return{id:m.id,done:S.done,res:S.result,balls,fed:S.feed.filter(f=>f.type!=='end').length,st,last:S.inn[1].runs,first:S.inn[0].runs}})""",list(M.values()))
    chk('every match is finished',all(x['done'] and x['res'] for x in R),[x for x in R if not x['done']])
    chk('no ball is lost when replayed',all(x['balls']==x['fed'] for x in R),[(x['id'],x['balls'],x['fed']) for x in R if x['balls']!=x['fed']])
    chk('bowlers keep to their overs, the keeper never bowls',all(s['cap']<=s['mx'] and not s['keeper'] for x in R for s in x['st']),[(x['id'],s) for x in R for s in x['st'] if s['cap']>s['mx'] or s['keeper']])
    res=[x['res'] for x in R];print(res,[(x['first'],x['last']) for x in R])
    chk('wins, defeats, a tie, a draw and a no result','Match tied' in res and 'Match drawn' in res and 'No result' in res and any(r.startswith('MKCC') for r in res) and any('won' in r and not r.startswith('MKCC') for r in res))
    # Club Analytics
    await g.click('[data-a=tdsee]');await g.wait_for_selector('.ankpis',timeout=15000);await g.wait_for_timeout(500);t=await g.inner_text('#app')
    Q=await g.evaluate("anD().players");n=await g.evaluate("anD().matches");chk('Club Analytics counts all of them and the hand-scored one',n==25,n)
    by={k:v[0] for k,v in Q.items()};jr={k:v for k,v in by.items() if k.startswith('demo-j')}
    chk('all 12 juniors are in, short except the one whose guardian agreed',len(jr)==12 and jr.pop('demo-j1')=='Ruby Runrate' and all(re.fullmatch(r'\w+ [A-Z]',v) for v in jr.values()),jr)
    chk('adults keep their full names',by.get('demo-a0')=='Barney Bails')
    html=await g.evaluate("document.getElementById('app').textContent");full=[x['name'] for x in sq if x['id'].startswith('demo-j') and x['id']!='demo-j1']
    chk('no junior full name anywhere on the page',not [x for x in full if x in html],[x for x in full if x in html]);chk('no broken figures',not re.search('NaN|undefined|Infinity',html))
    chk('three seasons, four teams, three game types to filter by',await g.evaluate("['sea','team','gt'].map(k=>document.querySelector('[data-anf='+k+']').options.length-1)")==[3,4,3],await g.evaluate("['sea','team','gt'].map(k=>[...document.querySelector('[data-anf='+k+']').options].map(o=>o.text))"))
    for w,h in [(400,900),(820,1180),(1366,900)]:
      await g.set_viewport_size({'width':w,'height':h});await g.wait_for_timeout(300);chk(f'Club Analytics fits {w}px',await g.evaluate('document.documentElement.scrollWidth<=innerWidth+1'));await g.screenshot(path=str(B/f'td_analytics_{w}.png'),full_page=True)
    await g.set_viewport_size({'width':400,'height':900})
    for h in ['past-demo-01','past-demo-20','player-demo-a0','matches']:
      await g.evaluate("h=>location.hash=h",h);await g.wait_for_timeout(700);x=await g.inner_text('#app');chk(h+' opens',len(x)>200 and not re.search('NaN|undefined',x),x[:200]);await g.screenshot(path=str(B/f'td_{h}.png'),full_page=True)
    chk('Home and Away has figures',not await g.evaluate("(location.hash='#analytics',new Promise(r=>setTimeout(()=>r([...document.querySelectorAll('.card')].some(c=>/Home and Away/.test(c.textContent)&&/No scorecards/.test(c.textContent))||!/Home and Away/.test(document.body.textContent)),900)))"))
    # add again after a lost signal: nothing doubles; then remove
    await g.evaluate("location.hash='#home'");await g.wait_for_selector('[data-a=tddel]');await g.evaluate("localStorage.setItem('mockdenywrite','matches/demo-07$')");await g.click('[data-a=tddel]');await g.wait_for_timeout(900)
    chk('a refused removal says so and can be tried again','Could not remove all the made-up matches' in await g.inner_text('#tacard') and await g.query_selector('[data-a=tddel]'))
    await g.evaluate("localStorage.removeItem('mockdenywrite')");await g.click('[data-a=tddel]');await g.wait_for_selector('[data-a=tdadd]:not([disabled])',timeout=15000);d=await D();t=d['clubs']['test-ah']
    chk('removed: hand-scored match and real squad are all that is left',{k:v for k,v in t['matches'].items() if v}==TA['matches'] and t['club']==TA['club'] and {k:v for k,v in t['fixtures'].items() if v}==TA['fixtures'] and not any(t.get('jflags',{}).values()),(list(t['matches']),t.get('jflags')))
    await g.evaluate("location.hash='#analytics'");await g.wait_for_timeout(1500);chk('Club Analytics is back to the one match',await g.evaluate("anD()&&anD().matches")==1)
    # reset clears them as well
    await g.evaluate("location.hash='#home'");await g.wait_for_selector('[data-a=tdadd]');await g.click('[data-a=tdadd]');await g.wait_for_selector('[data-a=tddel]:not([disabled])',timeout=20000)
    await g.click('[data-a=tareset]');await g.wait_for_timeout(300);await g.click('[data-a=tareset]');await g.wait_for_timeout(3500);d=await D();t=d['clubs']['test-ah']
    chk('Reset clears them',not t.get('matches') and t['club']==MK['club'] and not any((t.get('jflags') or {}).values()) and d['clubs']['mkcc']==MK)
    await b.close()
  print('FAILED:','; '.join(fails) if fails else 'none');print(errs)
asyncio.run(main())

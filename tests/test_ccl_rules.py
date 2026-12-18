"""Cherwell League match rules (Win-Lose and Win-Lose-Draw): league tables, setup presets,
fixtures, over carry-over, declarations, rain cuts, results (incl. Winning/Losing Draw) and points.
Matches are seeded straight into the fake DB as event logs, then the result page is read."""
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

class Inn:
  """Builds the events for one innings: runs come one ball at a time from `plan` (a list of ints, 'W' = bowled)."""
  def __init__(s,ev):s.ev=ev;s.st,s.ns,s.nxt,s.balls=0,1,2,0;ev+= [{'k':'bat','s':'st','p':0},{'k':'bat','s':'ns','p':1}]
  def ball(s,r):
    if s.balls%6==0:s.ev.append({'k':'bowl','p':(s.balls//6)%5})
    if r=='W':
      s.ev.append({'k':'ball','x':'','r':0,'w':{'how':'bowled','p':s.st},'t':0});s.st=None
    else:
      s.ev.append({'k':'ball','r':r,'t':0})
      if r%2:s.st,s.ns=s.ns,s.st
    s.balls+=1
    if s.balls%6==0:s.st,s.ns=s.ns,s.st
    if s.st is None or s.ns is None:
      if s.nxt<=10:
        slot='st' if s.st is None else 'ns'
        s.ev.append({'k':'bat','s':slot,'p':s.nxt})
        if slot=='st':s.st=s.nxt
        else:s.ns=s.nxt
        s.nxt+=1
  def play(s,runs,balls,wkts=0,early=False):
    """`runs` spread over `balls` legal balls, with `wkts` wickets on the last balls (or the first, if early)."""
    plan=[0]*balls;free=[i for i in range(balls) if (i>=wkts if early else i<balls-wkts)]
    for i in range(runs):plan[free[(i*7)%len(free)]]+=1
    for j in range(wkts):plan[j if early else balls-1-j]='W'
    for r in plan:s.ball(r)

def match(mid,rules,a,b=None,extra=None,end=None,decl=False,cut1=None):
  """a, b = (runs, balls, wickets). rules = None (friendly) or CCL.make() output."""
  ev=[];i=Inn(ev)
  if cut1:i.play(*cut1[0]);ev.append({'k':'cut','tot':cut1[1]});
  i.play(*a)
  if decl:ev.append({'k':'decl'})
  if b:
    ev.append({'k':'inn'});Inn(ev).play(*b)
  for e in extra or []:ev.append(e)
  if end:ev.append({'k':'end','res':end})
  m={'id':mid,'title':mid,'created':1700000000000+len(mid),'overs':(rules or {}).get('overs') or (rules or {}).get('inn1Max') or 20,'wdR':1,'nbR':1,'freeHit':True,
     'teams':[{'name':'Home XI','short':'HOM','col':'#003366','players':['H%d'%k for k in range(1,12)]},{'name':'Away XI','short':'AWY','col':'#660000','players':['A%d'%k for k in range(1,12)]}],
     'toss':{'w':0,'el':'bat'},'batFirst':0,'ch':1,'ev':ev}
  if rules:m['rules']=rules
  return m

async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=CHROME)
    pg=await b.new_page(viewport={'width':430,'height':900});errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    await pg.goto(U+'#home');await pg.evaluate("localStorage.clear()");await pg.reload();await pg.wait_for_timeout(500)

    # 1. League tables and presets
    t=await pg.evaluate("""()=>({w90:CCL.SPLIT['t5-7'][90],w89:CCL.SPLIT['t5-7'][89],w98:CCL.SPLIT['t1-4'][98],w90a:CCL.SPLIT['t1-4'][90],w64:CCL.SPLIT['t8-9'][64],
      n:Object.values(CCL.SPLIT).map(o=>Object.keys(o).length),wl:CCL.make('ccl-wl','t5-7'),wld:CCL.make('ccl-wld','t5-7'),
      c37:CCL.caps({preset:'ccl-wl'},37),c47:CCL.caps({preset:'ccl-wld'},47),c51:CCL.caps({preset:'ccl-wld'},51),bp:[CCL.batPts({tier:'t5-7'},79),CCL.batPts({tier:'t5-7'},225),CCL.batPts({tier:'t1-4'},225)],
      bw:[CCL.bowlPts(3,false),CCL.bowlPts(6,false),CCL.bowlPts(2,true)]})""")
    check('WLD 1st-innings overs T5-7 at 90 / 89',(t['w90'],t['w89']),(47,46))
    check('WLD 1st-innings overs T1-4 at 98 / 90 (table, not 53%)',(t['w98'],t['w90a']),(52,48))
    check('WLD 1st-innings overs T8-9 at 64',t['w64'],34)
    check('Appendix 4 rows per tier',t['n'],[41,41,41])
    check('WL preset T5-7',(t['wl']['overs'],t['wl']['freeHit']),(45,True))
    check('WLD preset T5-7',(t['wld']['total'],t['wld']['inn1Max'],t['wld']['min2nd'],t['wld']['freeHit']),(90,47,20,False))
    check('WL 37 overs: base 7, 2 bowlers on 8',(t['c37']['base'],t['c37']['extra']),(7,2))
    check('WLD bowler limits 47 / 51 overs',(t['c47']['base'],t['c51']['base']),(15,17))
    check('batting points 79 / 225 runs (T5-7), 225 (T1-4)',t['bp'],[0,7,6])
    check('bowling points 3 wkts / 6 wkts / all out',t['bw'],[0,3,7])
    wl,wld=t['wl'],t['wld']

    # 2. Seeded results
    M=[match('wld_draw_a',wld,(200,282,5),(150,258,6)),                       # 47 overs v 43 overs, not out
       match('wld_draw_b',wld,(250,282,8),(248,258,6)),                       # B quicker: winning draw to B
       match('wld_level',wld,(150,282,5),(150,258,5)),                        # level, B not out: draw, not tie
       match('wld_tie',wld,(150,200,10),(150,150,10)),
       match('wld_allout',wld,(120,182,10),(119,354,2)),                       # A all out in 30.2: B gets 59 overs
       match('wld_bwins',wld,(150,282,5),(151,200,3,True)),
       match('wld_decl',wld,(180,240,4),(179,300,5),decl=True),               # A declares after 40: B gets 50
       match('wld_rain_draw',wld,(200,282,5),(30,60,1),end='rain'),           # 47 + 10 overs >= 50: draw (rule 4.7)
       match('wld_rain_aban',wld,(100,180,2),end='rain'),                     # rain in the 1st innings
       match('wld_cutoff',wld,(200,282,5),(60,90,1),end='cutoff'),            # 7.30pm, B faced 15 < 20: abandoned
       match('wld_cut',wld,(140,132,4),(90,228,2),cut1=((60,120,1),80)),      # cut to 80 at 20 overs: 42 + 38
       match('wl_tie',wl,(200,270,5),(200,270,7)),
       match('wl_awin',wl,(200,270,5),(150,200,10)),
       match('wl_decl',wl,(150,180,3),(151,150,2,True),decl=True),
       match('wl_rain',wl,(200,270,5),(50,60,1),end='rain'),
       match('friendly',None,(150,120,3),(140,120,9))]
    db={'matches':{m['id']:m for m in M}}
    await pg.evaluate("d=>localStorage.setItem('mockdb',JSON.stringify(d))",db);await pg.reload();await pg.wait_for_timeout(700)
    async def res(mid):
      await pg.goto(U+'#past-'+mid);await pg.wait_for_timeout(350)
      tx=await pg.evaluate("document.body.innerText")
      line=[l for l in tx.split('\n') if any(k in l for k in ('won by','drawn','tied','Abandoned'))]
      pts=[l for l in tx.split('\n') if l.startswith('League points')]
      return (line[0].strip() if line else ''),(pts[0].strip() if pts else '')
    r,pt=await res('wld_draw_a');check('WLD overs out, A quicker',r,'Match drawn: winning draw to Home XI (run rate 4.26 v 3.49)')
    check('  points',pt,'League points: Home XI 16 (7 + 6 bat + 3 bowl) · Away XI 8 (2 + 4 bat + 2 bowl)')
    r,pt=await res('wld_draw_b');check('WLD overs out, B quicker',r,'Match drawn: winning draw to Away XI (run rate 5.32 v 5.77)')
    r,pt=await res('wld_level');check('WLD level, B not all out',r,'Match drawn: winning draw to Away XI (run rate 3.19 v 3.49)')
    r,pt=await res('wld_tie');check('WLD tie (B all out level)',r,'Match tied');check('  points',pt,'League points: Home XI 18 · Away XI 18')
    r,pt=await res('wld_allout');check('WLD A all out in 30.2: B gets 59 overs, A rate over 47',r,'Match drawn: winning draw to Home XI (run rate 2.55 v 2.02)')
    r,pt=await res('wld_bwins');check('WLD B chases',r,'Away XI won by 7 wickets');check('  points',pt,'League points: Home XI 4 (0 + 4 bat) · Away XI 25')
    r,pt=await res('wld_decl');check('WLD declaration: rate over overs batted, B gets 50',r,'Match drawn: winning draw to Home XI (run rate 4.50 v 3.58)')
    r,pt=await res('wld_rain_draw');check('WLD rain after 50 overs bowled',r,'Match drawn: winning draw to Home XI (run rate 4.26 v 3.00)')
    r,pt=await res('wld_rain_aban');check('WLD rain in 1st innings',r,'Abandoned');check('  points',pt,'League points: Home XI 7 · Away XI 7')
    r,pt=await res('wld_cutoff');check('WLD 7.30pm cut-off, B under 20 overs',r,'Abandoned')
    r,pt=await res('wld_cut');check('WLD cut to 80 overs: 42 + 38',r,'Match drawn: winning draw to Home XI (run rate 4.76 v 2.37)')
    r,pt=await res('wl_tie');check('WL tie, wickets do not matter',r,'Match tied')
    r,pt=await res('wl_awin');check('WL A wins',r,'Home XI won by 50 runs');check('  points',pt,'League points: Home XI 25 · Away XI 6 (0 + 4 bat + 2 bowl)')
    r,pt=await res('wl_decl');check('WL declaration: fielding side gets 7 bowling points',(r,pt),('Away XI won by 8 wickets','League points: Home XI 4 (0 + 4 bat) · Away XI 25'))
    r,pt=await res('wl_rain');check('WL rain before B has its overs',r,'Abandoned')
    r,pt=await res('friendly');check('Friendly unchanged, no points',(r,pt),('Home XI won by 10 runs',''))

    # 3. Setup: presets lock overs, bowler limit and free hit
    await pg.goto(U+'#new');await pg.wait_for_timeout(500)
    await pg.select_option('#rules','ccl-wld');await pg.select_option('#tier','t5-7');await pg.wait_for_timeout(100)
    s=await pg.evaluate("(()=>{const $=q=>document.querySelector(q);return [$('#overs').value,$('#overs').disabled,$('#maxbo').value,$('#fh').checked,getComputedStyle($('#tierbox')).display!=='none',$('#rulesnote').textContent.slice(0,40)]})()")
    check('WLD setup: overs 47 locked, bowlers 15, no free hit',s[:5],['47',True,'15',False,True]);print('    note:',s[5])
    await pg.select_option('#rules','ccl-wl');await pg.wait_for_timeout(100)
    s=await pg.evaluate("(()=>{const $=q=>document.querySelector(q);return [$('#overs').value,$('#maxbo').value,$('#fh').checked]})()");check('WL setup: 45 overs, 9 each, free hit',s,['45','9',True])
    await pg.select_option('#rules','');await pg.wait_for_timeout(100)
    s=await pg.evaluate("(()=>{const $=q=>document.querySelector(q);return [$('#overs').disabled,getComputedStyle($('#tierbox')).display]})()");check('Friendly: unlocked, no tier',s,[False,'none'])
    await pg.select_option('#rules','ccl-wld')
    await pg.fill('#apl','\n'.join('A%d'%i for i in range(1,12)));await pg.fill('#bpl','\n'.join('B%d'%i for i in range(1,12)))
    await pg.click('button[type=submit]');await pg.wait_for_timeout(800)
    d=await pg.evaluate("JSON.parse(localStorage.getItem('mockdb')||'{}')")
    nm=[m for m in d['matches'].values() if m['id'] not in db['matches']][0]
    check('saved match.rules',(nm.get('rules',{}).get('preset'),nm.get('rules',{}).get('tier'),nm.get('overs'),nm.get('maxBo'),nm.get('freeHit')),('ccl-wld','t5-7',47,15,False))
    # declare button in the 1st innings, Reduce overs instead of DLS
    for _ in range(3):
      bt=await pg.query_selector_all('[data-a=pick]')
      if bt:await bt[0].click();await pg.wait_for_timeout(80)
    btns=await pg.evaluate("[...document.querySelectorAll('[data-a]')].map(x=>x.dataset.a)")
    check('WLD scorer screen: Reduce overs, no DLS',('cut' in btns,'dls' in btns),(True,False))
    await pg.click('[data-a=end]');await pg.wait_for_timeout(150)
    check('Declare offered in the 1st innings',await pg.query_selector('[data-a=decl]') is not None,True)
    await pg.click('[data-a=cancel]');await pg.wait_for_timeout(100)
    await pg.click('[data-a=cut]');await pg.wait_for_timeout(150);await pg.fill('#cut_tot','80');await pg.wait_for_timeout(100)
    check('Reduce overs preview',await pg.inner_text('#cut_out'),'1st innings 42 overs, 2nd innings 38 overs. Bowlers: 14 overs each this innings.')
    await pg.click('[data-a=cutok]');await pg.wait_for_timeout(300)
    d=await pg.evaluate("JSON.parse(localStorage.getItem('mockdb')||'{}')");ev=d['matches'][nm['id']]['ev']
    check('cut event saved',[e for e in ev if e.get('k')=='cut'][0]['tot'],80)
    await pg.click('[data-a=end]');await pg.wait_for_timeout(150);await pg.click('[data-a=decl]');await pg.wait_for_timeout(300)
    tx=await pg.evaluate("document.body.innerText");check('declared: B gets 80 overs less 0 used',('Declared' in tx,'get 80 overs' in tx),(True,True))

    # 4. Fixtures: format read from the pasted line, the rest set on the preview, prefilled at Start match
    await pg.goto(U+'#fixtures');await pg.wait_for_timeout(500)
    await pg.click('[data-a=fxpastebox]');await pg.wait_for_timeout(100)
    await pg.fill('#fx_text','02/05/2027 13:00 MKCC 1st XI v ATCC 1st XI Win/Lose/Draw\n09/05/2027 13:00 MKCC 2nd XI v BCC 2nd XI\n')
    await pg.click('[data-a=fxparse]');await pg.wait_for_timeout(300)
    tx=await pg.evaluate("document.body.innerText");check('preview tags the WLD line, opponent clean',('ATCC 1st XI · Win-Lose-Draw' in tx.replace('\n',' ')) or ('ATCC 1st XI · Win-Lose-Draw' in tx),True)
    await pg.select_option('#fx_brules','ccl-wl');await pg.select_option('#fx_btier','t5-7');await pg.click('[data-a=fxpastesave]');await pg.wait_for_timeout(500)
    d=await pg.evaluate("JSON.parse(localStorage.getItem('mockdb')||'{}')");fx=sorted(d.get('fixtures',{}).values(),key=lambda f:f['date'])
    check('fixtures saved with rules',[(f['opp'],f.get('rules'),f.get('tier')) for f in fx],[('ATCC 1st XI','ccl-wld','t5-7'),('BCC 2nd XI','ccl-wl','t5-7')])
    await pg.evaluate("location.hash='#fixtures'");await pg.wait_for_timeout(300)
    st=await pg.query_selector_all('[data-a=fxstart]')
    if st:
      await st[0].click();await pg.wait_for_timeout(600)
      s=await pg.evaluate("(()=>{const $=q=>document.querySelector(q);return [$('#rules').value,$('#tier').value,$('#overs').value,$('#overs').disabled]})()")
      check('Start match from fixture: rules prefilled',s,['ccl-wld','t5-7','47',True])
    else:check('fixture start button',False,True)
    print('page errors',errs)
    print('FAILED:',FAIL if FAIL else 'none')
    await b.close()
asyncio.run(main())

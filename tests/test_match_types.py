"""League-based match types (1.32.1-ah14): standard formats (T10, T20, T25, T35, 40 and 50 overs) for every club;
league presets (Cherwell Win-Lose / Win-Lose-Draw) only for clubs that play in that league, set on the club profile."""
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

async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=CHROME)
    pg=await b.new_page(viewport={'width':430,'height':900});errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    await pg.goto(U+'#home');await pg.evaluate("localStorage.clear();sessionStorage.clear()");await pg.reload();await pg.wait_for_timeout(600)
    dbv=lambda: pg.evaluate("JSON.parse(localStorage.getItem('mockdb')||'{}')")
    async def go(h,t=500):await pg.goto(U+h);await pg.wait_for_timeout(t)
    async def setpub(pub):
      d=await dbv();d.setdefault('profile',{})['pub']=pub;await pg.evaluate("d=>localStorage.setItem('mockdb',JSON.stringify(d))",d);await pg.reload();await pg.wait_for_timeout(700)
    opts=lambda q: pg.evaluate(f"[...document.querySelectorAll('{q} option')].map(o=>o.value)")
    STD=['fmt:t10','fmt:t20','fmt:t25','fmt:t35','fmt:o40','fmt:o50']

    # 1. MKCC with no club profile yet: standard formats plus Cherwell
    await go('#new',700);o=await opts('#rules')
    check('New match: Friendly first, then the six standard formats',o[:7],['']+STD)
    check('MKCC keeps the Cherwell presets',[x for x in o if x.startswith('ccl')],['ccl-wl','ccl-wld'])
    labels=await pg.evaluate("[...document.querySelectorAll('#rules optgroup')].map(g=>g.label)")
    check('grouped as Standard and League',labels,['Standard','League'])
    # 2. Picking T35 fills overs and the bowler limit, and they can still be changed
    await pg.select_option('#rules','fmt:t35');await pg.wait_for_timeout(200)
    r=await pg.evaluate("({o:document.querySelector('#overs').value,b:document.querySelector('#maxbo').value,dis:document.querySelector('#overs').disabled,fh:document.querySelector('#fh').checked,n:document.querySelector('#rulesnote').textContent,tier:document.querySelector('#tierbox').style.display})")
    check('T35 fills 35 overs, 7 per bowler, fields stay editable',(r['o'],r['b'],r['dis'],r['fh'],r['tier']),('35','7',False,True,'none'))
    check('note explains the format','T35: 35 overs a side' in r['n'],True)
    await pg.fill('#overs','30');await pg.fill('#aname','MKCC 1st XI');await pg.fill('#bname','Olney 1');await pg.click('button[type=submit]');await pg.wait_for_timeout(1200)
    d=await dbv();M=[m for m in d.get('matches',{}).values() if m['teams'][0]['name']=='MKCC 1st XI']
    check('match saved with its format; changing overs re-works the bowler limit (30 -> 6)',(len(M),M and M[0].get('fmt'),M and M[0].get('overs'),M and M[0].get('maxBo'),M and 'rules' in M[0]),(1,'t35',30,6,False))
    # 3. A club that has ticked no league: no Cherwell presets anywhere
    await setpub({'grounds':[{'n':'Home','post':'MK9 4AD'}],'lgSet':True})
    await go('#new',700);o=await opts('#rules')
    check('club with no league: standard formats only',o,['']+STD)
    await go('#fixtures',500);await pg.click('[data-a=fxnew]');await pg.wait_for_timeout(300)
    check('fixture form matches',await opts('#fx_rules'),['']+STD)
    check('clubLgs() empty',await pg.evaluate("clubLgs()"),[])
    # 4. A fixture already set to Cherwell still starts with Cherwell rules
    await go('#new',600)
    await pg.evaluate("rulesSet('ccl-wl','t5-7')");await pg.wait_for_timeout(150)
    check('old Cherwell fixture keeps its preset',await pg.evaluate("document.querySelector('#rules').value"),'ccl-wl')
    # 5. Leagues typed on the profile before this update still count
    await setpub({'grounds':[{'n':'Home','post':'MK9 4AD'}],'leagues':['Cherwell Cricket League']})
    check('typed "Cherwell Cricket League" turns Cherwell on',await pg.evaluate("clubLgs()"),['ccl'])
    await setpub({'grounds':[{'n':'Home','post':'MK9 4AD'}],'lgSet':True,'lg':['ccl']})
    await go('#new',600);check('ticked Cherwell: presets back',[x for x in await opts('#rules') if x.startswith('ccl')],['ccl-wl','ccl-wld'])
    # 6. Club profile: tick box, saved as lg
    await setpub({'grounds':[{'n':'Home Ground','post':'MK9 4AD'}],'lgSet':True})
    await go('#clubprofile',800)
    if await pg.query_selector('[data-a=cpedit]'):await pg.click('[data-a=cpedit]');await pg.wait_for_timeout(300)
    await pg.click('[data-a=cptab][data-v=af]');await pg.wait_for_timeout(300)
    cb=await pg.query_selector('input[data-cp="pub.lgs.ccl"]')
    check('profile has a Cherwell League tick box, unticked',cb is not None and not await cb.is_checked(),True)
    await pg.screenshot(path='match_types_profile.png',full_page=True)
    await cb.check();await pg.click("[data-a=cpsave]");await pg.wait_for_timeout(900)
    d=await dbv();pub=d['profile']['pub']
    check('saved: lg [ccl], lgSet true',(pub.get('lg'),pub.get('lgSet')),(['ccl'],True))
    # 7. Tournament wizard: picking a format fills overs and the bowler limit
    await go('#tournaments',400);await pg.click('[data-a=tournew]');await pg.wait_for_timeout(300)
    check('age group says Adults, not Veterans',await pg.evaluate("(()=>{const o=[...document.querySelectorAll('#tw_age option')].map(x=>x.textContent);return o.includes('Adults')&&!o.includes('Veterans')})()"),True)
    check('affiliation field is optional and suggests Cherwell',await pg.evaluate("!!document.querySelector('#tw_aff')&&[...document.querySelectorAll('#tw_afflist option')].some(o=>o.value==='Cherwell League')"),True)
    await pg.fill('#tw_aff','Cherwell League')
    await pg.fill('#tw_name','Evening T10 Bash');await pg.fill('#tw_short','T10B');await pg.click('[data-a=twgo][data-v="2"]');await pg.wait_for_timeout(300)
    vis=lambda: pg.evaluate("getComputedStyle(document.querySelector('#tw_tierbox')).display!=='none'")
    check('no league tier asked for a custom tournament',await vis(),False)
    await pg.select_option('#tw_rules','ccl-wl');await pg.wait_for_timeout(200)
    check('league tier shows for a Cherwell preset',await vis(),True)
    await pg.select_option('#tw_rules','');await pg.wait_for_timeout(200)
    o=await opts('#tw_rules');check('wizard offers the standard formats',all(x in o for x in STD) and o[0]=='',True)
    await pg.select_option('#tw_rules','fmt:t10');await pg.wait_for_timeout(200)
    check('T10 fills 10 overs, 2 per bowler',await pg.evaluate("[document.querySelector('#tw_overs').value,document.querySelector('#tw_maxbo').value]"),['10','2'])
    check('rules text names the format',(await pg.evaluate("tourRulesTxt({rules:{preset:'fmt:t10',overs:10,maxBo:2}})")).startswith('T10: 10 overs'),True)
    for st in ('3',):
      await pg.click('[data-a=twgo][data-v="3"]');await pg.wait_for_timeout(300)
    for n in ('Alpha CC','Beta CC'):
      await pg.fill('#tw_new',n);await pg.click('[data-a=twaddname]');await pg.wait_for_timeout(200)
    await pg.click('[data-a=twsave]');await pg.wait_for_timeout(900)
    d=await dbv();T=[t for t in d.get('tournaments',{}).values() if t.get('name')=='Evening T10 Bash']
    check('affiliation saved and shown',(T and T[0].get('aff'),'Affiliated to Cherwell League' in await pg.inner_text('body')),('Cherwell League',True))
    await pg.goto(U+'#new');await pg.wait_for_timeout(500);await pg.screenshot(path='match_types_new.png')
    print('page errors',errs)
    print('FAILED:',', '.join(FAIL) or 'none')
    await b.close()
asyncio.run(main())

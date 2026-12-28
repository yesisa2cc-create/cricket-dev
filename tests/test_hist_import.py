"""Club History import (1.32.1-ah22): a Master uploads the club's Play-Cricket CSVs, sees the totals and checks,
saves, loads the same files again (nothing changes), a missing season blocks saving, and only a Master can open it, not an admin or a captain (1.32.1-ah32)."""
import asyncio,json,os,pathlib,glob
from playwright.async_api import async_playwright
HERE=pathlib.Path(__file__).resolve().parent
U=(HERE/'_build'/'index.html').as_uri()
CHROME=os.environ.get('CHROME','/usr/bin/google-chrome')
os.chdir(HERE/'_build')
FILES=sorted(glob.glob(str(HERE/'fixtures_hist'/'*.csv')))
PK=['score','stream','squad','fixtures','media','settings','finesSee','finesEdit','availAll','users','clear','juniors','members','history']
base={'club':{'main':{'name':'Milton Keynes CC','short':'MKCC','teams':['1st XI','2nd XI'],'members':[]}},
 'roles':{'admin':{'name':'Admin','o':1,'p':{k:True for k in PK}},'captain':{'name':'Captain','o':2,'p':dict({k:True for k in PK},users=False,clear=False,juniors=False,members=False,history=False)},'player':{'name':'Player','o':3,'p':dict({k:False for k in PK},score=True,stream=True,finesSee=True)}},
 'users':{'ua':{'email':'adm@test.com','r':'admin'},'u4':{'email':'cap@test.com','r':'captain'}}}
fails=[]
def check(name,ok):
  print(name,ok)
  if not ok: fails.append(name)
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=CHROME)
    pg=await b.new_page(viewport={'width':400,'height':900});errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    dbv=lambda: pg.evaluate("JSON.parse(localStorage.getItem('mockdb'))")
    def hist(d):
      if 'hist' in d: return d['hist']
      return ((d.get('clubs') or {}).get('mkcc') or {}).get('hist')
    async def boot(d,uid='u1',email='me@test.com',h='#histimport',role='master'):
      await pg.goto(U+'#home');await pg.evaluate("localStorage.clear();sessionStorage.clear()")
      await pg.evaluate("localStorage.setItem('mockdb',%s);localStorage.setItem('mockrole',%s);sessionStorage.setItem('mockuid',%s);sessionStorage.setItem('mockemail',%s)"%(json.dumps(json.dumps(d)),json.dumps(role),json.dumps(uid),json.dumps(email)))
      await pg.goto(U+h);await pg.reload();await pg.wait_for_timeout(900)
    body=lambda: pg.evaluate("document.body.innerText")
    async def choose(files):
      await pg.set_input_files('input[data-histf]:not([webkitdirectory])',files);await pg.wait_for_timeout(900)
    # 1. a Master opens it from the Admin section
    await boot(base,h='#admin')
    check('Admin section has a Club History tile',await pg.evaluate("!!document.querySelector('a[href=\"#histimport\"]')"))
    await pg.goto(U+'#histimport');await pg.wait_for_timeout(600)
    check('nothing loaded yet','No club history loaded yet' in await body())
    # 2. choose the files: totals and checks shown, nothing saved yet
    await choose(FILES)
    t=await body()
    check('totals shown (1,169 runs, 70 wickets, 22 victims, 6 players)',all(x in t for x in ['1,169','70','22','4 current and 2 ex-players']))
    check('every check passes',await pg.evaluate("document.querySelectorAll('.hichk li.bad').length===0&&document.querySelectorAll('.hichk li.ok').length===13"))
    check('unsure and unmatched bowlers explained','1 wicket is down as "Unsure"' in t)
    check('nothing saved before Save',hist(await dbv()) is None)
    check('says Not saved yet, with Save at the top of the report','Not saved yet.' in t and await pg.query_selector('#hiuns [data-a=histsave]') is not None)
    await pg.screenshot(path='hist_import_report.png',full_page=True)
    # 3. save
    await pg.click('[data-a=histsave]');await pg.wait_for_timeout(700)
    h1=hist(await dbv())
    check('saved: public part with check code and data',bool(h1 and h1['pub']['meta']['hash'] and 'bat' in h1['pub']['d'] and isinstance(h1['pub']['d']['bat'],str)))
    check('saved: admin part holds the full junior names',bool(h1 and json.loads(h1['club']['full']).get('104')=='Dev Evans'))
    check('public player list shows juniors as first name and initial',bool(h1 and json.loads(h1['pub']['d']['players'])['104'][0]=='Dev E'))
    check('page says Saved','Saved.' in await body())
    # 3b. figures saved by an older version of the app: the page says so, and saving again clears it (1.32.1-ah26)
    check('saved with this version: no out-of-date warning',await pg.query_selector('#hiold') is None)
    await pg.evaluate("()=>{const d=JSON.parse(localStorage.mockdb),w=o=>{for(const k in o){if(o[k]&&typeof o[k]==='object'){if(o[k].hash&&o[k].fix)delete o[k].fix;w(o[k])}}};w(d);localStorage.mockdb=JSON.stringify(d)}")
    await pg.goto(U+'#histimport');await pg.reload();await pg.wait_for_timeout(900)
    check('older version: says the figures are out of date',await pg.query_selector('#hiold') is not None)
    await choose(FILES);check('older version: Save is offered again','exactly what is loaded already' not in await body() and await pg.query_selector('#hiuns') is not None)
    await pg.click('[data-a=histsave]');await pg.wait_for_timeout(700)
    check('older version: gone after Save',await pg.query_selector('#hiold') is None and 'Not saved yet' not in await body())
    # 4. same files again: same check code, nothing changes
    await pg.goto(U+'#home');await pg.goto(U+'#histimport');await pg.wait_for_timeout(600)
    check('loaded now shows the totals','1,169' in await body())
    await choose(FILES)
    check('says it is the same as what is loaded','exactly what is loaded already' in await body())
    await pg.click('[data-a=histsave]');await pg.wait_for_timeout(700)
    h2=hist(await dbv())
    check('saving again changes nothing (same data and check code)',h2['pub']['d']==h1['pub']['d'] and h2['pub']['meta']['hash']==h1['pub']['meta']['hash'])
    # 5. a season file missing: a check fails and there is no Save button
    await pg.click('[data-a=histcancel]') if await pg.query_selector('[data-a=histcancel]') else None
    await choose([f for f in FILES if not f.endswith('2024-standard-batting.csv')])
    check('missing season caught',await pg.evaluate("document.querySelectorAll('.hichk li.bad').length===1")and "can't be saved" in await body())
    check('no Save button when a check fails',await pg.query_selector('[data-a=histsave]') is None)
    # 6. nobody but a Master can open it, whatever their role says
    for who,uid in [('an admin','ua'),('a captain','u4')]:
      await boot(dict(base,hist=h1),uid=uid,email=uid+'@test.com',role='x')
      check(who+' is sent to the Analytics section',await pg.evaluate("location.hash")=='#stats' and 'Club History' not in await body() and '1,169' not in await body())
    await b.close()
    print('FAILED:',', '.join(fails) if fails else 'none')
    print(errs)
asyncio.run(main())

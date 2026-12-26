"""Saved choices and the club history on a phone (1.32.1-ah30): moving, renaming or removing a favourite keeps the pages
this role can't open; changing anything before the account's choices have loaded never saves over them; a second person
signing in without a reload gets their own favourites; Home reads only the history's summary, the whole history is read
once and then kept on the phone until it changes, and signing out removes the copy."""
import asyncio,json,os,pathlib,glob
from playwright.async_api import async_playwright
HERE=pathlib.Path(__file__).resolve().parent
U=(HERE/'_build'/'index.html').as_uri()
CHROME=os.environ.get('CHROME','/usr/bin/google-chrome')
os.chdir(HERE/'_build')
FILES=sorted(glob.glob(str(HERE/'fixtures_hist'/'*.csv')))
fails=[]
def chk(n,ok,extra=''):
  print(n,bool(ok),extra)
  if not ok:fails.append(n)
PK=['score','stream','squad','fixtures','media','settings','finesSee','finesEdit','availAll','users','clear']
DB={'club':{'main':{'name':'Milton Keynes CC','short':'MKCC','teams':['1st XI'],'members':[{'id':'m1','name':'Ali Khan','team':'0'}]}},
 'roles':{'admin':{'name':'Admin','o':1,'p':{k:True for k in PK}},'player':{'name':'Player','o':3,'p':{k:False for k in PK}}},
 'users':{'u2':{'email':'a@test.com','r':'player','mid':'m1'},'u3':{'email':'b@test.com','r':'player'}}}
def prefs(*favs,tabs=('mc','stats','media')):return {'favs':json.dumps(list(favs)),'tabs':json.dumps(list(tabs)),'at':1}
F=lambda h,t=None:{'h':h,'t':t} if t else {'h':h}
# counts reads by path in window.__reads, and holds back (or refuses) reads of prefs when a test asks
SPY="""(()=>{let v;window.__reads=[];Object.defineProperty(window,'firebase',{configurable:true,get:()=>v,set(x){const D=x.database;
 x.database=()=>{const o=D();return{ref:p=>{const r=o.ref(p),n=r.once;r.once=e=>{window.__reads.push(p);const w=/^prefs/.test(p)&&localStorage.getItem('testprefs');
  if(w==='fail')return Promise.reject({code:'NETWORK'});return w?new Promise(k=>setTimeout(()=>n(e).then(k),+w)):n(e)};return r}}};v=x}})})()"""
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=CHROME);errs=[]
    async def start(db,uid,role='player',**ls):
      c=await b.new_context(viewport={'width':400,'height':860});pg=await c.new_page();pg.on('pageerror',lambda e:errs.append(str(e)))
      await pg.add_init_script(SPY);await pg.goto(U+'#help')
      await pg.evaluate("([d,u,r,ls])=>{localStorage.clear();sessionStorage.clear();localStorage.setItem('mockdb',d);sessionStorage.setItem('mockuid',u);if(r)localStorage.setItem('mockrole',r);Object.entries(ls).forEach(([k,v])=>localStorage.setItem(k,v))}",[json.dumps(db),uid,role,ls]);return pg
    async def saved(pg,u,k='favs'):return json.loads(await pg.evaluate("([u,k])=>((JSON.parse(localStorage.getItem('mockdb')).prefs||{})[u]||{})[k]||'null'",[u,k]))
    async def go(pg,h,ms=900):
      await pg.goto(U+h);await pg.reload();await pg.wait_for_timeout(ms)
    toast="[...document.querySelectorAll('.toast')].map(x=>x.textContent).join(' ')"
    # 1. pages this role can't open are kept (#users is for admins)
    pg=await start(dict(DB,prefs={'u2':prefs(F('#users'),F('#fixtures'),F('#avail'),F('#matches'),tabs=('admin','stats','media'))}),'u2');await go(pg,'#favs')
    chk('a page the role cannot open is hidden',await pg.locator('[data-favname]').count()==3)
    await pg.click('[data-a=favmove][data-v="0"][data-d="1"]');await pg.wait_for_timeout(200)
    chk('move keeps it',[f['h'] for f in await saved(pg,'u2')]==['#users','#avail','#fixtures','#matches'],await saved(pg,'u2'))
    await pg.fill('[data-favname="1"]','Games');await pg.dispatch_event('[data-favname="1"]','change');await pg.wait_for_timeout(200)
    chk('rename keeps it and renames the right one',await saved(pg,'u2')==[F('#users'),F('#avail'),F('#fixtures','Games'),F('#matches')],await saved(pg,'u2'))
    await pg.click('[data-a=favdel][data-v="0"]');await pg.wait_for_timeout(200)
    chk('remove keeps it and removes the right one',[f['h'] for f in await saved(pg,'u2')]==['#users','#fixtures','#matches'],await saved(pg,'u2'))
    await pg.select_option('[data-favtab="2"]','fixtures');await pg.wait_for_timeout(200)
    chk('changing one menu tab keeps a hidden one',await saved(pg,'u2','tabs')==['admin','stats','fixtures'],await saved(pg,'u2','tabs'))
    # 2. slow signal on a new phone
    four=[F('#fixtures'),F('#avail'),F('#matches'),F('#users')]
    pg=await start(dict(DB,prefs={'u2':prefs(*four)}),'u2',testprefs='2500');await go(pg,'#compare',1000)
    await pg.click('.tnav .fstar');await pg.wait_for_timeout(200)
    chk('a tap before the choices load changes nothing and says so',await saved(pg,'u2')==four and 'still loading' in await pg.evaluate(toast),await pg.evaluate(toast))
    await pg.wait_for_timeout(2500);await pg.click('.tnav .fstar');await pg.wait_for_timeout(200)
    chk('once loaded, the star adds to the saved list',await saved(pg,'u2')==four+[F('#compare')],await saved(pg,'u2'))
    pg=await start(dict(DB,prefs={'u2':prefs(*four)}),'u2',testprefs='fail');await go(pg,'#compare')
    await pg.click('.tnav .fstar');await pg.wait_for_timeout(200)
    chk('if the account cannot be read, nothing is saved over it',await saved(pg,'u2')==four and await pg.evaluate("document.querySelector('.tnav .fstar').classList.contains('on')"))
    # 3. two people, one phone, no reload
    pg=await start(dict(DB,prefs={'u2':prefs(F('#fixtures'),F('#matches')),'u3':prefs(F('#avail'))}),'u2');await go(pg,'#compare')
    await pg.evaluate("window.__mine=1;sessionStorage.setItem('mockuid','u3');window.__authcb(null)");await pg.wait_for_timeout(1500)
    chk('signing out loads the page afresh, so nothing of the first person stays in memory',await pg.evaluate("window.__mine===undefined"))
    await pg.click('.tnav .fstar');await pg.wait_for_timeout(200)
    chk('the second person keeps their own favourites',await saved(pg,'u3')==[F('#avail'),F('#compare')],await saved(pg,'u3'))
    chk('the first person\'s are untouched',await saved(pg,'u2')==[F('#fixtures'),F('#matches')])
    # 4. the club history
    pg=await start(DB,'u1','');await go(pg,'#histimport')
    await pg.set_input_files('input[data-histf]:not([webkitdirectory])',FILES);await pg.wait_for_timeout(900)
    await pg.click('[data-a=histsave]');await pg.wait_for_timeout(900)
    full="window.__reads.filter(p=>/hist\\/pub$/.test(p)).length";summ="window.__reads.filter(p=>/hist\\/pub\\/meta$/.test(p)).length"
    copy="new Promise(r=>{const o=indexedDB.open('pcs_hist',1);o.onupgradeneeded=()=>o.result.createObjectStore('h');o.onsuccess=()=>{const q=o.result.transaction('h').objectStore('h').count();q.onsuccess=()=>{o.result.close();r(q.result)}}})"
    await go(pg,'#home',1200)
    chk('Home reads the summary, not the history',await pg.evaluate(full)==0 and await pg.evaluate(summ)==1)
    g=await pg.inner_text('#dglance');chk('At a Glance shows the club totals','1,169' in g and '70' in g and 'current players' in g,g.replace('\n',' '))
    await pg.evaluate("window.__reads.length=0");await pg.goto(U+'#analytics');await pg.wait_for_timeout(1000)
    n1=await pg.evaluate(full);await go(pg,'#analytics',1200);n2=await pg.evaluate(full);t=await pg.inner_text('body')
    chk('the history is read once, then comes from the phone','1,169' in t and n2==0 and await pg.evaluate(copy)==1,(n1,n2))
    await pg.evaluate("(()=>{const d=JSON.parse(localStorage.getItem('mockdb'));d.hist.pub.meta.at++;localStorage.setItem('mockdb',JSON.stringify(d))})()");await go(pg,'#analytics',1200)
    chk('a new save is read again',await pg.evaluate(full)==1)
    await pg.evaluate("sessionStorage.setItem('mockout','1');window.__authcb(null)");await pg.wait_for_timeout(1200)
    chk('signing out removes the copy',await pg.evaluate(copy)==0)
    await b.close()
    print('FAILED:',fails or 'none');print(errs)
asyncio.run(main())

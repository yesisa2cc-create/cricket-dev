"""Favourites and menu tabs (1.32.1-ah20): star on page headers and page tiles, Favourites on Home and the desktop side menu,
Me -> Favourites (rename, reorder, remove, menu tabs), saved to prefs/<uid>, role-based starting set, pages the role can't open hidden."""
import asyncio,json,os,pathlib
from playwright.async_api import async_playwright
HERE=pathlib.Path(__file__).resolve().parent
U=(HERE/'_build'/'index.html').as_uri()
CHROME=os.environ.get('CHROME','/usr/bin/google-chrome')
os.chdir(HERE/'_build')
fails=[]
def chk(n,ok,extra=''):
  print(n,bool(ok),extra)
  if not ok:fails.append(n)
PK=['score','stream','squad','fixtures','media','settings','finesSee','finesEdit','availAll','users','clear']
DB={'club':{'main':{'name':'Milton Keynes CC','short':'MKCC','teams':['1st XI','2nd XI'],'members':[{'id':'m1','name':'Ali Khan','team':'0'}]}},
 'roles':{'admin':{'name':'Admin','o':1,'p':{k:True for k in PK}},'player':{'name':'Player','o':3,'p':dict({k:False for k in PK})}},
 'users':{'u2':{'email':'pl@test.com','r':'player','mid':'m1'}}}
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=CHROME)
    errs=[]
    ctx=await b.new_context(viewport={'width':400,'height':860})
    pg=await ctx.new_page();pg.on('pageerror',lambda e:errs.append(str(e)))
    await pg.goto(U+'#home');await pg.evaluate("localStorage.clear();sessionStorage.clear();localStorage.setItem('mockdb',%s)"%json.dumps(json.dumps(DB)))
    await pg.reload();await pg.wait_for_timeout(900)
    favs="[...document.querySelectorAll('#homefavs .fv:not(.add) span')].map(x=>x.textContent).join(',')"
    tabs="[...document.querySelectorAll('.appnav .it')].map(a=>((a.querySelector('.lb')||{}).textContent||a.getAttribute('aria-label'))+(a.classList.contains('cur')?'*':'')).join(',')"
    prefs="JSON.parse(localStorage.getItem('mockdb')).prefs"
    chk('scorer starts with New match, Score, Fixtures',await pg.evaluate(favs)=='Start a new match,Score,Fixtures',await pg.evaluate(favs))
    # star on a page header
    await pg.goto(U+'#avail');await pg.wait_for_timeout(500)
    chk('page header has a star (not on)',await pg.evaluate("(()=>{const s=document.querySelector('.tnav .fstar');return !!s&&!s.classList.contains('on')})()"))
    await pg.click('.tnav .fstar');await pg.wait_for_timeout(400)
    chk('tapping the star adds the page and fills the star',await pg.evaluate("document.querySelector('.tnav .fstar').classList.contains('on')"))
    pr=await pg.evaluate(prefs)
    chk('saved to prefs/<uid> as JSON strings',pr and 'u1' in pr and json.loads(pr['u1']['favs'])[-1]['h']=='#avail' and isinstance(pr['u1']['at'],(int,float)),pr)
    # star on a hub tile
    await pg.goto(U+'#stats');await pg.wait_for_timeout(500)
    await pg.click('.hubw:has(a[href="#compare"]) .fstar');await pg.wait_for_timeout(400)
    chk('tile star adds without opening the page',await pg.evaluate("location.hash")=='#stats' and await pg.evaluate("document.querySelector('.hubw:has(a[href=\"#compare\"]) .fstar').classList.contains('on')"))
    await pg.goto(U+'#home');await pg.wait_for_timeout(500)
    chk('Home shows the new favourites',await pg.evaluate(favs)=='Start a new match,Score,Fixtures,Availability,Compare players',await pg.evaluate(favs))
    # edit page: rename, move, remove
    await pg.goto(U+'#favs');await pg.wait_for_timeout(500)
    chk('Favourites page opens from Me and marks Me',(await pg.evaluate(tabs)).endswith('Me*'))
    await pg.fill('[data-favname="3"]','Who can play');await pg.dispatch_event('[data-favname="3"]','change');await pg.wait_for_timeout(300)
    await pg.click('[data-a=favmove][data-v="3"][data-d="-1"]');await pg.wait_for_timeout(300)
    await pg.click('[data-a=favdel][data-v="0"]');await pg.wait_for_timeout(300)
    await pg.goto(U+'#home');await pg.wait_for_timeout(500)
    chk('renamed, moved up and removed',await pg.evaluate(favs)=='Score,Who can play,Fixtures,Compare players',await pg.evaluate(favs))
    # menu tabs: swap Media for Availability
    await pg.goto(U+'#favs');await pg.wait_for_timeout(400)
    await pg.select_option('[data-favtab="2"]','avail');await pg.wait_for_timeout(400)
    await pg.goto(U+'#avail');await pg.wait_for_timeout(400)
    chk('third tab is now the favourite, current on its page',await pg.evaluate(tabs)=='Home,Match centre,Analytics,Who can play*,Me',await pg.evaluate(tabs))
    await pg.screenshot(path='fav_tabs_phone.png')
    # desktop side menu lists favourites
    await pg.set_viewport_size({'width':1280,'height':800});await pg.goto(U+'#fixtures');await pg.wait_for_timeout(500)
    side=await pg.evaluate("[...document.querySelectorAll('.appnav .sidefav a')].map(a=>a.textContent).join(',')")
    chk('desktop side menu lists favourites',side.startswith('Score,Who can play,Fixtures,Compare players'),side)
    await pg.screenshot(path='fav_desktop.png')
    await pg.set_viewport_size({'width':400,'height':860})
    # follows you: a new phone (localStorage cleared apart from the database) loads them from the account
    db=await pg.evaluate("localStorage.getItem('mockdb')")
    await pg.evaluate("localStorage.clear();localStorage.setItem('mockdb',%s)"%json.dumps(db))
    await pg.goto(U+'#home');await pg.reload();await pg.wait_for_timeout(1000)
    chk('favourites come back from the account on another phone',await pg.evaluate(favs)=='Score,Who can play,Fixtures,Compare players',await pg.evaluate(favs))
    await pg.goto(U+'#favs');await pg.wait_for_timeout(400);await pg.click('[data-a=favtabreset]');await pg.wait_for_timeout(300)
    chk('tabs reset to Match centre, Analytics, Media',(await pg.evaluate(tabs)).startswith('Home,Match centre,Analytics,Media'))
    await pg.close()
    # a player: starting set, and admin pages they can't open are hidden even if saved
    d2=json.loads(json.dumps(DB));d2['prefs']={'u2':{'favs':json.dumps([{'h':'#users'},{'h':'#fixtures'}]),'tabs':json.dumps(['mc','users','media']),'at':1}}
    pg=await ctx.new_page();pg.on('pageerror',lambda e:errs.append(str(e)))
    await pg.goto(U+'#home');await pg.evaluate("localStorage.clear();sessionStorage.setItem('mockuid','u2');sessionStorage.setItem('mockemail','pl@test.com');localStorage.setItem('mockrole','player');localStorage.setItem('mockdb',%s)"%json.dumps(json.dumps(d2)))
    await pg.reload();await pg.wait_for_timeout(1000)
    chk('player: Users hidden from favourites',await pg.evaluate(favs)=='Fixtures',await pg.evaluate(favs))
    chk('player: a tab they cannot open falls back to Analytics',await pg.evaluate(tabs)=='Home*,Match centre,Analytics,Media,Me',await pg.evaluate(tabs))
    await pg.evaluate("localStorage.setItem('mockdb',JSON.stringify(Object.assign(JSON.parse(localStorage.getItem('mockdb')),{prefs:{}})));localStorage.removeItem('pcs_favs_u2')")
    await pg.reload();await pg.wait_for_timeout(1000)
    chk('player starts with Availability, Fixtures, My profile',await pg.evaluate(favs)=='Availability,Fixtures,My profile',await pg.evaluate(favs))
    print('FAILED:',', '.join(fails) or 'none')
    print('page errors',errs);await b.close()
asyncio.run(main())

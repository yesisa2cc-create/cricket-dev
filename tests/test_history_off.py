"""The club's Play-Cricket history is for Dev only (1.32.1-ah30). With it off, as on Live, even with history sitting in
the database and a squad member linked to it: no history pages, tiles, permission or Help, old links and saved favourites
go nowhere they shouldn't, and nothing is ever read from hist. Also checks that only config.js saying Dev switches it on."""
import asyncio,json,os,pathlib,re
from playwright.async_api import async_playwright
HERE=pathlib.Path(__file__).resolve().parent
U=(HERE/'_build'/'index.html').as_uri()
CHROME=os.environ.get('CHROME','/usr/bin/google-chrome')
os.chdir(HERE/'_build')
fails=[]
def chk(n,ok,extra=''):
  print(n,bool(ok),extra)
  if not ok:fails.append(n)
DB={'club':{'main':{'name':'Milton Keynes CC','short':'MKCC','teams':['1st XI'],'members':[{'id':'m1','name':'Alan Brook','team':'0','pc':'101'}]}},
 'users':{'u2':{'email':'a@test.com','r':'player','mid':'m1'}},
 'prefs':{'u1':{'favs':json.dumps([{'h':'#analytics'},{'h':'#pl-101'},{'h':'#fixtures'}]),'tabs':'["mc","analytics","media"]','htiles':'["glance:f","lead:h","career:h","form:h","miles:h","favs:f"]','at':1}},
 'hist':{'pub':{'meta':{'hash':'x','at':1,'tot':{'runs':987654,'wkts':4321},'n':{'all':654,'cur':102}},'d':{'players':'{"101":["Alan Brook","c",0,1]}'}}}}
SPY="""(()=>{let v;window.__reads=[];Object.defineProperty(window,'firebase',{configurable:true,get:()=>v,set(x){const D=x.database;
 x.database=()=>{const o=D();return{ref:p=>{window.__reads.push(p);return o.ref(p)}}};v=x}})})()"""
WORDS=re.compile(r'Club Analytics|Club History|Club Leaders|My Analytics|My Next Milestones|ex-player|\{\{|\}\}',re.I)
async def main():
  src=(HERE.parent/'index.html').read_text(encoding='utf-8')
  chk('only config.js saying Dev switches it on',"const HIST_ON=window.HIST_ON!==undefined?!!window.HIST_ON:window.APP_ENV==='dev';" in src and src.count('window.HIST_ON')==src.count("window.HIST_ON!==undefined?!!window.HIST_ON:window.APP_ENV==='dev'")*2+src.count('tests set window.HIST_ON'))
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=CHROME);errs=[]
    pg=await b.new_page(viewport={'width':1280,'height':900});pg.on('pageerror',lambda e:errs.append(str(e)))
    await pg.add_init_script(SPY);await pg.goto(U+'#help')
    await pg.evaluate("d=>{localStorage.clear();sessionStorage.clear();localStorage.setItem('mockdb',d);localStorage.setItem('mocknohist','1')}",json.dumps(DB))
    seen=[]
    async def page(h,ms=700):
      await pg.goto(U+h);await pg.reload();await pg.wait_for_timeout(ms);seen.extend(await pg.evaluate("window.__reads"));return await pg.inner_text('body')
    t=await page('#home',1200);g=await pg.inner_text('#dglance')
    chk('Home: no history tiles, At a Glance uses the app\'s own figures',not WORDS.search(t) and '987,654' not in t and 'in the squad' in g,WORDS.findall(t) or g.replace('\n',' '))
    chk('saved favourites for history pages are hidden',await pg.evaluate("[...document.querySelectorAll('#homefavs .fv:not(.add) span')].map(x=>x.textContent).join(',')")=='Fixtures')
    chk('no link to a history page anywhere on Home',await pg.evaluate("document.querySelectorAll('a[href=\"#analytics\"],a[href^=\"#pl-\"],a[href=\"#pl\"],a[href=\"#histimport\"]').length")==0)
    await pg.click('[data-a=hted]');await pg.wait_for_timeout(300);t=await pg.inner_text('#htedit')
    chk('the tile editor does not offer them',not re.search('Club Leaders|My Career|My Form|Milestones',t+await pg.evaluate("[...document.querySelectorAll('#htedit option')].map(o=>o.textContent).join()")))
    t=await page('#stats');chk('Analytics section still has the other pages','App Match Insights' in t and 'Compare Players' in t and not WORDS.search(t),WORDS.findall(t))
    for h in ['#analytics','#pl','#pl-101','#pl-101~102','#histimport']:
      t=await page(h);chk(h+' goes to the Analytics section',await pg.evaluate("location.hash")=='#stats' and not WORDS.search(t),await pg.evaluate("location.hash"))
    for h in ['#admin','#roles','#compare','#players','#player-m1','#profile','#profile-u2','#favs','#privacy','#account','#club']:
      t=await page(h);chk(h+' has nothing about the history',not WORDS.search(t) and "club's cricket history" not in t and await pg.evaluate("document.querySelectorAll('a[href^=\"#pl-\"]').length")==0,WORDS.findall(t))
    await page('#help')
    for tab in ['pl','ad']:
      await pg.click(f'[data-a=helptab][data-v={tab}]');await pg.wait_for_timeout(200);bad=[]
      for sec in await pg.evaluate("[...new Set([...document.querySelectorAll('[data-a=helpsec]')].map(x=>x.dataset.v))]"):
        await pg.click(f'[data-a=helpsec][data-v={sec}]');await pg.wait_for_timeout(200)
        bad+=WORDS.findall(await pg.evaluate("document.getElementById('app').textContent"))
      chk('Help ('+tab+') has nothing about the history',not bad,bad)
    chk('nothing is ever read from hist',not [r for r in seen if re.search(r'(^|/)hist(/|$)',r)],[r for r in seen if 'hist' in r])
    # and on again, as on Dev
    await pg.evaluate("localStorage.removeItem('mocknohist')");t=await page('#stats')
    chk('on Dev the pages are there','Club Analytics' in t)
    await page('#help');await pg.click('[data-a=helpsec][data-v=new]');t=await pg.inner_text('body');chk('on Dev Help covers it, with no markers left',"Club Analytics" in t and '{{' not in t)
    await b.close()
    print('FAILED:',fails or 'none');print(errs)
asyncio.run(main())

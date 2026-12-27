"""The club's Play-Cricket history is only on Ahsan's preview, for Masters (1.32.1-ah30, ah32). With it off, as on Live, the Dev site
and the other previews, and with it on for an admin (even one with a leftover history permission), a captain and a player: even with history sitting in the database and a squad member linked to it: no history pages, tiles, permission or Help, old links and saved favourites
go nowhere they shouldn't, and nothing is ever read from hist. Also checks that only Ahsan's preview switches it on."""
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
ALL={k:True for k in ['score','stream','squad','fixtures','media','settings','finesSee','finesEdit','availAll','users','clear','juniors','members','history']}  # history: left over from an older build
DB={'club':{'main':{'name':'Milton Keynes CC','short':'MKCC','teams':['1st XI'],'members':[{'id':'m1','name':'Alan Brook','team':'0','pc':'101'}]}},
 'roles':{'admin':{'name':'Admin','o':1,'p':ALL},'captain':{'name':'Captain','o':2,'p':dict(ALL,users=False,clear=False)},'player':{'name':'Player','o':3,'p':{'score':True,'stream':True,'finesSee':True,'history':True}}},
 'users':{'u2':{'email':'a@test.com','r':'player','mid':'m1'},'uA':{'email':'adm@test.com','r':'admin','mid':'m1'},'uC':{'email':'c@test.com','r':'captain','mid':'m1'}},
 'prefs':{u:{'favs':json.dumps([{'h':'#analytics'},{'h':'#pl-101'},{'h':'#fixtures'}]),'tabs':'["mc","analytics","media"]','htiles':'["glance:f","lead:h","career:h","form:h","miles:h","favs:f"]','at':1} for u in ['u1','u2','uA','uC']},
 'hist':{'pub':{'meta':{'hash':'x','at':1,'tot':{'runs':987654,'wkts':4321},'n':{'all':654,'cur':102}},'d':{'players':'{"101":["Alan Brook","c",0,1]}'}}}}
SPY="""(()=>{let v;window.__reads=[];Object.defineProperty(window,'firebase',{configurable:true,get:()=>v,set(x){const D=x.database;
 x.database=()=>{const o=D();return{ref:p=>{window.__reads.push(p);return o.ref(p)}}};v=x}})})()"""
WORDS=re.compile(r'Club History|Club Leaders|My Analytics|My Next Milestones|ex-player|\{\{|\}\}',re.I)
async def main():
  src=(HERE.parent/'index.html').read_text(encoding='utf-8')
  chk('one switch, set nowhere else',src.count('window.HIST_ON')==3 and len(re.findall(r'const HIST_ON=',src))==1)
  rule=re.search(r'const HIST_ON=(.*?);',src).group(1)
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=CHROME);errs=[]
    pg=await b.new_page(viewport={'width':1280,'height':900});pg.on('pageerror',lambda e:errs.append(str(e)))
    await pg.add_init_script(SPY);await pg.goto(U+'#help')
    for env,pv,want in [('dev','test-ah',True),('dev',None,False),('dev','test-ai',False),('dev','test-hk',False),(None,None,False),(None,'test-ah',False)]:
      got=await pg.evaluate("([r,e,p])=>new Function('window','return '+r)({APP_ENV:e||undefined,PREVIEW_CLUB:p||undefined})",[rule,env,pv]);chk(f'{env or "Live"}, {pv or "main site"}: old statistics '+('on' if want else 'off'),got==want)
    for who,uid,off in [('Dev site or Live, Master','',1),('Preview, admin','uA',0),('Preview, captain','uC',0),('Preview, player','u2',0)]:
      print('---',who);await pg.goto(U+'#help')
      await pg.evaluate("([d,u,o])=>{localStorage.clear();sessionStorage.clear();localStorage.setItem('mockdb',d);if(o)localStorage.setItem('mocknohist','1');if(u){localStorage.setItem('mockrole','x');sessionStorage.setItem('mockuid',u)}}",[json.dumps(DB),uid,off])
      seen=[]
      async def page(h,ms=700):
        await pg.goto(U+h);await pg.reload();await pg.wait_for_timeout(ms);seen.extend(await pg.evaluate("window.__reads"));return await pg.inner_text('body')
      t=await page('#home',1200);g=await pg.inner_text('#dglance')
      chk('Home: no history tiles, At a Glance uses the app\'s own figures',not WORDS.search(t) and '987,654' not in t and 'in the squad' in g,WORDS.findall(t) or g.replace('\n',' '))
      chk('saved favourites for history pages are hidden',await pg.evaluate("[...document.querySelectorAll('#homefavs .fv:not(.add) span')].map(x=>x.textContent).join(',')")=='Club Analytics,Fixtures',await pg.evaluate("[...document.querySelectorAll('#homefavs .fv:not(.add) span')].map(x=>x.textContent).join(',')"))
      chk('no link to a history page anywhere on Home',await pg.evaluate("document.querySelectorAll('a[href^=\"#pl-\"],a[href=\"#pl\"],a[href=\"#histimport\"]').length")==0)
      await pg.click('[data-a=hted]');await pg.wait_for_timeout(300);t=await pg.inner_text('#htedit')
      chk('the tile editor does not offer them',not re.search('Club Leaders|My Career|My Form|Milestones',t+await pg.evaluate("[...document.querySelectorAll('#htedit option')].map(o=>o.textContent).join()")))
      t=await page('#stats');chk('Analytics section still has the other pages','App Match Insights' in t and 'Compare Players' in t and not WORDS.search(t),WORDS.findall(t))
      t=await page('#analytics',1200);chk('Club Analytics opens on matches scored in the app',await pg.evaluate("location.hash")=='#analytics' and not WORDS.search(t) and 'Old statistics' not in t and '987,654' not in t and 'Loading' not in t,t[-500:])
      for h in ['#pl','#pl-101','#pl-101~102','#histimport']:
        t=await page(h);chk(h+' goes to the Analytics section',await pg.evaluate("location.hash")=='#stats' and not WORDS.search(t),await pg.evaluate("location.hash"))
      for h in ['#admin','#roles','#compare','#players','#player-m1','#profile','#profile-u2','#favs','#privacy','#account','#club']:
        t=await page(h);chk(h+' has nothing about the history',not WORDS.search(t) and "club's cricket history" not in t and await pg.evaluate("document.querySelectorAll('a[href^=\"#pl-\"]').length")==0,WORDS.findall(t))
      await page('#help')
      for tab in ['pl','ad']:
        if not await pg.query_selector(f'[data-a=helptab][data-v={tab}]'):
          if tab=='ad':continue
        else:await pg.click(f'[data-a=helptab][data-v={tab}]');await pg.wait_for_timeout(200)
        bad=[]
        for sec in await pg.evaluate("[...new Set([...document.querySelectorAll('[data-a=helpsec]')].map(x=>x.dataset.v))]"):
          await pg.click(f'[data-a=helpsec][data-v={sec}]');await pg.wait_for_timeout(200)
          bad+=WORDS.findall(await pg.evaluate("document.getElementById('app').textContent"))
        chk('Help ('+tab+') has nothing about the history',not bad,bad)
      chk('nothing is ever read from hist',not [r for r in seen if re.search(r'(^|/)hist(/|$)',r)],[r for r in seen if 'hist' in r])
    # and on again: a Master on Ahsan's preview
    await pg.evaluate("localStorage.removeItem('mocknohist');localStorage.removeItem('mockrole');sessionStorage.clear()");t=await page('#stats')
    chk('a Master on the preview has the pages','Club History' in await page('#admin'))
    await page('#help');await pg.click('[data-a=helpsec][data-v=new]');t=await pg.inner_text('body')
    await pg.click('[data-a=helpsec][data-v=faq]');f=await pg.evaluate("document.querySelector('#app').textContent");chk('and Help covers them, with no markers left',"Club Analytics" in f and '{{' not in t+f)
    await b.close()
    print('FAILED:',fails or 'none');print(errs)
asyncio.run(main())

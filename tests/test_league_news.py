"""League News on Home (1.32.1-ah39): headlines read from the league's front page through the relay, saved for the club, refreshed
after 6 hours, kept when the page can't be read, Cherwell League clubs only."""
import asyncio,json,os,pathlib,time,urllib.parse
from playwright.async_api import async_playwright
HERE=pathlib.Path(__file__).resolve().parent
U=(HERE/'_build'/'index.html').as_uri()
CHROME=os.environ.get('CHROME','/usr/bin/google-chrome')
PAGE=(HERE/'fixtures_lg'/'home.html').read_text()
os.chdir(HERE/'_build')
fails=[]
def chk(n,ok,extra=''):
  print(n,bool(ok),'' if ok else extra)
  if not ok:fails.append(n)
WANT=['2027 Divisions are now available','AGM Documents are in the new Resources section','Bucks Umpires Courses','Oxon based ECB Core Coach Courses','Umpire Development Course Tiddington March 2027']
B='https://www.cherwellcricketleague.com/'
LINKS=[B+'leaguetable.php?DivisionID=1',B+'resources.php','https://buckscricket.co.uk/pages/umpiring-courses',B+'downloads/Core_Coach_2027.pdf','https://docs.google.com/forms/d/e/x/viewform']
def db(news=None,**k):
  d={'club':{'main':{'name':'Milton Keynes CC','short':'MKCC','teams':['1st XI'],'members':[]}},'settings':{'pc':{'worker':'https://relay.test'}},'league':{'data':{'at':int(time.time()*1000),'divs':{},'teams':{}}}}
  if news:d['league']['news']=news
  d.update(k);return d
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=CHROME);errs=[];st={'html':PAGE,'code':200};calls=[]
    async def relay(route):
      u=urllib.parse.parse_qs(urllib.parse.urlparse(route.request.url).query).get('u',[''])[0]
      if not u.endswith('/index.php'):await route.fulfill(status=404,body='');return
      calls.append(u);await route.fulfill(status=st['code'],content_type='text/html',body=st['html'])
    async def pg(d,w=1024,h=768,mode='light',wait=4200,q=''):
      calls.clear();c=await b.new_context(viewport={'width':w,'height':h});g=await c.new_page();g.on('pageerror',lambda e:errs.append(str(e)))
      await c.route('https://relay.test/**',relay);await g.goto(U+q+'#home')
      await g.evaluate("([d,m])=>{localStorage.clear();sessionStorage.clear();localStorage.setItem('mockdb',d);localStorage.setItem('pcs_theme',JSON.stringify({mode:m}))}",[json.dumps(d),mode])
      await g.reload();await g.wait_for_timeout(wait);return g
    saved=lambda g:g.evaluate("(()=>{const d=JSON.parse(localStorage.getItem('mockdb')),r=(d.clubs&&d.clubs.mkcc&&d.clubs.mkcc.league)||d.league||{};return r.news||null})()")
    heads=lambda g:g.evaluate("[...document.querySelectorAll('#dnews .nw b')].map(x=>x.textContent)")
    g=await pg(db())
    chk('five headlines, cleaned up',await heads(g)==WANT,await heads(g))
    chk('they link to the right pages',await g.evaluate("[...document.querySelectorAll('#dnews .nw')].map(x=>x.href)")==LINKS)
    chk('and open in a new tab',await g.evaluate("[...document.querySelectorAll('#dnews a')].every(x=>x.target==='_blank'&&x.rel==='noopener')"))
    n=await saved(g)
    chk('saved for the club, no made-up dates',n and [x['t'] for x in n['items']]==WANT and all(x['d']==0 for x in n['items']),n)
    chk('the tile says no date','Added' not in await g.inner_text('#dnews'));chk('one read',len(calls)==1,calls);await g.context.close()
    now=int(time.time()*1000);items=[{'t':t,'u':u,'d':0} for t,u in zip(WANT,LINKS)]
    g=await pg(db({'at':now-3600000,'items':items}));chk('under 6 hours old: not read again',not calls and await heads(g)==WANT,calls);await g.context.close()
    g=await pg(db({'at':now-7*3600000,'items':items[1:]}));n=await saved(g)
    chk('over 6 hours old: read again; only the new headline is dated',len(calls)==1 and n['items'][0]['d']>=now-5000 and all(x['d']==0 for x in n['items'][1:]) and (await g.inner_text('#dnews')).count('Added')==1,n);await g.context.close()
    for nm,html,code in [('relay down','x',500),('News heading gone','<h4>Welcome</h4><a href="x.php">here</a>',200)]:
      st.update(html=html,code=code);g=await pg(db({'at':now-7*3600000,'items':items}));chk(nm+': last headlines stay',calls and await heads(g)==WANT and (await saved(g))['items']==items);await g.context.close()
      g=await pg(db());chk(nm+' and nothing saved: no empty tile',await g.evaluate("!document.querySelector('#dnews')&&!!document.querySelector('#dlive')"));await g.context.close()
    st.update(html=PAGE,code=200)
    P=lambda h:g.evaluate("h=>nwParse(h).map(x=>x.t)",h)
    g=await pg(db({'at':now,'items':[{'t':'<img src=x onerror=alert(1)>','u':'https://a.test/'},{'t':'bad','u':'javascript:alert(1)'}]}),wait=900)
    chk('text is escaped and unsafe links dropped',await g.evaluate("document.querySelectorAll('#dnews .nw').length===1&&!document.querySelector('#dnews img')"))
    for nm,h,w in [('one line broken by <br>','<h3>Latest News</h3>"One story" <a href="a">here</a><br>"Two story" Details <a href="b">here</a><h3>x</h3>',['One story','Two story']),
      ('a list of whole-headline links','<h2>News</h2><ul><li><a href="a">Rule book</a></li><li><a href="b">Final details</a></li></ul>',['Rule book','Final details']),
      ('table rows','<h4>News</h4><table><tr><td>Cup draw</td><td><a href="a">Click here</a></td></tr></table><h4>y</h4><a href="z">Other</a>',['Cup draw'])]:
      chk('reads '+nm,await P(h)==w,await P(h))
    await g.context.close()
    o=db({'at':now,'items':items})
    g=await pg({'clubs':{'oth':dict(o,club={'main':{'name':'Other CC','short':'OCC','teams':[],'members':[]}})},'clubIndex':{'oth':{'name':'Other CC','short':'OCC','status':'active','by':'u1'}},'settings':{'master':{'ok':1}}},q='?club=oth',wait=1500)
    chk('a club outside the Cherwell League: no tile',await g.evaluate("!nwOk()&&!!document.querySelector('#dlive')&&!document.querySelector('#dnews')"));await g.context.close()
    for w,h in [(360,740),(390,844),(768,1024),(1024,768),(1440,900)]:
      for mode in ['light','dark']:
        g=await pg(db({'at':now,'items':[dict(items[0],d=now)]+items[1:]}),w,h,mode,900)
        chk(f'{w} {mode}: fits',await g.evaluate("document.documentElement.scrollWidth<=innerWidth&&[...document.querySelectorAll('#dnews *')].every(e=>e.closest('svg')||!e.clientWidth||e.scrollWidth<=e.clientWidth+2||getComputedStyle(e).display==='inline')"))
        chk(f'{w} {mode}: big enough to tap',await g.evaluate("[...document.querySelectorAll('#dnews .nw')].every(e=>e.getBoundingClientRect().height>=44)"))
        await (await g.query_selector('#dnews')).screenshot(path=f'news_{w}_{mode}.png');await g.screenshot(path=f'news_home_{w}_{mode}.png',full_page=True);await g.context.close()
    print('FAILED:',', '.join(fails) or 'none');print('page errors',errs);await b.close()
asyncio.run(main())

"""Players available for the next fixture, on Home (1.32.1-ah38): counts Yes and Yes (H), goes up and down when you or anyone else
answers, leaves out people no longer in the squad and refused answers. The button is the size of the others on the tile and opens
Availability, with This Week on the right week. Each fixture under Coming Up has its own number."""
import asyncio,datetime,json,os,pathlib
from playwright.async_api import async_playwright
HERE=pathlib.Path(__file__).resolve().parent
U=(HERE/'_build'/'index.html').as_uri()
CHROME=os.environ.get('CHROME','/usr/bin/google-chrome')
os.chdir(HERE/'_build')
fails=[]
def chk(n,ok,extra=''):
  print(n,bool(ok),extra)
  if not ok:fails.append(n)
day=lambda n:(datetime.date.today()+datetime.timedelta(days=n)).isoformat()
A=lambda v:{'v':v,'at':1,'by':'x'}
def db(n=17):
  return {'club':{'main':{'name':'Milton Keynes CC','short':'MKCC','teams':['1st XI','2nd XI'],'members':[{'id':'m%d'%i,'name':'Player %s'%chr(64+i),'team':'0'} for i in range(1,14)]}},
   'roles':{'player':{'name':'Player','o':3,'p':{}}},'users':{'u1':{'email':'me@test.com','r':'player','mid':'m1'}},
   'fixtures':{'f1':{'date':day(n),'time':'13:00','team':'1st XI','venue':'Home','opp':'Bicester'},'f2':{'date':day(n+7),'time':'13:00','team':'1st XI','venue':'Away','opp':'Banbury'}},
   'avail':{'f1':{'m2':A('yes'),'m3':A('yesh'),'m4':A('no'),'m5':A('backup'),'gone':A('yes')},'f2':{'m6':A('yes')}}}
TXT="(document.querySelector('.davn')||{innerText:''}).innerText.replace(/\\s+/g,' ').trim()"
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=CHROME);errs=[]
    ctx=await b.new_context(viewport={'width':400,'height':860})
    pg=await ctx.new_page();pg.on('pageerror',lambda e:errs.append(str(e)))
    other=await ctx.new_page();await other.goto(U+'?watch=1')
    async def start(d,role='x'):
      await pg.goto(U+'#home')
      await pg.evaluate("([d,r])=>{localStorage.clear();sessionStorage.clear();localStorage.setItem('mockdb',d);localStorage.setItem('mockrole',r)}",[json.dumps(d),role])
      await pg.reload();await pg.wait_for_timeout(1000)
    async def someone(mid,v):   # another phone answers; this page only hears about it from the database
      await other.evaluate("([m,v])=>{const d=JSON.parse(localStorage.getItem('mockdb'));if(v)d.avail.f1[m]={v,at:2,by:'y'};else delete d.avail.f1[m];localStorage.setItem('mockdb',JSON.stringify(d))}",[mid,v]);await pg.wait_for_timeout(400)
    txt=lambda:pg.evaluate(TXT)
    async def mine(v):
      await pg.click('#dnext [data-a=dav][data-v=%s]'%v);await pg.wait_for_timeout(400);return await txt()
    await start(db())
    t=await txt();chk('a player sees Yes and Yes (H) counted, someone who left the squad is not',t=='2 players available',t)
    t=await mine('yes');chk('my Yes adds one',t.startswith('3 players available'),t)
    t=await mine('no');chk('changing to No takes it off',t=='2 players available',t)
    t=await mine('yesh');chk('Yes (H) counts',t.startswith('3 '),t)
    t=await mine('backup');chk('Back-up does not',t=='2 players available',t)
    await mine('yes');t=await mine('yes');chk('clearing my answer takes it off',t=='2 players available',t)
    await someone('m7','yes');t=await txt();chk('goes up by itself when someone else says Yes',t.startswith('3 '),t)
    await someone('m7','no');t=await txt();chk('goes down by itself when they change to No',t.startswith('2 '),t)
    await someone('m2',None);t=await txt();chk('one player: singular',t=='1 player available',t)
    await pg.evaluate("localStorage.setItem('mockdenywrite','avail/')");t=await mine('yes');chk('an answer the database refuses is not counted',t.startswith('1 player '),t)
    await pg.evaluate("localStorage.removeItem('mockdenywrite')")
    for n in (0,1,6,7,17,120):
      await start(db(n));await pg.click('.davn');await pg.wait_for_timeout(400)
      chk('fixture in %d days: the button opens Availability'%n,await pg.evaluate("location.hash")=='#avail' and 'My availability' in await pg.evaluate("document.querySelector('#app').innerText"))
      await pg.click('a[href="#availweek"]');await pg.wait_for_timeout(300)
      t=await pg.evaluate("document.querySelector('#app').innerText");chk('fixture in %d days: This Week is on its week'%n,'Bicester' in t and '2/11 available' in t and 'Player B' in t)
    d=db();d['prefs']={'u1':{'htiles':json.dumps(['who:h'])}};await start(d)
    t=await pg.evaluate("[...document.querySelectorAll('#dwho .hwho b')].map(x=>x.textContent).join()");chk("Who's Available tile shows the same figures",t=='1,1,1,1',t)
    await start(db());t=await pg.evaluate("[...document.querySelectorAll('#dsoon .davs')].map(x=>x.textContent).join()");chk('Coming Up: its own number',t=='1 available',t)
    d=db();d['avail']={};await start(d);t=await txt();chk('nobody has answered: 0',t=='0 players available',t)
    d=db();d['fixtures']={};await start(d);chk('no fixture: no count',not await txt())
    SZ="(()=>{const B=[...document.querySelectorAll('.dlive .dbtn>*')].map(e=>{const r=e.getBoundingClientRect();return {w:Math.round(r.width),h:Math.round(r.height),y:Math.round(r.top),me:e.classList.contains('davn'),cut:e.scrollWidth>e.clientWidth+1}});return {B,svg:!!document.querySelector('.davn svg'),side:document.documentElement.scrollWidth-innerWidth}})()"
    for who in ('x','master'):
      await start(db(),who)
      for w,h in [(320,640),(400,860),(820,1180),(1366,900)]:
        await pg.set_viewport_size({'width':w,'height':h});await pg.wait_for_timeout(300)
        r=await pg.evaluate(SZ);B=r['B'];me=[x for x in B if x['me']][0];n=(who,w)
        oth=[x for x in B if not x['me']]
        chk('%s %d px: same size as the other buttons, no arrow, nothing cut off'%n,oth and all(abs(x['w']-me['w'])<=1 and abs(x['h']-me['h'])<=1 for x in oth) and not any(x['cut'] for x in B) and not r['svg'] and r['side']<=0,r)
        rows=[sum(x['y']==y for x in B) for y in sorted({x['y'] for x in B})]
        chk('%s %d px: buttons in even rows'%n,len(set(rows))==1,rows)
        await pg.screenshot(path='availcount_%s_%d.png'%n)
    print('FAILED:',', '.join(fails) or 'none')
    print('page errors',errs)
    await b.close()
asyncio.run(main())

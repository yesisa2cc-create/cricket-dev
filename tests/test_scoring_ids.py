"""Match and scorer IDs on the Scorecard tab while scoring, up to date after a takeover (1.32.1-ah71)."""
import asyncio,functools,http.server,json,os,pathlib,threading
from playwright.async_api import async_playwright
HERE=pathlib.Path(__file__).resolve().parent;B=HERE/'_build'
CHROME=os.environ.get('CHROME','/usr/bin/google-chrome')
class H(http.server.SimpleHTTPRequestHandler):
  def log_message(self,*a):pass
srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(H,directory=str(B)));threading.Thread(target=srv.serve_forever,daemon=True).start()
U='http://127.0.0.1:%d/'%srv.server_port
mem=[{'id':'m%d'%i,'name':'Player%d Smith'%i,'role':'Batter','team':'0'} for i in range(12)]
XI=['Player%d Smith'%i for i in range(11)];OP=['Opp %d'%i for i in range(11)]
ball=lambda r,i:{'k':'ball','r':r,'t':1000+i}
M={'id':'mt1','title':'League game','created':1790000000000,'overs':20,'maxBo':4,'wdR':1,'nbR':1,'freeHit':True,'ball':'leather','toss':{'w':0,'el':'bat'},'batFirst':0,'ch':2,'by':'ali@x',
 'teams':[{'name':'MKCC 1st XI','short':'MKCC','col':'#0b4169','players':XI},{'name':'Chinnor 1','short':'CHI','col':'#a00','players':OP}],
 'ev':[{'k':'bat','s':'st','p':0},{'k':'bat','s':'ns','p':1},{'k':'bowl','p':3},ball(1,0),ball(4,1)]}
base={'scorers':{'mt1':{'pc-ann123':1790000000000}},'club':{'main':{'name':'Milton Keynes CC','short':'MKCC','teams':['1st XI','2nd XI'],'members':mem}},'matches':{'mt1':M},'live':{'ch2':{'matchId':'mt1','pcMode':'score'}},
 'fixtures':{'f1':{'date':'2099-05-01','time':'13:00','team':'1st XI','venue':'Home','opp':'Westcott'}},
 'users':{'uA':{'email':'ali@x','r':'player','mid':'m0'},'uB':{'email':'ben@x','r':'player','mid':'m1'}}}
FAIL=[]
def ok(n,c,x=''):
  print(('ok   ' if c else 'FAIL ')+n,x if not c else '')
  if not c:FAIL.append(n)
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=CHROME);errs=[]
    ctx=await b.new_context(viewport={'width':400,'height':860})   # one browser, so both pages share the made-up database
    async def device(dev,uid='uA',email='ali@x',first=False):
      """A page that sees its own device number in localStorage, as a second phone or iPad would. dev None = the browser's own."""
      pg=await ctx.new_page();pg.set_default_timeout(6000);pg.on('pageerror',lambda e:errs.append(str(e)))
      if dev:await pg.add_init_script("{const g=Storage.prototype.getItem;Storage.prototype.getItem=function(k){return k==='pcs_dev'?%s:g.call(this,k)}}"%json.dumps(dev))
      await pg.goto(U+'privacy-none');await pg.evaluate("([d,u,e])=>{if(d){localStorage.clear();localStorage.setItem('mockdb',d);localStorage.setItem('mockrole','x')}sessionStorage.setItem('mockuid',u);sessionStorage.setItem('mockemail',e)}",[json.dumps(base) if first else '',uid,email])
      await pg.goto(U+'#score');await pg.wait_for_timeout(900);return pg
    db=lambda pg,e:pg.evaluate("e=>{const d=JSON.parse(localStorage.getItem('mockdb'));return eval(e)}",e)
    txt=lambda pg:pg.evaluate("document.body.innerText")
    async def runs(pg,v):
      for _ in range(3):   # a new over asks for the bowler first
        if await pg.query_selector('.pad'):break
        await pg.evaluate("document.querySelector('[data-a=pick]').click()");await pg.wait_for_timeout(120)
      await pg.click(f'.pad [data-a=run][data-v="{v}"]')
    edit=lambda pg,js:pg.evaluate("js=>{const d=JSON.parse(localStorage.getItem('mockdb'));eval(js);localStorage.setItem('mockdb',JSON.stringify(d))}",js)
    pad=lambda pg:pg.evaluate("!!document.querySelector('.pad,[data-a=pick]')")
    btn=lambda pg:pg.evaluate("(document.querySelector('[data-a=othopen]')||{}).innerText||''")
    async def go(pg,h):await pg.evaluate("h=>{location.hash=h}",h);await pg.wait_for_timeout(700)
    ids=lambda pg:pg.evaluate("(document.getElementById('idmatch')||{}).innerText||''")
    prof=lambda i,u:"d.pids=Object.assign(d.pids||{},{'%s':{u:'%s',c:'mkcc'}});d.profiles=Object.assign(d.profiles||{},{'%s':{pid:'%s',first:'X',last:'Y',dob:'1990-01-01'}})"%(i,u,u,i)
    a=await device('phone-a',first=True);await edit(a,"delete d.locks;"+prof('pc-ali111','uA')+";"+prof('pc-ben222','uB'));await a.reload();await a.wait_for_timeout(1200)
    ok('no ID box under the scoring keys',await pad(a) and await ids(a)=='')
    await a.click('[data-a=sctab][data-v=card]');await a.wait_for_timeout(500);t=await ids(a)
    ok('the Scorecard tab shows the match ID and who scored it','ma-mt1' in t and 'pc-ann123' in t and 'pc-ali111' not in t,t)
    ok('it fits a phone',await a.evaluate("document.documentElement.scrollWidth<=innerWidth"))
    await a.evaluate("document.getElementById('idmatch').scrollIntoView({block:'end'})");await a.screenshot(path=str(B/'scoring_ids.png'))
    b2=await device('pc-b','uB','ben@x');await b2.wait_for_timeout(600);t=await ids(b2)
    ok('the person watching sees them too',await pg_take(b2) and 'ma-mt1' in t and 'pc-ann123' in t,t)
    await b2.click('[data-a=locktake]');await b2.wait_for_timeout(200)
    if await pg_take(b2):await b2.click('[data-a=locktake]')
    await b2.wait_for_timeout(600);await runs(b2,1);await b2.wait_for_timeout(1500)
    ok('taking over and scoring records the second scorer',await db(b2,"!!d.scorers.mt1['pc-ben222']"))
    t=await ids(a);ok('the first device lists them without a reload','pc-ann123' in t and 'pc-ben222' in t and 'Scorers' in t,t)
    await b2.click('[data-a=sctab][data-v=card]');await b2.wait_for_timeout(500);t=await ids(b2);ok('and so does the one now scoring','pc-ben222' in t,t)
    ok('no email shown','@' not in t)
    print('errors',errs);await b.close()
    assert not errs and not FAIL,FAIL
pg_take=lambda pg:pg.evaluate("!!document.querySelector('[data-a=locktake]')")
asyncio.run(main())

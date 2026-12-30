"""Fines buttons (1.32.1-ai8): once a match has a result, the scoring screen, the scorecard and the
past-match page offer 'Add fines' for that match; not on the supporters' page or for people without fines access."""
import asyncio,random,json,os,pathlib
from playwright.async_api import async_playwright
random.seed(7)
A=['Muhammad Ali','Aamir Iqbal','Waqar Ahmed','Dan Jones','Sam Patel','Imran Khan']
B=['James Carter','Oliver Smith','Harry Brown','Jack Wilson','Leo Taylor','Noah Davies']
HERE=pathlib.Path(__file__).resolve().parent
U=(HERE/'_build'/'index.html').as_uri()
CHROME=os.environ.get('CHROME','/usr/bin/google-chrome')
os.chdir(HERE/'_build')
import datetime
Y=(datetime.date.today()-datetime.timedelta(days=1)).isoformat()
mem=[{'id':'m%d'%i,'name':n,'role':'Batter','team':'0'} for i,n in enumerate(A)]
_unused={'asOf':Y,'m':'50','inn':'45','no':'5','r':'1200','b':'1000','hs':'98*','f50':'6','f100':'0','ov':'100.2','br':'600','bw':'40','best':'5/23'}
base={'club':{'main':{'name':'Milton Keynes CC','short':'MKCC','teams':['1st XI','2nd XI'],'members':mem}},
 'users':{'u1':{'email':'me@test.com','r':'admin','mid':'m0'}},
 'profiles':{'u1':{'first':'Muhammad','last':'Ali','prole':'ar','bat':'rhb','bowl':'ram','pid':'pc-muh123'}},'pids':{'pc-muh123':{'u':'u1','at':1}}}
async def play(pg,opp,first,overs):
    await pg.goto(U+'#new');await pg.wait_for_timeout(500)
    await pg.fill('#title','Friendly');await pg.fill('#overs',str(overs))
    a,b=(A,B) if first else (B,A)
    await pg.fill('#aname','Milton Keynes CC 1st XI' if first else opp);await pg.fill('#apl','\n'.join(a))
    await pg.fill('#bname',opp if first else 'Milton Keynes CC 1st XI');await pg.fill('#bpl','\n'.join(b))
    await pg.click('button[type=submit]');await pg.wait_for_timeout(600)
    for step in range(400):
      if await pg.query_selector('[data-a=nextinn]'):
        await pg.click('[data-a=nextinn]');await pg.wait_for_timeout(120);continue
      if await pg.query_selector('a[href="#report"]'):break
      if await pg.query_selector('[data-a=overok]'):await pg.click('[data-a=overok]');await pg.wait_for_timeout(30);continue
      picks=await pg.query_selector_all('[data-a=pick]:not([disabled])')
      if picks:
        c=random.choice(picks);sel='[data-a=pick][data-s="%s"][data-v="%s"]'%(await c.get_attribute('data-s'),await c.get_attribute('data-v'))
        await pg.click(sel);await pg.wait_for_timeout(30);continue
      r=random.random()
      if r<0.12:
        await pg.click('[data-a=wk]');await pg.wait_for_timeout(30)
        how=random.choice(['bowled','caught','lbw'])
        await pg.click(f'[data-a=wh][data-v="{how}"]')
        if how=='caught':
          fs=await pg.query_selector_all('[data-a=wf]')
          if fs: await fs[random.randrange(len(fs))].click()
        await pg.click('[data-a=wok]')
      else:
        v=random.choices(['0','1','2','4','6'],[30,32,12,14,6])[0]
        await pg.click(f'[data-a=run][data-v="{v}"] >> nth=0')
      await pg.wait_for_timeout(20)
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=CHROME)
    pg=await b.new_page(viewport={'width':400,'height':900});errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    await pg.goto(U+'#home');await pg.evaluate("localStorage.clear();sessionStorage.clear();localStorage.setItem('mockdb',%s)"%json.dumps(json.dumps(base)))
    await pg.reload();await pg.wait_for_timeout(800)
    await play(pg,'Chinnor CC',True,2)
    btn="(()=>{const a=[...document.querySelectorAll('a.btn')].find(x=>x.textContent.includes('Add fines')&&x.getAttribute('href').startsWith('#fines-'));return a?a.getAttribute('href')+' | '+a.textContent:null})()"
    mid=await pg.evaluate("(()=>{const d=JSON.parse(localStorage.getItem('mockdb'));return Object.keys(d.matches||{})[0]})()");print('match',mid)
    await pg.goto(U+'#score');await pg.wait_for_timeout(800)
    s1=await pg.evaluate(btn);print('scoring screen after the result:',s1)
    await pg.screenshot(path='fines_btn_score.png',full_page=True)
    await pg.goto(U+'#card');await pg.wait_for_timeout(600);s2=await pg.evaluate(btn);print('scorecard:',s2)
    await pg.evaluate("location.hash='#past-'+%s"%json.dumps(mid));await pg.wait_for_timeout(900);s3=await pg.evaluate(btn);print('past match:',s3)
    ok=all(x and x.startswith('#fines-'+mid) for x in [s1,s2,s3]);print('all three go to this match\'s fines',ok)
    await pg.evaluate("document.querySelector('a.btn[href^=\"#fines-\"]').click()");await pg.wait_for_timeout(900)
    t=await pg.evaluate("document.body.innerText");print('fines page opens with the XI','Add fines' in t and 'Muhammad Ali' in t,'| hash',await pg.evaluate("location.hash")=='#fines-'+mid)
    # add one fine, then the button shows the count
    d=await pg.evaluate("JSON.parse(localStorage.getItem('mockdb'))");d.setdefault('fines',{})['f1']={'mid':'m0','name':'Muhammad Ali','amt':2,'why':'Late','matchId':mid,'date':'2026-12-18','paid':False,'at':1,'by':'u'}
    await pg.evaluate("localStorage.setItem('mockdb',%s)"%json.dumps(json.dumps(d)));await pg.goto(U+'#card');await pg.reload();await pg.wait_for_timeout(1500)
    print('button shows the count',await pg.evaluate(btn))
    # supporters' page: no fines button
    await pg.goto(U.replace('index.html','index.html?watch=1')+'#home');await pg.wait_for_timeout(1500)
    print('supporters page has no fines button',not await pg.evaluate("[...document.querySelectorAll('a')].some(a=>(a.getAttribute('href')||'').startsWith('#fines-'))"))
    print('page errors',errs)
    await b.close()
asyncio.run(main())

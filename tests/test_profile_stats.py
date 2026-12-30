"""Profile stats (1.32.1-ah9): a linked player's profile shows their own figures from scored matches:
overview tiles, recent form, yearly overview, best against teams, statistics by format and a match list."""
import asyncio,random,json,os,pathlib
from playwright.async_api import async_playwright
random.seed(7)
A=['Muhammad Ali','Aamir Iqbal','Waqar Ahmed','Dan Jones','Sam Patel','Imran Khan']
B=['James Carter','Oliver Smith','Harry Brown','Jack Wilson','Leo Taylor','Noah Davies']
HERE=pathlib.Path(__file__).resolve().parent
U=(HERE/'_build'/'index.html').as_uri()
CHROME=os.environ.get('CHROME','/usr/bin/google-chrome')
os.chdir(HERE/'_build')
mem=[{'id':'m%d'%i,'name':n,'role':'Batter','team':'0'} for i,n in enumerate(A)]
base={'club':{'main':{'name':'Milton Keynes CC','short':'MKCC','teams':['1st XI','2nd XI'],'members':mem}},
 'users':{'u1':{'email':'me@test.com','r':'admin','mid':'m0'}},
 'profiles':{'u1':{'first':'Muhammad','last':'Ali','prole':'ar','bat':'rhb','bowl':'ram','pid':'pc-muh123'}},'pids':{'pc-muh123':{'u':'u1','at':1}},'clubIndex':{'mkcc':{'name':'Milton Keynes CC','short':'MKCC','status':'active','cid':'cl-mkc123','by':'u1'}}}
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
    await play(pg,'Chinnor CC',True,3);await play(pg,'Banbury CC',False,12)
    # reference figures from Player insights
    await pg.goto(U+'#player-m0');await pg.reload();await pg.wait_for_timeout(1500)
    await pg.goto(U+'#players');await pg.wait_for_timeout(800)
    ref=await pg.evaluate("(()=>{const r=[...document.querySelectorAll('table.lt tbody tr')].find(t=>t.innerText.includes('Muhammad Ali'));return r?[...r.cells].map(c=>c.innerText):null})()")
    print('insights row',ref)
    await pg.goto(U+'#profile');await pg.wait_for_timeout(800)
    tiles=await pg.evaluate("document.querySelector('.pft').closest('.card').innerText.replace(/\\n+/g,' ')")
    print('overview tiles',tiles[:200])
    print('tiles match insights (matches, runs, wickets)',ref and (' %s Runs'%ref[2]) in ' '+tiles and ('%s Wickets'%ref[6]) in tiles and tiles.count(' ')>0, '| matches line',('%s match'%ref[1]) in tiles)
    hero=await pg.inner_text('.pfh')
    print('card: club shown',('Milton Keynes CC' in hero),'| club ID hidden by default',('cl-mkc123' not in hero),'| chips',await pg.evaluate("[...document.querySelectorAll('.pfh .chip')].map(c=>c.innerText)"))
    print('card figures (matches, runs, wickets)',await pg.evaluate("[...document.querySelectorAll('.pfh .stats b')].map(b=>b.innerText)"),'| insights',ref and [ref[1],ref[2],ref[6]])
    await pg.click('.pfh [data-v=ed]');await pg.wait_for_timeout(200);print('club ID under Edit','cl-mkc123' in await pg.inner_text('.pfed'));await pg.click('[data-a=pftab][data-v=ov]');await pg.wait_for_timeout(200)
    await pg.locator('.pfh').screenshot(path='profile_card.png')
    t=await pg.evaluate("document.body.innerText")
    print('sections',[x for x in ['Recent Form','Career','By Year','Best Against'] if x.lower() in t.lower()])
    print('best against has both opponents',sum(x in t for x in ['Chinnor CC','Banbury CC']))
    await pg.click('[data-a=pfyr][data-v=bowl]');await pg.wait_for_timeout(200)
    print('yearly bowling headings',await pg.evaluate("[...document.querySelectorAll('.pfgr table')][0].tHead.innerText.replace(/\\s+/g,' ')"))
    await pg.screenshot(path='profile_overview.png',full_page=True)
    await pg.click('[data-a=pftab][data-v=st]');await pg.wait_for_timeout(300)
    print('stats columns',await pg.evaluate("document.querySelector('table.lt thead').innerText.replace(/\\s+/g,' ').trim()"))
    print('bat rows',await pg.evaluate("[...document.querySelectorAll('table.lt tbody tr')].map(r=>r.cells[0].innerText).join(',')"))
    for k in ['bowl','field']:
      await pg.click(f'[data-a=pfst][data-v={k}]');await pg.wait_for_timeout(200)
      print(k,'rows',await pg.evaluate("[...document.querySelectorAll('table.lt tbody tr')].map(r=>r.cells[0].innerText+'='+r.cells[1].innerText).join(', ')"))
    await pg.screenshot(path='profile_stats.png',full_page=True)
    await pg.click('[data-a=pftab][data-v=mt]');await pg.wait_for_timeout(300)
    print('match list',await pg.evaluate("[...document.querySelectorAll('.card.list .item')].length"),'| view links',await pg.evaluate("[...document.querySelectorAll('.card.list a[href^=\"#past-\"]')].length"))
    # unlinked login: no stats, clear message
    d=await pg.evaluate("JSON.parse(localStorage.getItem('mockdb'))");d['users']['u1'].pop('mid',None);await pg.evaluate("localStorage.setItem('mockdb',%s)"%json.dumps(json.dumps(d)))
    await pg.goto(U+'#profile');await pg.reload();await pg.wait_for_timeout(900)
    print('unlinked message',await pg.evaluate("document.body.innerText.includes(\"isn't linked to a squad name yet\")"))
    print('page errors',errs)
    await b.close()
asyncio.run(main())

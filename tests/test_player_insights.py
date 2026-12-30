import asyncio,random,json
from playwright.async_api import async_playwright
random.seed(4)
A=['Muhammad Ali','Aamir Iqbal','Waqar Ahmed','Wahab Oryakhel','Dan Jones','Sam Patel','Imran Khan','Raj Mehta','Tom Hill','Asad Shah','Bilal Noor']
B=['James Carter','Oliver Smith','Harry Brown','Jack Wilson','Leo Taylor','Noah Davies','Ethan Evans','Liam White','Mason Clark','Lucas Hall','Ryan King']
import os,pathlib
HERE=pathlib.Path(__file__).resolve().parent
U=(HERE/'_build'/'index.html').as_uri()
CHROME=os.environ.get('CHROME','/usr/bin/google-chrome')
os.chdir(HERE/'_build')
async def one(pg,opp,first):
    await pg.goto(U+'#new');await pg.wait_for_timeout(500)
    await pg.fill('#title','Cherwell 7C');await pg.fill('#overs','8')
    a,b=(A,B) if first else (B,A)
    await pg.fill('#aname','Milton Keynes CC 2nd XI' if first else opp);await pg.fill('#apl','\n'.join(a))
    await pg.fill('#bname',opp if first else 'Milton Keynes CC 2nd XI');await pg.fill('#bpl','\n'.join(b))
    await pg.click('button[type=submit]');await pg.wait_for_timeout(600)
    for step in range(700):
      if await pg.query_selector('[data-a=nextinn]'):
        await pg.click('[data-a=nextinn]');await pg.wait_for_timeout(120);continue
      if await pg.query_selector('a[href="#report"]'):break
      if await pg.query_selector('[data-a=overok]'):await pg.click('[data-a=overok]');await pg.wait_for_timeout(30);continue
      picks=await pg.query_selector_all('[data-a=pick]:not([disabled])')
      if picks:
        c=random.choice(picks);sel='[data-a=pick][data-s="%s"][data-v="%s"]'%(await c.get_attribute('data-s'),await c.get_attribute('data-v'))
        await pg.click(sel);await pg.wait_for_timeout(30);continue  # by selector: the score screen can re-render just after the picker opens
      r=random.random()
      if r<0.07:
        await pg.click('[data-a=wk]');await pg.wait_for_timeout(30)
        how=random.choice(['bowled','caught','lbw','caught','run out'])
        await pg.click(f'[data-a=wh][data-v="{how}"]')
        if how in('caught','run out'):
          fs=await pg.query_selector_all('[data-a=wf]')
          if fs: await pg.click('[data-a=wf][data-v="%d"]'%random.randrange(max(1,len(fs)-1)))  # by selector, for the same reason
        await pg.click('[data-a=wok]')
      elif r<0.10:
        await pg.click('[data-a=x][data-v=wd]');await pg.click('[data-a=xr][data-v="0"]')
      else:
        v=random.choices(['0','1','2','4','6'],[30,32,12,14,6])[0]
        await pg.click(f'[data-a=run][data-v="{v}"] >> nth=0')
      await pg.wait_for_timeout(20)
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=CHROME)
    pg=await b.new_page(viewport={'width':430,'height':900});errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    await pg.goto(U+'#home');await pg.evaluate("localStorage.clear()")
    mem=[{'id':'m%d'%i,'name':n,'role':'All-rounder','team':'both' if i<3 else '1'} for i,n in enumerate(A)]+[{'id':'x1','name':'Zed Newman','role':'Bowler','team':'0'},{'id':'x2','name':'Old Timer','role':'Batter','team':''}]
    await pg.evaluate("localStorage.setItem('mockdb',"+json.dumps(json.dumps({'club':{'main':{'name':'Milton Keynes CC','short':'MKCC','teams':['1st XI','2nd XI'],'members':mem}}}))+")")
    await pg.reload();await pg.wait_for_timeout(600)
    await one(pg,'Chinnor 2',True);await one(pg,'Westcott 1',False)
    await pg.goto(U+'#players');await pg.wait_for_timeout(2500)
    print(await pg.evaluate("document.querySelector('table.lt')?document.querySelector('table.lt').innerText.slice(0,400):document.body.innerText.slice(0,300)"))
    await pg.screenshot(path='ins_list.png',full_page=True)
    print('picker groups',await pg.evaluate("[...document.querySelectorAll('select[data-ins=go] optgroup')].map(g=>g.label+': '+g.children.length)"))
    print('new player flagged',await pg.evaluate("[...document.querySelectorAll('select[data-ins=go] option')].some(o=>o.textContent=='Zed Newman (no matches yet)')"))
    await pg.select_option('select[data-ins=go]','m4');await pg.wait_for_timeout(600)
    print('picker opens player',await pg.evaluate("location.hash"),await pg.evaluate("document.querySelector('h1').textContent"))
    await pg.select_option('select[data-ins=go]','x1');await pg.wait_for_timeout(600)
    print('no-match player page',await pg.evaluate("document.body.innerText.includes('No scored matches for this player')"))
    await pg.goto(U+'#players');await pg.wait_for_timeout(600)
    await pg.click('table.lt a >> nth=0');await pg.wait_for_timeout(800);await pg.screenshot(path='ins_player.png',full_page=True)
    print('h3',await pg.evaluate("[...document.querySelectorAll('h3')].map(h=>h.textContent)"))
    await pg.select_option('select[data-ins=lastN]','5');await pg.wait_for_timeout(300)
    await pg.goto(U+'#compare');await pg.wait_for_timeout(500)
    await pg.select_option('select[data-ins=a]','m0');await pg.wait_for_timeout(300);await pg.select_option('select[data-ins=b]','m1');await pg.wait_for_timeout(400)
    await pg.screenshot(path='ins_cmp.png',full_page=True)
    print('cmp rows',await pg.evaluate("document.querySelectorAll('.cmp-r').length"))
    await pg.select_option('select[data-ins=b]','x1');await pg.wait_for_timeout(300)
    print('cmp no-match msg',await pg.evaluate("document.body.innerText.includes('Zed Newman has no scored matches yet')"))
    d=await pg.evaluate("Object.values(JSON.parse(localStorage.getItem('mockdb')).matches).map(m=>m.teams.map(t=>(t.pids||[]).slice(0,3)))")
    print('pids',d);print(errs);await b.close()
asyncio.run(main())

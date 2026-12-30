"""Profile career totals (1.32.1-ai5): a player with imported Play-Cricket starting figures sees
career totals (starting figures + app matches after their date) on the profile, the same as the overlay career card."""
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
mem[0]['base']={'asOf':Y,'m':'50','inn':'45','no':'5','r':'1200','b':'1000','hs':'98*','f50':'6','f100':'0','ov':'100.2','br':'600','bw':'40','best':'5/23'}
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
    await play(pg,'Chinnor CC',True,3);await play(pg,'Banbury CC',False,4)
    await pg.goto(U+'#players');await pg.reload();await pg.wait_for_timeout(1500)
    ref=await pg.evaluate("(()=>{const r=[...document.querySelectorAll('table.lt tbody tr')].find(t=>t.innerText.includes('Muhammad Ali'));return r?[...r.cells].map(c=>c.innerText):null})()")
    print('insights row (app only)',ref)
    appR,appW=int(ref[2]),int(ref[6])
    await pg.goto(U+'#club');await pg.wait_for_timeout(800)
    await pg.click('[data-a=cardedit][data-v=m0]');await pg.wait_for_timeout(400)
    await pg.click('[data-a=cardprev][data-v=m0]');await pg.wait_for_timeout(1500)
    cp=await pg.evaluate("document.querySelector('#cardprevout').innerText")
    print('career card preview',cp[:160])
    import re
    card={'bat':{'r':int(re.search(r'(\d+) runs',cp).group(1))},'bowl':{'w':int(re.search(r'(\d+) wkts',cp).group(1))}}
    await pg.goto(U+'#profile');await pg.wait_for_timeout(1200)
    tiles=await pg.evaluate("document.querySelector('.pft').closest('.card').innerText.replace(/\\n+/g,' ')")
    print('overview',tiles[:260])
    ok=[('%d Runs'%(1200+appR)) in tiles,('%d Wickets'%(40+appW)) in tiles,'Career: Play-Cricket figures up to' in tiles,'+ 2 matches scored in the app since' in tiles]
    print('overview = starting figures + app',ok)
    print('profile matches career card',card['bat']['r']==1200+appR and card['bowl']['w']==40+appW)
    await pg.click('[data-a=pftab][data-v=st]');await pg.wait_for_timeout(300)
    hd=await pg.evaluate("document.querySelector('table.lt thead').innerText.replace(/\\s+/g,' ').trim()")
    rows=await pg.evaluate("Object.fromEntries([...document.querySelectorAll('table.lt tbody tr')].map(r=>[r.cells[0].innerText,[...r.cells].slice(1,3).map(c=>c.innerText)]))")
    print('stats columns',hd)
    print('career column',{k:rows[k] for k in ['Matches','Runs','Highest','Ducks'] if k in rows})
    print('career runs/matches right',rows['Runs'][0]==str(1200+appR) and rows['Runs'][1]==str(appR) and rows['Matches'][0]=='52','| not-imported rows show –',rows['Ducks'][0]=='–')
    await pg.screenshot(path='profile_career.png',full_page=True)
    await pg.click('[data-a=pfst][data-v=bowl]');await pg.wait_for_timeout(200)
    rows=await pg.evaluate("Object.fromEntries([...document.querySelectorAll('table.lt tbody tr')].map(r=>[r.cells[0].innerText,r.cells[1].innerText]))")
    print('bowling career',rows['Wickets'],rows['Best'],'| best kept 5/23 unless beaten',rows['Best'] in ('5/23',) or int(rows['Best'].split('/')[0])>5)
    await pg.click('[data-a=pfst][data-v=field]');await pg.wait_for_timeout(200)
    print('fielding has no Career column',not (await pg.evaluate("document.querySelector('table.lt thead').innerText")).count('Career'))
    # a player with no starting figures: app-only, as before
    d=await pg.evaluate("JSON.parse(localStorage.getItem('mockdb'))");d['club']['main']['members'][0].pop('base',None);await pg.evaluate("localStorage.setItem('mockdb',%s)"%json.dumps(json.dumps(d)))
    await pg.goto(U+'#profile');await pg.reload();await pg.wait_for_timeout(1500)
    t=await pg.evaluate("document.body.innerText")
    print('no starting figures: app only',('%d Runs'%appR) in t.replace('\\n',' ') or ('%d\nRuns'%appR) in t,'Career:' not in t)
    print('page errors',errs)
    await b.close()
asyncio.run(main())

"""Stumped uses the match wicketkeeper: auto-filled from the Playing XI WK,
can be changed, and a changed keeper is remembered for the rest of the innings."""
import asyncio,os,pathlib,json
from playwright.async_api import async_playwright
HERE=pathlib.Path(__file__).resolve().parent
U=(HERE/'_build'/'index.html').as_uri()
CHROME=os.environ.get('CHROME','/usr/bin/google-chrome')
os.chdir(HERE/'_build')
A=['Muhammad Ali','Aamir Iqbal','Waqar Ahmed','Wahab Oryakhel','Dan Jones','Sam Patel','Imran Khan','Raj Mehta','Tom Hill','Asad Shah','Bilal Noor']
B=['James Carter','Oliver Smith','Harry Brown','Jack Wilson','Leo Taylor','Noah Davies','Ethan Evans','Liam White','Mason Clark','Lucas Hall','Ryan King']
async def picks(pg):
    while True:
        if await pg.query_selector('[data-a=overok]'):await pg.click('[data-a=overok]');await pg.wait_for_timeout(30);continue
        ps=await pg.query_selector_all('[data-a=pick]:not([disabled])')
        if not ps:return
        await ps[0].click();await pg.wait_for_timeout(60)
async def stumped(pg):
    await picks(pg);await pg.click('[data-a=wk]');await pg.wait_for_timeout(60)
    await pg.click('[data-a=wh][data-v="stumped"]');await pg.wait_for_timeout(60)
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=CHROME)
    pg=await b.new_page(viewport={'width':420,'height':900});errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    await pg.goto(U+'#home');await pg.evaluate("localStorage.clear()")
    # The fielding side (B) is the club XI; Jack Wilson is ticked WK in the Playing XI picker
    mem=[{'id':'m%d'%i,'name':n,'role':'All-rounder','team':'both'} for i,n in enumerate(B)]
    await pg.evaluate("localStorage.setItem('mockdb',"+json.dumps(json.dumps({'club':{'main':{'name':'Milton Keynes CC','short':'MKCC','teams':['1st XI','2nd XI'],'members':mem}}}))+")")
    await pg.reload();await pg.wait_for_timeout(600)
    await pg.goto(U+'#new');await pg.wait_for_timeout(500)
    await pg.fill('#title','Stumping test');await pg.fill('#overs','8')
    await pg.fill('#aname','Chinnor');await pg.fill('#apl','\n'.join(A))
    await pg.select_option('#bsaved','club:1st XI');await pg.wait_for_timeout(300)
    for i in range(11): await pg.click(f'[data-a=xiadd][data-k=b][data-v=m{i}]');await pg.wait_for_timeout(30)
    await pg.click('[data-a=xiwk][data-k=b][data-v=m3]');await pg.wait_for_timeout(100)
    await pg.screenshot(path='stumped_xi.png',full_page=True)
    await pg.click('button[type=submit]');await pg.wait_for_timeout(600)
    await picks(pg)
    dis=lambda: pg.evaluate("(()=>{const M=JSON.parse(localStorage.getItem('mockdb')).matches;const m=Object.values(M)[0];return Object.values(m.ev||{}).filter(e=>e&&e.w).map(e=>e.w.how+' by '+(e.w.f>=0?m.teams[1].players[e.w.f]:e.w.f))})()")
    # 1. Keeper filled in, no picker
    await stumped(pg)
    print('keeper shown, no picker',await pg.evaluate("!!document.querySelector('[data-a=wfchg]')&&!document.querySelector('[data-a=wf]')&&document.querySelector('.sheet').innerText.includes('Jack Wilson')"))
    await pg.screenshot(path='stumped_keeper.png')
    await pg.click('[data-a=wok]');await pg.wait_for_timeout(200)
    print('1st dismissal',(await dis())[-1])
    # 2. Change keeper mid-innings
    await stumped(pg);await pg.click('[data-a=wfchg]');await pg.wait_for_timeout(60)
    print('Change opens picker, keeper ticked',await pg.evaluate("document.querySelector('[data-a=wf][data-v=\"3\"]').classList.contains('on')"))
    await pg.click('[data-a=wf][data-v="5"]');await pg.click('[data-a=wok]');await pg.wait_for_timeout(200)
    print('2nd dismissal',(await dis())[-1])
    # 3. New keeper remembered
    await stumped(pg)
    print('new keeper remembered',await pg.evaluate("document.querySelector('.sheet').innerText.includes('Noah Davies')&&!!document.querySelector('[data-a=wfchg]')"))
    # 4. Switching to Caught does not keep the keeper as catcher
    await pg.click('[data-a=wh][data-v="caught"]');await pg.wait_for_timeout(60)
    print('caught: picker, nobody ticked',await pg.evaluate("!!document.querySelector('[data-a=wf]')&&!document.querySelector('[data-a=wf].on')"))
    await pg.click('[data-a=wh][data-v="stumped"]');await pg.click('[data-a=wok]');await pg.wait_for_timeout(200)
    print('3rd dismissal',(await dis())[-1])
    # 5. Fielding side with no WK and no stumping yet: picker as before
    await picks(pg);await pg.click('[data-a=end]');await pg.wait_for_timeout(60);await pg.click('[data-a=endok]');await pg.wait_for_timeout(300)
    nx=await pg.query_selector('[data-a=nextinn]')
    if nx: await nx.click();await pg.wait_for_timeout(300)
    await stumped(pg)
    print('no WK set: picker shown',await pg.evaluate("!!document.querySelector('[data-a=wf]')&&!document.querySelector('[data-a=wfchg]')"))
    await pg.click('[data-a=wok]');await pg.wait_for_timeout(200)
    print('Confirm without a keeper is refused',len(await dis())==3)
    print(errs);await b.close()
asyncio.run(main())

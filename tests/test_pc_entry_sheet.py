"""Play-Cricket entry sheet (1.32.1-ai20): the scorecard set out in Play-Cricket's result-entry order:
How out / Fielder / Bowler split out, did-not-bat listed, extras by type, bowling figures, and Copy as text."""
import asyncio,os,pathlib,json
from playwright.async_api import async_playwright
HERE=pathlib.Path(__file__).resolve().parent
U=(HERE/'_build'/'index.html').as_uri()
CHROME=os.environ.get('CHROME','/usr/bin/google-chrome')
os.chdir(HERE/'_build')
A=['Muhammad Ali','Aamir Iqbal','Waqar Ahmed','Wahab Oryakhel','Dan Jones','Sam Patel','Imran Khan','Raj Mehta','Tom Hill','Asad Shah','Bilal Noor']
B=['James Carter','Oliver Smith','Harry Brown','Jack Wilson','Leo Taylor','Noah Davies','Ethan Evans','Liam White','Mason Clark','Lucas Hall','Ryan King']
fails=[]
def chk(n,ok):
  print(n,bool(ok))
  if not ok:fails.append(n)
async def picks(pg):
    while True:
        if await pg.query_selector('[data-a=overok]'):await pg.click('[data-a=overok]');await pg.wait_for_timeout(30);continue
        ps=await pg.query_selector_all('[data-a=pick]:not([disabled])')
        if not ps:return
        await ps[0].click();await pg.wait_for_timeout(60)
async def run(pg,v):
    await picks(pg);await pg.click('[data-a=run][data-v="%s"]'%v);await pg.wait_for_timeout(80)
async def wicket(pg,how,f=None):
    await picks(pg);await pg.click('[data-a=wk]');await pg.wait_for_timeout(60)
    await pg.click('[data-a=wh][data-v="%s"]'%how);await pg.wait_for_timeout(60)
    if f is not None: await pg.click('[data-a=wf][data-v="%s"]'%f);await pg.wait_for_timeout(60)
    await pg.click('[data-a=wok]');await pg.wait_for_timeout(150)
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=CHROME)
    ctx=await b.new_context(viewport={'width':420,'height':900},permissions=['clipboard-read','clipboard-write'])
    pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    await pg.goto(U+'#home');await pg.evaluate("localStorage.clear()")
    await pg.evaluate("localStorage.setItem('mockdb',"+json.dumps(json.dumps({'club':{'main':{'name':'Milton Keynes CC','short':'MKCC','teams':['1st XI'],'members':[]}}}))+")")
    await pg.reload();await pg.wait_for_timeout(600)
    await pg.goto(U+'#new');await pg.wait_for_timeout(500)
    await pg.fill('#title','PC sheet test');await pg.fill('#overs','2')
    await pg.fill('#aname','Chinnor');await pg.fill('#apl','\n'.join(A))
    await pg.fill('#bname','MKCC');await pg.fill('#bpl','\n'.join(B))
    await pg.click('button[type=submit]');await pg.wait_for_timeout(600)
    await run(pg,4);await run(pg,1);await wicket(pg,'bowled');await run(pg,6);await run(pg,0)
    await wicket(pg,'caught',4);await run(pg,2)
    await pg.goto(U+'#card');await pg.wait_for_timeout(500)
    chk('button on the scorecard',await pg.evaluate("!!document.querySelector('[data-a=pcview][data-v=\"1\"]')"))
    await pg.click('[data-a=pcview][data-v="1"]');await pg.wait_for_timeout(300)
    rows=await pg.evaluate("[...document.querySelector('table.pcs').querySelectorAll('tbody tr')].map(r=>[...r.cells].map(c=>c.innerText.trim()))")
    for r in rows[:5]:print(r)
    chk('bowled: no fielder, bowler named',rows[1][2]=='Bowled' and rows[1][3]=='' and rows[1][4]=='James Carter' and rows[0][5]=='7')
    chk('caught: fielder and bowler in their own columns',any(r[2]=='Caught' and r[3]=='Leo Taylor' and r[4] for r in rows))
    chk('not out batter',any(r[2]=='Not out' for r in rows))
    chk('all 11 listed, rest did not bat',len(rows)==11 and sum(r[2]=='Did not bat' for r in rows)==7)
    t=await pg.evaluate("document.querySelector('#app').innerText")
    chk('extras by type and total line','Byes 0' in t and 'Leg byes 0' in t and 'Total 13' in t and 'Wickets 2' in t)
    bw=await pg.evaluate("[...document.querySelectorAll('table.pcs')[1].querySelectorAll('tbody tr')].map(r=>[...r.cells].map(c=>c.innerText.trim()))")
    print('bowling',bw)
    chk('bowling figures',len(bw)>=1 and bw[0][3]!='' )
    await pg.screenshot(path='pc_sheet.png',full_page=True)
    await pg.click('[data-a=pccopy]');await pg.wait_for_timeout(300)
    txt=await pg.evaluate("navigator.clipboard.readText()")
    print(txt[:400])
    chk('copied text','INNINGS 1' in txt and 'Bowled' in txt and 'did not bat' in txt and 'Extras: b 0' in txt)
    await pg.click('[data-a=pcview][data-v="0"]');await pg.wait_for_timeout(300)
    chk('back to the normal scorecard',await pg.evaluate("!document.querySelector('table.pcs')&&!!document.querySelector('[data-a=pcview][data-v=\"1\"]')"))
    print('FAILED:',', '.join(fails) or 'none')
    print('page errors',errs);await b.close()
asyncio.run(main())

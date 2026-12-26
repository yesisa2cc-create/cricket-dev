import asyncio,json
from playwright.async_api import async_playwright
import os,pathlib
HERE=pathlib.Path(__file__).resolve().parent
U=(HERE/'_build'/'index.html').as_uri()
CHROME=os.environ.get('CHROME','/usr/bin/google-chrome')
os.chdir(HERE/'_build')
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=CHROME)
    ctx=await b.new_context(viewport={'width':420,'height':900},accept_downloads=True);pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    await pg.goto(U+'#home');await pg.evaluate("localStorage.clear()")
    db={"club":{"main":{"name":"Milton Keynes CC","short":"MKCC","teams":["1st XI","2nd XI","Outlaws"],"members":[{"id":"a","name":"Keep One","role":"Batter","team":"0"},{"id":"b","name":"Keep Two","role":"Bowler","team":"both"},{"id":"c","name":"Outlaw Guy","role":"Batter","team":"2"}]}},
        "teams":{"t1":{"name":"MKCC 2nd XI","players":["x"]},"t2":{"name":"X11 1ST X1","players":["y"]},"t3":{"name":"Westcott 1","players":["z"]}},
        "matches":{"m1":{"id":"m1","created":1,"teams":[{"name":"A","players":["a"]},{"name":"B","players":["b"]}]},"m2":{"id":"m2","created":2,"teams":[{"name":"A","players":["a"]},{"name":"B","players":["b"]}]}},
        "nets":{"n1":{"id":"n1"}},"logos":{"westcott":{"img":"x"}},"cards":{"a":{"photo":"p"}},"live":{"current":{"matchId":"m2","theme":{"top":"#111111","bg":"#ffffff"}}}}
    await pg.evaluate(f"localStorage.setItem('mockdb',{json.dumps(json.dumps(db))})");await pg.reload();await pg.wait_for_timeout(800)
    print('dev banner',await pg.evaluate("document.body.innerText.includes('DEV – test environment')"),await pg.title())
    await pg.goto(U+'#users');await pg.wait_for_timeout(400);await pg.click('text=Clear Test Data…');await pg.wait_for_timeout(800)
    t=await pg.evaluate("document.body.innerText");print([l for l in t.split('\n') if 'removed' in l.lower() or 'match' in l.lower() or 'squad' in l.lower() or 'member' in l.lower()][:8])
    await pg.screenshot(path='clr.png',full_page=True)
    await pg.click('[data-a=clrgo]');await pg.wait_for_timeout(300);print('no confirm ->',await pg.evaluate("JSON.parse(localStorage.getItem('mockdb')).matches?'kept':'gone'"))
    await pg.fill('#clr_ok','CLEAR')
    async with pg.expect_download() as dl: await pg.click('[data-a=clrgo]')
    d=await dl.value;print('backup file',d.suggested_filename);await pg.wait_for_timeout(800)
    x=await pg.evaluate("JSON.parse(localStorage.getItem('mockdb'))")
    print('matches',x.get('matches'),'nets',x.get('nets'),'teams',list((x.get('teams') or {}).keys()),'members',[m['name'] for m in x['club']['main']['members']],'logos kept','westcott' in x.get('logos',{}),'cards kept','a' in x.get('cards',{}),'live',x.get('live'))
    print(await pg.evaluate("document.body.innerText.split('Done')[1].slice(0,140)"))
    print(errs);await b.close()
asyncio.run(main())

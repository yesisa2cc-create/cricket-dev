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
    # emails in public records (1.32.1-ah50, ah52): Master only, every club, each email becomes that person's ID or goes, and nothing else changes
    M=lambda i,**k:dict({"id":i,"created":1,"title":"T","teams":[{"name":"A","players":["a"]},{"name":"B","players":["b"]}],"ev":[{"k":"ball","r":4}]},**k)
    db2={"clubIndex":{"mkcc":{"name":"MKCC","status":"active","by":"u0"},"btcc":{"name":"BT","status":"suspended","by":"u1","email":"b@x.org"},"test-ah":{"name":"Test","status":"active","test":True}},
         "matches":{"old":M("old",by="z@x.org")},
         "clubs":{"mkcc":{"club":db["club"],"users":{"u0":{"email":"a@x.org","name":"Ann","r":"admin"}},"profiles":{"u0":{"first":"Ann","pid":"pc-ann123"}},"tournaments":{"t1":{"name":"Cup","by":"a@x.org","adj":{"q":{"pts":1,"by":"z@x.org"}},"admins":{"u5":{"name":"b@x.org","at":1},"u6":{"name":"Six","at":1}}},"t2":{"name":"Bowl","by":"pc-ann123"}},"matches":{"m1":M("m1",by="a@x.org"),"m2":M("m2"),"m3":M("m3",by="")}},"btcc":{"matches":{"b1":M("b1",by="b@x.org")}},"test-ah":{"matches":{"t1":M("t1",by="a@x.org")}}}}
    async def setdb():await pg.evaluate(f"localStorage.clear();localStorage.setItem('mockclubs','1');localStorage.setItem('mockdb',{json.dumps(json.dumps(db2))})")
    get=lambda:pg.evaluate("JSON.parse(localStorage.getItem('mockdb'))")
    await setdb();await pg.goto(U+'#home');await pg.reload();await pg.wait_for_timeout(600);await pg.goto(U+'#cleardata');await pg.wait_for_selector('[data-a=selook]')
    before=await get();await pg.click('[data-a=selook]');await pg.wait_for_selector('[data-a=seclear]')
    t=await pg.inner_text('#app');assert '4 matches, 1 club and 1 tournament' in t and '3 of the emails belong' in t,t[-600:];assert (await get())['matches']==before['matches'],'looking changes nothing'
    await pg.screenshot(path='scorer_emails.png',full_page=True)
    await pg.click('[data-a=seclear]');await pg.wait_for_timeout(700);t=await pg.inner_text('#app');assert 'No emails left on 4 matches, 1 club and 1 tournament' in t,t[-600:]
    after=await get()
    for m in before['matches'].values():m.pop('by',None)
    want={}
    for cid,c in before['clubs'].items():
      for i,m in c['matches'].items():
        if m.get('by') and m.pop('by')=='a@x.org':want.setdefault(cid,{})[i]=['pc-ann123']
    assert want and {c:{i:list(x) for i,x in v['scorers'].items()} for c,v in after['clubs'].items() if v.get('scorers')}==want,'the scorer is listed by ID beside the match'
    before['clubIndex']['btcc'].pop('email');T=before['clubs']['mkcc']['tournaments']['t1'];T['by']='pc-ann123';T['adj']['q']['by']='';T['admins']['u5']['name']='Co-admin'
    drop=lambda d:json.loads(json.dumps(d),object_hook=lambda o:{k:v for k,v in o.items() if v is not None})
    assert drop(after['clubIndex'])==before['clubIndex'] and drop(after['clubs']['mkcc']['tournaments'])==before['clubs']['mkcc']['tournaments'] and drop(after['matches'])==before['matches'] and all(drop(after['clubs'][c]['matches'])==before['clubs'][c]['matches'] for c in before['clubs']),'only the emails change'
    await pg.click('[data-a=selook]');await pg.wait_for_timeout(500);assert 'No emails left' in await pg.inner_text('#app')
    await setdb();await pg.evaluate("localStorage.setItem('mockrole','scorer')");await pg.goto(U+'#home');await pg.reload();await pg.wait_for_timeout(500);await pg.goto(U+'#cleardata');await pg.wait_for_timeout(600)
    assert not await pg.query_selector('[data-a=selook]'),'only the Master sees it'
    print('emails in public records: found, replaced with IDs in every club, nothing else changed, Master only')
    print(errs);await b.close()
asyncio.run(main())

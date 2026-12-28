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
    ctx=await b.new_context(viewport={'width':420,'height':900});pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)));pg.on('console',lambda m:print('CONSOLE',m.text) if 'DBG' in m.text else None)
    await pg.goto(U+'#home');await pg.wait_for_timeout(600)
    print('footer',await pg.evaluate("[...document.querySelectorAll('p')].map(x=>x.innerText).find(t=>t.includes('Version'))"))
    # a new phone starts on Channel 2 (1.32.1-ai11)
    await pg.goto(U+'#new');await pg.wait_for_timeout(400)
    print('new phone defaults to Channel 2',await pg.evaluate("(document.querySelector('#lch option:checked')||{}).value")=='2')
    # the rest of this test picks Channel 1 first, then Channel 2
    await pg.evaluate("localStorage.setItem('pcs_ch','1')");await pg.reload();await pg.wait_for_timeout(600)
    # channel 1 match
    await pg.goto(U+'#new');await pg.wait_for_timeout(400)
    print('ch select',await pg.evaluate("[...document.querySelectorAll('#lch option')].map(o=>o.textContent+(o.selected?'*':''))"))
    await pg.fill('#aname','MKCC 1st XI');await pg.fill('#apl','A1\nA2\nA3');await pg.fill('#bname','Opp One');await pg.fill('#bpl','B1\nB2\nB3')
    await pg.click('button[type=submit]');await pg.wait_for_timeout(700)
    db=lambda: pg.evaluate("JSON.parse(localStorage.getItem('mockdb'))")
    d=await db();m1=d['live']['current']['matchId'];print('ch1 live',m1,'ch2' in d['live'])
    # channel 2 match
    await pg.goto(U+'#new');await pg.wait_for_timeout(400)
    await pg.fill('#aname','MKCC 2nd XI');await pg.fill('#apl','C1\nC2\nC3');await pg.fill('#bname','Opp Two');await pg.fill('#bpl','D1\nD2\nD3')
    await pg.select_option('#lch','2');await pg.wait_for_timeout(300);print('val before submit',await pg.input_value('#lch'),await pg.input_value('#aname'));await pg.click('button[type=submit]');await pg.wait_for_timeout(1500)
    print('url',pg.url,await pg.evaluate("document.body.innerText.slice(0,300)"))
    d=await db();print('DBG',{k:v.get('ch') for k,v in d.get('matches',{}).items()},list(d['live'].keys()),await pg.evaluate("localStorage.getItem('pcs_ch')"));m2=d['live']['ch2']['matchId'];print('ch2 live',m2,'ch1 unchanged',d['live']['current']['matchId']==m1,'hash',pg.url.split('#')[-1])
    print('device ch',await pg.evaluate("localStorage.getItem('pcs_ch')"),'match ch',d['matches'][m2].get('ch'),'by',d['matches'][m2].get('by'))
    print('sm bar',await pg.evaluate("document.body.innerText.includes('SCORING MODE · CH 2')"))
    # overlays
    o1=await ctx.new_page();await o1.goto(U+'?ov=1#overlay');o2=await ctx.new_page();await o2.goto(U+'?ov=1&ch=2#overlay');await o1.wait_for_timeout(1500)
    t1=await o1.evaluate("document.body.innerText");t2=await o2.evaluate("document.body.innerText")
    print('ov1 shows Opp One',('OPP ONE' in t1.upper()),'not Opp Two',('OPP TWO' not in t1.upper()))
    print('ov2 shows Opp Two',('OPP TWO' in t2.upper()),'not Opp One',('OPP ONE' not in t2.upper()))
    # stream page
    await pg.goto(U+'#stream');await pg.wait_for_timeout(500)
    l1=await pg.input_value('#st_link');l2=await pg.input_value('#st_link2');print('link1 has ch',('ch=' in l1),'link2 ch2',('ch=2' in l2))
    await pg.click('[data-a=chswitch]');await pg.wait_for_timeout(1200);print('after switch device ch',await pg.evaluate("localStorage.getItem('pcs_ch')"))
    # users page (master in mock)
    await pg.goto(U+'#users');await pg.wait_for_timeout(500);print('users page',await pg.evaluate("document.querySelector('h1').innerText"))
    # pending role
    # someone who asked to join MKCC (since 1.32.1-ah28 a login with no club record goes back to choosing a club)
    await pg.evaluate("localStorage.setItem('mockrole','pending');(()=>{const d=JSON.parse(localStorage.getItem('mockdb'));d.members=Object.assign(d.members||{},{u1:{c:'mkcc'}});d.users=Object.assign(d.users||{},{u1:{email:'me@test.com',req:true,at:1,want:'player'}});localStorage.setItem('mockdb',JSON.stringify(d))})()");await pg.goto(U+'#home');await pg.reload();await pg.wait_for_timeout(800)
    print('pending screen',await pg.evaluate("document.body.innerText.includes('Waiting for approval')"),'req written',json.dumps((await db()).get('users',{}).get('u1')))
    # approve as master -> scorer
    await pg.evaluate("localStorage.setItem('mockrole','master')");await pg.reload();await pg.wait_for_timeout(700);await pg.goto(U+'#users');await pg.wait_for_timeout(500)
    await pg.screenshot(path='users.png',full_page=True)
    await pg.select_option('[data-uappr]','captain');await pg.click('[data-a=userappr]');await pg.wait_for_timeout(300);print('approved',(await db())['users']['u1'].get('r'))
    await pg.evaluate("localStorage.setItem('mockrole','x')");await pg.goto(U+'#home');await pg.reload();await pg.wait_for_timeout(800)
    print('scorer footer',await pg.evaluate("[...document.querySelectorAll('p')].map(x=>x.innerText).find(t=>t.includes('Version'))"))
    await pg.goto(U+'#sponsors');await pg.wait_for_timeout(400);print('captain sponsors allowed',not await pg.evaluate("document.body.innerText.includes('only')"))
    await pg.goto(U+'#fixtures');await pg.wait_for_timeout(400);print('captain fixtures ok',not await pg.evaluate("document.body.innerText.includes('admins only')"))
    await pg.evaluate("localStorage.removeItem('mockrole')")
    print(errs);await b.close()
asyncio.run(main())

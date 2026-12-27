"""Me menu: from the sliding menu on every screen (1.32.1-ah55), and from the bottom bar on a phone; its links
(My Profile...) can be seen and tapped, and Sign out works."""
import asyncio,os,pathlib
from playwright.async_api import async_playwright
HERE=pathlib.Path(__file__).resolve().parent
U=(HERE/'_build'/'index.html').as_uri()
CHROME=os.environ.get('CHROME','/usr/bin/google-chrome')
os.chdir(HERE/'_build')
fails=[]
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=CHROME);errs=[]
    for w,h,bar in [(1366,860,0),(820,1100,0),(400,860,0),(400,860,1)]:
      pg=await b.new_page(viewport={'width':w,'height':h});pg.on('pageerror',lambda e:errs.append(str(e)))
      await pg.goto(U+'#home');await pg.evaluate("localStorage.clear()");await pg.reload();await pg.wait_for_timeout(1000)
      Q='.appnav .avdd a[href="#profile"]' if bar else '.drp a[href="#profile"]'
      if bar:await pg.click('.appnav details.avw summary')
      else:await pg.click('[data-a=drw]');await pg.click('.drp [data-dr=me]')
      await pg.wait_for_timeout(400)
      top=await pg.evaluate("q=>{const e=document.querySelector(q),r=e.getBoundingClientRect(),t=document.elementFromPoint(r.x+r.width/2,r.y+r.height/2);return r.y>=0&&r.bottom<=innerHeight&&!!t&&e.contains(t)}",Q)
      await pg.click(Q);await pg.wait_for_timeout(400)
      ok=top and await pg.evaluate('location.hash')=='#profile'
      print(w,'px: My Profile in the Me menu can be seen and tapped',ok)
      if not ok:fails.append(str(w))
      if not bar:
        await pg.click('[data-a=drw]');await pg.click('.drp [data-dr=me]');await pg.evaluate("(()=>{const o=firebase.auth;firebase.auth=()=>Object.assign({},o(),{signOut(){window.__so=1}})})()");await pg.click('.drp [data-a=signout]');await pg.wait_for_timeout(700)
        out=await pg.evaluate("window.__so===1");print(w,'px: Sign out in it signs out',out)
        if not out:fails.append(f'{w} sign out')
      await pg.close()
    await b.close()
    print('FAILED:',', '.join(fails) if fails else 'none')
    print(errs)
asyncio.run(main())

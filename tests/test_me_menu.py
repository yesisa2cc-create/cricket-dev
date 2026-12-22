"""Me menu (1.32.1-ah18 fix, 22 Dec): on a tablet and a computer the Me menu opens beside the side menu,
and its links (My profile...) can be seen and tapped. A blur on the side menu used to trap it inside the rail."""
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
    for w,h in [(1366,860),(820,1100),(400,860)]:
      pg=await b.new_page(viewport={'width':w,'height':h});pg.on('pageerror',lambda e:errs.append(str(e)))
      await pg.goto(U+'#home');await pg.evaluate("localStorage.clear()");await pg.reload();await pg.wait_for_timeout(1000)
      await pg.click('.appnav details.avw summary');await pg.wait_for_timeout(300)
      top=await pg.evaluate("(()=>{const e=document.querySelector('.appnav .avdd a[href=\"#profile\"]'),r=e.getBoundingClientRect(),t=document.elementFromPoint(r.x+r.width/2,r.y+r.height/2);return r.y>=0&&r.bottom<=innerHeight&&!!t&&e.contains(t)})()")
      await pg.click('.appnav .avdd a[href="#profile"]');await pg.wait_for_timeout(400)
      ok=top and await pg.evaluate('location.hash')=='#profile'
      print(w,'px: My profile in the Me menu can be seen and tapped',ok)
      if not ok:fails.append(str(w))
      await pg.close()
    await b.close()
    print('FAILED:',', '.join(fails) if fails else 'none')
    print(errs)
asyncio.run(main())

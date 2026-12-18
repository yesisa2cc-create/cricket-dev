import asyncio
from playwright.async_api import async_playwright
import os,pathlib
HERE=pathlib.Path(__file__).resolve().parent
U=(HERE/'_build'/'index.html').as_uri()
CHROME=os.environ.get('CHROME','/usr/bin/google-chrome')
os.chdir(HERE/'_build')
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=CHROME)
    ctx=await b.new_context(viewport={'width':420,'height':900});pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    await pg.goto(U+'#home');await pg.evaluate("localStorage.clear()");await pg.reload();await pg.wait_for_timeout(600)
    await pg.click('text=Start nets session');await pg.wait_for_timeout(300);await pg.click('[data-a=ntstart]');await pg.wait_for_timeout(500)
    await pg.fill('#nt_name','Guest');await pg.click('[data-a=ntbatname]');await pg.wait_for_timeout(300)
    o=await ctx.new_page();o.on('pageerror',lambda e:errs.append('O:'+str(e)))
    await o.add_init_script("window.__sp=0;const _s=()=>{};Object.defineProperty(window,'speechSynthesis',{value:{speak:()=>{window.__sp++},cancel:_s,getVoices:()=>[],addEventListener:_s,speaking:false,pending:false}});window.SpeechSynthesisUtterance=function(t){this.text=t};")
    await o.goto(U+'?ov=1&voice=1&crowd=1#overlay');await o.wait_for_timeout(1200)
    await pg.click('[data-a=ntball][data-v="6"]');await o.wait_for_timeout(1500);a=await o.evaluate("window.__sp");print('speech after six',a)
    print('mute buttons on nets',await pg.evaluate("!!document.querySelector('[data-a=mutec]')&&!!document.querySelector('[data-a=mutex]')"))
    await pg.click('[data-a=mutec]');await pg.wait_for_timeout(500)
    await pg.click('[data-a=ntball][data-v="6"]');await o.wait_for_timeout(1500);b2=await o.evaluate("window.__sp");print('speech after muted six',b2,'(unchanged=',b2==a,')')
    print('btn label',await pg.evaluate("document.querySelector('[data-a=mutec]').textContent"))
    await pg.click('[data-a=mutec]');await pg.wait_for_timeout(500)
    await pg.click('[data-a=ntball][data-v="4"]');await o.wait_for_timeout(1500);c=await o.evaluate("window.__sp");print('speech after unmute four',c,'(more=',c>b2,')')
    print(errs);await b.close()
asyncio.run(main())

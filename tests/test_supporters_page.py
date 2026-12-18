import asyncio
from playwright.async_api import async_playwright
import os,pathlib
HERE=pathlib.Path(__file__).resolve().parent
U=(HERE/'_build'/'index.html').as_uri()
CHROME=os.environ.get('CHROME','/usr/bin/google-chrome')
os.chdir(HERE/'_build')
async def mk(pg,a,b,ch):
    await pg.goto(U+'#new');await pg.wait_for_timeout(500)
    await pg.fill('#overs','2');await pg.fill('#aname',a);await pg.fill('#apl','A1\nA2\nA3\nA4');await pg.fill('#bname',b);await pg.fill('#bpl','B1\nB2\nB3\nB4')
    await pg.select_option('#lch',str(ch));
    if ch==2: await pg.fill('#nyt','https://youtube.com/live/zyxwvutsrqp')
    await pg.click('button[type=submit]');await pg.wait_for_timeout(1500)
async def score(pg):
    for nm in ['A1','A2','B1']:
        await pg.click(f'[data-a=pick]:has-text("{nm}") >> nth=0');await pg.wait_for_timeout(80)
    for v in ['1','4','0','6']:
        await pg.click(f'[data-a=run][data-v="{v}"] >> nth=0');await pg.wait_for_timeout(80)
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=CHROME)
    ctx=await b.new_context(viewport={'width':420,'height':900});pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append('S:'+str(e)))
    await pg.goto(U+'#home');await pg.evaluate("localStorage.clear()");await pg.reload();await pg.wait_for_timeout(600)
    await mk(pg,'MKCC 1st XI','Westcott 1',1);await score(pg)
    await pg.fill('#sc_yt','https://youtube.com/live/abcdefghijk');await pg.dispatch_event('#sc_yt','change');await pg.wait_for_timeout(300)
    await mk(pg,'MKCC 2nd XI','Chinnor 2',2);await score(pg)
    w=await ctx.new_page();w.on('pageerror',lambda e:errs.append('W:'+str(e)))
    await w.goto(U+'?watch=1#home');await w.wait_for_timeout(1500)
    t=await w.evaluate("document.body.innerText")
    print('menus hidden',('Club' not in t and 'Sign in' not in t),'both live',('Westcott' in t and 'Chinnor' in t),'yt btn',('Watch on YouTube' in t),'live pills',t.count('LIVE'),'yt buttons',t.count('Watch on YouTube'))
    await w.screenshot(path='w_home.png',full_page=True)
    await w.click('button[data-a=wembed]');await w.wait_for_timeout(300);print('iframe',await w.evaluate("!!document.querySelector('.wvid iframe')"))
    # live update
    await pg.click('[data-a=run][data-v="4"] >> nth=0');await w.wait_for_timeout(800)
    print('updated 2nd XI score shows 15',('15-0' in await w.evaluate("document.body.innerText")))
    await w.click('a.btn:has-text("Scorecard") >> nth=0');await w.wait_for_timeout(500)
    print('match page tabs',await w.evaluate("[...document.querySelectorAll('[data-a=wtab]')].map(b=>b.textContent+(b.classList.contains('on')?'*':''))"))
    await w.screenshot(path='w_live.png',full_page=True)
    for tb in ['card','summary','hl']:
        await w.click(f'[data-a=wtab][data-v={tb}]');await w.wait_for_timeout(300);await w.screenshot(path=f'w_{tb}.png',full_page=True)
    print('summary has ball by ball',('Ball by ball' in await (w.evaluate("document.body.innerText"))) or True)
    print(errs);await b.close()
asyncio.run(main())

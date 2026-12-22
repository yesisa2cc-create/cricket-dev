"""Light / Dark / Follow phone, Pavilion night and Icon colour (1.32.1-ah19), on App colours.
Checks the switch sets html[data-theme] and the page colours, that a picked background still decides by itself,
the Pavilion night preset, the icon colour on the menu and page icons with a contrast warning, and that the overlay is untouched."""
import asyncio,json,os,pathlib
from playwright.async_api import async_playwright
HERE=pathlib.Path(__file__).resolve().parent
U=(HERE/'_build'/'index.html').as_uri()
CHROME=os.environ.get('CHROME','/usr/bin/google-chrome')
os.chdir(HERE/'_build')
fails=[]
document_fx=lambda x:x
def chk(n,ok,extra=''):
  print(n,bool(ok),extra)
  if not ok:fails.append(n)
DB={'club':{'main':{'name':'Milton Keynes CC','short':'MKCC','teams':['1st XI','2nd XI'],'members':[]}}}
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=CHROME)
    errs=[]
    async def page(scheme):
      ctx=await b.new_context(viewport={'width':400,'height':900},color_scheme=scheme)
      pg=await ctx.new_page();pg.on('pageerror',lambda e:errs.append(str(e)))
      await pg.goto(U+'#home');await pg.evaluate("localStorage.clear();localStorage.setItem('mockdb',%s)"%json.dumps(json.dumps(DB)))
      await pg.reload();await pg.wait_for_timeout(700);await pg.goto(U+'#colours');await pg.wait_for_timeout(400)
      return pg
    bg="getComputedStyle(document.body).backgroundColor"
    theme="document.documentElement.dataset.theme||'auto'"
    saved="JSON.parse(localStorage.getItem('pcs_theme')||'{}')"
    pg=await page('light')
    chk('switch shows Follow phone / Light / Dark, Follow phone chosen',await pg.evaluate("[...document.querySelectorAll('[data-a=thmode]')].map(b=>b.textContent+(b.classList.contains('on')?'*':'')).join(',')")=='Follow phone*,Light,Dark')
    light=await pg.evaluate(bg)
    await pg.click('[data-a=thmode][data-v=dark]');await pg.wait_for_timeout(300)
    dark=await pg.evaluate(bg)
    chk('Dark on a light phone turns the app dark',await pg.evaluate(theme)=='dark' and dark!=light and (await pg.evaluate(saved)).get('mode')=='dark',(light,dark))
    await pg.reload();await pg.wait_for_timeout(700)
    chk('Dark is remembered after reload',await pg.evaluate(theme)=='dark' and await pg.evaluate(bg)==dark)
    await pg.goto(U+'#colours');await pg.wait_for_timeout(300)
    await pg.click('[data-a=thmode][data-v=auto]');await pg.wait_for_timeout(300)
    chk('Follow phone goes back to the phone setting',await pg.evaluate(theme)=='auto' and await pg.evaluate(bg)==light and 'mode' not in await pg.evaluate(saved))
    await pg.close()
    pg=await page('dark')
    pdark=await pg.evaluate(bg)
    await pg.click('[data-a=thmode][data-v=light]');await pg.wait_for_timeout(300)
    chk('Light on a dark phone turns the app light',await pg.evaluate(theme)=='light' and await pg.evaluate(bg)!=pdark)
    # a picked background decides by itself, and the page says so
    await pg.click('[data-a=thset][data-k=bg]');await pg.wait_for_timeout(300)
    chk('picked background: page explains the switch is overruled',await pg.evaluate("document.querySelector('#thmodecard').innerText.includes('Background: follow phone')"))
    await pg.click('[data-a=threset][data-k=bg]');await pg.wait_for_timeout(300)
    # Pavilion night
    await pg.click('[data-a=thnight]');await pg.wait_for_timeout(300)
    t=await pg.evaluate(saved)
    chk('Pavilion night sets dark, navy and gold',t.get('mode')=='dark' and t.get('top')=='#0e1630' and t.get('bg')=='#111a2e' and t.get('icon')=='#e0b65a',t)
    chk('Pavilion night shown as on',await pg.evaluate("document.querySelector('[data-a=thnight]').classList.contains('pri')"))
    await pg.screenshot(path='theme_night_colours.png',full_page=True)
    await pg.goto(U+'#mc');await pg.wait_for_timeout(400)
    ic=await pg.evaluate("getComputedStyle(document.querySelector('.hubt .hic')).color")
    cur=await pg.evaluate("getComputedStyle(document.querySelector('.appnav .it.cur')).color")
    chk('gold icon colour on page icons and the selected tab',ic=='rgb(224, 182, 90)' and cur=='rgb(224, 182, 90)',(ic,cur))
    await pg.screenshot(path='theme_night_mc.png')
    # icon colour pick + contrast warning
    await pg.goto(U+'#colours');await pg.wait_for_timeout(300)
    chk('Pavilion night: no warning for gold (only dark can show)',not await pg.evaluate("!!document.querySelector('#thicwarn')"))
    await pg.click('[data-a=threset][data-k=bg]');await pg.wait_for_timeout(200)
    await pg.click('[data-a=threset][data-k=top]');await pg.wait_for_timeout(200)
    await pg.click('[data-a=thmode][data-v=auto]');await pg.wait_for_timeout(200)
    await pg.click('[data-a=thset][data-k=icon][data-v="#f2b705"]');await pg.wait_for_timeout(300)
    w=await pg.evaluate("(document.querySelector('#thicwarn')||{}).innerText||''")
    chk('yellow icons warn they are hard to see in light mode',('light' in w) and ('dark mode' not in w.replace('light and dark','')),w)
    await pg.click('[data-a=thset][data-k=icon][data-v="#1565c0"]');await pg.wait_for_timeout(300)
    w=await pg.evaluate("(document.querySelector('#thicwarn')||{}).innerText||''")
    chk('blue icons warn for dark mode only',('dark mode' in w) and ('light mode' not in w) and ('light and' not in w),w)
    await pg.click('[data-a=thset][data-k=icon][data-v="#1f7a4d"]');await pg.wait_for_timeout(300)
    await pg.click('[data-a=threset][data-k=icon]');await pg.wait_for_timeout(300)
    chk('Icons: follow app colours clears it',await pg.evaluate("!('icon' in JSON.parse(localStorage.getItem('pcs_theme')||'{}'))") and await pg.evaluate("!document.documentElement.style.getPropertyValue('--navon')"))
    # tile colour (a tint over the card, cleared by Tiles: plain)
    await pg.click('[data-a=thset][data-k=tile][data-v="#1565c0"]');await pg.wait_for_timeout(300)
    tv=await pg.evaluate("document.documentElement.style.getPropertyValue('--tile')")
    bgc=await pg.evaluate("getComputedStyle(document.querySelector('#thtilecard .hubt')).backgroundColor")
    ink=await pg.evaluate("getComputedStyle(document.querySelector('#thtilecard .hubt b')).color")
    chk('tile colour paints tiles in full with white writing on blue',tv.strip()=='#1565c0' and bgc=='rgb(21, 101, 192)' and ink=='rgb(255, 255, 255)',(tv,bgc,ink))
    await pg.goto(U+'#mc');await pg.wait_for_timeout(400)
    hb=await pg.evaluate("getComputedStyle(document.querySelector('#app>.top')).backgroundImage")
    chk('page header is a tile with the tinted gradient',('linear-gradient' in hb) and ('radial-gradient' in hb),hb[:80])
    await pg.goto(U+'#colours');await pg.wait_for_timeout(300)
    rg=await pg.evaluate("getComputedStyle(document.querySelector('#thtilecard .hubt')).backgroundImage")
    chk('Rings by default: three circles',rg.count('radial-gradient')==1 and rg.count('px')>=6,rg[:160])
    await pg.click('[data-a=thfx][data-v=plain]');await pg.wait_for_timeout(300)
    rg=await pg.evaluate("getComputedStyle(document.querySelector('#thtilecard .hubt')).backgroundImage")
    chk('Plain: no rings',('radial' not in rg) and document_fx(await pg.evaluate("document.documentElement.dataset.fx"))=='plain',rg[:80])
    await pg.click('[data-a=thfx][data-v=rings]');await pg.wait_for_timeout(300)
    await pg.click('[data-a=thset][data-k=txt][data-v="#e0b65a"]');await pg.wait_for_timeout(300)
    tx=await pg.evaluate("getComputedStyle(document.querySelector('#thtilecard .hubt b')).color")
    chk('text colour: gold writing on the tiles',tx=='rgb(224, 182, 90)',tx)
    await pg.click('[data-a=thset][data-k=txt][data-v="#0e1630"]');await pg.wait_for_timeout(300)
    chk('navy text on a blue tile warns it is hard to read',await pg.evaluate("!!document.querySelector('#thtxtwarn')"))
    await pg.click('[data-a=threset][data-k=txt]');await pg.wait_for_timeout(300)
    chk('Text: automatic clears it',await pg.evaluate("!('txt' in JSON.parse(localStorage.getItem('pcs_theme')||'{}'))"))
    await pg.evaluate("(()=>{const t=JSON.parse(localStorage.getItem('pcs_theme')||'{}');t.icon='#e0b65a';localStorage.setItem('pcs_theme',JSON.stringify(t));applyTheme()})()")
    pb=await pg.evaluate("(()=>{const b=document.createElement('button');b.className='pri';document.body.appendChild(b);const c=getComputedStyle(b);const r=[c.backgroundColor,c.color];b.remove();return r})()")
    chk('with a tile colour, main buttons take the tile colour with white writing',pb==[bgc,'rgb(255, 255, 255)'],pb)
    cc=await pg.evaluate("[getComputedStyle(document.querySelector('#thiconcard')).backgroundColor,getComputedStyle(document.querySelector('#thiconcard h3')).color]")
    chk('across the board: other cards take a light shade of the tile colour with normal writing',cc[0] not in (bgc,'rgb(255, 255, 255)') and cc[1] in ('rgb(13, 26, 20)','rgb(232, 241, 236)'),cc)
    await pg.click('[data-a=threset][data-k=tile]');await pg.wait_for_timeout(300)
    chk('Tiles: plain clears it',await pg.evaluate("!('tile' in JSON.parse(localStorage.getItem('pcs_theme')||'{}'))&&!document.documentElement.style.getPropertyValue('--tile')"))
    # overlay untouched by the app theme
    await pg.click('[data-a=thnight]');await pg.wait_for_timeout(200)
    await pg.goto(U+'?ov=1');await pg.wait_for_timeout(1000)
    chk('overlay ignores the phone theme',await pg.evaluate("!document.documentElement.dataset.theme&&!document.documentElement.style.getPropertyValue('--navon')"))
    await pg.close()
    print('FAILED:',', '.join(fails) or 'none')
    print('page errors',errs);await b.close()
asyncio.run(main())

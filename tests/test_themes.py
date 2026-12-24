"""Themes (1.32.1-ah24): ten one-tap looks on App Colours; with nothing picked the app starts in
Badge Navy and Gold (light) or Pavilion Night (dark); light cards are white; the Home badge is clear."""
import asyncio,os
from playwright.async_api import async_playwright
U='file://'+os.path.abspath(os.path.join(os.path.dirname(__file__),'_build','index.html'))
EXE=os.environ.get('CHROME','/usr/bin/google-chrome')
fails=[]
def chk(n,ok,extra=''):
  print(n,bool(ok),extra if not ok else '')
  if not ok:fails.append(n)
async def main():
  async with async_playwright() as p:
    kw={'executable_path':EXE} if os.path.exists(EXE) else {}
    b=await p.chromium.launch(**kw);errs=[]
    for scheme,top in [('light','#141e2e'),('dark','#0e1630')]:
      pg=await b.new_page(viewport={'width':400,'height':860},color_scheme=scheme);pg.on('pageerror',lambda e:errs.append(str(e)))
      await pg.goto(U+'#home');await pg.evaluate("localStorage.clear()");await pg.reload();await pg.wait_for_timeout(1200)
      got=await pg.evaluate("getComputedStyle(document.documentElement).getPropertyValue('--top').trim()")
      chk(f'{scheme}: app starts in its default theme',got==top,got)
      op=await pg.evaluate("+getComputedStyle(document.querySelector('.dhero .dwm')).opacity")
      chk(f'{scheme}: Home badge is clear (opacity >= .5)',op>=.5,op)
      if scheme=='light':
        bg=await pg.evaluate("getComputedStyle(document.querySelector('#homefavs')).backgroundColor")
        chk('light: cards are white',bg in ('rgb(255, 255, 255)',),bg)
      await pg.close()
    pg=await b.new_page(viewport={'width':400,'height':860});pg.on('pageerror',lambda e:errs.append(str(e)))
    await pg.goto(U+'#home');await pg.evaluate("localStorage.clear()");await pg.goto(U+'#colours');await pg.reload();await pg.wait_for_timeout(1200)
    n=await pg.evaluate("document.querySelectorAll('#thprecard [data-a=thpre]').length")
    chk('App Colours lists ten themes plus App default',n==11,n)
    chk('App default is selected when nothing is picked',await pg.evaluate("document.querySelector('[data-a=thpre][data-v=\"\"]').classList.contains('on')"))
    await pg.click('[data-a=thpre][data-v=crest]');await pg.wait_for_timeout(500)
    t=await pg.evaluate("JSON.parse(localStorage.pcs_theme)")
    chk('one tap sets top, tile and icon',t.get('top')=='#131627' and t.get('tile')=='#c20706' and t.get('icon')=='#df332e',t)
    chk('the chosen theme is marked',await pg.evaluate("document.querySelector('[data-a=thpre][data-v=crest]').classList.contains('on')"))
    await pg.click('[data-a=thpre][data-v=""]');await pg.wait_for_timeout(500)
    t=await pg.evaluate("JSON.parse(localStorage.pcs_theme)")
    chk('App default clears the picks',not any(k in t for k in ['top','tile','icon']),t)
    await pg.screenshot(path=os.path.join(os.path.dirname(__file__),'_build','themes.png'),full_page=True)
    print('FAILED:',', '.join(fails) or 'none');print(errs);await b.close()
asyncio.run(main())

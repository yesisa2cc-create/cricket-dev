"""App colours (1.32.1-ai21): a 6-across grid of quick picks (36 top bar, 24 background) and a labelled
"Any colour" picker for each, like the team colour fields."""
import asyncio,json,os,pathlib
from playwright.async_api import async_playwright
HERE=pathlib.Path(__file__).resolve().parent
U=(HERE/'_build'/'index.html').as_uri()
CHROME=os.environ.get('CHROME','/usr/bin/google-chrome')
os.chdir(HERE/'_build')
fails=[]
def chk(n,ok):
  print(n,bool(ok))
  if not ok:fails.append(n)
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=CHROME)
    pg=await b.new_page(viewport={'width':400,'height':900});errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    await pg.goto(U+'#home');await pg.evaluate("localStorage.clear();localStorage.setItem('mockdb',%s)"%json.dumps(json.dumps({'club':{'main':{'name':'Milton Keynes CC','short':'MKCC','teams':['1st XI'],'members':[]}}})))
    await pg.reload();await pg.wait_for_timeout(700)
    await pg.goto(U+'#colours');await pg.wait_for_timeout(400)
    n=await pg.evaluate("[...document.querySelectorAll('.thsw')].filter(g=>!g.closest('#thiconcard')&&!g.closest('#thtilecard')).map(g=>g.querySelectorAll('button').length)")
    print('quick picks',n);chk('36 top bar and 24 background quick picks',n==[36,24])
    cols=await pg.evaluate("getComputedStyle(document.querySelector('.thsw')).gridTemplateColumns.split(' ').length")
    chk('6 across',cols==6)
    chk('labelled Any colour pickers',await pg.evaluate("!!document.querySelector('label[for=th_top]')&&!!document.querySelector('label[for=th_bg]')&&document.querySelector('#th_top').type==='color'"))
    await pg.click('[data-a=thset][data-k=top][data-v="#4a148c"]');await pg.wait_for_timeout(300)
    t=json.loads(await pg.evaluate("localStorage.getItem('pcs_theme')"))
    chk('picking a swatch saves it',t.get('top')=='#4a148c')
    chk('swatch marked as chosen',await pg.evaluate("document.querySelector('[data-a=thset][data-k=top][data-v=\"#4a148c\"]').classList.contains('on')"))
    await pg.evaluate("const i=document.querySelector('#th_bg');i.value='#123456';i.dispatchEvent(new Event('input',{bubbles:true}));i.dispatchEvent(new Event('change',{bubbles:true}))");await pg.wait_for_timeout(300)
    t=json.loads(await pg.evaluate("localStorage.getItem('pcs_theme')"))
    chk('any colour saves too',t.get('bg')=='#123456')
    await pg.screenshot(path='app_colours.png',full_page=True)
    print('FAILED:',', '.join(fails) or 'none')
    print('page errors',errs);await b.close()
asyncio.run(main())

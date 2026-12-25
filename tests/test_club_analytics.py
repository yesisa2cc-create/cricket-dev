"""Club Analytics (1.32.1-ah23): with the made-up club history saved, Analytics > Club Analytics shows the headline
figures, the record book, leaders and charts; the Current / Ex switch and the season filter change the figures;
the page fits a phone, a tablet and a computer screen; and without history it says how to load it."""
import asyncio,json,os,pathlib,glob
from playwright.async_api import async_playwright
HERE=pathlib.Path(__file__).resolve().parent
U=(HERE/'_build'/'index.html').as_uri()
CHROME=os.environ.get('CHROME','/usr/bin/google-chrome')
os.chdir(HERE/'_build')
FILES=sorted(glob.glob(str(HERE/'fixtures_hist'/'*.csv')))
fails=[]
def check(name,ok):
  print(name,ok)
  if not ok: fails.append(name)
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=CHROME)
    pg=await b.new_page(viewport={'width':400,'height':900});errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    body=lambda: pg.evaluate("document.body.innerText")
    kpis=lambda: pg.evaluate("[...document.querySelectorAll('.ankpi b')].map(x=>x.innerText)")
    await pg.goto(U+'#home');await pg.evaluate("localStorage.clear();sessionStorage.clear()")
    # 1. nothing loaded yet: the page says how to load it
    await pg.goto(U+'#analytics');await pg.reload();await pg.wait_for_timeout(900)
    check('no history: says how to load it','Club History' in await body() and await pg.query_selector('.ankpi') is None)
    # 2. load the made-up club through the import page (as Master)
    await pg.goto(U+'#histimport');await pg.wait_for_timeout(600)
    await pg.set_input_files('input[data-histf]:not([webkitdirectory])',FILES);await pg.wait_for_timeout(900)
    await pg.click('[data-a=histsave]');await pg.wait_for_timeout(700)
    await pg.goto(U+'#analytics');await pg.wait_for_timeout(900)
    t=await pg.inner_text('#app')
    check('wickets by batting position card','Wickets by Batting Position' in t and 'Top order 1–3' in t)
    el=await pg.query_selector("h3:has-text('Wickets by Batting Position')")
    if el: await (await el.evaluate_handle('e=>e.closest(".card")')).as_element().screenshot(path='_build/wkts-by-pos.png')
    check('best strike rate card, top 5 with the innings minimum',await pg.evaluate("(()=>{const h=document.evaluate(\"//h3[contains(.,'Best Strike Rate')]\",document,null,9,null).singleNodeValue;return !!h&&/at least 10 innings/.test(h.closest('.card').innerText)&&h.closest('.card').querySelectorAll('li').length<=5})()"))
    check('most ducks card',await pg.evaluate("!!document.evaluate(\"//h3[contains(.,'Most Ducks')]\",document,null,9,null).singleNodeValue"))
    check('one card grid on the page',await pg.evaluate("document.querySelectorAll('.dsh.angrid').length")==1)
    check('best bowling card','Best Bowling in a Match' in t and '5/21' in t and 'Xavier' not in t.split('Best Bowling in a Match')[1][:300])
    check('record partnerships card','Record Partnerships by Wicket' in t and 'Alan Brook & Bill Carter' in t and 'Someone E' in t)
    await pg.goto(U+'#home');await pg.wait_for_timeout(900)
    g=await pg.inner_text('#dglance')
    check('Home at a Glance uses the history','at a Glance' in g and 'players all time' in g and 'wickets taken' in g and 'runs scored' in g)
    el=pg.locator('#dglance');await el.scroll_into_view_if_needed();await el.screenshot(path='glance.png')
    await pg.set_viewport_size({'width':1280,'height':900});await pg.goto(U+'#analytics');await pg.wait_for_timeout(900)
    gap=await pg.evaluate("""(()=>{const c=[...document.querySelectorAll('.dsh.angrid>.card')].filter(e=>/Where the Runs Came From/.test(e.innerText))[0];if(!c)return -1;const inner=[...c.children].reduce((a,e)=>Math.max(a,e.getBoundingClientRect().bottom),0);return Math.round(c.getBoundingClientRect().bottom-inner)})()""")
    print('runs-came-from spare space',gap);check('cards are only as tall as their content (desktop)',0<=gap<40)
    await pg.screenshot(path='_build/analytics-desktop-packed.png',full_page=True)
    await pg.set_viewport_size({'width':400,'height':900})
    # 3. the page at three widths: no sideways scrolling
    for w,h in [(360,800),(768,1024),(1280,900)]:
      await pg.set_viewport_size({'width':w,'height':h});await pg.goto(U+'#analytics');await pg.wait_for_timeout(900)
      check(f'{w} px: no sideways scrolling',not await pg.evaluate("document.documentElement.scrollWidth>innerWidth"))
      await pg.screenshot(path=f'club_analytics_{w}.png',full_page=True)
    await pg.set_viewport_size({'width':400,'height':900});await pg.goto(U+'#analytics');await pg.wait_for_timeout(700)
    check('Analytics menu has a Club Analytics tile',await pg.evaluate("!!document.querySelector('a[href=\"#analytics\"]')"))
    check('headline figures: 1,169 runs, 70 wickets, 22 victims, 6 players',(await kpis())==['1,169','70','22','6'])
    t=await body()
    check('record book: highest score 243 and best bowling 3/20','243' in t and '3/20' in t)
    check('leaders list Alan Brook first','Alan Brook' in await pg.evaluate("(document.querySelector('.anlb li')||{}).innerText||''"))
    check('charts drawn with a numbers table',await pg.evaluate("document.querySelectorAll('svg.ch').length>0&&document.querySelectorAll('.chnum').length>0"))
    check('more cards: eras and longest serving','Eras' in t and 'Longest Serving' in t)
    # 4. Current players only
    await pg.click('[data-a=anst][data-v=cur]');await pg.wait_for_timeout(500)
    check('Current: 1,014 runs from 4 players',(await kpis())[0]=='1,014' and (await kpis())[3]=='4')
    # 5. one season
    await pg.click('[data-a=anst][data-v=all]');await pg.wait_for_timeout(400)
    if not await pg.evaluate("document.querySelector('.anfd').open"): await pg.click('.anfd summary')
    await pg.select_option('select[data-anf=sea]','2024');await pg.wait_for_timeout(500)
    check('season 2024: 542 runs',(await kpis())[0]=='542')
    check('filters stay open after a change',await pg.evaluate("document.querySelector('.anfd').open"))
    await pg.click('[data-a=anclr]');await pg.wait_for_timeout(400)
    check('Clear all goes back to every season',(await kpis())[0]=='1,169')
    await b.close()
    print('FAILED:',', '.join(fails) if fails else 'none')
    print(errs)
asyncio.run(main())

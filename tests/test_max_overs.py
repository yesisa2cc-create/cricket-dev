"""Max overs per bowler: setup field auto-fills, is saved on the match, and the
bowler picker hides anyone who has bowled their quota."""
import asyncio,json,os,pathlib
from playwright.async_api import async_playwright
HERE=pathlib.Path(__file__).resolve().parent
U=(HERE/'_build'/'index.html').as_uri()
CHROME=os.environ.get('CHROME','/usr/bin/google-chrome')
os.chdir(HERE/'_build')
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=CHROME)
    pg=await b.new_page(viewport={'width':430,'height':900});errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    await pg.goto(U+'#home');await pg.evaluate("localStorage.clear()");await pg.reload();await pg.wait_for_timeout(500)
    await pg.goto(U+'#new');await pg.wait_for_timeout(500)
    print('default 20 overs -> max',await pg.input_value('#maxbo'),'(want 4)')
    await pg.fill('#overs','45');print('45 overs -> max',await pg.input_value('#maxbo'),'(want 9)')
    await pg.fill('#overs','10');print('10 overs -> max',await pg.input_value('#maxbo'),'(want 2)')
    await pg.fill('#maxbo','3');await pg.fill('#overs','12');print('after own edit, overs change keeps',await pg.input_value('#maxbo'),'(want 3)')
    await pg.fill('#overs','10');await pg.fill('#maxbo','2')
    await pg.fill('#apl','\n'.join('A%d'%i for i in range(1,12)));await pg.fill('#bpl','\n'.join('B%d'%i for i in range(1,12)))
    await pg.click('button[type=submit]');await pg.wait_for_timeout(700)
    db=lambda:pg.evaluate("JSON.parse(localStorage.getItem('mockdb')||'{}')")
    d=await db();m=list(d['matches'].values())[0];print('saved maxBo',m.get('maxBo'),'(want 2)')
    worst=0;offered_capped=False;notes=set()
    for step in range(400):
      if await pg.query_selector('[data-a=nextinn]') or await pg.query_selector('a[href="#report"]'):break
      if await pg.query_selector('[data-a=overok]'):await pg.click('[data-a=overok]');await pg.wait_for_timeout(30);continue
      picks=await pg.query_selector_all('[data-a=pick][data-s=bo]')
      if picks:
        d=await db();ev=list(d['matches'].values())[0]['ev'];cnt={}
        for e in ev:
          if e.get('k')=='bowl':cnt[e['p']]=cnt.get(e['p'],0)+1
        for el in picks:
          if cnt.get(int(await el.get_attribute('data-v')),0)>=2:offered_capped=True
        n=await pg.evaluate("[...document.querySelectorAll('.sheet p')].map(x=>x.textContent).join('|')")
        if 'Bowled their' in n:notes.add(n.split('|')[0])
        await picks[0].click();await pg.wait_for_timeout(40);continue
      bp=await pg.query_selector_all('[data-a=pick]')
      if bp:await bp[0].click();await pg.wait_for_timeout(40);continue
      await pg.click('[data-a=run][data-v="0"] >> nth=0');await pg.wait_for_timeout(15)
    d=await db();ev=list(d['matches'].values())[0]['ev'];cnt={}
    for e in ev:
      if e.get('k')=='bowl':cnt[e['p']]=cnt.get(e['p'],0)+1
    print('overs per bowler',cnt,'max',max(cnt.values()),'(want 2)','bowlers used',len(cnt),'(want 6: 4 bowl 2 each, then the next two)')
    print('capped bowler ever offered',offered_capped,'(want False)')
    print('note seen',sorted(notes)[:1])
    print(errs);await b.close()
asyncio.run(main())

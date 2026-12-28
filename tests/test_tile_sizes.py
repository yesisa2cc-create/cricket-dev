"""Section page tiles (1.32.1-ah26): on Match Centre, Analytics, Media and Admin every tile is the same size and icons line up."""
import asyncio,json,os,pathlib
from playwright.async_api import async_playwright
HERE=pathlib.Path(__file__).resolve().parent
U=(HERE/'_build'/'index.html').as_uri()
CHROME=os.environ.get('CHROME','/usr/bin/google-chrome')
os.chdir(HERE/'_build')
fails=[]
def chk(n,ok,extra=''):
  print(n,bool(ok),extra)
  if not ok:fails.append(n)
DB={'club':{'main':{'name':'Milton Keynes CC','short':'MKCC','teams':['1st XI','2nd XI'],'members':[{'id':'m1','name':'Ahsan Rana','team':'0'}]}},
 'users':{'u1':{'email':'me@test.com','r':'admin','mid':'m1'}}}
SIZES="""[...document.querySelectorAll('.hubg .hubt')].map(e=>{const r=e.getBoundingClientRect(),i=e.querySelector('.hic').getBoundingClientRect();
 return {s:Math.round(r.width)+'x'+Math.round(r.height),i:Math.round(i.top-r.top),cut:e.scrollHeight>e.clientHeight+1||e.scrollWidth>e.clientWidth+1}})"""
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=CHROME);errs=[]
    for w,h in [(360,740),(390,844),(768,1024),(1024,768),(1440,900)]:
      c=await b.new_context(viewport={'width':w,'height':h});g=await c.new_page();g.on('pageerror',lambda e:errs.append(str(e)))
      await g.goto(U+'#home');await g.evaluate("d=>{localStorage.clear();localStorage.setItem('mockdb',d)}",json.dumps(DB))
      await g.reload();await g.wait_for_timeout(700)
      for v in ['mc','stats','media','admin']:
        await g.evaluate("v=>location.hash=v",v);await g.wait_for_timeout(250)
        T=await g.evaluate(SIZES);S={x['s'] for x in T}
        chk(f'{w} px {v}: one tile size, icons level, nothing cut off',len(T)>3 and len(S)==1 and len({x['i'] for x in T})==1 and not any(x['cut'] for x in T),f'{len(T)} tiles {sorted(S)}')
        if v=='mc':await g.screenshot(path=f'tiles_mc_{w}.png',full_page=True)
      await c.close()
    print('FAILED:',fails or 'none');print('page errors',errs);await b.close()
asyncio.run(main())

"""Pop-ups and milestones (1.32.1-ai12): FOUR / SIX / WICKET is a small badge above the score strip (not over the batter);
a 50 / 100 for a batter and five wickets for a bowler get a banner with that match's figures."""
import asyncio,random,json,os,pathlib
from playwright.async_api import async_playwright
random.seed(7)
A=['Muhammad Ali','Aamir Iqbal','Waqar Ahmed','Dan Jones','Sam Patel','Imran Khan']
B=['James Carter','Oliver Smith','Harry Brown','Jack Wilson','Leo Taylor','Noah Davies']
HERE=pathlib.Path(__file__).resolve().parent
U=(HERE/'_build'/'index.html').as_uri()
CHROME=os.environ.get('CHROME','/usr/bin/google-chrome')
os.chdir(HERE/'_build')
import datetime
Y=(datetime.date.today()-datetime.timedelta(days=1)).isoformat()
mem=[{'id':'m%d'%i,'name':n,'role':'Batter','team':'0'} for i,n in enumerate(A)]
_unused={'asOf':Y,'m':'50','inn':'45','no':'5','r':'1200','b':'1000','hs':'98*','f50':'6','f100':'0','ov':'100.2','br':'600','bw':'40','best':'5/23'}
base={'club':{'main':{'name':'Milton Keynes CC','short':'MKCC','teams':['1st XI','2nd XI'],'members':mem}},
 'users':{'u1':{'email':'me@test.com','r':'admin','mid':'m0'}},
 'profiles':{'u1':{'first':'Muhammad','last':'Ali','prole':'ar','bat':'rhb','bowl':'ram','pid':'pc-muh123'}},'pids':{'pc-muh123':{'u':'u1','at':1}}}
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=CHROME)
    ctx=await b.new_context(viewport={'width':400,'height':900});pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    await pg.goto(U+'#home');await pg.evaluate("localStorage.clear();sessionStorage.clear();localStorage.setItem('pcs_ch','1');localStorage.setItem('mockdb',%s)"%json.dumps(json.dumps(base)))
    await pg.reload();await pg.wait_for_timeout(800)
    await pg.goto(U+'#new');await pg.wait_for_timeout(500)
    await pg.fill('#title','Friendly');await pg.fill('#overs','20')
    await pg.fill('#aname','Milton Keynes CC 1st XI');await pg.fill('#apl','\n'.join(A))
    await pg.fill('#bname','Chinnor CC');await pg.fill('#bpl','\n'.join(B))
    await pg.click('button[type=submit]');await pg.wait_for_timeout(700)
    o=await ctx.new_page();await o.set_viewport_size({'width':1280,'height':590});o.on('pageerror',lambda e:errs.append('ov:'+str(e)))
    await o.goto(U.replace('index.html','index.html?ov=1')+'#overlay');await o.wait_for_timeout(1500)
    await o.evaluate("""window.__ms=[];window.__pop=[];new MutationObserver(()=>{const m=document.getElementById('msb');if(m&&m.classList.contains('show')&&!m.classList.contains('out')){const t=m.innerText.replace(/\\s+/g,' ');if(window.__ms.at(-1)!==t)window.__ms.push(t)}
      const p=document.getElementById('pop'),bar=document.getElementById('bar');if(p&&p.classList.contains('show')&&!window.__pw){window.__pw=1;setTimeout(()=>{window.__pw=0;if(!p.classList.contains('show'))return;const r=p.getBoundingClientRect(),br=bar.getBoundingClientRect();window.__pop.push({h:r.height/innerHeight,above:r.bottom<=br.top+2,cx:Math.abs((r.left+r.right)/2-innerWidth/2)<innerWidth*.05,t:p.innerText.replace(/\\s+/g,' ')})},600)}}).observe(document.body,{subtree:true,attributes:true,childList:true})""")
    async def picks():
      while True:
        if await pg.query_selector('[data-a=overok]'):await pg.click('[data-a=overok]');await pg.wait_for_timeout(30);continue
        ps=await pg.query_selector_all('[data-a=pick]:not([disabled])')
        if not ps:return
        sel='[data-a=pick][data-s="%s"][data-v="%s"]'%(await ps[0].get_attribute('data-s'),await ps[0].get_attribute('data-v'))
        await pg.click(sel);await pg.wait_for_timeout(120)
    async def hit(v):
      await picks();await pg.click(f'[data-a=run][data-v="{v}"] >> nth=0');await pg.wait_for_timeout(250)
    # a four (screenshot of the small pop-up), then 24 sixes: both openers pass fifty
    await hit('4');await o.wait_for_timeout(700);await o.screenshot(path='ms_popsmall.png');await o.wait_for_timeout(3500)
    for _ in range(24):await hit('6')
    await o.wait_for_timeout(9000)
    await o.screenshot(path='ms_pop.png')
    for _ in range(4):await o.wait_for_timeout(5000)
    # five wickets in one over for the same bowler
    await picks()
    for _ in range(5):
      await picks();await pg.click('[data-a=wk]');await pg.wait_for_timeout(60);await pg.click('[data-a=wh][data-v="bowled"]');await pg.click('[data-a=wok]');await pg.wait_for_timeout(300)
    await o.wait_for_timeout(14000);await o.screenshot(path='ms_5w.png');await o.wait_for_timeout(9000)
    ms=await o.evaluate("window.__ms");P=await o.evaluate("window.__pop")
    print('banners',ms)
    print('fifty banners for both openers',sum('FIFTY' in t for t in ms)>=2,'| five-wicket banner','FIVE WICKETS' in ' '.join(ms))
    print('fifty banner has the figures',any('FIFTY' in t and 'BALLS' in t and '6s' in t and 'SR' in t for t in ms))
    print('five-wicket banner has the figures',any('FIVE WICKETS' in t and '5-' in t and 'OVERS' in t and 'ECON' in t for t in ms))
    print('pop-ups seen',len(P),'| all small (<16% of the height)',all(x['h']<.16 for x in P),'| above the score strip',all(x['above'] for x in P),'| centred',all(x['cx'] for x in P))
    print('no FIFTY text in the pop-ups',not any('FIFTY' in x['t'] for x in P))
    print('page errors',errs)
    await b.close()
asyncio.run(main())

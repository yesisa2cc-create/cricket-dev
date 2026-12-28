"""Home dashboard (1.32.1-ah21): greeting with the faint round badge, live match or latest result, next fixture with
one-tap availability, favourites, recent results, club at a glance, More; no section tiles repeated; 3 widths, no sideways scroll."""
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
PK=['score','stream','squad','fixtures','media','settings','finesSee','finesEdit','availAll','users','clear']
DB={'club':{'main':{'name':'Milton Keynes CC','short':'MKCC','teams':['1st XI','2nd XI'],'members':[{'id':'m1','name':'Ali Khan','team':'0'},{'id':'m2','name':'Ben Ford','team':'1'}]}},
 'roles':{'admin':{'name':'Admin','o':1,'p':{k:True for k in PK}},'player':{'name':'Player','o':3,'p':dict({k:False for k in PK})}},
 'users':{'u1':{'email':'me@test.com','r':'admin','mid':'m1'},'u2':{'email':'pl@test.com','r':'player','mid':'m2'}},
 'fixtures':{'f1':{'date':'2099-04-17','time':'13:00','team':'1st XI','venue':'Home','opp':'Bicester'},'f2':{'date':'2099-04-24','time':'13:00','team':'2nd XI','venue':'Away','opp':'Banbury'}}}
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=CHROME)
    errs=[]
    pg=await b.new_page(viewport={'width':400,'height':860});pg.on('pageerror',lambda e:errs.append(str(e)))
    await pg.goto(U+'#home');await pg.evaluate("localStorage.clear();sessionStorage.clear();localStorage.setItem('mockdb',%s)"%json.dumps(json.dumps(DB)))
    await pg.reload();await pg.wait_for_timeout(1000)
    chk('greeting with a name',await pg.evaluate("/^Good (morning|afternoon|evening)/.test(document.querySelector('.dhero .hello').textContent)"))
    chk('whole round badge beside the greeting',await pg.evaluate("(()=>{const i=document.querySelector('.dhero .dwm'),c=document.querySelector('.dhero').getBoundingClientRect(),r=i.getBoundingClientRect();return +getComputedStyle(i).opacity===1&&r.top>=c.top&&r.bottom<=c.bottom&&r.right<=c.right&&r.left>=c.left})()"))
    chk('no section tiles repeated on Home',await pg.evaluate("![...document.querySelectorAll('#app .hubt')].some(a=>['#mc','#stats','#media','#admin'].includes(a.getAttribute('href')))"))
    t=await pg.evaluate("document.querySelector('#app').innerText")
    chk('scorer sees New Match and nets',('New Match' in t) and ('Start nets session' in t))
    chk('next fixture is the earliest coming up',await pg.evaluate("document.querySelector('#dnext').innerText.includes('Bicester')"))
    chk('cards: favourites, at a glance, More with Help; no empty Recent Results',await pg.evaluate("!!document.querySelector('#homefavs .fv')&&!document.querySelector('#dres')&&!!document.querySelector('#dglance')&&!!document.querySelector('.dmore .hubt[href=\"#help\"]')"))
    await pg.click('[data-a=dav][data-v=yes]');await pg.wait_for_timeout(500)
    saved=await pg.evaluate("((JSON.parse(localStorage.getItem('mockdb')).avail||{}).f1||{}).m1")
    chk('tapping Yes saves my availability',saved and saved.get('v')=='yes',saved)
    chk('Yes shown as chosen',await pg.evaluate("document.querySelector('[data-a=dav][data-v=yes]').classList.contains('on')"))
    await pg.click('[data-a=dav][data-v=yes]');await pg.wait_for_timeout(500)
    chk('tapping it again clears it',not ((await pg.evaluate("((JSON.parse(localStorage.getItem('mockdb')).avail||{}).f1||{})"))or{}).get('m1'))
    for w,h in [(360,780),(820,1180),(1366,900)]:
      await pg.set_viewport_size({'width':w,'height':h});await pg.wait_for_timeout(300)
      chk('%d px: no sideways scroll'%w,await pg.evaluate("document.documentElement.scrollWidth-innerWidth")<=0)
      # the coloured panel (1.32.1-ah31): greeting, badge and big tile together, buttons the same height
      st=await pg.evaluate("(()=>{const h=document.querySelector('.hst'),r=h&&h.getBoundingClientRect(),i=h&&h.querySelector('.dwm').getBoundingClientRect();return {one:document.querySelectorAll('.hst').length===1,all:!!h&&['.hello','.dwm','#dnext'].every(q=>h.querySelector(q)),badge:i?Math.round(i.width):0,inside:!!i&&i.left>=r.left&&i.right<=r.right&&i.top>=r.top&&i.bottom<=r.bottom,loaded:!!h&&h.querySelector('.dwm').naturalWidth>0,btn:h?[...new Set([...h.querySelectorAll('[data-a=dav]')].map(b=>Math.round(b.getBoundingClientRect().height)))]:[]}})()")
      chk('%d px: one panel with the greeting, badge and big tile'%w,st['one'] and st['all'],st)
      chk('%d px: badge is whole and at least 88 px'%w,st['inside'] and st['loaded'] and st['badge']>=88,st)
      chk('%d px: answer buttons are the same height'%w,len(st['btn'])==1 and st['btn'][0]>=44,st['btn'])
      await pg.screenshot(path='dash_%d.png'%w)
    await pg.close()
    # a player: no Start buttons, still the dashboard
    pg=await b.new_page(viewport={'width':400,'height':860});pg.on('pageerror',lambda e:errs.append(str(e)))
    await pg.goto(U+'#home');await pg.evaluate("localStorage.clear();sessionStorage.setItem('mockuid','u2');sessionStorage.setItem('mockemail','pl@test.com');localStorage.setItem('mockrole','player');localStorage.setItem('mockdb',%s)"%json.dumps(json.dumps(DB)))
    await pg.reload();await pg.wait_for_timeout(1000)
    t=await pg.evaluate("document.querySelector('#app').innerText")
    chk('player: dashboard without New Match',('New Match' not in t) and ('Next match' in t))
    # weather on the greeting (22 Dec): stub location and Open-Meteo
    pw=await b.new_page(viewport={'width':400,'height':860});pw.on('pageerror',lambda e:errs.append(str(e)))
    await pw.add_init_script("""navigator.geolocation.getCurrentPosition=(ok)=>ok({coords:{latitude:52.04,longitude:-0.76}});
      if(navigator.permissions)navigator.permissions.query=()=>Promise.resolve({state:'granted'});
      const F=window.fetch;window.fetch=(u,o)=>String(u).includes('open-meteo')?Promise.resolve({json:()=>Promise.resolve({current:{temperature_2m:7.6,weather_code:61,wind_speed_10m:12.2,is_day:1}})}):F(u,o);""")
    await pw.goto(U+'#home');await pw.evaluate("sessionStorage.removeItem('pcs_wx');localStorage.setItem('mockdb',%s)"%json.dumps(json.dumps(DB)));await pw.reload();await pw.wait_for_timeout(1500)
    wx=await pw.evaluate("(document.querySelector('#dwx')||{}).innerText||''")
    chk('greeting shows the weather here',('8°C' in wx) and ('Rain' in wx) and ('12 mph' in wx),wx)
    await pw.close()
    # Home cards follow the tile colour (22 Dec)
    await pg.evaluate("localStorage.setItem('pcs_theme',JSON.stringify({tile:'#0e1630',txt:'#fdf6e3'}))");await pg.reload();await pg.wait_for_timeout(1000)
    r=await pg.evaluate("(()=>{const c=document.querySelector('#dglance'),d=c.closest('.dc')||c,g=getComputedStyle(d),k=[...document.querySelectorAll('#app .card')].map(e=>getComputedStyle(e).backgroundColor);return [g.backgroundColor,g.color,k]})()")
    chk('at a glance is a light card with normal writing (24 Dec)',r[1]=='rgb(13, 26, 20)' and 'rgb(14, 22, 48)' not in r[0],r[:2])
    nx=await pg.evaluate("[getComputedStyle(document.querySelector('#dnext')).backgroundColor,getComputedStyle(document.querySelector('#dnext')).color]")
    chk('the countdown tile takes the text colour',nx[1]=='rgb(253, 246, 227)',nx)
    chk('every other card takes a light shade too',all(x not in ('rgb(14, 22, 48)','rgb(255, 255, 255)') for x in r[2]),r[2])
    await pg.close()
    print('FAILED:',', '.join(fails) or 'none')
    print('page errors',errs);await b.close()
asyncio.run(main())

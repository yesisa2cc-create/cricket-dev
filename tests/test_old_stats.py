"""Old Statistics (1.32.1-ah34): a club may load figures from before the app only after its six checks. With the preview's switch off, as on the
Dev site and Live: an admin answers five checks, a Master ticks them and opens the import, everyone in the club then sees the figures, an admin
takes a player's name out, and closing it hides everything at once. The fake database has no rules: tests/rulecheck.js covers those."""
import asyncio,json,re
from applib import *
from playwright.async_api import async_playwright
ALL={k:True for k in ['score','stream','squad','fixtures','media','settings','finesSee','finesEdit','availAll','users','clear','juniors','members']}
DB={'club':{'main':{'name':'Milton Keynes CC','short':'MKCC','teams':['1st XI'],'members':[{'id':'m1','name':'Alan Brook','team':'0'}]}},
 'roles':{'admin':{'name':'Admin','o':1,'p':ALL},'captain':{'name':'Captain','o':2,'p':dict(ALL,users=False,clear=False)},'player':{'name':'Player','o':3,'p':{'score':True}}},
 'users':{'u2':{'email':'p@test.com','r':'player'},'uA':{'email':'adm@test.com','r':'admin'},'uC':{'email':'c@test.com','r':'captain'}},
 'clubIndex':{'mkcc':{'name':'Milton Keynes CC','short':'MKCC','by':'u9','status':'active'},'lahore':{'name':'Lahore Test CC','by':'u8','status':'active'}},
 'oldstats':{'lahore':{'ask':dict({k:'Answer kept in the club safe' for k in ['perm','told','u18','agree','law']},country='Pakistan',src='Another app',at=5,by='u8')}}}
fails=[];errs=[]
def chk(n,ok,x=''):
  print(n,bool(ok),'' if ok else x)
  if not ok:fails.append(n)
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=CHROME);pg=await (await b.new_context(viewport={'width':390,'height':844})).new_page();pg.on('pageerror',lambda e:errs.append(str(e)))
    async def who(uid,h,ms=900):
      await pg.goto(U+'#help');await pg.evaluate("u=>{sessionStorage.clear();localStorage.setItem('mocknohist','1');if(u){localStorage.setItem('mockrole','x');sessionStorage.setItem('mockuid',u)}else localStorage.removeItem('mockrole')}",uid)
      return await go(h,ms)
    async def go(h,ms=900):
      await pg.goto(U+h);await pg.reload();await pg.wait_for_timeout(ms);return await pg.inner_text('#app')
    at=lambda:pg.evaluate("location.hash");dbv=lambda:pg.evaluate("JSON.parse(localStorage.getItem('mockdb'))")
    toast=lambda:pg.evaluate("(document.querySelector('#toast,.toast')||{}).textContent||''")
    await pg.goto(U+'#help');await pg.evaluate("d=>{localStorage.clear();localStorage.setItem('mockdb',d)}",json.dumps(DB))
    print('--- before anything is sent')
    for uid in ['u2','uC']:
      t=await who(uid,'#oldstats');chk(uid+' cannot open Old Statistics','Not part of your role' in t,t[:200]);await go('#histimport');chk(uid+' cannot open Club History',await at()=='#stats',await at())
    await who('uA','#histimport');chk('nor can an admin yet',await at()=='#stats',await at())
    t=await go('#oldstats');chk('an admin sees the six checks, and no Master card','Not asked yet' in t and all(w in t for w in ['Written permission','Players told','Under-18s protected','Agreement with Pitch Comedians','Local law checked','Approved by a Master']) and 'For the Master' not in t and 'Lahore' not in t,t[:300])
    await pg.fill('#os_country','Pakistan');await pg.fill('#os_src','Another app');await pg.fill('#os_perm','Board agreed in writing, 1 June');await pg.click('[data-a=ossend]')
    chk('half an answer is not sent','ask' not in (await dbv())['oldstats'].get('mkcc',{}))
    for k in ['told','u18','agree','law']:await pg.fill('#os_'+k,'Done on 1 June, kept by the secretary')
    await pg.click('[data-a=ossend]');await pg.wait_for_timeout(500);t=await pg.inner_text('#app');A=(await dbv())['oldstats']['mkcc']['ask']
    chk('five answers are sent','Waiting for a Master' in t and A['perm'].startswith('Board agreed') and A['by']=='uA' and A['at']>0,t[:200])
    for w in [360,820,1280]:
      await pg.set_viewport_size({'width':w,'height':900});await pg.wait_for_timeout(200);chk('no sideways scroll at %d'%w,await pg.evaluate("document.documentElement.scrollWidth<=innerWidth"))
      await pg.screenshot(path='_build/oldstats_admin_%d.png'%w,full_page=True)
    print('--- the Master')
    t=await who('','#home',1300);chk('Home tells the Master','2 clubs ask to load old statistics' in t and await pg.get_attribute('#waitcard','href')=='#oldstats',t[:300])
    t=await go('#oldstats');chk('sees the answers and every request','For the Master' in t and 'Lahore Test CC' in t and 'both the ECB and the Cherwell' in t,t[-500:])
    await pg.screenshot(path='_build/oldstats_master.png',full_page=True)
    await pg.click('[data-osm=perm]');await pg.fill('#osm_who','ah');await pg.click('[data-a=osdecide][data-v=open]');await pg.wait_for_timeout(300)
    chk('one tick does not open it','ok' not in (await dbv())['oldstats']['mkcc'])
    await pg.fill('#osm_note','Who agreed at the league?');await pg.click('[data-a=osdecide][data-v=save]');await pg.wait_for_timeout(400)
    t=await who('uA','#oldstats');chk('the club sees what is missing','Changes needed' in t and 'Who agreed at the league?' in t and t.count('Confirmed')==1,t[:300])
    await go('#histimport');chk('still shut',await at()=='#stats')
    await go('#oldstats');await pg.fill('#os_perm','Board and league agreed in writing, 2 June');await pg.click('[data-a=ossend]');await pg.wait_for_timeout(500);t=await pg.inner_text('#app')
    chk('a new answer goes back to waiting, with no old ticks','Waiting for a Master' in t and 'Confirmed' not in t,t[:300])
    await who('','#oldstats');chk('and the Master starts again',await pg.evaluate("[...document.querySelectorAll('[data-osm][type=checkbox]')].every(x=>!x.checked)"))
    for k in ['perm','told','u18','agree','law']:await pg.click(f'[data-osm={k}]')
    await pg.click('[data-a=osdecide][data-v=open]');await pg.wait_for_timeout(300);chk('initials are needed','ok' not in (await dbv())['oldstats']['mkcc'] or not (await dbv())['oldstats']['mkcc']['ok']['open'])
    await pg.fill('#osm_who','ah');await pg.click('[data-a=osdecide][data-v=open]');await pg.wait_for_timeout(500);O=(await dbv())['oldstats']['mkcc'];chk('all five and initials open it',O['ok']['open'] is True and O['ok']['ask']==O['ask']['at'] and O['ok']['who']=='ah',O)
    print('--- open')
    await who('u2','#analytics');chk('nothing loaded: a player sees no switch',not await pg.query_selector('[data-a=ansrc]'))
    await who('uC','#histimport');chk('a captain still cannot load files','Not part of your role' in await pg.inner_text('#app'))
    t=await who('uA','#histimport',1200);chk('an admin can','Choose the Files' in t,t[:200])
    await pg.set_input_files('[data-histf]:not([webkitdirectory])',sorted(str(x) for x in (HERE/'fixtures_hist').glob('*.csv')));await pg.wait_for_selector('[data-a=histsave]',timeout=20000)
    await pg.locator('[data-a=histsave]').first.click();await pg.wait_for_timeout(1800);d=await dbv();chk('and saves them',bool(d['hist']['pub']['meta']['hash']))
    P=json.loads(d['hist']['pub']['d']['players']);F=json.loads(d['hist']['club']['full']);pid=next(k for k,v in P.items() if v[1]=='c' and not v[2]);nm=P[pid][0];at0=d['hist']['pub']['meta']['at'];tot=d['hist']['pub']['meta']['tot']
    await who('u2','#analytics',1500);chk('a player starts on app matches, with one switch',await pg.evaluate("document.querySelector('[data-a=ansrc].on').dataset.v")=='app')
    await pg.click('[data-a=ansrc][data-v=hist]');await pg.wait_for_timeout(1500);t=await pg.inner_text('#app');chk('and can see the old figures',f"{tot['runs']:,}" in t and 'test only' not in t,t[:300])
    t=await go('#pl');chk('player pages are open, the name is there',nm in t)
    chk('no Club History in a player\'s menus','Club History' not in await go('#admin') )
    print('--- a player objects')
    await who('uA','#histimport',1500);await pg.fill('#higi',nm+' · '+pid);await pg.click('[data-a=higone]');await pg.wait_for_timeout(1200);d=await dbv()
    chk('the name is gone from what is saved',nm not in json.dumps(d['hist']['pub']['d']['players']) and json.loads(d['hist']['pub']['d']['players'])[pid][0]=='Name removed' and d['oldstats']['mkcc']['gone']=={pid:True})
    chk('totals stay, phones fetch it again',d['hist']['pub']['meta']['tot']==tot and d['hist']['pub']['meta']['at']>at0)
    await pg.set_input_files('[data-histf]:not([webkitdirectory])',sorted(str(x) for x in (HERE/'fixtures_hist').glob('*.csv')));await pg.wait_for_timeout(1500)
    sv=pg.locator('[data-a=histsave]');await sv.first.click();await pg.wait_for_timeout(1500);d=await dbv();chk('loading the files again keeps it out',json.loads(d['hist']['pub']['d']['players'])[pid][0]=='Name removed' and nm not in json.dumps(d['hist']['club']))
    await who('u2','#pl',1500);chk('and off the pages',nm not in await pg.inner_text('#app'))
    print('--- everything deleted and loaded again')
    await who('uA','#histimport',1200);await pg.click('[data-a=oswipe][data-v=ask]');await pg.wait_for_timeout(200)
    bx=await pg.evaluate("[...document.querySelectorAll('#oswipe button')].map(b=>{const r=b.getBoundingClientRect();return [Math.round(r.width),Math.round(r.height)]})");chk('the two delete buttons are the same size',len(bx)==2 and bx[0]==bx[1],bx)
    await pg.click('[data-a=oswipe][data-v=yes]');await pg.wait_for_timeout(500);d=await dbv();chk('deleted, but the list of names taken out stays',not d.get('hist') and d['oldstats']['mkcc']['gone']=={pid:True})
    await pg.set_input_files('[data-histf]:not([webkitdirectory])',sorted(str(x) for x in (HERE/'fixtures_hist').glob('*.csv')));await pg.wait_for_selector('[data-a=histsave]',timeout=20000)
    await pg.locator('[data-a=histsave]').first.click();await pg.wait_for_timeout(1500);d=await dbv();chk('the name is still out after a fresh load',nm not in json.dumps(d['hist']) and json.loads(d['hist']['pub']['d']['players'])[pid][0]=='Name removed')
    await go('#oldstats');await pg.evaluate("window.__authcb(null)");await pg.wait_for_timeout(1500);chk('signing out and in again still shows it open','Open Club History' in await pg.inner_text('#app'))
    print('--- a member who is removed')
    cp="new Promise(r=>{const q=indexedDB.open('pcs_hist',1);q.onupgradeneeded=()=>q.result.createObjectStore('h');q.onsuccess=()=>{const c=q.result.transaction('h').objectStore('h').count();c.onsuccess=()=>{q.result.close();r(c.result)}}})"
    await who('u2','#pl',1500);had=await pg.evaluate(cp);await pg.evaluate("(()=>{const d=JSON.parse(localStorage.mockdb);d.users.u2.r='removed';localStorage.mockdb=JSON.stringify(d)})()");await go('#home',1200)
    chk('no copy of the old statistics stays on their phone',had==1 and await pg.evaluate(cp)==0,had);await pg.evaluate("(()=>{const d=JSON.parse(localStorage.mockdb);d.users.u2.r='player';localStorage.mockdb=JSON.stringify(d)})()")
    print('--- closed again')
    await who('','#oldstats');await pg.click('[data-a=osdecide][data-v=close]');await pg.wait_for_timeout(500);chk('the Master closes it',(await dbv())['oldstats']['mkcc']['ok']['open'] is False)
    await who('u2','#pl');chk('players lose the pages at once',await at()=='#stats')
    chk('and the copy on the phone is removed',await pg.evaluate("new Promise(r=>{const q=indexedDB.open('pcs_hist');q.onerror=()=>r(true);q.onsuccess=()=>{const d=q.result,s=[...d.objectStoreNames];if(!s.length)return r(true);const c=d.transaction(s[0]).objectStore(s[0]).count();c.onsuccess=()=>r(c.result===0)}})"))
    await who('uA','#oldstats');await pg.click('[data-a=oswipe][data-v=ask]');await pg.wait_for_timeout(200);chk('deleting asks first','hist' in await dbv())
    await pg.click('[data-a=oswipe][data-v=yes]');await pg.wait_for_timeout(500);chk('an admin can still delete it all',not (await dbv()).get('hist'))
    await b.close()
  print('FAILED:',fails or 'none');print(errs)
asyncio.run(main())

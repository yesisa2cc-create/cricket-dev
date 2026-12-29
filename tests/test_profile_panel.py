"""My Profile, "Home panel" (1.32.1-ah61, Ahsan's pick): one panel, tiles of one size on iPad and computer, close together on
phones, the Share button (date of birth asked only when missing, never under 18), and membership that nobody else can see."""
import os,sys,asyncio,datetime
from applib import *
from playwright.async_api import async_playwright
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)),'_build'))
ok=[]
def check(n,v,x=''):
  ok.append((n,bool(v)));print('ok ' if v else 'BAD',n,'' if v else x)
Y=str(datetime.date.today().year)
def db(dob='1990-05-05',**k):
  d=club_db(False);d['club']['main']['members'][0]['base']={'asOf':day(-60),'m':'31','inn':'18','no':'4','r':k.get('r','211'),'b':'260','hs':'54','f50':'1','ov':'150.2','br':'719','bw':'22','best':'2/13'}
  p={'first':'Ahsan','last':'Rana','prole':'ar','bat':'rhb','bowl':'ram','pid':'pc-ahs546','bio':'Middle-order bat and medium pacer.'}
  if dob:p['dob']=dob
  p.update(k.get('p',{}));d['profiles']={'u1':p};d['pids']={'pc-ahs546':{'u':'u1','at':1}};d['players']=k.get('players',{});d['matches']={}
  for i,(o,seq) in enumerate([('Banbury',[1,4,0,1,0,2]),('Oxford',[0,0,1,4]),('Bicester',[4,1,0,6,0]),('Chinnor',[1,0,0]),('Tring',[2,1,4,0,1])]):
    m=match('q%d'%i,20,overs(60,seq,(9+7*i%30,31))+[{'k':'inn'}]+overs(50,[1,0,4,0,2],(5+i,20,33+i)),title='2nd XI v '+o,ago=864e5*(7*(i+1)))
    m['teams']=[{'name':'Milton Keynes CC 2nd XI','short':'MKCC','col':'#0b4169','players':['Ahsan Rana']+A[1:10]+['Ben Ford'],'pids':['m1']},{'name':o+' 2nd XI','short':o[:3].upper(),'col':'#7a1f2b','players':B}]
    d['matches']['q%d'%i]=m
  d['memb']={Y:{'m1':{'type':'a','due':120,'paid':40,'at':NOW,'by':'x'}}};d['settings']={'memb':{'fees':[{'id':'a','n':'Adult','a':120}]}}
  return d
G="JSON.parse(localStorage.getItem('mockdb'))"
TILES="[...document.querySelectorAll('.pfgr>.card')].map(c=>{const r=c.getBoundingClientRect();return [Math.round(r.left),Math.round(r.top+scrollY),Math.round(r.width),Math.round(r.height)]})"
OVER="[document.documentElement.scrollWidth-innerWidth,[...document.querySelectorAll('.pfpg *')].filter(e=>!e.children.length&&e.clientWidth>0&&e.scrollWidth>e.clientWidth+1&&getComputedStyle(e).display!='inline'&&!e.closest('svg')).map(e=>e.textContent.slice(0,30))]"
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=CHROME);errs=[]
    async def go(w,h,d,mode='light',v='profile'):
      g=await (await b.new_context(viewport={'width':w,'height':h},color_scheme=mode)).new_page();g.on('pageerror',lambda e:errs.append(str(e)))
      await seed(g,mode=mode,live=False,db=d);await g.evaluate("location.hash='%s'"%v);await g.wait_for_timeout(1100);return g
    # 1. sizes
    worst=dict(r='12247',p={'first':'Christopher','last':'Featherstonehaugh'})
    for n,w,h,cols,mode in [('phone',390,844,0,'light'),('small',320,700,0,'light'),('ipad',820,1180,2,'light'),('ipadwide',1180,820,3,'light'),('computer',1440,900,3,'light'),('big',1920,1080,3,'light'),('phonedark',390,844,0,'dark'),('ipaddark',820,1180,2,'dark')]:
      for k in (['','worst'] if n in('phone','small','ipad','ipadwide') else ['']):
        g=await go(w,h,db(**(worst if k else {})),mode);t=await g.evaluate(TILES);o=await g.evaluate(OVER)
        check(f'{n}{k}: six tiles, nothing cut off',len(t)==6 and o[0]<=0 and not o[1],(t,o))
        if cols:check(f'{n}{k}: every tile the same size, {cols} across',len({x[0] for x in t})==cols and max(x[2] for x in t)-min(x[2] for x in t)<=1 and max(x[3] for x in t)-min(x[3] for x in t)<=1,t)
        else:check(f'{n}{k}: tiles close together',all(0<=y[1]-(x[1]+x[3])<=11 for x,y in zip(t[:3],t[1:4])),t)
        await g.screenshot(path=f'pfp-{n}{k}.png',full_page=True)
        if n=='phone' and not k:print('   phone page height',await g.evaluate("document.documentElement.scrollHeight"))
        await g.context.close()
    # 2. share: date of birth only when missing
    g=await go(390,844,db(dob=''));check('sharing starts off',await g.get_attribute('#pfshb','aria-label')=='Share my profile. Sharing is off' and 'Let people follow me' not in await g.inner_text('.pfpg'))
    await g.click('#pfshb');await g.wait_for_selector('#sh_dob');await g.wait_for_timeout(350);await g.screenshot(path='pfp-share-dob.png')
    await g.click('[data-a=foshare]');check('empty date: asks for it',await g.inner_text('#sh_e')=='Enter your date of birth.')
    await g.fill('#sh_dob','%d-01-01'%(int(Y)-15));await g.click('[data-a=foshare]');d=await g.evaluate(G)
    check('under 18: refused, nothing saved','18 or over' in await g.inner_text('#sh_e') and not d.get('players') and 'dob' not in d['profiles']['u1'] if 'profiles' in d else True)
    await g.fill('#sh_dob','1990-05-05');await g.click('[data-a=foshare]');await g.wait_for_selector('[data-a=pfsend]');d=await g.evaluate(G);q=d.get('players',{}).get('pc-ahs546') or {}
    P=(d.get('clubs',{}).get('mkcc',d))['profiles']['u1']
    check('adult: date saved on the profile, sharing on',P.get('dob')=='1990-05-05' and q.get('n')=='Ahsan Rana',(P,q))
    check('public page holds no date of birth, membership or email',not {'dob','post','email','memb','paid','due'}&set(q),q)
    await g.wait_for_timeout(350);await g.screenshot(path='pfp-share-on.png');check('the button says it is on','is on' in await g.get_attribute('#pfshb','aria-label') and 'on' in (await g.get_attribute('#pfshb','class')).split())
    await g.uncheck('[data-pidshow]');await g.wait_for_timeout(400);check('profile ID hidden from the pop-up, which stays open','hidden' in await g.inner_text('#pf_pid') and await g.query_selector('#pfshare'))
    await g.click('#pfshare a[href^="#fp-"]');await g.wait_for_timeout(900);t=await g.evaluate("document.body.innerText")
    check('the shared page never shows membership',"foplayer" in await g.content() and 'embership' not in await g.inner_text('#foplayer') and '£' not in t,t[:300]);await g.screenshot(path='pfp-public.png',full_page=True)
    await g.evaluate("location.hash='profile'");await g.wait_for_timeout(700);await g.click('#pfshb');await g.click('#pfshare [data-a=foshare]');await g.wait_for_timeout(700);d=await g.evaluate(G)
    check('switched off: page taken down, pop-up closed',not d.get('players',{}).get('pc-ahs546') and not await g.query_selector('#pfshare') and 'is off' in await g.get_attribute('#pfshb','aria-label'))
    await g.click('#pfshb');await g.wait_for_selector('#pfshare');check('date of birth known: not asked again',not await g.query_selector('#sh_dob') and await g.query_selector('[data-a=foshare][data-v="1"]'))
    await g.keyboard.press('Escape')
    # 3. under 18 on the profile already
    g=await go(390,844,db(dob='%d-01-01'%(int(Y)-15)));await g.click('#pfshb');await g.wait_for_selector('#pfshare');check('under 18: no way to share','aged 18 or over' in await g.inner_text('#pfshare') and not await g.query_selector('[data-a=foshare]'))
    # 4. membership: own profile only
    g=await go(820,1180,db());t=await g.inner_text('#pfmemb');check('own membership shown, marked private','£80 to pay' in t and 'Private' in t,t)
    await g.click('.pfh [data-a=pftab][data-v=ed]');await g.wait_for_timeout(300);check('pencil opens Edit',await g.query_selector('#pf_first') and await g.get_attribute('.pfh [data-v=ed]','aria-pressed')=='true');await g.screenshot(path='pfp-edit.png',full_page=True)
    d=db();d['users']['u2']={'email':'x@test.com','r':'player','mid':'m1','name':'Ahsan Rana'};d['profiles']['u2']=dict(d['profiles']['u1'],pid='pc-ahs999')
    g=await go(820,1180,d,v='profile-u2');t=await g.inner_text('.pfpg');T=await g.evaluate(TILES)
    check('someone else\'s profile: no membership, juniors or share button',len(T)==4 and 'embership' not in t and '£' not in t and not await g.query_selector('#pfshb'),(T,t[:200]))
    # 5. faults found in the review of ah61 (1.32.1-ah62)
    check('admin: the player\'s page can still be made a favourite',await g.query_selector('.ptop .fstar'))
    d['profiles']['u2']['hid']=True;g=await go(390,844,d,v='profile-u2');check('admin: a hidden ID can be read but not sent',await g.evaluate("document.querySelector('#pf_pid').tagName")=='SPAN' and 'pc-ahs999' in await g.inner_text('#pf_pid'))
    g=await go(320,700,db());check('small phone: Back is there',await g.is_visible('.ptop [data-a=navback]') and (await g.evaluate(OVER))[0]<=0)
    t=await g.inner_text('.see');check('not sharing is about the public, the club still sees figures','Not public' in t and 'club can still see' in t,t)
    d=db();d['users']['u1'].pop('mid',None);g=await go(820,1180,d);T=await g.evaluate(TILES);check('no squad name: My Juniors is there, tiles the same size',await g.query_selector('#pfjun') and len(T)==2 and T[0][2:]==T[1][2:],T)
    g=await go(390,844,db());await g.click('.pfh [data-v=ed]');await g.fill('#pf_dob','1991-06-06');await g.click('#pfshb');await g.click('[data-a=foshare][data-v="1"]');await g.wait_for_selector('[data-a=pfsend]');await g.click('#pfshare [data-a=foshare]');await g.wait_for_timeout(500)
    check('a date of birth not saved yet is kept',await g.input_value('#pf_dob')=='1991-06-06');check('closing the pop-up goes back to Share',await g.evaluate("document.activeElement.id")=='pfshb')
    g=await go(390,844,db(dob='%d-01-01'%(int(Y)-15)));await g.click('#pfshb');check('under 18: can still hide their ID',await g.wait_for_selector('[data-pidshow]') and not await g.query_selector('[data-a=foshare]'))
    d=db(players={'pc-ahs546':{'n':'Ahsan Rana','adult':True,'clubs':{'mkcc':'m1','other':'z9'},'at':1}});g=await go(390,844,d);await g.evaluate("localStorage.setItem('mockdenyread','^(players|clubs/mkcc/memb|memb)/')");await g.reload();await g.wait_for_timeout(1500)
    check('could not read: does not say sharing is off','not known' in await g.get_attribute('#pfshb','aria-label') and 'Not public' not in await g.inner_text('.see'));check('membership that can\'t be read says so','Could not be loaded' in await g.inner_text('#pfmemb'))
    await g.click('#pfshb');await g.wait_for_selector('#pfshare');check('and offers Try again, not Turn on',await g.query_selector('#pfshare [data-a=pfshare]') and not await g.query_selector('[data-a=foshare]'))
    await g.evaluate("localStorage.removeItem('mockdenyread')");await g.click('#pfshare [data-a=pfshare]');check('then finds it is on',await g.wait_for_selector('[data-a=pfsend]'))
    g=await go(390,844,db());await g.evaluate("window.FO_MS=700");await g.click('#pfshb');await g.wait_for_selector('[data-a=foshare]');await g.evaluate("__net(false)");await g.click('[data-a=foshare]');await g.wait_for_timeout(1600);t=await g.evaluate("document.body.innerText")
    check('signal lost while sharing: it says so and stops waiting','No answer yet' in t or 'No signal' in t,t[-300:])
    print('FAILED:',[k for k,v in ok if not v] or 'none');print('page errors',errs);await b.close()
asyncio.run(main())

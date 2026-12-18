"""Player profile (1.32.1-ah9): a player fills in their details, picks playing role and styles,
adds a photo, and gets a profile id pc-<3 letters><3 digits>. Admins see it from Users; other players can't."""
import asyncio,json,os,pathlib,re,base64
from playwright.async_api import async_playwright
HERE=pathlib.Path(__file__).resolve().parent
U=(HERE/'_build'/'index.html').as_uri()
CHROME=os.environ.get('CHROME','/usr/bin/google-chrome')
os.chdir(HERE/'_build')
mem=[{'id':'m%d'%i,'name':n,'role':'Batter','team':'0'} for i,n in enumerate(['Ali Khan','Ben Ford','Cal Dunn'])]
PK=['score','stream','squad','fixtures','media','settings','finesSee','finesEdit','availAll','users','clear']
base={'club':{'main':{'name':'Milton Keynes CC','short':'MKCC','teams':['1st XI','2nd XI'],'members':mem}},
 'roles':{'admin':{'name':'Admin','o':1,'p':{k:True for k in PK}},'captain':{'name':'Captain','o':2,'p':dict({k:True for k in PK},users=False,clear=False)},'player':{'name':'Player','o':3,'p':dict({k:False for k in PK},score=True,stream=True,finesSee=True)}},
 'users':{'ua':{'email':'adm@test.com','r':'admin'},'u1':{'email':'me@test.com','r':'player','mid':'m0','at':1734500000000}}}
# 2x2 red PNG for the photo upload
PNG=base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAIAAAACCAIAAAD91JpzAAAAFklEQVR4nGP8z8DAwMDAxMDAwMDAAAANHQEDasKb6QAAAABJRU5ErkJggg==')
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=CHROME)
    pg=await b.new_page(viewport={'width':400,'height':900});errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    dbv=lambda: pg.evaluate("JSON.parse(localStorage.getItem('mockdb'))")
    async def boot(d,r='x',uid='u1',email='me@test.com',h='#profile'):
      await pg.goto(U+'#home');await pg.evaluate("localStorage.clear();sessionStorage.clear()")
      await pg.evaluate("localStorage.setItem('mockdb',%s);localStorage.setItem('mockrole',%s);sessionStorage.setItem('mockuid',%s);sessionStorage.setItem('mockemail',%s)"%(json.dumps(json.dumps(d)),json.dumps(r),json.dumps(uid),json.dumps(email)))
      await pg.goto(U+h);await pg.reload();await pg.wait_for_timeout(900)
    # 1. player opens their profile
    await boot(base)
    txt=await pg.evaluate("document.body.innerText")
    print('nav has Profile',await pg.evaluate("[...document.querySelectorAll('nav a')].some(a=>a.textContent==='Profile')"))
    print('club card shows club, role, squad name',all(x in txt for x in ['Milton Keynes CC','Player','Ali Khan']))
    print('no id before saving',"Profile id comes when the first name is saved" in txt,'| name filled from squad name',await pg.input_value('#pf_first'),await pg.input_value('#pf_last'))
    print('bowling options',await pg.evaluate("[...document.querySelectorAll('#pf_bowl optgroup')].map(g=>g.label+': '+[...g.children].map(o=>o.textContent).join(', '))"))
    # empty first name is refused
    await pg.fill('#pf_first','');await pg.click('[data-a=profsave]');await pg.wait_for_timeout(300)
    print('needs first name',await pg.inner_text('#pf_msg'))
    await pg.fill('#pf_first','Ahsan');await pg.fill('#pf_last','Hussain');await pg.fill('#pf_dob','1992-03-14')
    await pg.select_option('#pf_gender','m');await pg.fill('#pf_post','mk93ep')
    await pg.select_option('#pf_prole','ar');await pg.select_option('#pf_bat','lhb');await pg.select_option('#pf_bowl','lao')
    await pg.fill('#pf_post','zz');await pg.click('[data-a=profsave]');await pg.wait_for_timeout(300)
    print('bad postcode refused',await pg.inner_text('#pf_msg'))
    await pg.fill('#pf_post','mk93ep');await pg.click('[data-a=profsave]');await pg.wait_for_timeout(600)
    d=await dbv();P=d['profiles']['u1'];pid=P.get('pid','')
    print('saved',{k:P.get(k) for k in ['first','last','dob','gender','post','prole','bat','bowl']})
    print('profile id',pid,'format ok',bool(re.fullmatch(r'pc-ahs\d{3}',pid)),'| reserved for me',d.get('pids',{}).get(pid,{}).get('u')=='u1')
    print('after first save shows overview',await pg.evaluate("document.querySelector('[data-a=pftab].pri').dataset.v"))
    print('header shows id and bio',await pg.inner_text('#pf_pid'),'|',await pg.evaluate("[...document.querySelectorAll('.card')][0].innerText.split('\\n').slice(1,4).join(' / ')"))
    print('no squad stats yet',await pg.evaluate("document.body.innerText.includes('No scored matches')||document.body.innerText.includes('0 matches scored')"))
    # hide / show profile id
    await pg.uncheck('[data-pidshow]');await pg.wait_for_timeout(400)
    print('id hidden',(await dbv())['profiles']['u1'].get('hid'),await pg.inner_text('#pf_pid'))
    await pg.check('[data-pidshow]');await pg.wait_for_timeout(400)
    print('id shown again',(await dbv())['profiles']['u1'].get('hid'),await pg.inner_text('#pf_pid'))
    await pg.click('[data-a=pftab][data-v=ed]');await pg.wait_for_timeout(200)
    # photo
    await pg.set_input_files('[data-pphoto=u1]',files=[{'name':'me.png','mimeType':'image/png','buffer':PNG}]);await pg.wait_for_timeout(800)
    ph=(await dbv())['profiles']['u1'].get('photo','')
    print('photo saved',ph[:15],len(ph)>50,'| details kept',(await dbv())['profiles']['u1'].get('pid')==pid)
    await pg.screenshot(path='profile_player.png',full_page=True)
    # id stays the same when the name changes
    await pg.fill('#pf_first','Ahmed');await pg.click('[data-a=profsave]');await pg.wait_for_timeout(500)
    print('id unchanged after rename',(await dbv())['profiles']['u1']['pid']==pid)
    # id clash: every other stem number taken except one -> picks a free one
    d=await dbv();taken={('pc-ben%03d'%i):{'u':'zz','at':1} for i in range(1000) if i!=417};d['pids'].update(taken)
    d['users']['u2']={'email':'ben@test.com','r':'player','mid':'m1'}
    await boot(d,uid='u2',email='ben@test.com')
    print('new player opens on Edit',await pg.evaluate("document.querySelector('[data-a=pftab].pri').dataset.v"))
    print('name filled from squad name',await pg.input_value('#pf_first'),await pg.input_value('#pf_last'))
    await pg.fill('#pf_first','Ben');await pg.click('[data-a=profsave]');await pg.wait_for_timeout(2500)
    print('clash avoided',(await dbv())['profiles'].get('u2',{}).get('pid'),'(only pc-ben417 was free)')
    # another player can't open someone else's profile
    await pg.goto(U+'#profile-u1');await pg.wait_for_timeout(400)
    print('player blocked from others',await pg.evaluate("document.body.innerText.includes('Not part of your role')"))
    # 2. admin sees ids on Users and can open and edit a profile
    d=await dbv();await boot(d,uid='ua',email='adm@test.com',h='#users')
    t=await pg.evaluate("document.body.innerText");print('users page shows id',pid in t,'| profile button',await pg.evaluate("[...document.querySelectorAll('a[href^=\"#profile-\"]')].map(a=>a.textContent)"))
    await pg.click('a[href="#profile-u1"]');await pg.wait_for_timeout(500);await pg.click('[data-a=pftab][data-v=ed]');await pg.wait_for_timeout(200)
    print('admin sees details',await pg.input_value('#pf_dob'),await pg.input_value('#pf_post'),await pg.input_value('#pf_bowl'))
    await pg.fill('#pf_last','Hussain-Khan');await pg.click('[data-a=profsave]');await pg.wait_for_timeout(500)
    P=(await dbv())['profiles']['u1'];print('admin edit saved',P['last'],'| id kept',P['pid']==pid,'| photo kept',P.get('photo','')[:10])
    await pg.screenshot(path='profile_admin.png',full_page=True)
    print('page errors',errs)
    await b.close()
asyncio.run(main())

"""One photo (1.32.1-ai7): the career card and the linked player's profile share one picture.
Changing it on the profile updates the card, and changing or removing it on the card updates the profile."""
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
import zlib,struct
def png(col,n=40):  # plain-Python solid-colour PNG (no Pillow on the GitHub runner)
  raw=b''.join(b'\x00'+bytes(col)*n for _ in range(n))
  ch=lambda t,d:struct.pack('>I',len(d))+t+d+struct.pack('>I',zlib.crc32(t+d)&0xffffffff)
  return b'\x89PNG\r\n\x1a\n'+ch(b'IHDR',struct.pack('>IIBBBBB',n,n,8,2,0,0,0))+ch(b'IDAT',zlib.compress(raw))+ch(b'IEND',b'')
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=CHROME)
    pg=await b.new_page(viewport={'width':400,'height':900});errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    dbv=lambda: pg.evaluate("JSON.parse(localStorage.getItem('mockdb'))")
    async def boot(d,r='x',uid='u1',email='me@test.com',h='#profile'):
      await pg.goto(U+'#home');await pg.evaluate("localStorage.clear();sessionStorage.clear()")
      await pg.evaluate("localStorage.setItem('mockdb',%s);"%json.dumps(json.dumps(d))+("localStorage.setItem('mockrole',%s);"%json.dumps(r) if r else '')+"sessionStorage.setItem('mockuid',%s);sessionStorage.setItem('mockemail',%s)"%(json.dumps(uid),json.dumps(email)))
      await pg.goto(U+h);await pg.reload();await pg.wait_for_timeout(1000)
    card=lambda d:((d.get('cards') or {}).get('m0') or {}).get('photo')
    prof=lambda d:((d.get('profiles') or {}).get('u1') or {}).get('photo')
    # 1. player adds a photo on their profile -> card gets the same photo
    await boot(base)
    await pg.click('[data-a=pftab][data-v=ed]');await pg.wait_for_timeout(300)
    note=await pg.evaluate("document.body.innerText.includes('The same photo is used on your career card')")
    await pg.set_input_files('[data-pphoto=u1]',files=[{'name':'red.png','mimeType':'image/png','buffer':png((200,0,0))}]);await pg.wait_for_timeout(1200)
    d=await dbv();print('profile note',note,'| profile photo set',bool(prof(d)),'| card photo set',bool(card(d)),'| same picture',prof(d)==card(d))
    # 2. admin changes it on the card -> profile follows
    adm=await dbv();adm['users']['ua']=adm['users'].get('ua',{'email':'adm@test.com','r':'admin'})
    await boot(adm,r='x',uid='ua',email='adm@test.com',h='#club')
    await pg.click('[data-a=cardedit][data-v=m0]');await pg.wait_for_timeout(400)
    print('card note',await pg.evaluate("document.body.innerText.includes('The same photo is used on the player')"))
    await pg.goto(U+'#users');await pg.wait_for_timeout(800);await pg.goto(U+'#club');await pg.wait_for_timeout(500)
    await pg.click('[data-a=cardedit][data-v=m0]');await pg.wait_for_timeout(400)
    await pg.set_input_files('[data-cphoto=m0]',files=[{'name':'blue.png','mimeType':'image/png','buffer':png((0,0,200))}]);await pg.wait_for_timeout(1500)
    d=await dbv();print('card changed',card(d)!=None and card(d)!=prof(adm),'| profile follows the card',prof(d)==card(d))
    # 3. the player sees the new photo on their profile straight away
    await boot(d)
    src=await pg.evaluate("(document.querySelector('.card img')||{}).src||''")
    print('player profile shows the card photo',src==card(d))
    # 4. removing on the card removes both
    await boot(d,r='x',uid='ua',email='adm@test.com',h='#users');await pg.goto(U+'#club');await pg.wait_for_timeout(600)
    await pg.click('[data-a=cardedit][data-v=m0]');await pg.wait_for_timeout(400);await pg.click('[data-a=cphotodel][data-v=m0]');await pg.wait_for_timeout(1000)
    d=await dbv();print('removed from card',not card(d),'| removed from profile',not prof(d))
    # 5. removing on the profile removes both
    await boot(d);await pg.click('[data-a=pftab][data-v=ed]');await pg.wait_for_timeout(300)
    await pg.set_input_files('[data-pphoto=u1]',files=[{'name':'g.png','mimeType':'image/png','buffer':png((0,160,0))}]);await pg.wait_for_timeout(1200)
    await pg.click('[data-a=pphotodel]');await pg.wait_for_timeout(1000)
    d=await dbv();print('profile remove clears both',not prof(d) and not card(d))
    # 6. an older profile photo is copied onto a card that has none
    d['profiles']['u1']['photo']='data:image/png;base64,'+base64.b64encode(png((9,9,9))).decode();d.pop('cards',None)
    await boot(d);await pg.wait_for_timeout(800)
    d2=await dbv();print('old profile photo copied to the card',card(d2)==d['profiles']['u1']['photo'])
    await pg.screenshot(path='one_photo.png',full_page=True)
    print('page errors',errs)
    await b.close()
asyncio.run(main())

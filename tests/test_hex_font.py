"""Hex colour entry, modern font and crest circle (1.32.1-ah16): every colour picker gets a hex box,
typing a code sets the picker and saves through its usual handler; the app uses Inter for text;
the player card shows the club crest on a white circle."""
import asyncio,json,os,pathlib
from playwright.async_api import async_playwright
HERE=pathlib.Path(__file__).resolve().parent
U=(HERE/'_build'/'index.html').as_uri()
CHROME=os.environ.get('CHROME','/usr/bin/google-chrome')
os.chdir(HERE/'_build')
PK=['score','stream','squad','fixtures','media','settings','finesSee','finesEdit','availAll','users','clear']
ROLES={'admin':{'name':'Admin','o':1,'p':{k:True for k in PK}},'player':{'name':'Player','o':3,'p':dict({k:False for k in PK},score=True)}}
ok=[]
def check(name,cond,extra=''):ok.append((name,bool(cond)));print(('PASS ' if cond else 'FAIL ')+name+(' | '+str(extra) if extra else ''))
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=CHROME)
    pg=await b.new_page(viewport={'width':400,'height':900});errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    dbv=lambda: pg.evaluate("JSON.parse(localStorage.getItem('mockdb'))")
    async def boot(d,uid,email,h):
      await pg.goto(U+'#home');await pg.evaluate("localStorage.clear();sessionStorage.clear()")
      await pg.evaluate("localStorage.setItem('mockdb',%s);localStorage.setItem('mockrole','x');localStorage.setItem('mockclubs','1');sessionStorage.setItem('mockuid',%s);sessionStorage.setItem('mockemail',%s)"%(
        json.dumps(json.dumps(d)),json.dumps(uid),json.dumps(email)))
      await pg.goto(U+h);await pg.reload();await pg.wait_for_timeout(1100)
    mk={'settings':{'master':True},'clubIndex':{'mkcc':{'name':'Milton Keynes CC','short':'MKCC','by':'uO','status':'active','at':1,'cid':'cl-mkc123'}},'cids':{'cl-mkc123':{'c':'mkcc','at':1}},'members':{'ua':{'c':'mkcc'}},
        'clubs':{'mkcc':{'roles':ROLES,'users':{'ua':{'email':'adm@test.com','r':'admin','name':'Ahsan Rana'}},'club':{'main':{'name':'Milton Keynes CC','short':'MKCC','teams':['1st XI'],'members':[]}},
          'profile':{'pub':{'c1':'#0b4169','c2':'#f2b705','grounds':[{'n':'Stantonbury','post':'MK14 6BN'}]}},'profiles':{'ua':{'first':'Ahsan','last':'Rana','pid':'pc-ahs123','prole':'ar','at':1}}}}}
    # 1. club colours: hex box beside each picker, typing a code saves it
    await boot(mk,'ua','adm@test.com','#clubprofile')
    await pg.click('[data-a=cptab][data-v=id]');await pg.wait_for_timeout(300)
    n=await pg.evaluate("[...document.querySelectorAll('input[type=color]')].map(c=>!!c.parentNode.querySelector('.hexin'))")
    check('club colour pickers each have a hex box',len(n)>=2 and all(n),n)
    check('hex box shows the current colour',await pg.evaluate("document.querySelector('#cp_c1').parentNode.querySelector('.hexin').value")=='#0B4169')
    hx='#cp_c1 ~ .hexin'
    await pg.fill(hx,'zz12');await pg.wait_for_timeout(100)
    check('bad code is marked',await pg.evaluate("document.querySelector('#cp_c1 ~ .hexin').classList.contains('bad')"))
    await pg.fill(hx,'7a1f2b');await pg.wait_for_timeout(100)
    check('typing a code sets the picker',await pg.evaluate("document.querySelector('#cp_c1').value")=='#7a1f2b')
    await pg.fill('#cp_c2 ~ .hexin','#FFF');await pg.press('#cp_c2 ~ .hexin','Tab');await pg.wait_for_timeout(100)
    check('3-digit code expanded on leaving the box',await pg.evaluate("[document.querySelector('#cp_c2').value,document.querySelector('#cp_c2 ~ .hexin').value]")==['#ffffff','#FFFFFF'])
    await pg.click('[data-a=cpsave]');await pg.wait_for_timeout(900)
    pub=(await dbv())['clubs']['mkcc']['profile']['pub']
    check('club colours saved from the hex boxes',pub.get('c1')=='#7a1f2b' and pub.get('c2')=='#ffffff',(pub.get('c1'),pub.get('c2')))
    # 2. app colours page (picker without an id)
    await pg.goto(U+'#colours');await pg.wait_for_timeout(500)
    await pg.fill('[data-th=top] ~ .hexin','#123456');await pg.wait_for_timeout(200)
    th=await pg.evaluate("JSON.parse(localStorage.getItem('pcs_theme')||'{}')")
    check('app top bar colour set from hex box',th.get('top')=='#123456',th)
    await pg.evaluate("document.querySelector('[data-th=bg]').value='#abcdef';document.querySelector('[data-th=bg]').dispatchEvent(new Event('input',{bubbles:true}))")
    check('using the picker updates the hex box',await pg.evaluate("document.querySelector('[data-th=bg] ~ .hexin').value")=='#ABCDEF')
    await pg.screenshot(path='hex_colours.png')
    # 3. font and crest circle
    await pg.evaluate("localStorage.removeItem('pcs_theme')")
    await pg.goto(U+'#profile');await pg.wait_for_timeout(900)
    f=await pg.evaluate("[getComputedStyle(document.body).fontFamily,getComputedStyle(document.querySelector('button')).fontFamily,getComputedStyle(document.querySelector('.pfh .nm')).fontFamily]")
    check('Inter used for text, buttons and the card name',all(x.startswith('Inter') for x in f),f)
    cr=await pg.evaluate("(()=>{const w=document.querySelector('.pfh .crw');if(!w)return null;const s=getComputedStyle(w);return [s.backgroundColor,s.borderRadius,w.getBoundingClientRect().width]})()")
    check('club crest sits on a white circle',cr and cr[0]=='rgb(255, 255, 255)' and cr[1]=='50%' and cr[2]>=38,cr)
    el=await pg.query_selector('.pfh');await el.screenshot(path='profile_card_ah16.png')
    print('page errors',errs)
    print('FAILED:',[k for k,v in ok if not v] or 'none')
    await b.close()
asyncio.run(main())

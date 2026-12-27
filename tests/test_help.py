"""Help page and profile menu (1.32.1-ah17): FAQs, an App map (spider) and What's new for players and admins;
the round picture menu at the right of the top bar and the Account Settings page.
The map is built from the menus (SECS), so every menu page must appear on it; the newest
"What's new" line must carry the footer's version, so each update keeps Help current."""
import asyncio,json,os,pathlib,re
from playwright.async_api import async_playwright
HERE=pathlib.Path(__file__).resolve().parent
U=(HERE/'_build'/'index.html').as_uri()
CHROME=os.environ.get('CHROME','/usr/bin/google-chrome')
os.chdir(HERE/'_build')
mem=[{'id':'m%d'%i,'name':n,'role':'Batter','team':'0'} for i,n in enumerate(['Ali Khan','Ben Ford','Cal Dunn'])]
PK=['score','stream','squad','fixtures','media','settings','finesSee','finesEdit','availAll','users','clear','juniors','members']
base={'club':{'main':{'name':'Milton Keynes CC','short':'MKCC','teams':['1st XI','2nd XI'],'members':mem}},
 'roles':{'admin':{'name':'Admin','o':1,'p':{k:True for k in PK}},'player':{'name':'Player','o':3,'p':dict({k:False for k in PK})}}}
async def main():
  fails=[]
  def check(name,ok,extra=''):
    print(name,ok,extra)
    if not ok:fails.append(name)
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=CHROME)
    pg=await b.new_page(viewport={'width':400,'height':900});errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    async def as_role(r,me=None,prof=None):
      d=json.loads(json.dumps(base));d['users']={}
      if me is not None:d['users']['u1']=me
      if prof:d['profiles']={'u1':prof}
      await pg.goto(U+'#home');await pg.evaluate("localStorage.clear();sessionStorage.clear()")
      await pg.evaluate("localStorage.setItem('mockdb',%s)"%json.dumps(json.dumps(d)))
      if r!='master':await pg.evaluate("localStorage.setItem('mockrole','x')")
      await pg.reload();await pg.wait_for_timeout(900)
    async def go(x):
      await pg.evaluate("location.hash=%s"%json.dumps(x));await pg.wait_for_timeout(350)
    nav="[...document.querySelectorAll('nav > a')].map(a=>a.textContent+(a.classList.contains('cur')?'*':'')).join(',')"
    nodes="[...document.querySelectorAll('svg.spd[role=img] g.hn:not(.hub)')].map(g=>g.getAttribute('aria-label')+':'+g.classList[1])"
    faqs="document.querySelectorAll('#help details.hfaq').length"
    async def click_node(v):
      await pg.click('svg.spd g[data-v=\"%s\"]'%v);await pg.wait_for_timeout(300)

    await as_role('master')
    t=await pg.evaluate("document.body.innerText")
    # picture menu: initials without a photo, items with icons, sign out
    check('top bar has no Profile or Help tabs',not await pg.evaluate("[...document.querySelectorAll('nav > a')].some(a=>['Profile','Help'].includes(a.textContent))"))
    av=await pg.evaluate("(()=>{const s=document.querySelector('nav details.avw summary .avp');return s?[s.tagName,s.textContent]:null})()")
    check('round picture shows initials when there is no photo',av is not None and av[0]=='SPAN' and len(av[1])>=1,av)
    await pg.click('nav details.avw summary');await pg.wait_for_timeout(200)
    items=await pg.evaluate("[...document.querySelectorAll('.avdd a, .avdd button')].map(x=>x.innerText.split('\\n')[0]+(x.querySelector('svg.ico')?'+icon':''))")
    check('menu lists profile, settings, following, clubs, juniors, Help, privacy and sign out, each with an icon',items[:7]+items[-1:]==['My Profile+icon','Account Settings+icon','Following+icon','My Clubs+icon','My Juniors+icon','Help+icon','Privacy Notice+icon','Sign out+icon'] and all(x.endswith('+icon') for x in items),items)
    await pg.screenshot(path='help_avatar_menu.png')
    await pg.mouse.click(20,40);await pg.wait_for_timeout(150)   # above the Me sheet (1.32.1-ah20 made the sheet taller)
    check('tapping elsewhere closes the menu',await pg.evaluate("!document.querySelector('details.avw[open]')"))
    await go('#account')
    check('Account Settings page',await pg.evaluate("!!document.querySelector('#account [data-a=acpw]')&&!!document.querySelector('#account [data-a=signout]')"))
    check('picture menu marked on its pages',await pg.evaluate("!!document.querySelector('summary.avb.cur')"))
    await pg.screenshot(path='help_account.png',full_page=True)
    await go('#home')
    check('home has a Help tile and footer link',await pg.evaluate("!!document.querySelector('.hubt[href=\"#help\"]')&&!!document.querySelector('p.sm a[href=\"#help\"]')"))
    await go('#help')
    check('Help opens on the FAQs',await pg.evaluate(faqs)>=12 and await pg.evaluate("!document.querySelector('svg.spd g.hub')"))
    check('master sees both tabs',await pg.evaluate("document.querySelectorAll('[data-a=helptab]').length")==2)
    await pg.click('[data-a=helpsec][data-v=map]');await pg.wait_for_timeout(300)
    check('App map section has the spider and a key',await pg.evaluate("!!document.querySelector('svg.spd g.hub')&&document.querySelectorAll('.hkey').length==5"))
    br=await pg.evaluate(nodes);print('admin branches',br)
    check('admin map has every section plus You, Watch and Behind the Scenes',[x.split(':')[0] for x in br]==['Match Centre','Media','Analytics','Admin','You','Watch and Share','Behind the Scenes'])
    await pg.screenshot(path='help_admin_map.png',full_page=True)
    # every menu page is on the map (the map builds itself from SECS)
    secs=await pg.evaluate("HELPMAP.secs()")
    miss=[]
    async def whole():
      if await pg.evaluate("!!document.querySelector('button[data-a=helpnode]')"):
        await pg.click('button[data-a=helpnode]');await pg.wait_for_timeout(300)
    for sid,labels in secs:
      await whole();await click_node(sid)
      got=[x.split(':')[0] for x in await pg.evaluate(nodes)]
      miss+=[l for l in labels if l not in got]
    check('every menu page appears on the admin map',not miss,miss)
    await whole();await click_node('mc')
    await pg.screenshot(path='help_branch.png',full_page=True)
    lst=await pg.evaluate("[...document.querySelectorAll('#help .hli')].map(x=>x.innerText.replace(/\\s+/g,' '))")
    check('branch list shows what each page needs',any('Needs: Score matches and nets' in x for x in lst),lst[:2])
    await click_node('fixtures')
    check('tapping a page on the map opens it',await pg.evaluate("location.hash")=='#fixtures')
    await go('#help');await whole();await pg.click('[data-a=helptab][data-v=pl]');await pg.wait_for_timeout(200);await pg.click('[data-a=helpsec][data-v=map]');await pg.wait_for_timeout(300)
    br=[x.split(':')[0] for x in await pg.evaluate(nodes)];print('players branches (as master)',br)
    check('players map leaves out Admin and Behind the Scenes',not({'Admin','Behind the Scenes'}&set(br)) and 'You' in br)
    await click_node('mc');got=[x.split(':')[0] for x in await pg.evaluate(nodes)]
    check('players map shows only pages anyone can open',('New Match' not in got) and ('Availability' in got),got)
    await pg.click('[data-a=helpsec][data-v=faq]');await pg.wait_for_timeout(250)
    check('players FAQs',await pg.evaluate(faqs)>=10)
    await pg.click('[data-a=helpsec][data-v=new]');await pg.wait_for_timeout(250)
    hn=await pg.evaluate("document.getElementById('help').innerText");check("What's new section (newest 12, bold words shown as bold)",hn.count('1.32.1-')==12 and '<b>' not in hn)
    # What's new carries the build number in the footer
    ver=re.search(r'Version (\S+) ·',t).group(1)
    top=await pg.evaluate("HELPMAP.newest()")
    check("newest What's new line is this version",top==ver,(top,ver))

    PNG='data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=='
    await as_role('player',{'email':'me@test.com','r':'player','mid':'m1'},{'first':'Ali','last':'Khan','photo':PNG})
    await pg.wait_for_timeout(400)
    check('a profile photo replaces the initials',await pg.evaluate("(()=>{const s=document.querySelector('nav details.avw summary .avp');return !!s&&s.tagName==='IMG'})()"))
    await go('#help');await pg.click('[data-a=helpsec][data-v=map]');await pg.wait_for_timeout(250)
    check('player sees no admin tab',await pg.evaluate("document.querySelectorAll('[data-a=helptab]').length")==0)
    br=[x.split(':')[0] for x in await pg.evaluate(nodes)];print('player branches',br)
    check('player map has no Admin branch',('Admin' not in br) and ('Match Centre' in br))
    await click_node('you');lk=await pg.evaluate("[...document.querySelectorAll('#help .hli a.btn')].map(a=>a.getAttribute('href'))")
    check('You branch links to profile and juniors','#profile' in lk and '#myjuniors' in lk,lk)
    await pg.screenshot(path='help_player.png',full_page=True)
    await b.close()
  print('FAILED:',', '.join(fails) or 'none')
  print(errs)
asyncio.run(main())

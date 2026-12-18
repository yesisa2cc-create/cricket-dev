import asyncio,json,os,pathlib,datetime
from playwright.async_api import async_playwright
HERE=pathlib.Path(__file__).resolve().parent
U=(HERE/'_build'/'index.html').as_uri()
CHROME=os.environ.get('CHROME','/usr/bin/google-chrome')
os.chdir(HERE/'_build')
sat=(datetime.date.today()+datetime.timedelta(days=3)).isoformat()
mem=[{'id':'m%d'%i,'name':n,'role':'Batter','team':'0'} for i,n in enumerate(['Ali Khan','Ben Ford','Cal Dunn'])]
PK=['score','stream','squad','fixtures','media','settings','finesSee','finesEdit','availAll','users','clear']
base={'club':{'main':{'name':'Milton Keynes CC','short':'MKCC','teams':['1st XI','2nd XI'],'members':mem}},
 'fixtures':{'f1':{'date':sat,'time':'12:30','team':'1st XI','venue':'Home','opp':'Chinnor 1'}},
 'roles':{'admin':{'name':'Admin','o':1,'p':{k:True for k in PK}},'captain':{'name':'Captain','o':2,'p':dict({k:True for k in PK},users=False,clear=False)},'player':{'name':'Player','o':3,'p':dict({k:False for k in PK},score=True,stream=True,finesSee=True)},'rt':{'name':'Treasurer','o':11,'p':dict({k:False for k in PK},finesSee=True,finesEdit=True)}},
 'users':{'ua':{'email':'adm@test.com','r':'admin'},'uc':{'email':'cap@test.com','r':'captain'},'up':{'email':'pl@test.com','r':'player','mid':'m2'},
          'uold':{'email':'oldscorer@test.com','ok':True},'un':{'email':'new@test.com','req':True,'at':5}}}
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=CHROME)
    pg=await b.new_page(viewport={'width':420,'height':900});errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    async def as_role(r,me=None,noroles=False):
      d=json.loads(json.dumps(base))
      if noroles:d.pop('roles')
      if me is not None:d['users']['u1']=me
      await pg.goto(U+'#home');await pg.evaluate("localStorage.clear()")
      await pg.wait_for_timeout(400);await pg.evaluate("localStorage.clear();localStorage.setItem('mockdb',%s)"%json.dumps(json.dumps(d)))
      if r!='master':await pg.evaluate("localStorage.setItem('mockrole','x')")
      await pg.reload();await pg.wait_for_timeout(800)
    dbv=lambda: pg.evaluate("JSON.parse(localStorage.getItem('mockdb'))")
    nav="[...document.querySelectorAll('nav a')].map(a=>a.textContent).join(',')"
    foot="([...document.querySelectorAll('p')].map(x=>x.innerText).find(t=>t.includes('Version'))||'').replace(/·.*Signed in as/,'')"
    async def ok(h):
      await pg.goto(U+h);await pg.wait_for_timeout(250);return not await pg.evaluate("document.body.innerText.includes('Not part of your role')")
    # master with no roles in DB -> seeds defaults
    await as_role('master',None,noroles=True);await pg.wait_for_timeout(400)
    print('seeded roles',sorted((await dbv()).get('roles',{}).keys()))
    for r,me in [('master',None),('admin',{'email':'me@test.com','r':'admin'}),('captain',{'email':'me@test.com','r':'captain'}),('player',{'email':'me@test.com','r':'player','mid':'m1'}),('treasurer (custom)',{'email':'me@test.com','r':'rt'}),('legacy scorer',{'email':'me@test.com','ok':True})]:
      await as_role(r,me)
      res={h:await ok(h) for h in ['#users','#roles','#cleardata','#club','#sponsors','#new','#stream','#fines','#avail','#players']}
      await pg.goto(U+'#home');await pg.wait_for_timeout(300)
      print(r,'|',await pg.evaluate(foot),'| nav:',await pg.evaluate(nav));print('   allowed',[k for k,v in res.items() if v],'blocked',[k for k,v in res.items() if not v])
    # master: roles page
    await as_role('master');await pg.goto(U+'#roles');await pg.wait_for_timeout(500)
    print('role buttons',await pg.evaluate("[...document.querySelectorAll('[data-a=rolesel]')].map(b=>b.textContent)"))
    await pg.click('[data-a=rolesel][data-v=admin]');await pg.wait_for_timeout(200)
    print('admin users box locked',await pg.evaluate("document.querySelector('[data-rperm=admin][data-k=users]').disabled"))
    await pg.click('[data-a=rolesel][data-v=player]');await pg.wait_for_timeout(200)
    await pg.screenshot(path='roles_page_master.png',full_page=True)
    await pg.click('[data-rperm=player][data-k=fixtures]');await pg.wait_for_timeout(300)
    print('player can now edit fixtures',(await dbv())['roles']['player']['p']['fixtures'])
    await pg.fill('#rnew','Scorer');await pg.select_option('#rcopy','player');await pg.click('[data-a=roleadd]');await pg.wait_for_timeout(400)
    R=(await dbv())['roles'];sid=[k for k,v in R.items() if v['name']=='Scorer'][0];print('new role',R[sid]['name'],[k for k,v in R[sid]['p'].items() if v])
    await pg.fill('[data-rname=%s]'%sid,'Match scorer');await pg.press('[data-rname=%s]'%sid,'Tab');await pg.wait_for_timeout(300)
    print('renamed',(await dbv())['roles'][sid]['name'])
    await pg.click('[data-a=rolesel][data-v=rt]');await pg.wait_for_timeout(200)
    await pg.click('[data-a=roledel][data-v=rt]');await pg.wait_for_timeout(200)
    print('delete in-use role blocked',('rt' in (await dbv())['roles']))
    await pg.click('[data-a=rolesel][data-v=%s]'%sid);await pg.wait_for_timeout(200);await pg.click('[data-a=roledel][data-v=%s]'%sid);await pg.wait_for_timeout(300);await pg.click('[data-a=roledel][data-v=%s]'%sid);await pg.wait_for_timeout(300)
    print('deleted unused role',not (await dbv())['roles'].get(sid))
    # users page approve with role dropdown
    await pg.goto(U+'#users');await pg.wait_for_timeout(400)
    print('users sections',await pg.evaluate("[...document.querySelectorAll('h3')].map(h=>h.textContent)"))
    await pg.select_option('[data-uappr=un]','rt');await pg.click('[data-a=userappr][data-k=un]');await pg.wait_for_timeout(300)
    print('approved as treasurer',(await dbv())['users']['un'])
    # admin restrictions
    await as_role('admin',{'email':'me@test.com','r':'admin'});await pg.goto(U+'#users');await pg.wait_for_timeout(400)
    print('admin role options',await pg.evaluate("[...document.querySelectorAll('[data-urole=uc] option')].map(o=>o.value)"),'| admin row locked',await pg.evaluate("document.body.innerText.includes('Only the Master can change people')"))
    await pg.goto(U+'#roles');await pg.wait_for_timeout(400)
    await pg.click('[data-a=rolesel][data-v=admin]');await pg.wait_for_timeout(200)
    a1=await pg.evaluate("[...document.querySelectorAll('[data-rperm=admin]')].every(c=>c.disabled)")
    await pg.click('[data-a=rolesel][data-v=captain]');await pg.wait_for_timeout(200)
    print('admin: admin role locked',a1,'| captain users box disabled',await pg.evaluate("document.querySelector('[data-rperm=captain][data-k=users]').disabled"),'| captain score editable',await pg.evaluate("!document.querySelector('[data-rperm=captain][data-k=score]').disabled"))
    await pg.screenshot(path='roles_page_admin.png',full_page=True)
    await as_role('removed',{'email':'me@test.com','r':'removed','ok':False});print('removed screen',await pg.evaluate("document.body.innerText.includes('Access removed')"))
    await as_role('deleted role',{'email':'me@test.com','r':'rgone'});print('deleted-role user waits',await pg.evaluate("document.body.innerText.includes('Waiting for approval')"))
    print(errs);await b.close()
asyncio.run(main())

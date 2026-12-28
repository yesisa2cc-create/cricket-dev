"""Report, block and terms (1.32.1-ah47): report a player, a club page and a tournament; who it goes to; block and unblock; the Reports page
for a club admin and a Master (photo down, shut out, let back in, dealt with, deleted after 12 months); shut out people see only that; the terms
are accepted once before the first upload or save; the word filter; and the complaints address shows on Dev only."""
import asyncio,json,os,pathlib,sys,time
from playwright.async_api import async_playwright
U='file://'+str(pathlib.Path(__file__).parent/'_build'/'index.html');CHROME=os.environ.get('CHROME','/usr/bin/google-chrome');SHOTS=os.environ.get('SHOTS','')
PIC='data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=='
ALL=['score','stream','squad','fixtures','media','settings','finesSee','finesEdit','availAll','users','clear','juniors','members']
NOW=int(time.time()*1000);DAY=86400000
def ball(b,s,o,r=0):return {'k':'ball','b':r,'s':s,'ns':1,'bo':o}
def db():
  pl=['Sam Khan','Bob Ray']+['P%d'%i for i in range(9)];return {'clubIndex':{'mkcc':{'name':'Milton Keynes CC','short':'MKCC','by':'own','status':'active','cid':'cl-mkc123'},'bcc':{'name':'Bletchley CC','short':'BCC','by':'x','status':'active'}},
  'members':{u:{'c':'mkcc'} for u in ('u1','ua','up','ub')},
  'reports':{},'clubs':{'bcc':{'cards':{'b1':{'photo':PIC}},'users':{'ux':{'email':'x@b.org','r':'player','mid':'b1'}},'profiles':{'ux':{'first':'Xan','photo':PIC}}},
  'mkcc':{'club':{'main':{'name':'Milton Keynes CC','short':'MKCC','teams':['1st XI','2nd XI'],'members':[{'id':'m1','name':'Sam Khan','role':'Batter','team':'0'},{'id':'m2','name':'Bob Ray','role':'Bowler','team':'0'},{'id':'m3','name':'Ann Admin','role':'Batter','team':'0'}]}},
   'cards':{'m1':{'photo':PIC},'m2':{'photo':PIC}},'profile':{'pub':{'bio':'Friendly club','crest':PIC,'grounds':[{'n':'Main','post':'MK9 3EP'}]}},
   'profiles':{'ub':{'first':'Sam','last':'Khan','photo':PIC,'pid':'pc-sam123'},'up':{'first':'Bob','last':'Ray','pid':'pc-bob123'}},
   'tournaments':{'tour1':{'id':'tour1','name':'Summer Cup','teams':[{'id':'ta','name':'A','short':'A'},{'id':'tb','name':'B','short':'B'}],'overs':20}},
   'roles':{'admin':{'name':'Admin','o':1,'p':{k:True for k in ALL}},'player':{'name':'Player','o':3,'p':{'score':True}}},
   'users':{'ua':{'email':'ann@x.org','name':'Ann','r':'admin','mid':'m3','at':2},'up':{'email':'bob@x.org','name':'Bob','r':'player','mid':'m2','at':2},'ub':{'email':'sam@x.org','name':'Sam','r':'player','mid':'m1','at':2}},
   'matches':{'g1':{'id':'g1','title':'League','created':NOW-DAY,'overs':20,'batFirst':0,'toss':{'w':0,'el':'bat'},'teams':[{'name':'Milton Keynes CC','short':'MKCC','players':pl,'pids':['m1','m2']+['']*9,'club':True},{'name':'Olney','short':'OLN','players':['O%d'%i for i in range(11)]}],
     'ev':[{'k':'open','s':0,'ns':1,'bo':0}]+[{'k':'ball','r':1} for _ in range(4)]}}}}}
async def main():
  fails=[];errs=[]
  def check(n,c,x=''):
    print(('PASS ' if c else 'FAIL ')+n,'' if c else x)
    if not c:fails.append(n)
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=CHROME)
    async def page(uid='up',d=None,h='#home',dev=True,terms=False,out=False,size=(390,800),ls=None):
      c=await b.new_context(viewport={'width':size[0],'height':size[1]});g=await c.new_page();g.set_default_timeout(8000);g.on('pageerror',lambda e:errs.append(str(e)+' '+str(getattr(e,'stack',''))[:400]))
      if dev:await g.add_init_script("window.APP_ENV='dev'")
      await g.goto(U+'#privacy');await g.evaluate("([d,u,r,t,o,l])=>{localStorage.clear();sessionStorage.clear();localStorage.setItem('mockclubs','1');localStorage.setItem('mockdb',d);if(r)localStorage.setItem('mockrole','x');if(t)localStorage.setItem('mockterms','1');if(o)sessionStorage.setItem('mockout','1');sessionStorage.setItem('mockuid',u);sessionStorage.setItem('mockemail',u+'@x.org');for(const k in l)localStorage.setItem(k,l[k])}",[json.dumps(d or db()),uid,uid!='u1',terms,out,ls or {}])
      await g.goto('about:blank');await g.goto(U+h);await g.wait_for_timeout(700);return g
    data=lambda g:g.evaluate("JSON.parse(localStorage.getItem('mockdb'))")
    txt=lambda g,s='#app':g.evaluate("s=>(document.querySelector(s)||{innerText:''}).innerText",s)
    go=lambda g,h:g.evaluate("h=>{location.hash=h}",h)
    async def shot(g,n):
      if SHOTS:await g.screenshot(path=os.path.join(SHOTS,n+'.png'))
    async def tap(g,s,twice=False):
      for _ in range(2 if twice else 1):await g.click(s);await g.wait_for_timeout(250)
    has=lambda g,s:g.evaluate("s=>!!document.querySelector(s)",s)
    # 1. a player reports another player
    g=await page(h='#player-m1');await g.wait_for_selector('.rbbar');w=await g.evaluate("[...document.querySelectorAll('.rbbar button')].map(x=>[x.innerText.trim(),Math.round(x.offsetWidth),x.offsetHeight].join())")
    check('a player page has Report and Block, the same size',len(w)==2 and w[0].startswith('Report') and w[1].startswith('Block') and w[0].split(',')[1:]==w[1].split(',')[1:],w);await g.evaluate("document.querySelector('.rbbar').scrollIntoView()");await shot(g,'bar')
    await tap(g,'[data-a=rbrep]');t=await txt(g,'.rbdlg');check('the report box says where it goes and what to do about a child',not [x for x in ['Pitch Comedians team','don\'t see who sent it','safeguarding officer','999'] if x not in t],t);await shot(g,'report')
    await tap(g,'[data-a=rbsend]');check('it asks what is wrong first','Choose what is wrong' in await txt(g,'#rb_msg') and not (await data(g))['reports'])
    await g.select_option('#rb_why','photo');await g.fill('#rb_note','Not <b>him</b>');await tap(g,'[data-a=rbsend]');d=await data(g);r=list(d['reports']['mkcc'].values());k=list(d['reports']['mkcc'])[0]
    check('saved for the club, without the sender in it',len(r)==1 and r[0]['t']=='m1' and r[0]['why']=='photo' and r[0]['st']=='open' and 'up' not in json.dumps(r[0]),r)
    check('the sender is kept apart',d['reporters']['mkcc'][k]['u']=='up' and d['reporters']['mkcc'][k]['e']=='up@x.org')
    check('it offers to block them too','Thank you' in await txt(g,'.rbdlg') and await has(g,'[data-a=bldo]'));await shot(g,'sent')
    # 2. block, from there
    await tap(g,'[data-a=bldo]');check('blocked: the page and photo go',await has(g,'#blcard') and not await has(g,'.itiles') and not await g.evaluate("[...document.images].some(x=>x.src.startsWith('data:image/png'))"));check('saved for them only',(await data(g))['blocks']=={'up':{'mkcc~m1':(await data(g))['blocks']['up']['mkcc~m1']}})
    await shot(g,'blocked');await go(g,'#players');await g.wait_for_timeout(300);t=await g.evaluate("[...document.querySelectorAll('table.lt a')].map(x=>x.innerText).join()");check('and they leave the players list','Bob Ray' in t and 'Sam Khan' not in t,t)
    await g.reload();await g.wait_for_timeout(600);await go(g,'#account');await g.wait_for_selector('#bllist');check('still blocked after a reload, and listed in Account Settings','Sam Khan' in await txt(g,'#bllist'));await shot(g,'account')
    await tap(g,'#bllist [data-a=blun]');await go(g,'#player-m1');await g.wait_for_selector('.rbbar');check('unblocked',not await has(g,'#blcard') and not (await data(g)).get('blocks',{}).get('up',{}).get('mkcc~m1'))
    await go(g,'#player-m2');await g.wait_for_timeout(300);check('nothing to report or block on your own page',not await has(g,'.rbbar'))
    # 3. kept from the club; the club page; a tournament
    await go(g,'#player-m1');await g.wait_for_selector('.rbbar');await tap(g,'[data-a=rbrep]');await g.select_option('#rb_why','junior');await g.check('#rb_team');await tap(g,'[data-a=rbsend]');check('kept from the club: only the team gets it',[x['t'] for x in (await data(g))['reports']['_team'].values()]==['m1'])
    await tap(g,'[data-a=rbx]');await go(g,'#clubprofile');await g.wait_for_selector('.rbbar');check('the club page has Report but no Block',not await has(g,'[data-a=blask]'));await tap(g,'[data-a=rbrep]');check('it says the club will not get it','not to the club' in await txt(g,'.rbdlg'))
    await g.select_option('#rb_why','copy');await tap(g,'[data-a=rbsend]');check('a report about the club goes to the team',sorted(x['k'] for x in (await data(g))['reports']['_team'].values())==['club','player'])
    await tap(g,'[data-a=rbx]');await go(g,'#tour-tour1');await g.wait_for_selector('.rbbar');await tap(g,'[data-a=rbrep]');await g.select_option('#rb_why','other');await tap(g,'[data-a=rbsend]');d=await data(g);check('a tournament can be reported','tour' in [x['k'] for x in d['reports']['mkcc'].values()])
    check('Escape closes the box',await g.evaluate("()=>{document.dispatchEvent(new KeyboardEvent('keydown',{key:'Escape'}));return !document.querySelector('#rbov')}"));await go(g,'#reports');await g.wait_for_timeout(250);check('players have no Reports page',not await has(g,'#reports'))
    # 4. refused by the database: says so, keeps what was typed
    g=await page(h='#player-m1',ls={'mockdenywrite':'^reports'});await g.wait_for_selector('.rbbar');await tap(g,'[data-a=rbrep]');await g.select_option('#rb_why','fake');await g.fill('#rb_note','hello');await tap(g,'[data-a=rbsend]');check('not sent: says so and keeps the words','Could not send' in await txt(g,'#rb_msg') and await g.input_value('#rb_note')=='hello')
    # 5. the club's admin
    base=dict(d);base['reports']['mkcc']['rself']={'k':'player','t':'m3','n':'Ann Admin','c':'mkcc','why':'other','at':NOW,'st':'open'};base['reports']['mkcc']['rjr']={'k':'player','t':'m2','n':'Bob Ray','c':'mkcc','why':'junior','at':NOW+5,'st':'open'}
    g=await page('ua',base);check('Home counts them, not the one about themselves','3 reports to look at' in await txt(g,'#repcard'),await txt(g,'#repcard'));await shot(g,'home')
    await go(g,'#reports');await g.wait_for_selector('.rbcard');t=await txt(g,'#reports');first=await g.evaluate("document.querySelector('.rbcard').className")
    check('under-18s first; no sender, no team reports, none about themselves','jr' in first and 'up@x.org' not in t and 'Sent by' not in t and 'Ann Admin' not in t and await g.evaluate("document.querySelectorAll('.rbcard').length")==3,t)
    check('what people type cannot run as code',await g.evaluate("!document.querySelector('.rbcard p b b')") and '<b>him</b>' in t);check('shutting out is for Masters only',not await has(g,'[data-a=repban]'));await shot(g,'admin')
    s='[data-rep="%s"] '%k;await tap(g,s+'[data-a=repphoto]');check('Remove photo needs a second tap',bool((await data(g))['clubs']['mkcc']['cards']['m1'].get('photo')))
    await tap(g,s+'[data-a=repphoto]');d=await data(g);check('the photo goes from the card and the profile, nothing else does',not d['clubs']['mkcc']['cards']['m1'].get('photo') and not d['clubs']['mkcc']['profiles']['ub'].get('photo') and d['clubs']['mkcc']['profiles']['ub']['pid']=='pc-sam123' and d['clubs']['mkcc']['cards']['m2'].get('photo'))
    await tap(g,s+'[data-a=repdone]');r=(await data(g))['reports']['mkcc'][k];check('dealt with: by whom and what was done',r['st']=='done' and r['doneBy']=='ua' and 'Ann Admin' not in json.dumps(r) and 'by you' in await g.evaluate("document.querySelector('#reports').textContent") and r['act']=='photo removed',r);check('it moves under Dealt with','Dealt with (1)' in await txt(g,'#reports'))
    await g.click('#reports details summary');await tap(g,s+'[data-a=repre]');check('it can be opened again',(await data(g))['reports']['mkcc'][k]['st']=='open')
    # 6. a Master: every club, who sent it, crest down, shut out, let back in, old ones deleted
    base=await data(g);base['reports']['bcc']={'rb':{'k':'player','t':'b1','n':'Xan Other','c':'bcc','why':'sexual','at':NOW,'st':'open'},'rold':{'k':'player','t':'b1','n':'Old One','c':'bcc','why':'other','at':NOW-500*DAY,'st':'done','doneAt':NOW-400*DAY},'rnew':{'k':'player','t':'b1','n':'New One','c':'bcc','why':'other','at':NOW-500*DAY,'st':'done','doneAt':NOW-300*DAY}};base['reporters']['bcc']={'rold':{'u':'up','at':1}}
    g=await page('u1',base);await go(g,'#reports');await g.wait_for_selector('.rbcard');await g.wait_for_timeout(400);t=await txt(g,'#reports');check('a Master sees every club and who sent it','Bletchley CC' in t and 'Sent by up@x.org' in t and 'can\'t see this one' in t);await shot(g,'master')
    d=await data(g);check('deleted 12 months after it was dealt with, with the sender',not d['reports']['bcc'].get('rold') and not d['reporters'].get('bcc',{}).get('rold') and d['reports']['bcc'].get('rnew'))
    s='[data-rep="rb"] ';await tap(g,s+'[data-a=repphoto]',True);d=await data(g);check('a photo in another club comes down too',not d['clubs']['bcc']['cards']['b1'].get('photo') and not d['clubs']['bcc']['profiles']['ux'].get('photo'))
    c=[i for i,x in d['reports']['_team'].items() if x['k']=='club'][0];await tap(g,f'[data-rep="{c}"] [data-a=repcrest]',True);q=(await data(g))['clubs']['mkcc']['profile']['pub'];check('crest and bio come down, the rest of the club page stays',not q.get('crest') and not q.get('bio') and q['grounds'])
    await tap(g,s+'[data-a=repban]',True);d=await data(g);check('shut out, and listed',d['banned']['ux']['why']=='sexual' and 'Shut out of the app (1)' in await txt(g,'#reports'),d.get('banned'))
    bd=json.loads(json.dumps(d));bd['banned']['up']={'n':'Bob','at':1};await tap(g,'[data-a=repunban]',True);check('let back in',not (await data(g)).get('banned',{}).get('ux'))
    g=await page('up',bd,'#matches');check('someone shut out sees only that, and where to complain',"You can't use the app" in await txt(g) and 'pitchcomedians@gmail.com' in await txt(g) and not await has(g,'nav a'));await shot(g,'banned');await go(g,'#terms');await g.wait_for_timeout(200);check('they can still read the terms',await has(g,'#terms'))
    # 7. terms: once, before the first save or upload; scoring is never held up
    f={'name':'a.png','mimeType':'image/png','buffer':__import__('base64').b64decode(PIC.split(',')[1])}
    g=await page(h='#profile',terms=True);await tap(g,'[data-a=pftab][data-v=ed]');await g.set_input_files('input[data-pphoto]',f);await g.wait_for_selector('.rbdlg');await shot(g,'terms_ask');await tap(g,'.rbdlg button[data-a=rbx]');await g.wait_for_timeout(300);check('not accepted: no photo',not (await data(g))['clubs']['mkcc']['profiles']['up'].get('photo') and not (await data(g)).get('terms'))
    await g.set_input_files('input[data-pphoto]',f);await g.wait_for_selector('.rbdlg');await tap(g,'[data-a=tmok]');await g.wait_for_timeout(700);d=await data(g);check('accepted: saved, and the photo carries on',d['terms']['up']['v']==1 and d['clubs']['mkcc']['profiles']['up'].get('photo'),d.get('terms'))
    await go(g,'#home');await go(g,'#profile');await g.wait_for_timeout(200);await tap(g,'[data-a=pftab][data-v=ed]');await g.fill('#pf_first','Fucker');await tap(g,'[data-a=profsave]');check('asked only once; a bad word is refused',not await has(g,'#rbov') and "don't allow" in await txt(g,'#pf_msg'))
    await g.fill('#pf_first','Shital');await tap(g,'[data-a=profsave]');check('a real name that looks like one is fine',(await data(g))['clubs']['mkcc']['profiles']['up']['first']=='Shital')
    g=await page(h='#profile',terms=True,ls={'mockdenywrite':'^terms'});await tap(g,'[data-a=pftab][data-v=ed]');await tap(g,'[data-a=profsave]');await tap(g,'[data-a=tmok]');await g.reload();await g.wait_for_timeout(600);check('the database could not be reached: the phone remembers',await g.evaluate("TM.v")==1)
    g=await page(h='#new',terms=True);check('starting a match does not ask',not await g.evaluate("(()=>{document.querySelector('#nf button[type=submit],#nf .pri').click();return !!document.querySelector('#rbov')})()"))
    R=await g.evaluate("[['Pakistan','Pakeer','Scunthorpe','Dikshit','Cockburn','Mishit XI','1st XI','Sussex'].filter(rude),['sh1t','PAKI','F\\u00fccking','nigga'].filter(x=>!rude(x))]");check('the word filter: whole words, also with numbers or accents',R==[[],[]],R)
    # 8. signed out: a public tournament, by email; the address is for Dev only
    g=await page('u9',h='?tour=tour1',out=True);await g.wait_for_selector('.rbbar');check('signed out: no Block',not await has(g,'[data-a=blask]'));await tap(g,'[data-a=rbrep]');m=await g.evaluate("document.querySelector('.rbdlg a[href^=mailto]').href");check('signed out: an email with the page filled in',m.startswith('mailto:pitchcomedians@gmail.com?') and 'Summer%20Cup' in m,m)
    g=await page('u9',h='#terms',out=True);check('the terms open signed out, with the address on Dev','pitchcomedians@gmail.com' in await txt(g) and 'no tolerance' in await txt(g));await shot(g,'terms')
    g=await page('u9',h='#terms',out=True,dev=False);t=await txt(g);await go(g,'#signup-join');await g.wait_for_selector('#lterms');check('never on Live',"@gmail" not in t+await txt(g) and 'Speak to your club' in t)
    g=await page('u9',h='?tour=tour1',out=True,dev=False);await g.wait_for_selector('.rbbar');await tap(g,'[data-a=rbrep]');check('Live with no address yet: asks them to sign in',not await has(g,'.rbdlg a[href^=mailto]') and await has(g,'.rbdlg a[href="#signin"]'))
    # 8b. people others follow (ah40): a club's player and one without a club, reported, blocked, photo taken off, shut out
    fd=db();fd['clubIndex']['mkcc']['fol']=True;fd['pids']={'pc-sam123':{'u':'ub','c':'mkcc','at':1},'pc-zed123':{'u':'uz','at':1}};fd['people']={'uz':{'first':'Zed','pid':'pc-zed123','photo':PIC}}
    fd['players']={'pc-sam123':{'n':'Sam Khan','adult':True,'at':1,'clubs':{'mkcc':'m1'}},'pc-zed123':{'n':'Zed Solo','adult':True,'at':1}};fd['playerpics']={'pc-sam123':PIC,'pc-zed123':PIC}
    g=await page('up',fd,'#fc-mkcc');await g.wait_for_selector('.rbbar');check('a club people follow can be reported, not blocked',not await has(g,'[data-a=blask]'));check('its players to follow are listed','Sam Khan' in await txt(g))
    await go(g,'#fp-pc-zed123');await g.wait_for_selector('.rbbar');await tap(g,'[data-a=rbrep]');check('a player without a club: only the team hears of it','club' not in (await txt(g,'.rbdlg')).split("What's wrong")[0] and not await has(g,'#rb_team'));await g.select_option('#rb_why','photo');await tap(g,'[data-a=rbsend]');d=await data(g);q=list(d['reports'].get('_team',{}).values());check('saved with the profile id',len(q)==1 and q[0]['c']=='_' and q[0]['t']=='pc-zed123',q)
    await tap(g,'[data-a=bldo]');check('blocked: page and photo go',await has(g,'#blcard') and not await has(g,'#foplayer'));await go(g,'#find');await g.wait_for_selector('#fo_p .fori');t=await txt(g,'#fo_p');check('and they leave Find','Sam Khan' in t and 'Zed' not in t,t)
    await go(g,'#fp-pc-sam123');await g.wait_for_selector('.rbbar');await tap(g,'[data-a=blask]');await tap(g,'[data-a=bldo]');await go(g,'#player-m1');await g.wait_for_timeout(300);check('blocking the page people follow blocks the club page too',await has(g,'#blcard'))
    d['reports']['mkcc']={'rs':{'k':'player','t':'m1','n':'Sam Khan','c':'mkcc','why':'photo','at':1,'st':'open'}};g=await page('u1',d,'#reports');await g.wait_for_selector('.rbcard');z=list(d['reports']['_team'])[0]
    await tap(g,'[data-rep="rs"] [data-a=repphoto]',True);await tap(g,f'[data-rep="{z}"] [data-a=repphoto]',True);q=await data(g);check('Remove photo also clears the page people follow',not (q.get('playerpics') or {}).get('pc-sam123') and not (q.get('playerpics') or {}).get('pc-zed123') and not q['people']['uz'].get('photo') and not q['clubs']['mkcc']['profiles']['ub'].get('photo'),q.get('playerpics'))
    await tap(g,f'[data-rep="{z}"] [data-a=repban]',True);q=await data(g);check('shut out without a club: the login, and the page people follow goes',q['banned'].get('uz') and not q['players'].get('pc-zed123') and q['players'].get('pc-sam123'),q.get('banned'))
    g=await page('uz',q,'#home');check('they see only that they are shut out',"You can't use the app" in await txt(g));await go(g,'#delete');await g.wait_for_timeout(400);check('they can still delete their account',"You can't use the app" not in await txt(g))
    # 9. fits a small phone, an iPad and a computer
    for z in ((360,640),(820,1106),(1440,780)):
      g=await page('ua',base,'#reports',size=z);await g.wait_for_selector('.rbcard');o=await g.evaluate("document.documentElement.scrollWidth-innerWidth");await shot(g,'admin_%d'%z[0]);await go(g,'#player-m1');await g.wait_for_selector('.rbbar');await tap(g,'[data-a=rbrep]');q=await g.evaluate("(()=>{const r=document.querySelector('.rbdlg').getBoundingClientRect();return r.top>=0&&r.bottom<=innerHeight+1&&r.right<=innerWidth})()");check('%d x %d: nothing off the side, the report box fits'%z,o<=0 and q,(o,q))
    await b.close()
  print('FAILED:',fails or 'none');print('page errors',errs);sys.exit(1 if fails or errs else 0)
asyncio.run(main())

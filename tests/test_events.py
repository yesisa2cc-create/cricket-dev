"""Club events (1.32.1-ah72): adding nets that repeat, changing and cancelling one or all, answers and notes, "I'm away" dates, the event page,
picking and publishing a team, the team picture and text, starting the match with it, the register and its download, the calendar file and link,
and what a player can and can't do. The sender's side is in push_unit.mjs, the rules in rulecheck.js."""
import asyncio,csv,datetime,io,json,os
from applib import CHROME,HERE,U,NOW,day
from playwright.async_api import async_playwright
os.chdir(HERE/'_build')
fails=[]
def chk(n,ok,x=''):
  print(n,bool(ok),'' if ok else str(x)[:700])
  if not ok:fails.append(n)
N=['Ahsan Rana','Ben Ford','Cam Shah','Dan Lee','Eve Cole','Finn Roy','Gus Nash','Hal Bell','Ian Dar','Jo King','Kai Moss','Lou Hunt','Mo Webb','Sam Hill']
def db(role='player'):
  return {'club':{'main':{'name':'Milton Keynes CC','short':'MKCC','teams':['1st XI','2nd XI'],'members':[{'id':'m%d'%i,'name':n,'team':'1' if i in (12,13) else '0'} for i,n in enumerate(N,1)]}},
   'roles':{'player':{'name':'Player','o':3,'p':{}},'captain':{'name':'Captain','o':2,'p':{'availAll':True,'fixtures':True}}},
   'users':{'u1':{'email':'me@test.com','r':role,'mid':'m1'}},'jflags':{'j1':{'g':'gx','mid':'m14','name':False,'stream':False,'photo':False}},
   'fixtures':{'f1':{'date':day(5),'time':'13:00','team':'1st XI','venue':'Home','opp':'Bicester'},'f2':{'date':day(5),'time':'13:00','team':'2nd XI','venue':'Away','opp':'Banbury'}},
   'avail':{'f1':{**{'m%d'%i:{'v':'yes','at':1} for i in range(2,12)},'m3':{'v':'yes','at':1,'n':'can only bat'},'m12':{'v':'no','at':1}}},
   'events':{'n1':{'k':'nets','title':'Winter nets','date':day(2),'time':'18:00','meet':'17:45','place':'Bletchley Leisure Centre','who':'all','at':1,'by':'x'},'s2':{'k':'training','title':'Seconds only','date':day(3),'who':'1','at':1,'by':'x'},'j1':{'k':'training','title':'Colts','date':day(3),'who':'jun','at':1,'by':'x'},'past':{'k':'nets','title':'Last nets','date':day(-3),'who':'all','at':1,'by':'x'}}}
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=CHROME);errs=[]
    async def page(d,h,role='x',**ls):
      c=await b.new_context(viewport={'width':400,'height':860},accept_downloads=True);g=await c.new_page();g.set_default_timeout(6000);g.on('pageerror',lambda e:errs.append(str(e)))
      await g.goto(U+'#home');await g.evaluate("([d,r,l])=>{localStorage.clear();localStorage.setItem('mockdb',d);localStorage.setItem('mockrole',r);for(const k in l)localStorage.setItem(k,l[k])}",[json.dumps(d),role,ls])
      await g.goto(U+h);await g.reload();await g.wait_for_timeout(900);return g
    DB=lambda g,path:g.evaluate("p=>p.split('/').reduce((o,k)=>o==null?null:o[k]??null,JSON.parse(localStorage.getItem('mockdb')))",path)
    txt=lambda g:g.evaluate("document.querySelector('#app').innerText")
    async def go(g,h):await g.evaluate("h=>location.hash=h",h);await g.wait_for_timeout(450)
    async def tap(g,s,n=1):
      for _ in range(n):await g.click(s);await g.wait_for_timeout(350)
    # ---- an admin adds nets every week
    g=await page(db(),'#events','master');t=await txt(g)
    chk('one list: matches come from Fixtures by themselves, with the events','MKCC 1st XI v Bicester' in t and 'Winter nets' in t and 'Colts' in t,t)
    await tap(g,'[data-a=cenew]');await g.fill('#ce_title','Indoor nets');await g.fill('#ce_date',day(1));await g.fill('#ce_meet','19:00');await tap(g,'[data-a=cesave]')
    chk('a meet time after the start is refused','meet time' in await g.inner_text('#ce_msg'))
    await g.fill('#ce_meet','17:30');await g.fill('#ce_place','MK Centre');await g.select_option('#ce_rep','7');await g.fill('#ce_until',day(22));await tap(g,'[data-a=cesave]')
    E=lambda g:g.evaluate("Object.entries(JSON.parse(localStorage.mockdb).events).filter(([,e])=>e&&e.title==='Indoor nets').sort((a,b)=>a[1].date<b[1].date?-1:1)")
    L=await E(g);chk('every week until the last date: 4, one record each',[e['date'] for _,e in L]==[day(1),day(8),day(15),day(22)] and len({e['sid'] for _,e in L})==1 and '@' not in json.dumps(L),L)
    # ---- change one, then the rest
    await go(g,'event-'+L[1][0]);await tap(g,'[data-a=ceedit]');await g.fill('#ce_place','Sports hall');await tap(g,'[data-a=cesave]')
    L=await E(g);chk('only this one',[e['place'] for _,e in L]==['MK Centre','Sports hall','MK Centre','MK Centre'],L)
    await go(g,'event-'+L[2][0]);await tap(g,'[data-a=ceedit]');await g.select_option('#ce_scope','all');await g.fill('#ce_date',day(16));await g.fill('#ce_until',day(29));await tap(g,'[data-a=cesave]')
    L=await E(g);chk('this one and all after it move a day, and a later end date adds weeks',[e['date'] for _,e in L]==[day(1),day(8),day(16),day(23),day(30)] or [e['date'] for _,e in L]==[day(1),day(8),day(16),day(23)],[e['date'] for _,e in L])
    chk('moved ones ask again',[bool(e.get('mv')) for _,e in L][:4]==[False,False,True,True])
    await go(g,'event-'+L[0][0]);await tap(g,'[data-a=ceedit]');await tap(g,'[data-a=ceoff]');chk('cancel needs two taps',not (await E(g))[0][1].get('off'));await tap(g,'[data-a=ceoff]')
    L=await E(g);chk('one week cancelled, still in the list',[bool(e.get('off')) for _,e in L][:3]==[True,False,False] and 'Cancelled' in await txt(g))
    await tap(g,'[data-a=ceedit]');await g.select_option('#ce_scope','all');await tap(g,'[data-a=cedel]',2);chk('delete this and all after',await E(g)==[],await E(g))
    # ---- meet time for a match; only members' data
    await go(g,'event-f1');await tap(g,'[data-a=ceedit]');await g.fill('#ce_meet','12:00');await g.fill('#ce_place','Campbell Park');await tap(g,'[data-a=cesave]')
    x=await DB(g,'events/f1');t=await txt(g);chk('meet time and place on a match, beside the fixture',x['k']=='match' and x['meet']=='12:00' and 'Campbell Park' in t and await DB(g,'fixtures/f1/meet') is None,x)
    # ---- pick the team
    t=await g.inner_text('#cepick');chk('picker: answers and notes, best first',t.index('Ben Ford')<t.index('Lou Hunt') and 'can only bat' in t,t)
    # every player card the same size on every screen, whatever the name or note
    d2=db();d2['club']['main']['members'][4]['name']='Christopher Featherstonehaugh';d2['club']['main']['members'][5]['name']='Muhammad Abdul-Rahman Chaudhry';d2['avail']['f1']['m4']['n']='need a lift from Bletchley and must leave by six at the latest'
    d2['xid']={'f1':{'p':{'m3':{'o':1,'c':True},'m6':{'o':2},'m7':{'o':3}},'at':1,'by':'x'}};h=await page(d2,'#event-f1','master')
    for w in (320,360,390,430,768,1024,1366,1920):
      await h.set_viewport_size({'width':w,'height':1000});await h.wait_for_timeout(200)
      z=await h.evaluate("['.opts button','li'].map(q=>{const r=[...document.querySelectorAll('#selxi '+q)].map(e=>e.getBoundingClientRect());return [Math.max(...r.map(x=>x.height))-Math.min(...r.map(x=>x.height)),Math.max(...r.map(x=>x.width))-Math.min(...r.map(x=>x.width)),Math.max(...r.map(x=>x.width/x.height))]})")
      out=await h.evaluate("[...document.querySelectorAll('#selxi .opts button>span:first-child,#selxi li .row>span:first-child')].filter(e=>e.scrollWidth>e.clientWidth+1).length")
      chk('player cards one size at %d wide'%w,z[0][0]<=1 and z[0][1]<=1 and z[0][2]<5 and z[1][0]<=2 and not out,[z,out])
    await h.close()
    for i in [2,3,4,5,6,7,8,9,10,11,14]:await g.click('[data-a=xiadd][data-v=m%d]'%i)
    await g.click('[data-a=xicap][data-v=m3]');await g.click('[data-a=xiwk][data-v=m4]');await g.wait_for_timeout(900)
    x=await DB(g,'xid/f1');chk('the draft is kept, nothing published',len(x['p'])==11 and x['p']['m3'].get('c') and await DB(g,'xi/f1') is None,x)
    await g.reload();await g.wait_for_timeout(900);chk('and is there after closing the app','(11/11)' in await g.inner_text('#cepick'))
    await go(g,'event-f2');chk('the other captain sees who is taken','In 1st XI' in await g.inner_text('#cepick'),await g.inner_text('#cepick'))
    await go(g,'event-f1');await tap(g,'[data-a=cepub]');x=await DB(g,'xi/f1');chk('published, draft gone',len(x['p'])==11 and await DB(g,'xid/f1') is None and 'Published' in await g.inner_text('#ceselft'),x)
    t=await g.evaluate("ceTeamText(ceGet('f1'))");chk('text to share: order, captain, keeper, meet time; a junior without name consent is shortened',t.startswith('*MKCC 1st XI v Bicester*') and '2. Cam Shah (c)' in t and '3. Dan Lee (wk)' in t and 'meet 12:00' in t and 'Sam H' in t and 'Sam Hill' not in t,t)
    async with g.expect_download() as dl:await g.click('[data-a=ceimg]')
    f=await dl.value;chk('picture saved',f.suggested_filename=='mkcc-1st-xi-v-bicester-team.png');sz=await g.evaluate("[__ceImg.width,__ceImg.height]");chk('a size WhatsApp and Instagram show whole',sz==[1080,1350],sz)
    dark=await g.evaluate("(()=>{const d=__ceImg.getContext('2d').getImageData(20,300,1,1).data;return d[0]+d[1]+d[2]<330})()");chk('dark enough for white names',dark)
    # ---- start the match with it
    await go(g,'fixtures');await g.wait_for_timeout(200)
    s=await g.query_selector('[data-a=fxstart][data-v=f1],[data-a=fxuse][data-v=f1]')
    if s:await s.click()
    else:await go(g,'new');await g.evaluate("()=>{const s=document.querySelector('#nfx,#fxpick');if(s){s.value='f1';s.dispatchEvent(new Event('change',{bubbles:true}))}}")
    await g.wait_for_timeout(700);t=await txt(g);chk('New Match opens with the published team','(11/11)' in t and '(c)' in t,t[:900])
    await go(g,'event-f1');await tap(g,'[data-a=ceunpub]',2);chk('taken down, kept as a draft',await DB(g,'xi/f1') is None and len((await DB(g,'xid/f1'))['p'])==11)
    # ---- the register
    await go(g,'event-past');await tap(g,'[data-a=ceatt][data-v=y][data-m=m2]');await tap(g,'[data-a=ceatt][data-v=l][data-m=m3]');await tap(g,'[data-a=ceatt][data-v=n][data-m=m4]');await tap(g,'[data-a=ceatt][data-v=n][data-m=m5]',2)
    x=await DB(g,'attend/past');chk('came, late, missed, and a second tap clears',{k:v['v'] for k,v in x.items() if v}=={'m2':'y','m3':'l','m4':'n'},x)
    await go(g,'attendance');await g.fill('#at_f',day(-10));await g.dispatch_event('#at_f','change');await g.wait_for_timeout(300)
    async with g.expect_download() as dl:await g.click('[data-a=ceattcsv]')
    f=await dl.value;R=list(csv.reader(io.StringIO(open(await f.path(),encoding='utf-8-sig',newline='').read())));chk('download opens as a table',R[0][:5]==['Name','Came','Marked','Percent','Late'] and ['Cam Shah','1','1','100','1','Late'] in R and ['Dan Lee','0','1','0','0','Missed'] in R,R)
    # ---- a player
    g=await page(db(),'#events');t=await txt(g)
    chk('a player: own team and whole club, not another team\'s or the juniors\'; no admin buttons','Winter nets' in t and 'Seconds only' not in t and 'Colts' not in t and not await g.query_selector('[data-a=cenew],[href="#attendance"]'),t)
    await tap(g,'[data-a=dav][data-f=n1][data-v=yes]');x=await DB(g,'avail/n1/m1');chk('Yes to nets',x['v']=='yes',x)
    await go(g,'event-n1');await g.fill('.avn','back sore, batting only');await g.dispatch_event('.avn','change');await g.wait_for_timeout(300);x=await DB(g,'avail/n1/m1');chk('with a note, seen on the event',x.get('n')=='back sore, batting only' and '(back sore, batting only)' in await txt(g),x)
    await go(g,'event-f1');t=await txt(g);chk('no team yet; no picker or register for a player','Not picked yet' in t and not await g.query_selector('#cepick,#ceatt'),t)
    await go(g,'attendance');chk('attendance page is shut','Who came' not in await txt(g))
    await go(g,'avail');await g.evaluate("document.querySelector('#awcard').open=true");await g.fill('#aw_f',day(1));await g.fill('#aw_t',day(6));await tap(g,'[data-a=awadd]')
    x=list((await DB(g,'away/m1')).values())[0];t=await txt(g);chk('away dates saved, and count as No, over an earlier Yes too',x['f']==day(1) and 'away' in t and await g.evaluate("csRec(ceGet('n1'),'m1',JSON.parse(localStorage.mockdb).avail,JSON.parse(localStorage.mockdb).away).v")=='no',t)
    await go(g,'event-f1');await tap(g,'[data-a=dav][data-v=yes]');chk('a later Yes wins','Ahsan Rana' in (await txt(g)).split('Yes (H)')[1],await txt(g))
    d=db();d['xi']={'f1':{'p':{'m1':{'o':1},'m2':{'o':2,'c':True}},'at':1,'by':'x'}};g=await page(d,'#home');chk('Home says I am in the team',"You're in the team" in await txt(g))
    # ---- calendar
    ics=await g.evaluate("ceIcs()");chk('calendar file: mine only, UK times, long lines folded',ics.count('BEGIN:VEVENT')==2 and 'SUMMARY:Winter nets' in ics and 'DTSTART;TZID=Europe/London:'+day(2).replace('-','')+'T180000' in ics and 'Seconds only' not in ics and all(len(l.encode())<=75 for l in ics.split('\r\n')),ics)
    d['pushinfo']={'at':1,'cal':'https://push.example.dev'};g=await page(d,'#events');await tap(g,'[data-a=cestart]');k=await DB(g,'cals/u1/k');h=await g.get_attribute('#cecal a.pri','href')
    chk('calendar link: a long secret, and it opens the calendar app',len(k or '')==32 and h=='webcal://push.example.dev/cal/mkcc/u1/%s.ics'%k,h);await tap(g,'[data-a=cestop]');chk('and it stops',await DB(g,'cals/u1') is None)
    # ---- button rows: one shape, one size, even gaps (Ahsan, 1 Jan 2027)
    d=db('captain');d['users']['u1'].pop('mid',None);g=await page(d,'#events');bad=[]
    for w in (320,390,768,1024,1366,1920):
        await g.set_viewport_size({'width':w,'height':900})
        for h in ('events','avail','availweek','attendance'):
            await g.evaluate("h=>location.hash=h",h);await g.wait_for_timeout(250)
            r=await g.evaluate("""()=>{const o=[],R=e=>e.getBoundingClientRect(),B=[...document.querySelectorAll('.cebs')];if(!B.length)return ['no buttons'];
              const k=[...new Set(B.flatMap(b=>[...b.children].map(e=>Math.round(R(e).width)+'x'+Math.round(R(e).height)+' r'+getComputedStyle(e).borderRadius)))];if(k.length>1)o.push(k.join(' / '));
              for(const e of document.querySelectorAll('.cebs>*'))if(e.scrollWidth>e.clientWidth+1)o.push('cut: '+e.textContent);
              const w=[...document.querySelectorAll('[data-a=avwk]')].map(e=>Math.round(R(e).width));if(w[0]!==w[1])o.push('week buttons '+w);
              const c=document.querySelector('.cev');if(c){const q=[...c.children].filter(e=>R(e).height),g=[...new Set(q.slice(1).map((e,i)=>Math.round(R(e).top-R(q[i]).bottom)))];if(g.length!==1)o.push('gaps '+g)}
              return o}""")
            if r:bad.append((w,h,r))
    chk('page buttons: one shape and size, even gaps, nothing cut, on every screen',not bad,bad)
    # ---- captain, by role; and a club whose rules are older (a preview before the merge)
    g=await page(db('captain'),'#event-f1');chk('a captain can pick',await g.query_selector('#cepick [data-a=xiadd]'))
    g=await page(db(),'#events',mockdenyread='/?(events|xi|xid|away|attend|cals)(/|$)');t=await txt(g);chk('without the new rules: matches still show, and it says why','Bicester' in t and "aren't switched on" in t,t)
    await tap(g,'[data-a=dav][data-f=f1][data-v=yes]');chk('and matches can still be answered',(await DB(g,'avail/f1/m1'))['v']=='yes')
    print('page errors',errs);print('FAILED: '+(', '.join(fails) or 'none'));await b.close()
    print([*errs,*fails])
asyncio.run(main())

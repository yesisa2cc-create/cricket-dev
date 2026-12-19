"""YouTube scheduling in the app (1.32.1-ai17): the fixture form's "Schedule on YouTube" choice, the
fixture row badge, FIFA night scheduling (Masters) and the Scheduled streams page."""
import asyncio,json,os,pathlib,time
from playwright.async_api import async_playwright
HERE=pathlib.Path(__file__).resolve().parent
U=(HERE/'_build'/'index.html').as_uri()
CHROME=os.environ.get('CHROME','/usr/bin/google-chrome')
os.chdir(HERE/'_build')
PK=['score','stream','squad','fixtures','media','settings','finesSee','finesEdit','availAll','users','clear','juniors','members']
now=int(time.time()*1000)
base={'club':{'main':{'name':'Milton Keynes CC','short':'MKCC','teams':['1st XI','2nd XI'],'members':[]}},
 'roles':{'player':{'name':'Player','o':3,'p':{k:(k=='stream') for k in PK}}},'users':{'u9':{'email':'pl@test.com','r':'player'}},
 'fixtures':{'f1':{'date':'2027-05-08','time':'13:00','team':'2nd XI','venue':'Home','opp':'ATCC 2nd XI','overs':40,'ytAuto':'public','yt':'https://youtube.com/live/abc'},
   'f2':{'date':'2027-05-15','time':'13:00','team':'2nd XI','venue':'Home','opp':'TBC','overs':40}},
 'ytsched':{'_run':{'at':now-120000,'n':2,'errors':0},
   'fx-f1':{'vid':'abc','url':'https://youtube.com/live/abc','title':'🏏 MKCC 2nd XI v ATCC 2nd XI · Sat 8 May 2027','start':1809864000000,'priv':'public','kind':'cricket','st':'upcoming'},
   'ff-old':{'vid':'ff1','url':'https://youtube.com/live/ff1','title':'🎮 FIFA Night · Sat 19 Dec 2026','start':now+7200000,'priv':'unlisted','kind':'fifa','st':'upcoming'}}}
fails=[]
def chk(n,ok):
  print(n,bool(ok))
  if not ok:fails.append(n)
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=CHROME)
    ctx=await b.new_context(viewport={'width':400,'height':900});pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    await pg.goto(U+'#home');await pg.evaluate("localStorage.clear();sessionStorage.clear();localStorage.setItem('mockdb',%s)"%json.dumps(json.dumps(base)))
    await pg.reload();await pg.wait_for_timeout(900)
    await pg.goto(U+'#fixtures');await pg.wait_for_timeout(600)
    t=await pg.evaluate("document.querySelector('#app').innerText")
    chk('fixture row shows Scheduled',('📺 Scheduled' in t))
    await pg.click('[data-a=fxedit][data-v=f2]');await pg.wait_for_timeout(300)
    chk('form has Schedule on YouTube',await pg.evaluate("!!document.querySelector('#fx_ytauto')"))
    await pg.select_option('#fx_ytauto','unlisted');await pg.click('[data-a=fxsave]');await pg.wait_for_timeout(500)
    d=json.loads(await pg.evaluate("localStorage.getItem('mockdb')"))
    f2=d['clubs']['mkcc']['fixtures']['f2'] if 'clubs' in d else d['fixtures']['f2']
    chk('saved ytAuto unlisted',f2.get('ytAuto')=='unlisted')
    t=await pg.evaluate("document.querySelector('#app').innerText")
    chk('TBC opponent: waiting badge','Waiting for the opponent' in t)
    await pg.click('[data-a=fxedit][data-v=f1]');await pg.wait_for_timeout(300)
    chk('edit shows scheduled link','youtube.com/live/abc' in await pg.evaluate("document.querySelector('#fxform').innerText"))
    await pg.select_option('#fx_ytauto','');await pg.click('[data-a=fxsave]');await pg.wait_for_timeout(500)
    d=json.loads(await pg.evaluate("localStorage.getItem('mockdb')"))
    F=(d['clubs']['mkcc'] if 'clubs' in d else d)['fixtures']
    chk("Don't schedule removes ytAuto",'ytAuto' not in F['f1'] and F['f1'].get('yt')=='https://youtube.com/live/abc')
    # FIFA night scheduling
    await pg.goto(U+'#fifastream');await pg.wait_for_timeout(600)
    chk('FIFA schedule card',await pg.evaluate("!!document.querySelector('[data-a=ffplanadd]')"))
    await pg.fill('#ffp_name','Christmas Cup');await pg.fill('#ffp_time','23:59')
    tom=time.strftime('%Y-%m-%d',time.localtime(time.time()+86400));await pg.fill('#ffp_date',tom)
    await pg.select_option('#ffp_priv','public');await pg.click('[data-a=ffplanadd]');await pg.wait_for_timeout(700)
    d=json.loads(await pg.evaluate("localStorage.getItem('mockdb')"))
    P=(d['clubs']['mkcc'] if 'clubs' in d else d).get('fifa',{}).get('plan',{})
    pl=list(P.values())
    chk('FIFA plan saved',len(pl)==1 and pl[0]['name']=='Christmas Cup' and pl[0]['priv']=='public' and pl[0]['start']>now)
    t=await pg.evaluate("document.querySelector('#app').innerText")
    chk('plan listed as waiting','Christmas Cup' in t and 'Waiting for GitHub' in t)
    await pg.screenshot(path='yt_fifa.png',full_page=True)
    await pg.fill('#ffp_date','2020-01-01');await pg.click('[data-a=ffplanadd]');await pg.wait_for_timeout(400)
    d=json.loads(await pg.evaluate("localStorage.getItem('mockdb')"))
    chk('past time refused',len((d['clubs']['mkcc'] if 'clubs' in d else d)['fifa']['plan'])==1)
    pid=list(P.keys())[0]
    await pg.click('[data-a=ffplanpriv][data-v="%s"]'%pid);await pg.wait_for_timeout(500)
    d=json.loads(await pg.evaluate("localStorage.getItem('mockdb')"))
    chk('Make unlisted switches a public night',(d['clubs']['mkcc'] if 'clubs' in d else d)['fifa']['plan'][pid]['priv']=='unlisted')
    chk('button now offers Make public',await pg.evaluate("document.querySelector('[data-a=ffplanpriv]').textContent.trim()")=='Make public')
    await pg.click('[data-a=ffplanpriv][data-v="%s"]'%pid);await pg.wait_for_timeout(500)
    d=json.loads(await pg.evaluate("localStorage.getItem('mockdb')"))
    chk('...and back to public',(d['clubs']['mkcc'] if 'clubs' in d else d)['fifa']['plan'][pid]['priv']=='public')
    await pg.screenshot(path='yt_fifa_priv.png',full_page=True)
    await pg.click('[data-a=ffplanedit][data-v="%s"]'%pid);await pg.wait_for_timeout(300)
    chk('Change time opens the edit box',await pg.evaluate("!!document.querySelector('#ffe_time')"))
    await pg.fill('#ffe_name','Boxing Day Cup');await pg.fill('#ffe_time','22:15');await pg.click('[data-a=ffplansave][data-v="%s"]'%pid);await pg.wait_for_timeout(500)
    d=json.loads(await pg.evaluate("localStorage.getItem('mockdb')"))
    q=(d['clubs']['mkcc'] if 'clubs' in d else d)['fifa']['plan'][pid]
    hm=await pg.evaluate("(()=>{const d=new Date(%d);return d.getHours()+':'+d.getMinutes()})()"%q['start'])
    chk('saved new name and time, privacy kept',q['name']=='Boxing Day Cup' and hm=='22:15' and q['priv']=='public' and not await pg.evaluate("!!document.querySelector('#ffe_time')"))
    await pg.click('[data-a=ffplanedit][data-v="%s"]'%pid);await pg.wait_for_timeout(300);await pg.fill('#ffe_date','2020-01-01');await pg.click('[data-a=ffplansave][data-v="%s"]'%pid);await pg.wait_for_timeout(400)
    d=json.loads(await pg.evaluate("localStorage.getItem('mockdb')"))
    chk('a past time is refused',(d['clubs']['mkcc'] if 'clubs' in d else d)['fifa']['plan'][pid]['start']==q['start'])
    await pg.screenshot(path='yt_fifa_edit.png',full_page=True)
    await pg.click('[data-a=ffplanedit][data-v=""]');await pg.wait_for_timeout(200)
    await pg.click('[data-a=ffplandel][data-v="%s"]'%pid);await pg.click('[data-a=ffplandel][data-v="%s"]'%pid);await pg.wait_for_timeout(500)
    d=json.loads(await pg.evaluate("localStorage.getItem('mockdb')"))
    print('plan after remove',(d['clubs']['mkcc'] if 'clubs' in d else d)['fifa'].get('plan'));chk('plan removed (two taps)',not any((d['clubs']['mkcc'] if 'clubs' in d else d)['fifa'].get('plan',{}).values()))
    # Scheduled streams page
    await pg.goto(U+'#ytstreams');await pg.wait_for_timeout(500)
    t=await pg.evaluate("document.querySelector('#app').innerText")
    chk('streams page lists cricket and FIFA for the Master','ATCC' in t and 'FIFA Night' in t and 'Last checked' in t)
    await pg.screenshot(path='yt_streams.png',full_page=True)
    await pg.goto(U+'#media');await pg.wait_for_timeout(400)
    chk('in the Media menu','Scheduled streams' in await pg.evaluate("document.querySelector('#app').innerText"))
    # a player with stream permission: sees cricket, not FIFA
    await pg.evaluate("localStorage.setItem('mockrole','x');sessionStorage.setItem('mockuid','u9');sessionStorage.setItem('mockemail','pl@test.com')")
    await pg.goto(U+'#ytstreams');await pg.reload();await pg.wait_for_timeout(1000)
    t=await pg.evaluate("document.querySelector('#app').innerText")
    chk('player sees cricket streams but not FIFA','ATCC' in t and 'FIFA Night' not in t)
    print('FAILED:',', '.join(fails) or 'none')
    print('page errors',errs)
    await b.close()
asyncio.run(main())

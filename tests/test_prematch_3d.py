"""Pre-match preview (1.32.1-ai13): before the first ball the overlay shows both badges as spinning 3D coins,
the home side on the left with HOME / AWAY, the match type, the date and time, and a countdown to the start."""
import asyncio,json,os,pathlib,time,datetime
from playwright.async_api import async_playwright
HERE=pathlib.Path(__file__).resolve().parent
U=(HERE/'_build'/'index.html').as_uri()
CHROME=os.environ.get('CHROME','/usr/bin/google-chrome')
os.chdir(HERE/'_build')
now=time.time()*1000
def db(fx=None,mfx=''):
  t=lambda n,c,pl:{'name':n,'short':n[:4].upper(),'col':c,'players':pl}
  d={'club':{'main':{'name':'Milton Keynes CC','short':'MKCC','teams':['1st XI'],'members':[]}},
     'matches':{'m1':{'id':'m1','created':now,'title':'League match','overs':40,'wdR':1,'nbR':1,'fixtureId':mfx,
       'teams':[t('Milton Keynes CC 1st XI','#0b3b2c',['A','B','C']),t('Chinnor CC','#7a1f2b',['D','E','F'])],'toss':{'w':1,'el':'bowl'},'batFirst':0,'maxBo':8,'freeHit':True,'ch':1,'ev':[]}},
     'live':{'current':{'matchId':'m1','show':''}}}
  if fx:d['fixtures']={'f1':fx}
  return d
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=CHROME)
    o=await b.new_page(viewport={'width':1280,'height':590});errs=[];o.on('pageerror',lambda e:errs.append(str(e)))
    async def ov(d,name):
      await o.goto(U+'#home');await o.evaluate("localStorage.setItem('mockdb',%s)"%json.dumps(json.dumps(d)))
      await o.goto(U.replace('index.html','index.html?ov=1')+'#overlay');await o.wait_for_timeout(5000)
      st=await o.evaluate("""(()=>{const q=s=>document.querySelector('#ovtitle '+s),qa=s=>[...document.querySelectorAll('#ovtitle '+s)];
        return {coins:qa('.pm-coin').length,names:qa('.pm-n').map(x=>x.textContent),ha:qa('.pm-ha').map(x=>x.textContent),top:(q('.pm-top')||{}).textContent,
          cd:(q('.pm-cd')||{}).textContent,when:(q('.pm-when span')||{}).textContent,spin:q('.pm-coin')?getComputedStyle(q('.pm-coin')).animationName:''}})()""")
      await o.screenshot(path='pm_%s.png'%name);return st
    start=datetime.datetime.now()+datetime.timedelta(hours=2,minutes=5)
    fx={'id':'f1','date':start.strftime('%Y-%m-%d'),'time':start.strftime('%H:%M'),'team':'1st XI','venue':'Away','opp':'Chinnor CC','comp':'Cherwell League Division 2','overs':40}
    s=await ov(db(fx,'f1'),'away');print('away fixture',s)
    print('two spinning 3D coins',s['coins']==2 and s['spin']=='pmSpin')
    print('home side (Chinnor) on the left with HOME / AWAY',s['names']==['Chinnor CC','Milton Keynes CC 1st XI'] and s['ha']==['HOME','AWAY'])
    print('match type shown','Cherwell League Division 2' in (s['top'] or ''))
    print('countdown running',(s['cd'] or '').startswith('STARTS IN 2:0'),'| date and time',bool(s['when']))
    fx2=dict(fx,venue='Home');s=await ov(db(fx2,'f1'),'home');print('home fixture: club on the left',s['names'][0]=='Milton Keynes CC 1st XI' and s['ha']==['HOME','AWAY'])
    past=datetime.datetime.now()-datetime.timedelta(minutes=10);fx3=dict(fx,date=past.strftime('%Y-%m-%d'),time=past.strftime('%H:%M'))
    s=await ov(db(fx3,'f1'),'past');print('start time passed -> LIVE SHORTLY',s['cd']=='LIVE SHORTLY')
    s=await ov(db(),'nofx');print('no fixture: coins, no HOME/AWAY, LIVE SHORTLY',s['coins']==2 and not s['ha'] and s['cd']=='LIVE SHORTLY' and s['top']=='League match')
    print('page errors',errs)
    await b.close()
asyncio.run(main())

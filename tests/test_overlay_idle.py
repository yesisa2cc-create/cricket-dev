"""Overlay idle and full-screen summary (1.32.1-ai10): the Pitch Comedians logo shows when there's nothing live
(no match, an old finished match, an old unstarted match, nets with no batter); a finished match shows the summary (not after a nets session that ended later)
full screen with no score bar, fitting the screen; a live match shows only the bottom bar."""
import asyncio,random,json,os,pathlib
from playwright.async_api import async_playwright
random.seed(7)
A=['Muhammad Ali','Aamir Iqbal','Waqar Ahmed','Dan Jones','Sam Patel','Imran Khan']
B=['James Carter','Oliver Smith','Harry Brown','Jack Wilson','Leo Taylor','Noah Davies']
HERE=pathlib.Path(__file__).resolve().parent
U=(HERE/'_build'/'index.html').as_uri()
CHROME=os.environ.get('CHROME','/usr/bin/google-chrome')
os.chdir(HERE/'_build')
import datetime
Y=(datetime.date.today()-datetime.timedelta(days=1)).isoformat()
mem=[{'id':'m%d'%i,'name':n,'role':'Batter','team':'0'} for i,n in enumerate(A)]
_unused={'asOf':Y,'m':'50','inn':'45','no':'5','r':'1200','b':'1000','hs':'98*','f50':'6','f100':'0','ov':'100.2','br':'600','bw':'40','best':'5/23'}
base={'club':{'main':{'name':'Milton Keynes CC','short':'MKCC','teams':['1st XI','2nd XI'],'members':mem}},
 'users':{'u1':{'email':'me@test.com','r':'admin','mid':'m0'}},
 'profiles':{'u1':{'first':'Muhammad','last':'Ali','prole':'ar','bat':'rhb','bowl':'ram','pid':'pc-muh123'}},'pids':{'pc-muh123':{'u':'u1','at':1}}}
async def play(pg,opp,first,overs):
    await pg.goto(U+'#new');await pg.wait_for_timeout(500)
    await pg.fill('#title','Friendly');await pg.fill('#overs',str(overs))
    a,b=(A,B) if first else (B,A)
    await pg.fill('#aname','Milton Keynes CC 1st XI' if first else opp);await pg.fill('#apl','\n'.join(a))
    await pg.fill('#bname',opp if first else 'Milton Keynes CC 1st XI');await pg.fill('#bpl','\n'.join(b))
    await pg.click('button[type=submit]');await pg.wait_for_timeout(600)
    for step in range(400):
      if await pg.query_selector('[data-a=nextinn]'):
        await pg.click('[data-a=nextinn]');await pg.wait_for_timeout(120);continue
      if await pg.query_selector('a[href="#report"]'):break
      if await pg.query_selector('[data-a=overok]'):await pg.click('[data-a=overok]');await pg.wait_for_timeout(30);continue
      picks=await pg.query_selector_all('[data-a=pick]:not([disabled])')
      if picks:
        c=random.choice(picks);sel='[data-a=pick][data-s="%s"][data-v="%s"]'%(await c.get_attribute('data-s'),await c.get_attribute('data-v'))
        await pg.click(sel);await pg.wait_for_timeout(30);continue
      r=random.random()
      if r<0.12:
        await pg.click('[data-a=wk]');await pg.wait_for_timeout(30)
        how=random.choice(['bowled','caught','lbw'])
        await pg.click(f'[data-a=wh][data-v="{how}"]')
        if how=='caught':
          fs=await pg.query_selector_all('[data-a=wf]')
          if fs: await fs[random.randrange(len(fs))].click()
        await pg.click('[data-a=wok]')
      else:
        v=random.choices(['0','1','2','4','6'],[30,32,12,14,6])[0]
        await pg.click(f'[data-a=run][data-v="{v}"] >> nth=0')
      await pg.wait_for_timeout(20)
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=CHROME)
    pg=await b.new_page(viewport={'width':400,'height':900});errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    await pg.goto(U+'#home');await pg.evaluate("localStorage.clear();sessionStorage.clear();localStorage.setItem('pcs_ch','1');localStorage.setItem('mockdb',%s)"%json.dumps(json.dumps(base)))
    await pg.reload();await pg.wait_for_timeout(800)
    await play(pg,'Chinnor CC',True,2)
    D=json.loads(await pg.evaluate("localStorage.getItem('mockdb')"));mid=list(D['matches'])[0];M=D['matches'][mid]
    o=await b.new_page(viewport={'width':1280,'height':590});o.on('pageerror',lambda e:errs.append('ov:'+str(e)))
    async def ov(d,name):
      await o.goto(U+'#home');await o.evaluate("localStorage.setItem('mockdb',%s)"%json.dumps(json.dumps(d)))
      await o.goto(U.replace('index.html','index.html?ov=1')+'#overlay');await o.wait_for_timeout(2200)
      st=await o.evaluate("""(()=>{const q=s=>document.querySelector(s),vis=e=>!!e&&getComputedStyle(e).opacity!=='0'&&!e.classList.contains('hide');
        const bd=q('#board'),r=bd&&bd.getBoundingClientRect();
        return {idle:vis(q('#ovidle'))&&q('#ovidle').classList.contains('show'),bar:!!q('#bar')&&!q('#bar').classList.contains('hide'),
          board:!!bd&&bd.classList.contains('show')?bd.className:'',fits:!!r&&r.top>=-1&&r.bottom<=innerHeight+1&&r.left>=-1&&r.right<=innerWidth+1,
          pre:!!q('#ovtitle .pmw'),title:bd&&bd.classList.contains('show')?(bd.innerText.split('\\n')[0]):''}})()""")
      await o.screenshot(path='ov_%s.png'%name);return st
    cp=lambda: json.loads(json.dumps(D))
    import time
    now=time.time()*1000
    # 1 no match on the channel
    d=cp();d['live']={'current':{'show':''}};s=await ov(d,'none');print('no match -> logo',s['idle'] and not s['bar'] and not s['board'],s)
    # 2 finished just now -> full-screen summary, no bar, fits
    d=cp();s=await ov(d,'finished');print('finished now -> full summary',('full' in s['board']) and not s['bar'] and not s['idle'],'| fits the screen',s['fits'],'|',s['title'])
    # 3 finished 5 hours ago -> logo
    d=cp();[e.__setitem__('t',e['t']-5*3600e3) for e in d['matches'][mid]['ev'] if 't' in e];s=await ov(d,'old');print('finished 5h ago -> logo',s['idle'] and not s['board'] and not s['bar'])
    # 4 in progress -> bottom bar only
    d=cp();ev=d['matches'][mid]['ev'];d['matches'][mid]['ev']=ev[:9];s=await ov(d,'live');print('live -> bar only',s['bar'] and not s['board'] and not s['idle'])
    # 5 set up, not started: today -> pre-match card; two days old -> logo
    d=cp();d['matches'][mid]['ev']=[];d['matches'][mid]['created']=now;s=await ov(d,'pre');print('set up today -> pre-match card',s['pre'] and not s['idle'])
    d=cp();d['matches'][mid]['ev']=[];d['matches'][mid]['created']=now-48*3600e3;s=await ov(d,'preold');print('set up 2 days ago -> logo',s['idle'] and not s['pre'])
    # 6 nets: logo until a batter is in
    d=cp();d['nets']={'n1':{'id':'n1','created':now,'ev':[]}};d['live']={'current':{'mode':'nets','netsId':'n1','show':''}};s=await ov(d,'nets0');print('nets, no batter -> logo',s['idle'] and not s['bar'])
    d['nets']['n1']['ev']=[{'k':'bat','name':'Aamir Iqbal','t':now},{'k':'ball','r':4,'t':now}];s=await ov(d,'nets1');print('nets, batter in -> no logo',not s['idle'] and s['bar'])
    # 6b after a nets session ends (1.32.1-ai28), the match finished earlier isn't shown again: logo
    d=cp();d['live']['current']['netsEnd']=now+60000;s=await ov(d,'afternets');print('after nets ended -> logo, not the old summary',s['idle'] and not s['board'])
    d=cp();d['live']['current']['netsEnd']=now-10*3600e3;s=await ov(d,'netsbefore');print('nets ended before the match -> summary as usual',('full' in s['board']) and not s['idle'])
    # 7 innings-break / scorecard boards also fit a short landscape screen
    d=cp();ev=d['matches'][mid]['ev'];d['matches'][mid]['ev']=ev[:9];d['live']['current']['show']='card';s=await ov(d,'card');print('scorecard board fits',bool(s['board']) and s['fits'])
    print('page errors',errs)
    await b.close()
asyncio.run(main())

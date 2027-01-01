"""Shared by the whole-app tests (test_app_layout.py, test_app_figures.py): one seeded club with matches, fixtures,
members, money, sponsors and the club history, the list of every page, and the checks run inside each page.

Files used for the history: the made-up club in fixtures_hist/, or with HIST_DIR=<folder> the club's real
Play-Cricket files (never put those on GitHub: the repo is public and they hold junior names)."""
import datetime,glob,json,os,pathlib
HERE=pathlib.Path(__file__).resolve().parent
U=(HERE/'_build'/'index.html').as_uri()
CHROME=os.environ.get('CHROME','/usr/bin/google-chrome')
REAL=os.environ.get('HIST_DIR','')
day=lambda n:(datetime.date.today()+datetime.timedelta(days=n)).isoformat()
NOW=int(datetime.datetime.now().timestamp()*1000)
A=['A Khan','B Ford','C Shah','D Lee','E Cole','F Roy','G Nash','H Bell','I Dar','J King','K Moss']
B=['L Hunt','M Webb','N Price','O Grant','P Stone','Q Ali','R Tate','S Holt','T Lane','U Beck','J Carter']
def overs(n,runs,out=()):
  """n balls: runs cycles through the list; the bowler changes every over; out = balls that are wickets"""
  ev=[{'k':'bat','s':'st','p':0},{'k':'bat','s':'ns','p':1}];nxt=2;st,ns=0,1
  for i in range(n):
    if i%6==0:ev.append({'k':'bowl','p':10 if (i//6)%2==0 else 9})
    if i in out:ev+=[{'k':'ball','r':0,'w':{'p':st,'how':'bowled'}},{'k':'bat','s':'st','p':nxt}];st=nxt;nxt+=1
    else:
      r=runs[i%len(runs)];ev.append({'k':'ball','r':r})
      if r%2:st,ns=ns,st
    if i%6==5:st,ns=ns,st
  for e in ev:e['t']=NOW
  return ev
def match(id,o,ev,**k):
  return dict({'id':id,'title':k.pop('title','2nd XI v Banbury'),'created':NOW-int(k.pop('ago',0)),'overs':o,'batFirst':1,'wdR':1,'nbR':1,'freeHit':True,'ev':ev,
   'teams':[{'name':'Milton Keynes CC 2nd XI','short':'MKCC','col':'#0b4169','players':A},{'name':'Banbury 2nd XI','short':'BAN','col':'#7a1f2b','players':B}]},**k)
def files():
  L=sorted(glob.glob(os.path.join(REAL,'**','*.csv'),recursive=True)) if REAL else sorted(glob.glob(str(HERE/'fixtures_hist'/'*.csv')))
  return [{'name':os.path.basename(f),'text':open(f,encoding='utf-8-sig').read()} for f in L]
MEM=[('m1','Ahsan Rana','0'),('m2','Ben Ford','1'),('m3','Christopher Featherstonehaugh','0'),('m4','Muhammad Abdul-Rahman Chaudhry','1')]+[('m%d'%i,n,'1') for i,n in enumerate(A,5)]
def club_db(live=True):
  """A club with something on every page, including long names, which are what break layouts."""
  d={'club':{'main':{'name':'Milton Keynes CC','short':'MKCC','teams':['1st XI','2nd XI'],'members':[{'id':i,'name':n,'team':t} for i,n,t in MEM]}},
   'users':{'u1':{'email':'me@test.com','r':'admin','mid':'m1','name':'Ahsan Rana'},'u2':{'email':'a.very.long.address@playersmail.example.com','r':'player','mid':'m2'},'u3':{'email':'new@test.com'}},
   'fixtures':{'f%d'%i:{'date':day(d0),'time':'13:00','team':t,'venue':v,'opp':o,'overs':40} for i,(d0,t,v,o) in enumerate([(6,'2nd XI','Home','Bicester and North Oxford 2nd XI'),(13,'1st XI','Away','Banbury'),(20,'2nd XI','Home','Oxford')])},
   'avail':{'f0':{'m2':{'v':'yes','at':NOW},'m3':{'v':'no','at':NOW},'m4':{'v':'backup','at':NOW}}},
   'events':{'ev1':{'k':'nets','title':'Winter nets at Bletchley with the bowling machine','date':day(3),'time':'18:00','end':'20:00','meet':'17:45','place':'Bletchley Leisure Centre, Princes Way, Milton Keynes MK2 2HQ','notes':'Bring whites and 5 pounds','who':'all','sid':'s1','rep':7,'at':NOW,'by':'pc-ahs123'},'ev0':{'k':'training','title':'Fielding','date':day(-4),'who':'all','at':NOW,'by':'pc-ahs123'},'f0':{'k':'match','meet':'12:00','place':'Campbell Park','at':NOW,'by':'pc-ahs123'}},
   'xi':{'f0':{'p':{'m%d'%i:({'o':i,'c':True} if i==2 else {'o':i}) for i in range(1,12)},'at':NOW,'by':'pc-ahs123'}},'attend':{'ev0':{'m%d'%i:{'v':'yln'[i%3],'at':NOW} for i in range(1,9)}},'away':{'m3':{'w1':{'f':day(1),'t':day(9),'at':NOW,'by':'pc-ahs123'}}},
   'fines':{'x1':{'mid':'m3','name':'Christopher Featherstonehaugh','amt':5,'why':'Late to the ground and forgot the match balls','date':day(-3),'paid':False,'at':NOW},'x2':{'mid':'m2','name':'Ben Ford','amt':2,'why':'Dropped catch','date':day(-3),'paid':True,'paidAt':NOW,'at':NOW}},
   'matches':{'md':match('md',2,overs(12,[1,0,0,1])+[{'k':'inn'}]+overs(12,[4,1]),title='2nd XI v Bicester and North Oxford 2nd XI',ago=864e5*7)},
   'nets':{'n1':{'id':'n1','title':'Tuesday nets','created':NOW-864e5,'ev':[]}}}
  if live:
    d['matches']['ml']=match('ml',10,overs(60,[1,0,2,1,0,4])+[{'k':'inn'}]+overs(39,[1,2,0,1,4,0],(8,20)))
    d['live']={'current':{'matchId':'ml'},'ch2':{'matchId':'ml'}}
  return d
async def seed(pg,mode='light',live=True,db=None):
  """Open the app signed in as Master with the seeded club and its history saved."""
  await pg.goto(U+'#home')
  err=await pg.evaluate("""([d,F,m])=>{localStorage.clear();sessionStorage.clear();const r=HIST.build(F,{at:1,by:'u1'});d.hist={pub:r.pub,club:r.club};
    localStorage.setItem('mockdb',JSON.stringify(d));localStorage.setItem('pcs_theme',JSON.stringify({mode:m}));
    sessionStorage.setItem('pcs_wx',JSON.stringify({t:12,c:3,w:15,day:true,src:'ground',at:Date.now()}));return r.report.checks.filter(c=>!c.ok).map(c=>c.t)}""",[db or club_db(live),files(),mode])
  await pg.reload();await pg.wait_for_function("document.querySelector('.appnav')&&document.querySelector('#app').innerText.length>60",timeout=20000)
  await pg.wait_for_timeout(500);return err
def pages(pid):
  """Every page a signed-in Master can open. pid = a player in the history."""
  return ['home','mc','stats','media','admin','new','score','card','report','matches','fixtures','tournaments','avail','availweek','events','event-f0','event-ev1','attendance','fines','nets','dls','hl','stream','ytstreams','sponsors','logos','sounds','colours','settings','about',
   'analytics','pl','pl-'+pid,'players','compare','analysis','clubprofile','users','membership','roles','club','juniors','oldstats','histimport','cleardata','profile','account','myjuniors','favs','help','privacy','past-md']
# ---------- checks run inside the page. Each returns a list of plain-words problems. ----------
CHECK=r"""(opt)=>{
 const out=[],W=innerWidth,H=innerHeight,name=e=>{const t=(e.getAttribute('aria-label')||e.innerText||e.value||'').trim().replace(/\s+/g,' ').slice(0,38);return e.tagName.toLowerCase()+(e.id?'#'+e.id:e.className&&e.className.baseVal===undefined?'.'+String(e.className).trim().split(/\s+/).slice(0,2).join('.'):'')+(t?' "'+t+'"':'')};
 const all=[...document.querySelectorAll('body *')].filter(e=>!e.closest('svg')||e.tagName==='svg').filter(e=>!/^(SCRIPT|STYLE|OPTION|BR)$/.test(e.tagName));
 const vis=e=>{const r=e.getBoundingClientRect();if(r.width<2||r.height<2)return false;if(e.checkVisibility&&!e.checkVisibility({opacityProperty:true,visibilityProperty:true}))return false;return true};
 const V=all.filter(vis),cs=new Map(),st=e=>{let s=cs.get(e);if(!s){s=getComputedStyle(e);cs.set(e,s)}return s};
 const scroller=(e,ax)=>{for(let p=e.parentElement;p&&p!==document.body;p=p.parentElement)if(/auto|scroll|hidden|clip/.test(ax==='x'?st(p).overflowX:st(p).overflowY))return p;return null};
 // LAY-01 no sideways scrolling, LAY-02 nothing past the edge
 const sw=document.documentElement.scrollWidth;if(sw>W+1)out.push(['LAY-01','page scrolls sideways by '+(sw-W)+' px']);
 for(const e of V){const r=e.getBoundingClientRect();if((r.right>W+2||r.left<-2)&&!scroller(e,'x')&&st(e).position!=='fixed'&&(e.innerText||e.tagName==='INPUT'||e.tagName==='IMG'))out.push(['LAY-02',name(e)+' goes past the edge ('+Math.round(r.left)+' to '+Math.round(r.right)+' of '+W+')'])}
 // LAY-03 words cut off
 const own=e=>[...e.childNodes].some(n=>n.nodeType===3&&n.textContent.trim());
 for(const e of V){if(!own(e)||/^(SELECT|TEXTAREA|INPUT)$/.test(e.tagName))continue;const s=st(e);if(/hidden|clip/.test(s.overflowX)&&e.scrollWidth>e.clientWidth+1||/hidden|clip/.test(s.overflowY)&&e.scrollHeight>e.clientHeight+3)out.push(['LAY-03',name(e)+' is cut off'])}
 // RES-01 tap targets
 const T=V.filter(e=>e.matches('button,select,input:not([type=hidden]),summary,a[href]')&&!(e.tagName==='A'&&st(e).display==='inline'));
 for(const e of T){let r=e.getBoundingClientRect();if(e.matches('input[type=checkbox],input[type=radio],input[type=file]')){const l=e.closest('label');if(l)r=l.getBoundingClientRect()}if(r.height<opt.tap||r.width<opt.tap)out.push(['RES-01',name(e)+' is '+Math.round(r.width)+'x'+Math.round(r.height)+' px'])}
 // LAY-08 a word split over two lines (a squeezed column puts one letter on each line). Email addresses may split.
 for(const e of V){if(!own(e)||e.matches('.uem,textarea,select'))continue;for(const n of e.childNodes){if(n.nodeType!==3)continue;const re=/[\p{L}\p{N}]{2,}/gu;let m,bad='';while(!bad&&(m=re.exec(n.textContent))){const g=document.createRange();g.setStart(n,m.index);g.setEnd(n,m.index+m[0].length);const L=new Set([...g.getClientRects()].filter(q=>q.width>0).map(q=>Math.round(q.top)));if(L.size>1)bad=m[0]}if(bad){out.push(['LAY-08',name(e)+' splits the word "'+bad+'"']);break}}}
 // LAY-09 the header is never an empty bar
 const hd=document.querySelector('#app>.top');if(hd&&vis(hd)&&![...hd.querySelectorAll('*')].some(e=>vis(e)&&own(e)&&!e.closest('.fstar,[data-a=navback]')))out.push(['LAY-09','header has nothing written in it']);
 // LAY-04 buttons on top of each other (fixed bars are checked separately)
 const fx=e=>{for(let p=e;p&&p!==document.body;p=p.parentElement)if(/fixed|sticky/.test(st(p).position))return true;return false};
 const TT=T.filter(e=>!fx(e)&&!scroller(e,'x')).map(e=>[e,e.getBoundingClientRect()]);
 for(let i=0;i<TT.length;i++)for(let j=i+1;j<TT.length;j++){const [a,x]=TT[i],[b,y]=TT[j];if(a.contains(b)||b.contains(a))continue;const w=Math.min(x.right,y.right)-Math.max(x.left,y.left),h=Math.min(x.bottom,y.bottom)-Math.max(x.top,y.top);if(w>4&&h>4&&!(st(a).position==='absolute'||st(b).position==='absolute'))out.push(['LAY-04',name(a)+' overlaps '+name(b)])}
 // LAY-06 pictures that did not load
 for(const e of V)if(e.tagName==='IMG'&&e.complete&&!e.naturalWidth)out.push(['LAY-06',name(e)+' picture did not load']);
 // FIG-01 figures that broke
 const tx=document.querySelector('#app').innerText;const m=tx.match(/.{0,25}(\bNaN\b|\bundefined\b|\[object |\bInfinity\b|Invalid Date|\bnull\b).{0,25}/);if(m)out.push(['FIG-01','shows "'+m[0].trim()+'"']);
 // LOK-01 writing is readable: colour contrast against what is behind it
 if(opt.contrast){const cv=document.createElement('canvas');cv.width=cv.height=1;const cx=cv.getContext('2d',{willReadFrequently:true}),memo={};
  const rgb=c=>{if(memo[c])return memo[c];cx.clearRect(0,0,1,1);cx.fillStyle='rgba(0,0,0,0)';cx.fillStyle=c;cx.fillRect(0,0,1,1);const d=cx.getImageData(0,0,1,1).data;return memo[c]=[d[0],d[1],d[2],d[3]/255]};
  const over=(a,b)=>[0,1,2].map(i=>a[i]*a[3]+b[i]*(1-a[3])).concat(1),lum=c=>{const f=c.slice(0,3).map(v=>{v/=255;return v<=.03928?v/12.92:((v+.055)/1.055)**2.4});return .2126*f[0]+.7152*f[1]+.0722*f[2]};
  const seen={};for(const e of V){if(!own(e)||e.closest('.dwm,[aria-hidden=true],:disabled,[disabled]'))continue;const L=[];let skip=false,op=1;for(let p=e;p;p=p.parentElement){const s=st(p);op*=+s.opacity;const bi=s.backgroundImage;if(bi!=='none'){const cols=bi.match(/gradient/)&&!/url\(/.test(bi)?bi.match(/(rgba?|color)\([^()]*\)|#[0-9a-f]{3,8}/gi):null;if(!cols||p!==document.body&&/url\(/.test(bi)){skip=true;break}const solid=cols.map(rgb).filter(c=>c[3]>.95);if(solid.length){L.push(solid[0]);break}}const b=rgb(s.backgroundColor);if(b[3]>0)L.push(b);if(b[3]>.98)break}
   if(skip||op<.6)continue;let bg=rgb(getComputedStyle(document.documentElement).getPropertyValue('--bg').trim()||'#fff');if(bg[3]<1)bg=[255,255,255,1];for(const b of L.reverse())bg=over(b,bg);
   const s=st(e),fg=over(rgb(s.color),bg),a=lum(fg),b=lum(bg),r=(Math.max(a,b)+.05)/(Math.min(a,b)+.05),px=parseFloat(s.fontSize),big=px>=24||(px>=18.66&&+s.fontWeight>=700),need=big?3:4.5;
   if(r<need-.05){const k=e.className+s.color+bg.map(Math.round);if(seen[k])continue;seen[k]=1;out.push(['LOK-01',name(e)+' contrast '+r.toFixed(1)+' (needs '+need+')'])}}}
 // LAY-05 the bottom bar must not sit on the last thing on the page
 if(opt.end){scrollTo(0,document.documentElement.scrollHeight);const nav=document.querySelector('.appnav');if(nav&&W<600){const nt=nav.getBoundingClientRect().top;for(const e of T){if(fx(e)||scroller(e,'y'))continue;const r=e.getBoundingClientRect();if(r.bottom>nt+2&&r.top<H)out.push(['LAY-05',name(e)+' stays hidden behind the bottom bar'])}}scrollTo(0,0)}
 return out}"""

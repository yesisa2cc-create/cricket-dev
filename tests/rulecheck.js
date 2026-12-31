// Minimal Realtime Database rules evaluator for the expressions our rules use.
// Usage: node rulecheck.js rules.json
const fs=require('fs');
// The file starts with a /* Version ... */ comment (Firebase accepts comments); strip it before JSON.parse.
const rules=JSON.parse(fs.readFileSync(process.argv[2],'utf8').replace(/^\s*\/\*[\s\S]*?\*\//,'')).rules;
class Snap{constructor(v,up){this.v=v===undefined?null:v;this.up=up}parent(){return this.up instanceof Snap?this.up:new Snap(this.up)}
  child(p){if(typeof p!=='string')throw new Error('child(non-string)');let s=this;for(const k of p.split('/').filter(Boolean)){const v=(s.v&&typeof s.v==='object')?s.v[k]:null;s=new Snap(v===undefined?null:v,s)}return s}
  hasChildren(k){const o=this.v;return !!o&&typeof o==='object'&&(k||[]).every(x=>o[x]!==undefined&&o[x]!==null)}val(){return this.v}exists(){return this.v!==null&&this.v!==undefined}isString(){return typeof this.v==='string'}isNumber(){return typeof this.v==='number'}isBoolean(){return typeof this.v==='boolean'}}
String.prototype.contains=function(x){return this.includes(x)};String.prototype.matches=function(re){return re.test(this)};String.prototype.beginsWith=function(x){return this.startsWith(x)};
function get(o,path){let v=o;for(const k of path){v=v&&typeof v==='object'?v[k]:null;if(v===undefined)return null}return v===undefined?null:v}
function set(o,path,val){const c=JSON.parse(JSON.stringify(o||{}));let p=c;for(let i=0;i<path.length-1;i++){if(!p[path[i]]||typeof p[path[i]]!=='object')p[path[i]]={};p=p[path[i]]}if(val===null)delete p[path[path.length-1]];else p[path[path.length-1]]=val;return c}
function ev(expr,ctx){
  const vars=Object.keys(ctx.vars);
  try{const f=new Function('root','data','newData','auth','query','now',...vars.map(v=>v.replace('$','_')),'return ('+expr.replace(/\$(\w+)/g,'_$1').replace(/\.replace\(/g,'.replaceAll(')+')');
    return f(ctx.root,ctx.data,ctx.newData,ctx.auth,ctx.query||{orderByChild:null,equalTo:null},ctx.now||Date.now(),...vars.map(v=>ctx.vars[v]))===true}catch(e){return false}}
// walk rules along path collecting matching nodes
function nodes(path){const out=[{r:rules,vars:{},depth:0}];let cur=rules,vars={};
  for(let i=0;i<path.length;i++){const k=path[i];if(!cur)break;let nx=cur[k],v=Object.assign({},vars);
    if(nx===undefined){const wk=Object.keys(cur).find(x=>x.startsWith('$'));if(wk){nx=cur[wk];v[wk]=k}}
    cur=nx;vars=v;if(cur)out.push({r:cur,vars,depth:i+1})}
  return out}
function canWrite(db,auth,pathStr,val,all){
  const path=pathStr.split('/').filter(Boolean),after=all||set(db,path,val);
  const N=nodes(path);let ok=false;
  for(const n of N){const p=path.slice(0,n.depth);
    if(n.r['.write']!==undefined){const e=n.r['.write'];const r=typeof e==='boolean'?e:ev(e,{root:new Snap(db),data:new Snap(db).child(p.join('/')),newData:new Snap(after).child(p.join('/')),auth,vars:n.vars});if(r){ok=true;break}}}
  if(!ok)return false;
  // validate the written node and everything below it. Like Firebase, a value being deleted is not validated
  const ok1=(e,was,wasUp,now,nowUp,vars)=>now===null||now===undefined||e===undefined||(typeof e==='boolean'?e:ev(e,{root:new Snap(db),data:new Snap(was,wasUp),newData:new Snap(now,nowUp),auth,vars}))===true;
  const at=N[N.length-1];if(at&&at.depth===path.length){
    const walk=(r,vars,was,wasUp,now,nowUp)=>{if(!ok1(r['.validate'],was,wasUp,now,nowUp,vars))return false;if(!now||typeof now!=='object')return true;
      const ws=new Snap(was,wasUp),ns=new Snap(now,nowUp);
      return Object.keys(now).every(k=>{let c=r[k];const v=Object.assign({},vars);if(c===undefined){const wk=Object.keys(r).find(x=>x.startsWith('$'));if(wk){c=r[wk];v[wk]=k}}return !c||typeof c!=='object'||walk(c,v,was&&typeof was==='object'?was[k]:null,ws,now[k],ns)})};
    const b=path.slice(0,-1),wp=new Snap(db).child(b.join('/')),np=new Snap(after).child(b.join('/'));
    if(!walk(at.r,at.vars,get(db,path),wp,get(after,path),np))return false}
  return true}
// Several paths written at once (update): each is checked against the data before, and what all of them leave behind. Returns the new data, or null.
function canUpdate(db,auth,o){
  let after=db;for(const [p,v] of Object.entries(o))after=set(after,p.split('/').filter(Boolean),v);
  return Object.entries(o).every(([p,v])=>canWrite(db,auth,p,v,after))?after:null}
// q = {orderByChild, equalTo} when only some records are asked for
function canRead(db,auth,pathStr,q){const path=pathStr.split('/').filter(Boolean);for(const n of nodes(path)){const e=n.r['.read'];if(e===undefined)continue;const r=typeof e==='boolean'?e:ev(e,{root:new Snap(db),data:new Snap(get(db,path.slice(0,n.depth))),newData:null,auth,query:q,vars:n.vars});if(r)return true}return false}
module.exports={canUpdate,canWrite,canRead};
if(require.main===module){
  const MAIL=process.argv[3]||'your.email@example.com';
  const P=(o)=>Object.assign({score:false,stream:false,squad:false,fixtures:false,media:false,settings:false,finesSee:false,finesEdit:false,availAll:false,users:false,clear:false,juniors:false,members:false},o);
  const db0={roles:{admin:{name:'Admin',p:P({score:true,stream:true,squad:true,fixtures:true,media:true,settings:true,finesSee:true,finesEdit:true,availAll:true,users:true,clear:true})},
      captain:{name:'Captain',p:P({score:true,stream:true,squad:true,fixtures:true,media:true,settings:true,finesSee:true,finesEdit:true,availAll:true})},
      player:{name:'Player',p:P({score:true,stream:true,finesSee:true})},
      rtreas:{name:'Treasurer',p:P({finesSee:true,finesEdit:true})}},
    users:{uM:{email:MAIL},uA:{email:'a@x',r:'admin'},uC:{email:'c@x',r:'captain'},uP:{email:'p@x',r:'player',mid:'m1'},uT:{email:'t@x',r:'rtreas'},
      uL:{email:'old@x',ok:true},uN:{email:'n@x',req:true},uR:{email:'r@x',r:'removed',ok:false}},
    matches:{x:{a:1},lk:{a:1},old:{a:1}},fines:{f1:{amt:1}},settings:{join:{code:'MKCCAB12'}},tournaments:{t1:{name:'Summer Cup',join:'JOIN1234',admins:{uBP:{name:'Bletchley player'}},fx:{f1:{a:'ta',b:'tb'}}},t3:{name:'Paused Cup',join:'JOIN5678',joinOff:true}},treq:{t1:{uY:{olney:{team:'Olney',status:'pending',code:'JOIN1234'}}}},locks:{lk:{uid:'uC',at:Date.now()},old:{uid:'uC',at:Date.now()-3*3600e3}}};
  // Multi-club (1.32.1-ah7): the club above is MKCC, stored under clubs/mkcc. Club B (bcc) has its own admin and player.
  const mk=JSON.parse(JSON.stringify(db0));
  const bcc={roles:JSON.parse(JSON.stringify(mk.roles)),users:{uBA:{email:'ba@x',r:'admin',owner:true},uBP:{email:'bp@x',r:'player',mid:'b1'}},matches:{bm:{a:1}},fines:{bf:{amt:5}},settings:{join:{code:'BCCCODE99'}},avail:{fx:{b1:{v:'yes'}}},club:{main:{name:'B'}}};
  const db={settings:{master:true},clubIndex:{mkcc:{name:'Milton Keynes CC',status:'active',by:'uOwner'},bcc:{name:'Bletchley CC',status:'active',by:'uBA'},pend:{name:'Pending CC',status:'pending',by:'uQ'},susp:{name:'Gone CC',status:'suspended',by:'uS'}},
    codes:{MKCCAB12:{c:'mkcc'},BCCCODE99:{c:'bcc'}},members:{uA:{c:'mkcc'},uBA:{c:'bcc'}},
    pids:{'pc-pla123':{u:'uP',at:1},'pc-pat456':{u:'uP',at:1}},
    clubs:{mkcc:mk,bcc,pend:{roles:JSON.parse(JSON.stringify(mk.roles)),users:{uQ:{email:'q@x',r:'admin',owner:true}},settings:{join:{code:'PENDCODE1'}}},susp:{roles:JSON.parse(JSON.stringify(mk.roles)),users:{uS:{email:'s@x',r:'admin',owner:true}}}}};
  const A={Own:{uid:'uOwner',token:{email:'o@x'}},BA:{uid:'uBA',token:{email:'ba@x'}},BP:{uid:'uBP',token:{email:'bp@x'}},Q:{uid:'uQ',token:{email:'q@x'}},S:{uid:'uS',token:{email:'s@x'}},Y:{uid:'uY',token:{email:'y@x'}},M:{uid:'uM',token:{email:MAIL}},A:{uid:'uA',token:{email:'a@x'}},C:{uid:'uC',token:{email:'c@x'}},P:{uid:'uP',token:{email:'p@x'}},T:{uid:'uT',token:{email:'t@x'}},L:{uid:'uL',token:{email:'old@x'}},N:{uid:'uN',token:{email:'n@x'}},R:{uid:'uR',token:{email:'r@x'}},X:{uid:'uX',token:{email:'x@x'}},anon:null};
  Object.values(A).forEach(a=>{if(a)a.token.email_verified=true});// existing cases: confirmed emails
  A.V={uid:'uV',token:{email:'v@x',email_verified:false}};// new account, email not confirmed (1.32.1-ah28)
  let PNN=0;
  const T=[ // [who, op, path, value, expected]
    ['V','w','users/uV',{email:'v@x',req:true},false],['X','w','users/uX',{email:'someone.else@x',req:true},false],['X','w','users/uX',{req:true},false],['X','w','users/uX',{email:'x@x',name:'X',at:1,req:true,want:'parent'},true],
    // take back your own unanswered request; not someone else's, and not once you have been approved or removed
    ['N','w','users/uN',null,true],['X','w','users/uN',null,false],['P','w','users/uP',null,false],['R','w','users/uR',null,false],['L','w','users/uL',null,false],
    ['anon','r','matches',null,true],['anon','w','matches/y',{a:1},false],['anon','r','fines',null,false],
    ['P','w','matches/y',{a:1},true],['T','w','matches/y',{a:1},false],['L','w','matches/y',{a:1},true],['R','w','matches/y',{a:1},false],['N','w','matches/y',{a:1},false],
    ['P','w','fines/f2',{amt:2},false],['T','w','fines/f2',{amt:2},true],['C','w','fines/f2',{amt:2},true],['P','r','fines',null,true],['T','r','fines',null,true],['N','r','fines',null,false],
    ['P','w','avail/fx1/m1',{v:'yes'},true],['P','w','avail/fx1/m2',{v:'yes'},false],['C','w','avail/fx1/m2',{v:'no'},true],['P','w','avail/fx1/m1',{v:'maybe'},false],['A','w','avail',null,true],['P','w','avail',null,false],
    // standby stream privacy (1.32.1-ai31): stream permission sets public/unlisted per channel; approved users read
    ['C','w','settings/ytsb',{p2:'public',at:1,by:'c@x'},true],['A','w','settings/ytsb',{p1:'unlisted',p2:'public',at:1,by:'a@x'},true],['T','w','settings/ytsb',{p2:'public',at:1,by:'t@x'},false],['N','w','settings/ytsb',{p2:'public',at:1,by:'n@x'},false],
    ['C','w','settings/ytsb',{p2:'secret',at:1,by:'c@x'},false],['C','w','settings/ytsb',{p1:'private',at:1,by:'c@x'},false],['C','w','settings/ytsb',{p2:'public'},false],['C','w','settings/ytsb',{p2:'public',at:'now',by:'c@x'},false],
    ['P','r','settings/ytsb',null,true],['N','r','settings/ytsb',null,false],['anon','r','settings/ytsb',null,false],
    // nets streams planned in the app (1.32.1-ai36): stream permission writes, approved users read, fields checked
    ['C','w','ytnets/n1',{date:'2026-12-28',time:'21:00',ch:2,priv:'public',at:1,by:'c@x'},true],['A','w','ytnets/n1',{date:'2026-12-28',time:'19:30',ch:1,priv:'unlisted',title:'1st XI nets',at:1,by:'a@x'},true],['T','w','ytnets/n1',{date:'2026-12-28',time:'21:00',ch:2,priv:'public',at:1,by:'c@x'},false],['N','w','ytnets/n1',{date:'2026-12-28',time:'21:00',ch:2,priv:'public',at:1,by:'c@x'},false],['anon','w','ytnets/n1',{date:'2026-12-28',time:'21:00',ch:2,priv:'public',at:1,by:'c@x'},false],
    ['C','w','ytnets/n1',{date:'2026-12-28',time:'21:00',ch:3,priv:'public',at:1,by:'c@x'},false],['C','w','ytnets/n1',{date:'2026-12-28',time:'21:00',ch:2,priv:'private',at:1,by:'c@x'},false],
    ['C','w','ytnets/n1',{date:'28/12/2026',time:'21:00',ch:2,priv:'public',at:1,by:'c@x'},false],['C','w','ytnets/n1',{date:'2026-12-28',time:'9pm',ch:2,priv:'public',at:1,by:'c@x'},false],
    ['C','w','ytnets/n1',{date:'2026-12-28',time:'21:00',ch:2,priv:'public'},false],
    ['C','w','ytnets/n1',{date:'2026-12-28',time:'21:00',ch:2,priv:'public',at:1,by:'c@x',title:'x'.repeat(61)},false],['C','w','ytnets/bad id',{date:'2026-12-28',time:'21:00',ch:2,priv:'public',at:1,by:'c@x'},false],
    ['C','w','ytnets/n1',null,true],['T','w','ytnets/n1',null,false],['P','r','ytnets',null,true],['N','r','ytnets',null,false],['anon','r','ytnets',null,false],
    ['C','w','club/main',{a:1},true],['P','w','club/main',{a:1},false],['P','r','club',null,true],['N','r','club',null,false],
    ['P','w','cards/m1/m',{s:1},true],['P','w','cards/m1/photo','x',false],['C','w','cards/m1/photo','x',false],['C','w','cards/m1/photo','data:image/jpeg;base64,AA',true],
    // one photo (1.32.1-ai7): a player sets or removes only their own linked card photo
    ['P','w','cards/m1/photo','data:image/jpeg;base64,AA',true],['P','w','cards/m1/photo',null,true],['P','w','cards/m2/photo','data:image/jpeg;base64,AA',false],['T','w','cards/m1/photo','data:image/jpeg;base64,AA',false],['N','w','cards/m1/photo','data:image/jpeg;base64,AA',false],['P','w','cards/m1/photo','data:text/html,x',false],
    ['P','w','fixtures/fx1/matchId','x',true],['P','w','fixtures/fx1',{d:1},false],['C','w','fixtures/fx1',{d:1},true],
    // tournaments (1.32.1-ah12): public to read; fixtures permission sets up; a scorer may only link a match to a fixture
    ['anon','r','tournaments',null,true],['anon','w','tournaments/t2',{name:'Cup'},false],['P','w','tournaments/t2',{name:'Cup X'},false],['T','w','tournaments/t1/fx/f1/matchId','m1',false],
    ['C','w','tournaments/t2',{name:'Winter Cup'},true],['A','w','tournaments/t2',{name:'Winter Cup'},true],['C','w','tournaments/t2',{name:'X'},false],['C','w','tournaments/t1',null,true],
    ['P','w','tournaments/t1/fx/f1/matchId','m1',true],['P','w','tournaments/t1/fx/f1',{a:'ta',b:'tc'},false],['P','w','tournaments/t1/fx/f1/matchId',{x:1},false],['C','w','tournaments/t1/fx/f1',{a:'ta',b:'tb',date:'2027-05-01'},true],
    ['P','w','sponsors/s',{a:1},false],['C','w','sponsors/s',{a:1},true],['P','w','settings/dls',{a:1},false],
    ['A','r','users',null,true],['C','r','users',null,false],['P','r','users/uP',null,true],
    ['A','w','users/uN',{email:'n@x',r:'captain'},true],['A','w','users/uN',{email:'n@x',r:'admin'},false],['A','w','users/uC',{email:'c@x',r:'player'},true],
    ['A','w','users/uA2',{email:'z',r:'admin'},false],['A','w','users/uM',{email:MAIL,r:'player'},false],['A','w','users/uM',null,false],
    ['C','w','users/uN',{email:'n@x',r:'captain'},false],['N','w','users/uN',{email:'n@x',r:'admin'},false],['X','w','users/uX',{email:'x@x',req:true},true],['X','w','users/uX',{email:'x@x',r:'admin'},false],
    ['P','w','users/uP',{email:'p@x',r:'admin',mid:'m1'},false],['A','w','users/uA',{email:'a@x',r:'admin',mid:'m9'},true],['A','w','users/uA',{email:'a@x',r:'player'},false],
    ['M','w','roles/admin',{name:'Admin',p:P({users:true})},true],['A','w','roles/admin',{name:'Boss',p:P({users:true})},false],['A','w','roles/captain',{name:'Captain',p:P({score:true,clear:true})},true],
    ['A','w','roles/rnew',{name:'X',p:P({users:true})},false],['C','w','roles/rnew',{name:'X',p:P({score:true})},false],['A','w','roles/rnew',{name:'X',p:P({score:true})},true],
    ['T','r','roles',null,true],['M','r','settings/master',null,true],['A','r','settings/master',null,false],['P','r','settings/master',null,false],['N','r','roles',null,false],
    ['P','w','matches/lk',{a:2},false],['C','w','matches/lk',{a:2},true],['P','w','matches/old',{a:2},true],['P','w','matches/new',{a:2},true],['A','w','matches',null,true],['P','w','matches',null,false],
    ['P','w','locks/lk',{uid:'uP',at:1},true],['P','w','locks/lk',{uid:'uC',at:1},false],['T','w','locks/lk',{uid:'uT',at:1},false],['anon','r','locks',null,false],
    ['X','w','users/uX',{email:'x@x',r:'player',code:'MKCCAB12',self:true},false],['X','w','users/uX',{email:'x@x',r:'player',code:'WRONG123'},false],['X','w','users/uX',{email:'x@x',r:'captain',code:'MKCCAB12'},false],
    ['N','w','users/uN',{email:'n@x',r:'player',code:'MKCCAB12'},false],['R','w','users/uR',{email:'r@x',r:'player',code:'MKCCAB12'},false],['X','w','users/uX',{email:'x@x',r:'player',code:'MKCCAB12',mid:'m1'},false],
    ['P','r','settings/join',null,false],['A','r','settings/join',null,true],['A','w','settings/join',{code:'NEWCODE1'},true],['C','w','settings/join',{code:'NEWCODE1'},false],
  ];
  const CPx=p=>p==='settings/master'?p:'clubs/mkcc/'+p;
  for(const t of T)t[2]=CPx(t[2]);
  let fn=0;
  const X=[ // cross-club, club index, codes and members (paths are exact)
    // tournaments (1.32.1-ah12): co-admins from any club run that tournament only; the host club owner can always step in
    ['BP','w','clubs/mkcc/tournaments/t1/fx/f9',{a:'ta',b:'tb'},true],['BP','w','clubs/mkcc/tournaments/t1/name','Summer Cup 2',true],['BP','w','clubs/mkcc/tournaments/t1/adj/a1',{team:'ta',pts:-2,note:'x'},true],
    ['BP','w','clubs/mkcc/tournaments/t1/admins/uY',{name:'Y'},false],['BP','w','clubs/mkcc/tournaments/t1',null,false],['BP','w','clubs/mkcc/tournaments/t3/fx/f1',{a:'x'},false],['BP','w','clubs/mkcc/fixtures/fx9',{d:1},false],['BP','r','clubs/mkcc/fines',null,false],
    ['BP','w','clubs/mkcc/tournaments/t1/logo','data:text/html,x',false],['BP','w','clubs/mkcc/tournaments/t1/logo','data:image/png;base64,AA',true],
    ['Own','w','clubs/mkcc/tournaments/t9',{name:'Owner Cup'},true],['Own','w','clubs/mkcc/tournaments/t1/admins/uY',{name:'Y'},true],
    // join requests: own request with the current code, not while paused; see and withdraw your own; admins see and decide all
    ['Y','w','clubs/mkcc/treq/t1/uY/wolves',{team:'Wolves',status:'pending',code:'JOIN1234'},true],['Y','w','clubs/mkcc/treq/t1/uY/wolves',{team:'Wolves',status:'pending',code:'OLD12345'},false],
    ['Y','w','clubs/mkcc/treq/t1/uY/wolves',{team:'Wolves',status:'approved',code:'JOIN1234'},false],['Y','w','clubs/mkcc/treq/t3/uY/wolves',{team:'Wolves',status:'pending',code:'JOIN5678'},false],
    ['Y','w','clubs/mkcc/treq/t1/uX/wolves',{team:'Wolves',status:'pending',code:'JOIN1234'},false],['Y','w','clubs/mkcc/treq/t1/uY/olney',{team:'Olney',status:'withdrawn',code:'JOIN1234'},true],
    ['Y','r','clubs/mkcc/treq/t1/uY',null,true],['Y','r','clubs/mkcc/treq/t1',null,false],['anon','r','clubs/mkcc/treq/t1',null,false],['BP','r','clubs/mkcc/treq/t1',null,true],['C','r','clubs/mkcc/treq/t1',null,true],
    ['BP','w','clubs/mkcc/treq/t1/uY/olney',{team:'Olney',status:'approved',code:'JOIN1234'},true],['P','w','clubs/mkcc/treq/t1/uY/olney',{team:'Olney',status:'approved'},false],
    ['BA','r','clubs/mkcc/users',null,false],['BA','r','clubs/mkcc/fines',null,false],['BA','r','clubs/mkcc/avail',null,false],['BA','r','clubs/mkcc/settings/join',null,false],['BA','r','clubs/mkcc/roles',null,false],
    ['BA','w','clubs/mkcc/matches/z',{a:1},false],['BA','w','clubs/mkcc/fines/f9',{amt:1},false],['BA','w','clubs/mkcc/users/uP',{email:'p@x',r:'admin'},false],['BA','w','clubs/mkcc/roles/player',{name:'P',p:P({users:true})},false],['BA','w','clubs/mkcc/settings/join',{code:'HACKED123'},false],
    ['BP','w','clubs/mkcc/avail/fx1/m1',{v:'yes'},false],['A','r','clubs/bcc/users',null,false],['A','r','clubs/bcc/fines',null,false],['A','w','clubs/bcc/matches/z',{a:1},false],['P','w','clubs/bcc/matches/z',{a:1},false],
    ['BA','r','clubs/bcc/users',null,true],['BA','w','clubs/bcc/fines/f9',{amt:1},true],['BP','w','clubs/bcc/matches/z',{a:1},true],['BP','r','clubs/bcc/fines',null,true],['anon','r','clubs/bcc/matches',null,true],['anon','r','clubs/bcc/fines',null,false],
    ['M','r','clubs/bcc/users',null,true],['M','w','clubs/bcc/fines/f9',{amt:1},true],['anon','r','clubs',null,false],['A','r','clubs',null,false],
    // owner of a club can give admin; another club's admin can't
    ['BA','w','clubs/bcc/users/uBP',{email:'bp@x',r:'admin',mid:'b1'},true],['BA','w','clubs/bcc/roles/admin',{name:'Boss',p:P({users:true})},true],['A','w','clubs/mkcc/users/uOwner',{email:'o@x',r:'player'},true],
    // joining: ask only (codes stopped working in 1.32.1-ah28), active clubs only
    ['Y','w','clubs/bcc/users/uY',{email:'y@x',r:'player',code:'BCCCODE99'},false],['Y','w','clubs/bcc/users/uY',{email:'y@x',r:'player',code:'MKCCAB12'},false],['Y','w','clubs/mkcc/users/uY',{email:'y@x',r:'player',code:'BCCCODE99'},false],
    ['Y','w','clubs/pend/users/uY',{email:'y@x',r:'player',code:'PENDCODE1'},false],['Y','w','clubs/pend/users/uY',{email:'y@x',req:true},false],['Y','w','clubs/bcc/users/uY',{email:'y@x',req:true},true],
    ['Y','w','members/uY',{c:'bcc'},false],['Y','w','members/uX',{c:'mkcc'},false],['A','w','members/uA',{c:'bcc'},false],['A','w','members/uA',{c:'mkcc'},true],['A','w','members/uA',null,true],['A','r','members/uA',null,true],['A','r','members/uBA',null,false],['anon','r','members',null,false],
    // codes: lookup one, never list; only that club's user managers can set or remove
    ['anon','r','codes/MKCCAB12',null,true],['anon','r','codes',null,false],['A','w','codes/NEWMKCC99',{c:'mkcc'},true],['A','w','codes/NEWMKCC99',{c:'bcc'},false],['BA','w','codes/MKCCAB12',null,false],['BA','w','codes/MKCCAB12',{c:'bcc'},false],['A','w','codes/MKCCAB12',null,true],['C','w','codes/NEWMKCC99',{c:'mkcc'},false],['A','w','codes/bad.code',{c:'mkcc'},false],['A','w','codes/SHORT',{c:'mkcc'},false],
    // registering a club: pending, own name on it, one club per account; nobody but the Master approves
    ['Y','w','clubIndex/newcc',{name:'New CC',status:'pending',by:'uY'},true],['Y','w','clubIndex/newcc',{name:'New CC',status:'pending',by:'uY',email:'y@x'},false],['V','w','clubIndex/newcc',{name:'New CC',status:'pending',by:'uV'},false],['Y','w','clubIndex/newcc',{name:'New CC',status:'active',by:'uY'},false],['Y','w','clubIndex/newcc',{name:'New CC',status:'pending',by:'uZ'},false],['A','w','clubIndex/newcc',{name:'New CC',status:'pending',by:'uA'},false],['Y','w','clubIndex/Bad_Id',{name:'New CC',status:'pending',by:'uY'},false],['Y','w','clubIndex/bcc',{name:'Mine',status:'pending',by:'uY'},false],
    ['Q','w','clubIndex/pend',{name:'Pending CC',status:'active',by:'uQ'},false],['Q','w','clubIndex/pend',{name:'Pending Cricket Club',status:'pending',by:'uQ'},true],['BA','w','clubIndex/mkcc',{name:'MKCC',status:'suspended',by:'uOwner'},false],['M','w','clubIndex/pend',{name:'Pending CC',status:'active',by:'uQ'},true],['anon','r','clubIndex',null,true],
    // test areas (1.32.1-ai35): a Master can create a preview's test area (active, marked test) and copy Dev data into it; nobody else can
    ['M','w','clubIndex/test-ai',{name:'Test area · Aamir',short:'MKCC',status:'active',by:'uM',who:'pc-mas123',at:1,test:true,from:'mkcc'},true],
    ['M','w','clubs/test-ai/club/main',{name:'Milton Keynes CC',short:'MKCC',teams:['1st XI','2nd XI']},true],['M','w','clubs/test-ai/fixtures',{f1:{date:'2027-05-08',opp:'Chinnor'}},true],
    ['M','w','clubs/test-ai/cards/m1/photo','data:image/jpeg;base64,AA',true],['M','w','clubs/test-ai/matches',null,true],
    ['A','w','clubIndex/test-ai',{name:'Test area · Aamir',status:'active',by:'uA',test:true},false],['Y','w','clubIndex/test-ai',{name:'Test area',status:'active',by:'uY',test:true},false],
    ['A','w','clubs/test-ai/club/main',{name:'X'},false],['P','w','clubs/test-ai/fixtures/f1',{date:'2027-05-08'},false],
    // pending club owner can set the club up; suspended club is frozen
    ['Q','w','clubs/pend/matches/z',{a:1},true],['S','w','clubs/susp/matches/z',{a:1},false],['S','r','clubs/susp/users',null,false],
  ];
  // Player profiles (1.32.1-ah9): personal details seen by the player and the club's user managers only
  db.clubs.mkcc.profiles={uP:{first:'Pat',pid:'pc-pla123',dob:'1990-05-01',post:'MK9 3EP'}};
  const PR=(o)=>Object.assign({first:'Pat',last:'Lee',pid:'pc-pla123',dob:'1990-05-01',gender:'m',post:'MK9 3EP',prole:'ar',bat:'rhb',bowl:'raf',at:1},o);
  const X2=[
    ['P','r','clubs/mkcc/profiles/uP',null,true],['P','r','clubs/mkcc/profiles/uC',null,false],['P','r','clubs/mkcc/profiles',null,false],['A','r','clubs/mkcc/profiles',null,true],['A','r','clubs/mkcc/profiles/uP',null,true],
    ['C','r','clubs/mkcc/profiles',null,false],['C','r','clubs/mkcc/profiles/uP',null,false],['anon','r','clubs/mkcc/profiles/uP',null,false],['BA','r','clubs/mkcc/profiles/uP',null,false],['M','r','clubs/mkcc/profiles',null,true],
    ['P','w','clubs/mkcc/profiles/uP',PR(),true],['P','w','clubs/mkcc/profiles/uP',PR({photo:'data:image/webp;base64,AAA'}),true],['P','w','clubs/mkcc/profiles/uC',PR({pid:null}),false],
    ['A','w','clubs/mkcc/profiles/uP',PR({first:'Patrick'}),true],['C','w','clubs/mkcc/profiles/uP',PR(),false],['BA','w','clubs/mkcc/profiles/uP',PR(),false],
    ['P','w','clubs/mkcc/profiles/uP',PR({pid:'pc-pat456'}),false],['P','w','clubs/mkcc/profiles/uP',PR({pid:null}),false],['A','w','clubs/mkcc/profiles/uC',PR(),false],
    ['P','w','clubs/mkcc/profiles/uP',PR({hid:true}),true],['P','w','clubs/mkcc/profiles/uP',PR({hid:'yes'}),false],['P','w','clubs/mkcc/profiles/uP',PR({gender:'z'}),false],['P','w','clubs/mkcc/profiles/uP',PR({bowl:'fast'}),false],['P','w','clubs/mkcc/profiles/uP',PR({prole:'captain'}),false],['P','w','clubs/mkcc/profiles/uP',PR({photo:'https://x/y.jpg'}),false],['P','w','clubs/mkcc/profiles/uP',PR({dob:'1 May 1990'}),false],['P','w','clubs/mkcc/profiles/uP',PR({first:'x'.repeat(41)}),false],
    ['N','w','clubs/mkcc/profiles/uN',{first:'Nia',at:1},false],['R','w','clubs/mkcc/profiles/uR',{first:'Rob',at:1},false],['T','w','clubs/mkcc/profiles/uT',{first:'Tom',at:1},true],
    ['Y','w','pids/pc-yyy111',{u:'uY',at:1},true],['Y','w','pids/pc-pla123',{u:'uY',at:1},false],['Y','w','pids/pc-zzz111',{u:'uX',at:1},false],['Y','w','pids/PC-YYY111',{u:'uY',at:1},false],['Y','w','pids/pc-yy1111',{u:'uY',at:1},false],
    ['A','w','pids/pc-pat777',{u:'uP',c:'mkcc',at:1},true],['A','w','pids/pc-pat777',{u:'uNOPE',c:'mkcc',at:1},false],['C','w','pids/pc-pat777',{u:'uP',c:'mkcc',at:1},false],['BA','w','pids/pc-pat777',{u:'uP',c:'mkcc',at:1},false],['BA','w','pids/pc-pat777',{u:'uP',c:'bcc',at:1},false],['A','w','pids/pc-pla123',{u:'uP',c:'mkcc',at:1},false],['A','w','clubs/mkcc/profiles/uT',{first:'Tom',pid:'pc-pla123'},false],['anon','r','pids/pc-pla123',null,false],['Y','r','pids/pc-pla123',null,true],['Y','r','pids',null,false],['P','w','pids/pc-pla123',null,false],['Y','w','pids/pc-pla123',null,false],
  ];
  for(const x of X2)X.push(x);
  // Club profile and club IDs (1.32.1-ah10): public page for everyone; contacts for the club's admins; club ID reserved once, never changed
  db.clubIndex.bcc.cid='cl-bcc111';db.cids={'cl-bcc111':{c:'bcc',at:1},'cl-mkc222':{c:'mkcc',at:1}};
  db.clubs.bcc.profile={pub:{bio:'Hi'},priv:{sec:{n:'Sec',e:'s@x',p:'07000'}}};
  const PUB=o=>Object.assign({bio:'Friendly club',c1:'#0b4169',c2:'#f2b705',grounds:[{n:'Main',post:'MK9 3EP'}]},o);
  const X3=[
    ['anon','r','clubs/bcc/profile/pub',null,true],['anon','r','clubs/bcc/profile/priv',null,false],['BP','r','clubs/bcc/profile/priv',null,false],['BA','r','clubs/bcc/profile/priv',null,true],
    ['A','r','clubs/bcc/profile/priv',null,false],['C','r','clubs/mkcc/profile/priv',null,false],['T','r','clubs/mkcc/profile/priv',null,false],['C','w','clubs/mkcc/profile/priv',{sec:{n:'X'}},false],['A','w','clubs/mkcc/profile/priv',{sec:{n:'X'}},true],['T','w','clubs/mkcc/profile/pub',PUB(),false],['M','r','clubs/bcc/profile/priv',null,true],
    ['BA','w','clubs/bcc/profile/pub',PUB(),true],['BP','w','clubs/bcc/profile/pub',PUB(),false],['A','w','clubs/bcc/profile/pub',PUB(),false],['anon','w','clubs/bcc/profile/pub',PUB(),false],
    ['C','w','clubs/mkcc/profile/pub',PUB(),true],['P','w','clubs/mkcc/profile/pub',PUB(),false],['BA','w','clubs/bcc/profile/priv',{sec:{n:'X'}},true],['BP','w','clubs/bcc/profile/priv',{sec:{n:'X'}},false],
    ['BA','w','clubs/bcc/profile/pub',PUB({c1:'red'}),false],['BA','w','clubs/bcc/profile/pub',PUB({crest:'https://x/logo.png'}),false],['BA','w','clubs/bcc/profile/pub',PUB({crest:'data:image/png;base64,AA'}),true],['BA','w','clubs/bcc/profile/pub',PUB({bio:'x'.repeat(301)}),false],
    ['Q','w','clubs/pend/profile/pub',PUB(),true],['Q','r','clubs/pend/profile/priv',null,true],['S','w','clubs/susp/profile/pub',PUB(),false],
    ['BA','w','cids/cl-bcc999',{c:'bcc',at:1},true],['BP','w','cids/cl-bcc999',{c:'bcc',at:1},false],['BA','w','cids/cl-mkc999',{c:'mkcc',at:1},false],['A','w','cids/cl-mkc999',{c:'mkcc',at:1},true],
    ['Q','w','cids/cl-pen123',{c:'pend',at:1},true],['BA','w','cids/cl-bcc111',{c:'bcc',at:2},false],['BA','w','cids/cl-bcc111',null,false],['BA','w','cids/bcc-111',{c:'bcc',at:1},false],['BA','w','cids/cl-bc1111',{c:'bcc',at:1},false],
    ['anon','r','cids/cl-bcc111',null,false],['BP','r','cids/cl-bcc111',null,true],['BP','r','cids',null,false],
    ['BA','w','clubIndex/bcc',{name:'Bletchley CC',short:'BCC',status:'active',by:'uBA',cid:'cl-bcc111'},true],['BA','w','clubIndex/bcc',{name:'Bletchley CC',status:'active',by:'uBA',cid:'cl-mkc222'},false],
    ['BA','w','clubIndex/bcc',{name:'Bletchley CC',status:'active',by:'uBA'},false],['BA','w','clubIndex/bcc',{name:'Bletchley CC',short:'TOOLONGNAME',status:'active',by:'uBA',cid:'cl-bcc111'},false],
    ['A','w','clubIndex/mkcc',{name:'Milton Keynes CC',status:'active',by:'uOwner',cid:'cl-mkc222'},true],['A','w','clubIndex/mkcc',{name:'Milton Keynes CC',status:'active',by:'uOwner',cid:'cl-bcc111'},false],
    ['BP','w','clubIndex/bcc',{name:'Bletchley CC',status:'active',by:'uBA',cid:'cl-bcc111'},false],
  ];
  for(const x of X3)X.push(x);
  // Juniors (1.32.1-ah11): uP is a parent who added junior j1; uW is a safeguarding officer (Juniors permission only); uC is a captain (no Juniors permission)
  db.clubs.mkcc.roles.rsafe={name:'Safeguarding',p:P({juniors:true})};db.clubs.mkcc.users.uW={email:'w@x',r:'rsafe'};A.W={uid:'uW',token:{email:'w@x'}};
  db.pids['pc-sam111']={u:'uP',at:1};
  const JV=(o)=>Object.assign({first:'Sam',last:'Khan',dob:'2014-06-01',rel:'parent',gname:'Pat Khan',phone:'07700 900123',c:{name:false,stream:false,photo:false},pid:'pc-sam111',at:1},o);
  db.clubs.mkcc.juniors={uP:{j1:JV()}};db.clubs.mkcc.jflags={j1:{g:'uP',name:false,stream:false,photo:false}};
  const JF=(o)=>Object.assign({g:'uP',name:true,stream:false,photo:false},o);
  const XJ=[
    ['P','r','clubs/mkcc/juniors/uP',null,true],['P','r','clubs/mkcc/juniors',null,false],['C','r','clubs/mkcc/juniors/uP',null,false],['T','r','clubs/mkcc/juniors',null,false],['anon','r','clubs/mkcc/juniors/uP',null,false],
    ['W','r','clubs/mkcc/juniors',null,true],['A','r','clubs/mkcc/juniors',null,true],['M','r','clubs/mkcc/juniors',null,true],['BA','r','clubs/mkcc/juniors',null,false],['BA','r','clubs/mkcc/juniors/uP',null,false],
    ['P','w','clubs/mkcc/juniors/uP/j1',JV({c:{name:true,stream:true,photo:false}}),true],['P','w','clubs/mkcc/juniors/uP/j2',JV({pid:null,first:'Ria'}),true],['P','w','clubs/mkcc/juniors/uP/j1',null,true],
    ['T','w','clubs/mkcc/juniors/uP/j1',JV(),false],['C','w','clubs/mkcc/juniors/uC/j9',JV({pid:null}),true],['T','w','clubs/mkcc/juniors/uC/j9',JV({pid:null}),false],['N','w','clubs/mkcc/juniors/uN/j9',JV({pid:null}),false],['R','w','clubs/mkcc/juniors/uR/j9',JV({pid:null}),false],
    ['W','w','clubs/mkcc/juniors/uP/j1',JV({phone:'07700 900999'}),true],['BA','w','clubs/mkcc/juniors/uP/j1',JV(),false],
    ['P','w','clubs/mkcc/juniors/uP/j1',JV({rel:'uncle'}),false],['P','w','clubs/mkcc/juniors/uP/j1',JV({dob:'1 June 2014'}),false],['P','w','clubs/mkcc/juniors/uP/j1',JV({c:{name:'yes',stream:false,photo:false}}),false],['P','w','clubs/mkcc/juniors/uP/j1',JV({first:''}),false],
    ['P','w','clubs/mkcc/juniors/uP/j1',JV({pid:'pc-pla123'}),false],['C','w','clubs/mkcc/juniors/uC/j9',JV(),false],['P','w','clubs/mkcc/juniors/uP/j1',JV({phone:'call me'}),false],
    ['P','r','clubs/mkcc/jflags',null,true],['T','r','clubs/mkcc/jflags',null,true],['N','r','clubs/mkcc/jflags',null,false],['anon','r','clubs/mkcc/jflags',null,false],['BA','r','clubs/mkcc/jflags',null,false],
    ['P','w','clubs/mkcc/jflags/j1',JF(),true],['P','w','clubs/mkcc/jflags/j1',JF({mid:'m1'}),false],['P','w','clubs/mkcc/jflags/j1',null,true],['P','w','clubs/mkcc/jflags/j7',JF(),false],
    ['C','w','clubs/mkcc/jflags/j1',JF({g:'uC'}),false],['C','w','clubs/mkcc/jflags/j1',JF({mid:'m1'}),false],['W','w','clubs/mkcc/jflags/j1',JF({mid:'m1'}),true],['A','w','clubs/mkcc/jflags/j1',JF({mid:'m1'}),true],
    ['P','w','clubs/mkcc/jflags/j1',JF({name:'yes'}),false],['BA','w','clubs/mkcc/jflags/j1',JF({mid:'m1'}),false],
    // an Admin whose role lacks Juniors (roles saved before 1.32.1-ah11) can't hand it out; the Master or club owner can
    ['A','w','clubs/mkcc/roles/rnew2',{name:'S',p:P({juniors:true})},false],['M','w','clubs/mkcc/roles/rnew2',{name:'S',p:P({juniors:true})},true],['W','w','clubs/mkcc/roles/rnew2',{name:'S',p:P({juniors:true})},false],
  ];
  for(const x of XJ)X.push(x);
  // Membership (1.32.1-ai9): uK is a treasurer (Membership permission only). Admins (Users permission) manage it too; P (linked to m1) reads only their own
  db.clubs.mkcc.roles.rmemb={name:'Treasurer M',p:P({members:true})};db.clubs.mkcc.users.uK={email:'k@x',r:'rmemb'};A.K={uid:'uK',token:{email:'k@x'}};
  db.clubs.mkcc.memb={'2026':{m1:{type:'full',due:120,paid:60,at:1,by:'uK'},m2:{type:'full',due:120,paid:0,at:1,by:'uK'}}};
  const MV=(o)=>Object.assign({type:'full',due:120,paid:120,method:'bank',date:'2026-04-02',note:'Paid by BACS',at:1,by:'uK'},o);
  const XM=[
    ['K','r','clubs/mkcc/memb',null,true],['A','r','clubs/mkcc/memb',null,true],['M','r','clubs/mkcc/memb',null,true],['C','r','clubs/mkcc/memb',null,false],['T','r','clubs/mkcc/memb',null,false],['anon','r','clubs/mkcc/memb/2026/m1',null,false],
    ['P','r','clubs/mkcc/memb/2026/m1',null,true],['P','r','clubs/mkcc/memb/2026/m2',null,false],['P','r','clubs/mkcc/memb/2026',null,false],['N','r','clubs/mkcc/memb/2026/m1',null,false],['BA','r','clubs/mkcc/memb',null,false],['BP','r','clubs/mkcc/memb/2026/m1',null,false],
    ['K','w','clubs/mkcc/memb/2026/m1',MV(),true],['A','w','clubs/mkcc/memb/2026/m3',{type:'full',ex:true,at:1,by:'uA'},true],['K','w','clubs/mkcc/memb/2026/m1',null,true],
    ['P','w','clubs/mkcc/memb/2026/m1',MV(),false],['C','w','clubs/mkcc/memb/2026/m1',MV(),false],['BA','w','clubs/mkcc/memb/2026/m1',MV(),false],
    ['K','w','clubs/mkcc/memb/26/m1',MV(),false],['K','w','clubs/mkcc/memb/2026/m1',MV({method:'bitcoin'}),false],['K','w','clubs/mkcc/memb/2026/m1',MV({paid:-5}),false],['K','w','clubs/mkcc/memb/2026/m1',MV({due:'120'}),false],
    ['K','w','clubs/mkcc/memb/2026/m1',MV({date:'2 April'}),false],['K','w','clubs/mkcc/memb/2026/m1',MV({note:'x'.repeat(201)}),false],['K','w','clubs/mkcc/memb/2026/m1',MV({at:null}),false],['K','w','clubs/mkcc/memb/2026/m1',MV({ex:'yes'}),false],
    ['P','r','clubs/mkcc/settings/memb',null,true],['N','r','clubs/mkcc/settings/memb',null,false],['K','w','clubs/mkcc/settings/memb',{fees:[{id:'full',n:'Full',a:120}]},true],['A','w','clubs/mkcc/settings/memb',{fees:[{id:'full',n:'Full',a:100}]},true],['C','w','clubs/mkcc/settings/memb',{fees:[]},false],['P','w','clubs/mkcc/settings/memb',{fees:[]},false],
    // an Admin can't hand out Membership unless their own role has it (roles saved before 1.32.1-ai9 don't); the Master can
    ['A','w','clubs/mkcc/roles/rnew3',{name:'Tr',p:P({members:true})},false],['M','w','clubs/mkcc/roles/rnew3',{name:'Tr',p:P({members:true})},true],['K','w','clubs/mkcc/roles/rnew3',{name:'Tr',p:P({members:true})},false],
  ];
  for(const x of XM)X.push(x);
  // YouTube scheduling (1.32.1-ai17): ytsched written only by the scheduler; fixtures carry ytAuto
  const XF=[
    ['A','w','clubs/mkcc/ytsched/fx-f1',{vid:'v1'},false],['anon','r','clubs/mkcc/ytsched',null,false],['P','r','clubs/mkcc/ytsched',null,true],
    ['A','w','clubs/mkcc/fixtures/f1',{date:'2027-05-08',team:'2nd XI',opp:'ATCC',ytAuto:'public'},true],
  ];
  for(const x of XF)X.push(x);
  // guardian can change consents once the squad link is set, but can't move the link
  var bad4=0;const db4=JSON.parse(JSON.stringify(db));db4.clubs.mkcc.jflags.j1.mid='m1';
  for(const [w,p,v,exp] of [['P','clubs/mkcc/jflags/j1',JF({mid:'m1',stream:true}),true],['P','clubs/mkcc/jflags/j1',JF({mid:'m2'}),false],['P','clubs/mkcc/jflags/j1',JF(),false]]){
    const got=canWrite(db4,A[w],p,v);if(got!==exp){bad4++;console.log('FAIL',w,'w',p,JSON.stringify(v),'expected',exp,'got',got)}}
  const db3=JSON.parse(JSON.stringify(db));db3.clubIndex.newcc={name:'New CC',status:'pending',by:'uY'};
  const Y3=[['Y','w','clubs/newcc/roles',{player:{name:'P',p:P({})}},true],['Y','w','clubs/newcc/users/uY',{email:'y@x',r:'admin',owner:true},true],['BA','w','clubs/newcc/users/uBA',{email:'ba@x',r:'admin'},false],['Y','w','clubs/newcc/club/main',{name:'New CC'},true],['Y','w','clubs/bcc/roles',{x:{name:'X',p:P({})}},false]];
  let bad=bad4;for(const [w,op,p,v,exp] of Y3){const got=op==='r'?canRead(db3,A[w],p):canWrite(db3,A[w],p,v);if(got!==exp){bad++;console.log('FAIL',w,op,p,JSON.stringify(v),'expected',exp,'got',got)}}
  // Favourites and menu tabs (1.32.1-ah20): prefs/<uid>, only the person themselves, JSON strings with size limits
  const FV=(o)=>Object.assign({favs:'[{"h":"#fixtures"}]',tabs:'["mc","stats","media"]',at:1},o||{});
  T.push(['P','w','prefs/uP',FV(),true],['P','r','prefs/uP',null,true],['P','w','prefs/uP',null,true],['P','w','prefs/uA',FV(),false],['P','r','prefs/uA',null,false],
    ['A','r','prefs/uP',null,false],['A','w','prefs/uP',FV(),false],['M','r','prefs/uP',null,true],['anon','r','prefs/uP',null,false],['anon','w','prefs/uP',FV(),false],
    ['P','w','prefs/uP',FV({favs:'x'.repeat(4001)}),false],['P','w','prefs/uP',FV({tabs:'x'.repeat(201)}),false],['P','w','prefs/uP',FV({favs:[1]}),false],['P','w','prefs/uP',{favs:'[]',at:1},false],['P','w','prefs/uP',FV({at:'now'}),false]);
  // My Profile tiles (1.32.1-ah25): prefs/<uid>.ptiles, a short JSON string, only the person themselves
  T.push(['P','w','prefs/uP',FV({ptiles:'["form","shape"]'}),true],['P','w','prefs/uP',FV({ptiles:'x'.repeat(401)}),false],['P','w','prefs/uP',FV({ptiles:3}),false],['A','w','prefs/uP',FV({ptiles:'[]'}),false]);
  // Home tiles (1.32.1-ah26): prefs/<uid>.htiles, the same way
  T.push(['P','w','prefs/uP',FV({favs:'null',htiles:'["next:h","favs:f"]'}),true],['P','w','prefs/uP',FV({htiles:'x'.repeat(401)}),false],['P','w','prefs/uP',FV({htiles:3}),false],['A','w','prefs/uP',FV({htiles:'[]'}),false]);
  // Club history without the six checks: the Master only (1.32.1-ah32). A leftover history permission from an older build gives nothing.
  db.clubs.mkcc.roles.admin.p.history=true;db.clubs.mkcc.roles.player.p.history=true;
  db.clubs.mkcc.hist={pub:{meta:{hash:'a',at:1},d:{players:'{}'}},club:{full:'{}'}};
  const HP=(o)=>Object.assign({meta:{hash:'ddb79a8a',at:1,by:'uM'},d:{players:'{}',bat:'{}'}},o||{});
  for(const w of ['A','C','P','T','L','N','R','BA','BP','anon'])for(const x of ['','/pub','/pub/meta','/pub/d/players','/club','/club/full'])T.push([w,'r','clubs/mkcc/hist'+x,null,false]);
  for(const w of ['A','C','P','L','N','BA','anon'])T.push([w,'w','clubs/mkcc/hist/pub',HP(),false],[w,'w','clubs/mkcc/hist/club',{full:'{}'},false],[w,'w','clubs/mkcc/hist',null,w==='A']);// an admin may always delete it
  T.push(['M','r','clubs/test-ah/hist/pub',null,true],['M','w','clubs/test-ah/hist/pub',HP(),true],['M','w','clubs/test-ah/hist/club',{full:'{}',review:'[]',meta:{hash:'x',at:1}},true],
    ['M','w','clubs/test-ah/hist/pub',{meta:{hash:'x',at:1}},false],['M','w','clubs/test-ah/hist/pub',HP({meta:{at:1}}),false],
    ['A','r','clubs/test-ah/hist/pub',null,false],['A','w','clubs/test-ah/hist/pub',HP(),false]);
  // not even the Master can load it into any other club: the Dev club, another club, another preview; clearing it is always allowed
  for(const c of ['mkcc','bcc','test-ai'])T.push(['M','w','clubs/'+c+'/hist',{pub:HP()},false],['M','w','clubs/'+c+'/hist/pub',HP(),false],['M','w','clubs/'+c+'/hist/club',{full:'{}'},false],['M','w','clubs/'+c+'/hist',null,true]);
  // Old statistics, the six checks (1.32.1-ah34). The club answers five (ask), the Master ticks them and opens the import (ok).
  const ASK=(o)=>Object.assign({country:'Pakistan',src:'Another app',perm:'Agreed in writing',told:'Told by letter',u18:'Names shortened',agree:'Signed by both',law:'Checked by a solicitor',at:5,by:'uA'},o||{});
  const OK=(o)=>Object.assign({ask:5,open:true,perm:true,told:true,u18:true,agree:true,law:true,who:'ah',note:'',at:6,by:'uM'},o||{});
  const OSX=[],os=(d,a)=>OSX.push([d,...a]),with_=(o)=>{const d=JSON.parse(JSON.stringify(db));d.oldstats=o;return d};
  const none=with_({}),sent=with_({mkcc:{ask:ASK()}}),open=with_({mkcc:{ask:ASK(),ok:OK()}}),shut=with_({mkcc:{ask:ASK(),ok:OK({open:false})}});
  os(none,['A','w','oldstats/mkcc/ask',ASK(),true]);os(sent,['A','w','oldstats/mkcc/ask',ASK({at:9}),true]);
  for(const w of ['C','P','N','BA','anon'])os(none,[w,'w','oldstats/mkcc/ask',ASK({by:'u'+w}),false]);
  for(const b of [{perm:'ok'},{law:null},{country:''},{src:'x'},{at:'5'},{by:'uP'},{told:'x'.repeat(501)},{extra:1}])os(none,['A','w','oldstats/mkcc/ask',ASK(b),false]);
  os(sent,['A','w','oldstats/mkcc/ask',ASK({law:'Changed quietly'}),false]);os(open,['A','w','oldstats/mkcc/ask',ASK({at:9}),false]);os(open,['A','w','oldstats/mkcc/ask',null,false]);
  for(const w of ['A','C','P','BA','anon'])for(const p of ['oldstats/mkcc/ok','oldstats/mkcc'])os(sent,[w,'w',p,p.endsWith('ok')?OK():{ask:ASK(),ok:OK()},false]);
  for(const w of ['A','P','anon'])os(sent,[w,'w','oldstats/mkcc/ok/open',true,false]);
  os(sent,['M','w','oldstats/mkcc/ok',OK(),true]);os(sent,['M','w','oldstats/mkcc/ok',OK({open:false,law:false,note:'Who checked it?'}),true]);
  for(const b of [{perm:false},{told:false},{u18:false},{agree:false},{law:false},{ask:4},{who:''},{open:'yes'},{extra:1}])os(sent,['M','w','oldstats/mkcc/ok',OK(b),false]);
  os(none,['M','w','oldstats/mkcc/ok',OK(),false]);os(sent,['M','w','oldstats/mkcc/ok/open',true,false]);os(open,['M','w','oldstats/mkcc/ok/open',false,true]);
  for(const [w,a,k,o] of [['M',true,true,true],['A',true,true,true],['C',false,false,true],['P',false,false,true],['N',false,false,false],['BA',false,false,false],['anon',false,false,false]])
    {os(open,[w,'r','oldstats/mkcc/ask',null,a]);os(open,[w,'r','oldstats/mkcc/ok',null,k]);os(open,[w,'r','oldstats/mkcc/ok/open',null,o])}
  // answers can't be deleted and sent again with the old time (1.32.1-ah35)
  for(const w of ['A','P'])for(const d of [sent,shut])os(d,[w,'w','oldstats/mkcc/ask',null,false]);
  // names taken out: ids only, admins add, nobody but them reads, nobody takes one off, and it works whether the import is open or not
  for(const d of [none,sent,open,shut])os(d,['A','w','oldstats/mkcc/gone/101',true,true]);
  {const g=with_({mkcc:{gone:{101:true}}});os(g,['A','r','oldstats/mkcc/gone',null,true]);for(const w of ['C','P','N','BA','anon'])os(g,[w,'r','oldstats/mkcc/gone',null,false]);
    for(const w of ['A','P'])os(g,[w,'w','oldstats/mkcc/gone/101',null,false]);os(g,['A','w','oldstats/mkcc/gone',null,false]);os(g,['A','w','oldstats/mkcc/gone/102','Alan',false])}
  for(const w of ['C','P','N','BA','anon'])os(open,[w,'w','oldstats/mkcc/gone/101',true,false]);
  for(const w of ['A','P','anon'])os(open,[w,'r','oldstats',null,false]);os(open,['M','r','oldstats',null,true]);
  // open: everyone approved reads pub; only admins read club, load and delete. Another club stays shut.
  for(const [w,p,c,wr] of [['M',true,true,true],['A',true,true,true],['C',true,false,false],['P',true,false,false],['N',false,false,false],['BA',false,false,false],['anon',false,false,false]]){
    os(open,[w,'r','clubs/mkcc/hist/pub',null,p]);os(open,[w,'r','clubs/mkcc/hist/pub/meta',null,p]);os(open,[w,'r','clubs/mkcc/hist/club',null,c]);
    os(open,[w,'w','clubs/mkcc/hist/pub',HP(),wr]);os(open,[w,'w','clubs/mkcc/hist/club',{full:'{}'},wr]);os(open,[w,'w','clubs/mkcc/hist',null,wr])}
  os(open,['M','w','clubs/bcc/hist/pub',HP(),false]);os(open,['BA','w','clubs/bcc/hist/pub',HP(),false]);os(open,['A','w','clubs/mkcc/hist/pub',{meta:{hash:'x',at:1}},false]);
  // sent but not approved, or closed again: nobody but the Master reads, nobody loads, and the admins can still delete it all
  for(const d of [sent,shut]){for(const w of ['A','C','P'])os(d,[w,'r','clubs/mkcc/hist/pub',null,false]);for(const w of ['M','A','P'])os(d,[w,'w','clubs/mkcc/hist/pub',HP(),false]);os(d,['M','w','clubs/mkcc/hist/pub/d/bat','{}',false]);
    os(d,['A','w','clubs/mkcc/hist',null,true]);os(d,['P','w','clubs/mkcc/hist',null,false])}
  for(const [d,w,op,p,v,exp] of OSX){const got=op==='r'?canRead(d,A[w],p):canWrite(d,A[w],p,v);if(got!==exp){bad++;console.log('FAIL old statistics',w,op,p,JSON.stringify(v),'expected',exp,'got',got)}}
  // Report and block (1.32.1-ah47)
  const RPX=[],rp=(d,...a)=>RPX.push([d,...a]),RQ=(o)=>Object.assign({k:'player',t:'m9',n:'Sam',c:'mkcc',why:'photo',at:5,st:'open'},o||{}),who=(b,u)=>with2({reporters:{[b]:{r1:{u,at:5}}}});
  const with2=(o)=>Object.assign(JSON.parse(JSON.stringify(db)),JSON.parse(JSON.stringify(o)));
  // the sender's record: your own, once, and nobody but a Master reads it
  rp(db,'P','w','reporters/mkcc/r1',{u:'uP',e:'p@x',at:5},true);rp(db,'P','w','reporters/mkcc/r1',{u:'uA',at:5},false);rp(db,'anon','w','reporters/mkcc/r1',{u:'uP',at:5},false);rp(db,'P','w','reporters/mkcc/r1',{u:'uP',at:5,x:1},false);
  for(const w of ['P','A']){rp(who('mkcc','uP'),w,'w','reporters/mkcc/r1',null,false);rp(who('mkcc','uP'),w,'w','reporters/mkcc/r1',{u:'u'+w,at:6},false);for(const q of ['reporters','reporters/mkcc','reporters/mkcc/r1'])rp(who('mkcc','uP'),w,'r',q,null,false)}
  rp(who('mkcc','uP'),'M','r','reporters',null,true);
  // sending: needs that record; any login can, also without a club; not with an outcome already in it
  rp(who('mkcc','uP'),'P','w','reports/mkcc/r1',RQ({note:'x'}),true);rp(who('mkcc','uX'),'X','w','reports/mkcc/r1',RQ(),true);rp(db,'P','w','reports/mkcc/r1',RQ(),false);rp(who('mkcc','uA'),'P','w','reports/mkcc/r1',RQ(),false);
  for(const b of [{st:'done'},{act:'photo removed'},{doneBy:'A'},{why:'x'},{k:'x'},{c:'bcc'},{c:'nope'},{k:'club'},{n:'x'.repeat(81)},{note:'x'.repeat(501)},{at:'5'},{extra:1}])rp(who('mkcc','uP'),'P','w','reports/mkcc/r1',RQ(b),false);
  rp(who('_team','uP'),'P','w','reports/_team/r1',RQ({k:'club',t:'mkcc'}),true);rp(who('_team','uP'),'P','w','reports/_team/r1',RQ({k:'club',c:'nope'}),false);
  // reading and dealing with them
  const rs=with2({reports:{mkcc:{r1:RQ(),r2:RQ({t:'mA'})},_team:{r3:RQ()}}});rs.clubs.mkcc.users.uA.mid='mA';
  for(const [w,c,t] of [['M',true,true],['A',true,false],['C',false,false],['P',false,false],['X',false,false],['BA',false,false],['anon',false,false]]){rp(rs,w,'r','reports/mkcc',null,c);rp(rs,w,'r','reports/_team',null,t);rp(rs,w,'r','reports',null,w==='M');
    rp(rs,w,'w','reports/mkcc/r1',RQ({st:'done',doneAt:9,doneBy:'A',act:'photo removed'}),c);rp(rs,w,'w','reports/_team/r3',RQ({st:'done'}),t)}
  rp(rs,'A','w','reports/mkcc/r2',RQ({t:'mA',st:'done'}),false);rp(rs,'M','w','reports/mkcc/r2',RQ({t:'mA',st:'done'}),true);// not one about themselves
  rp(rs,'A','w','reports/mkcc/r1',null,false);rp(rs,'M','w','reports/mkcc/r1',null,true);for(const b of [{n:'Bob'},{why:'other'},{note:'new'},{t:'m1'}])rp(rs,'A','w','reports/mkcc/r1',RQ(Object.assign({st:'done'},b)),false);
  // a user manager may take a photo down, not put one up
  rp(db,'A','w','clubs/mkcc/cards/m9/photo',null,true);const noSq=with2({});noSq.clubs.mkcc.roles.admin.p.squad=false;rp(noSq,'A','w','clubs/mkcc/cards/m9/photo',null,true);rp(noSq,'A','w','clubs/mkcc/cards/m9/photo','data:image/png;base64,x',false);
  for(const w of ['P','BA'])rp(db,w,'w','clubs/mkcc/cards/m9/photo',null,false);
  // blocks and terms: only me
  for(const [q,v] of [['blocks/uP/mkcc~m9',{n:'Sam',at:1}],['terms/uP',{v:1,at:1}]]){for(const w of ['P','A','X','anon']){rp(db,w,'w',q,v,w==='P');rp(db,w,'r',q,null,w==='P')}rp(db,'P','w',q,{at:1},false);rp(db,'P','w',q,null,true)}
  // shut out: only a Master does it, the person can see it, and every club then refuses them
  for(const w of ['A','P'])rp(db,w,'w','banned/uP',{n:'P',at:1},false);rp(db,'M','w','banned/uP',{n:'P',at:1},true);
  const bn=with2({banned:{uP:{n:'P',at:1},uA:{n:'A',at:1},uX:{n:'X',at:1},uM:{n:'M',at:1}},reporters:{mkcc:{r1:{u:'uP',at:5}}}});
  rp(bn,'P','r','banned/uP',null,true);rp(bn,'C','r','banned/uP',null,false);rp(bn,'P','w','banned/uP',null,false);
  for(const [w,o,q,v] of [['P','r','clubs/mkcc/avail'],['P','w','clubs/mkcc/matches/x',{a:2}],['P','w','clubs/mkcc/profiles/uP',PR()],['P','w','clubs/mkcc/cards/m1/photo',null],['P','w','reports/mkcc/r1',RQ()],['P','w','reporters/mkcc/r9',{u:'uP',at:1}],['A','r','clubs/mkcc/users'],['A','w','clubs/mkcc/users/uN',{email:'n@x',r:'player'}],['A','r','reports/mkcc'],
    ['X','w','clubs/bcc/users/uX',{email:'x@x',req:true}],['X','w','clubIndex/xcc',{name:'X Club',by:'uX',status:'pending',at:1}]]){rp(bn,w,o,q,v,false);const free=JSON.parse(JSON.stringify(bn));delete free.banned;if(!(q.startsWith('reports')&&o==='r'))rp(free,w,o,q,v,true)}
  rp(bn,'M','w','clubs/mkcc/matches/x',{a:2},true);
  // people who are followed (ah40): a player without a club goes to the team; the photo on their page comes down; someone shut out can't publish but can delete
  rp(who('_team','uP'),'P','w','reports/_team/r1',RQ({c:'_',t:'pc-pla123'}),true);rp(who('_team','uP'),'P','w','reports/_team/r1',RQ({c:'_',t:'pc-zzz999'}),false);rp(who('mkcc','uP'),'P','w','reports/mkcc/r1',RQ({c:'_',t:'pc-pla123'}),false);
  const pp=with2({playerpics:{'pc-pla123':'data:image/png;base64,x'},players:{'pc-pla123':{n:'P',adult:true,at:1}},follows:{uP:{c:{mkcc:1}}},people:{uP:{first:'P'}}});pp.members.uP={c:'mkcc',at:1};pp.pids['pc-pla123']={u:'uP',c:'mkcc',at:1};
  for(const [w,e] of [['A',true],['M',true],['P',true],['C',false],['BA',false],['X',false],['anon',false]])rp(pp,w,'w','playerpics/pc-pla123',null,e);rp(pp,'A','w','playerpics/pc-pla123','data:image/png;base64,y',false);
  const pb=JSON.parse(JSON.stringify(pp));pb.banned={uP:{n:'P',at:1},uA:{n:'A',at:1}};
  for(const [q,v] of [['playerpics/pc-pla123','data:image/png;base64,y'],['players/pc-pla123',{n:'P',adult:true,bio:'x',at:2}],['follows/uP/c/bcc',1],['people/uP',{first:'Q',pid:'pc-pla123',at:2}]]){rp(pp,'P','w',q,v,true);rp(pb,'P','w',q,v,false);rp(pb,'P','w',q.split('/').slice(0,2).join('/'),null,true)}
  rp(pb,'A','w','playerpics/pc-pla123',null,false);
  for(const [d,w,op,q,v,exp] of RPX){const got=op==='r'?canRead(d,A[w],q):canWrite(d,A[w],q,v);if(got!==exp){bad++;console.log('FAIL report and block',w,op,q,JSON.stringify(v),'expected',exp,'got',got)}}
  // following, accounts without a club, more than one club (1.32.1-ah40)
  {const f=JSON.parse(JSON.stringify(db)),F=(d,x)=>{const got=x[1]==='r'?canRead(d,A[x[0]],x[2]):canWrite(d,A[x[0]],x[2],x[3]);fn++;if(got!==x[x.length-1]){bad++;console.log('FAIL follow',JSON.stringify(x),'got',got)}};
    A.Will={uid:'uWill',token:{email:'w@x',email_verified:true}};A.Vic={uid:'uV',token:{email:'v@x'}};
    f.pids['pc-wil111']={u:'uWill',at:1};f.pids['pc-vic111']={u:'uV',at:1};f.clubs.mkcc.users.uP.mid='m1';f.members.uP={c:'mkcc'};f.people={uWill:{first:'Will',dob:'1990-01-01'}};f.clubs.mkcc.profiles={uP:{first:'P',dob:'1990-01-01'}};
    const PL=o=>Object.assign({n:'Will W',adult:true,bat:'rhb',bio:'Hi',at:1},o),IMG='data:image/jpeg;base64,xx';
    for(const x of [
      ['Will','w','follows/uWill',{c:{mkcc:1},p:{'pc-pla123':1}},true],['Will','w','follows/uWill/c/mkcc',1,true],['Will','w','follows/uWill/p/pc-pla123',1,true],['Will','w','follows/uWill/p/nope',1,false],['Will','w','follows/uWill/c/mkcc','x',false],['Will','w','follows/uWill',{note:'x'},false],['Will','r','follows/uWill',null,true],['P','r','follows/uWill',null,false],['A','r','follows/uWill',null,false],['P','w','follows/uWill/c/mkcc',1,false],['anon','r','follows/uWill',null,false],
      ['Will','w','people/uWill',{first:'Will',last:'W',dob:'1990-01-01',bat:'rhb',bio:'Hi',pid:'pc-wil111',at:1,by:'uWill'},true],['Will','w','people/uWill',{first:'Will',pid:'pc-pla123'},false],['Will','w','people/uWill',{first:'Will',bio:'x'.repeat(301)},false],['Will','w','people/uWill',{first:'Will',secret:'x'},false],['Will','r','people/uWill',null,true],['A','r','people/uWill',null,false],['P','w','people/uWill',{first:'x'},false],
      ['Will','w','players/pc-wil111',PL(),true],['Vic','w','players/pc-vic111',PL(),false],['Will','w','players/pc-pla123',PL(),false],['Will','w','players/pc-wil111',PL({adult:false}),false],['Will','w','players/pc-wil111',PL({n:''}),false],['Will','w','players/pc-wil111',PL({dob:'1990-01-01'}),false],['Will','r','players',null,true],['anon','r','players',null,false],
      ['P','w','players/pc-pla123',PL({clubs:{mkcc:'m1'}}),true],['P','w','players/pc-pla123/clubs/mkcc','m1',true],['P','w','players/pc-pla123/clubs/mkcc','m2',false],['P','w','players/pc-pla123/clubs/bcc','m1',false],
      ['Will','w','playerpics/pc-wil111',IMG,false],
      ['Will','w','members/uWill',{c:'mkcc',at:1},false],['P','w','members/uP',{c:'mkcc',at:1,l:{mkcc:1}},true],['P','w','members/uP/l/bcc',1,false],['P','w','members/uP/l/mkcc',1,true],
      ['A','w','clubIndex/mkcc',Object.assign({},f.clubIndex.mkcc,{fol:true}),true],['A','w','clubIndex/mkcc',Object.assign({},f.clubIndex.mkcc,{fol:'yes'}),false],['P','w','clubIndex/mkcc',Object.assign({},f.clubIndex.mkcc,{fol:true}),false],['BA','w','clubIndex/mkcc',Object.assign({},f.clubIndex.mkcc,{fol:true}),false]])F(f,x);
    // a public page needs a saved date of birth of 18 or over (1.32.1-ah50)
    const yr=new Date().getUTCFullYear(),dobs=(will,p)=>{const x=JSON.parse(JSON.stringify(f));x.people=will?{uWill:{dob:will}}:{};x.clubs.mkcc.profiles={uP:{dob:p||null}};return x};
    for(const [d,e] of [[yr-30+'-06-15',true],[yr-18+'-01-01',true],[yr-17+'-01-01',false],[yr-10+'-06-15',false],['',false]]){F(dobs(d),['Will','w','players/pc-wil111',PL(),e]);F(dobs('',d),['P','w','players/pc-pla123',PL(),e])}
    F(dobs('',yr-10+'-01-01'),['P','w','players/pc-pla123',null,true]);{const x=dobs('',yr-10+'-01-01');x.people.uP={dob:'1990-01-01'};F(x,['P','w','players/pc-pla123',PL(),false])}// the club's date of birth counts first
    // the squad name of someone who lost access: user managers keep it, the person may only see it
    const ex=JSON.parse(JSON.stringify(f));ex.clubs.mkcc.exlinks={uR:{m:'m4',at:1}};
    for(const x of [['A','w','exlinks/uR',{m:'m4',at:1},true],['A','w','exlinks/uR',{m:'m4',at:1,x:1},false],['A','r','exlinks',null,true],['C','w','exlinks/uR',{m:'m4',at:1},false],['P','r','exlinks',null,false],['R','r','exlinks/uR',null,true],['P','r','exlinks/uR',null,false],['R','w','exlinks/uR',{m:'m1',at:1},false],['R','w','exlinks/uR',null,false],['BA','r','exlinks',null,false],['R','r','matches',null,true],['R','r','avail',null,false],['R','r','club/main',null,false]])F(ex,[x[0],x[1],'clubs/mkcc/'+x[2],...x.slice(3)]);
    // a Master clears the scorer's email from old matches in any club, even suspended ones or while someone else is scoring; nobody else can
    const se=JSON.parse(JSON.stringify(f));for(const c of ['mkcc','bcc','susp']){const k=se.clubs[c]=se.clubs[c]||{};k.matches=Object.assign({},k.matches,{e1:{id:'e1',by:'z@x'}});k.locks=Object.assign({},k.locks,{e1:{uid:'uC',at:Date.now()}})}se.matches={e1:{id:'e1',by:'z@x'}};
    for(const q of ['clubs/mkcc/matches/e1/by','clubs/bcc/matches/e1/by','clubs/susp/matches/e1/by','matches/e1/by'])for(const [w,y] of [['M',true],['P',false],['anon',false]])F(se,[w,'w',q,null,y]);
    // who started a match: only by themselves, once, and never readable signed out or by other players
    // IDs instead of emails (1.32.1-ah52): scorers listed in the match by ID, no email in anything the public can read, an ID never given out twice
    const st=JSON.parse(JSON.stringify(f)),MT=(o)=>Object.assign({title:'T',created:1},o);Object.assign(st.pids=st.pids||{},{'pc-pat123':{u:'uP',at:1},'pc-cap123':{u:'uC',at:1},'pc-old123':{gone:true,at:1},'pc-jun123':{u:'uP',j:true,at:1}});
    Object.assign(st.clubs.mkcc.matches=st.clubs.mkcc.matches||{},{s1:MT({by:'old@x.org'})});st.clubs.mkcc.scorers={s1:{'pc-cap123':5}};st.clubs.mkcc.tournaments={t1:{name:'Cup',by:'old@x.org',adj:{a1:{pts:1,by:'old@x.org'}}}};st.clubIndex.mkcc.email='own@x.org';
    const CI=st.clubIndex.mkcc,noE=Object.assign({},CI);delete noE.email;
    for(const x of [
      ['P','w','clubs/mkcc/matches/n1',MT({by:'p@x.org'}),false],['M','w','clubs/mkcc/matches/n1',MT({by:'m@x.org'}),false],['P','w','clubs/mkcc/matches/s1',MT({by:'old@x.org'}),true],['P','w','clubs/mkcc/matches/s1',MT({by:'p@x.org'}),false],
      // scorers (beside the match since 1.32.1-ah58): your own ID, once; nobody changes or removes one, the Masters fill in old matches, and the list goes only when all matches are cleared
      ...[['P','n1/pc-pat123',9,true],['P','s1/pc-pat123',9,true],['P','s1/pc-cap123',9,false],['P','s1/pc-cap123',null,false],['P','s1',null,false],['P','s1',{'pc-pat123':9},false],['P','',null,false],['C','s1/pc-cap123',9,false],['C','s1/pc-cap123',null,false],['P','n1/pc-cap123',9,false],['P','n1/pc-zzz999',9,false],['P','n1/pc-old123',9,false],['P','n1/pc-pat123','p@x.org',false],['P','n1/pc-jun123',9,false],
        ['M','s1/pc-pat123',9,true],['M','s1/pc-zzz999',9,false],['T','s1/pc-pat123',9,false],['N','s1/pc-pat123',9,false],['anon','s1/pc-pat123',9,false],['M','',null,true]].map(([w,q,v,y])=>[w,'w','clubs/mkcc/scorers'+(q?'/'+q:''),v,y]),
      ['P','r','clubs/mkcc/scorers/s1',null,true],['anon','r','clubs/mkcc/scorers/s1',null,false],['N','r','clubs/mkcc/scorers',null,false],
      ['C','w','clubs/mkcc/tournaments/t2',{name:'Cup Two',by:'pc-cap123'},true],['C','w','clubs/mkcc/tournaments/t2',{name:'Cup Two',by:'c@x.org'},false],['C','w','clubs/mkcc/tournaments/t1',{name:'Cup New',by:'old@x.org'},true],['C','w','clubs/mkcc/tournaments/t1/adj/a2',{pts:1,by:'c@x.org'},false],['C','w','clubs/mkcc/tournaments/t1/adj/a2',{pts:1,by:'pc-cap123'},true],
      ['C','w','clubs/mkcc/tournaments/t1/admins/uP',{name:'p@x.org',at:1},false],['C','w','clubs/mkcc/tournaments/t1/admins/uP',{name:'Pat',at:1},true],
      ['A','w','clubIndex/mkcc',Object.assign({},noE,{name:'MK Cricket Club'}),true],['A','w','clubIndex/mkcc',Object.assign({},noE,{email:'a@x.org'}),false],['M','w','clubIndex/mkcc',Object.assign({},noE,{email:'m@x.org'}),false],['M','w','clubIndex/mkcc/email',null,true],
      ['P','w','pids/pc-pat123',{gone:true,at:2},true],['P','w','pids/pc-pat123',{gone:true,u:'uC',at:2},false],['P','w','pids/pc-cap123',{gone:true,at:2},false],['P','w','pids/pc-old123',{u:'uP',at:2},false],['P','w','pids/pc-old123',null,false],['P','w','pids/pc-pat123',null,false],['P','w','pids/pc-pat123',{u:'uP',j:true,at:1},false],['P','w','pids/pc-jun123',null,true],['P','w','pids/pc-jun123',{gone:true,at:2},true],['C','w','pids/pc-jun123',null,false],['P','w','pids/pc-new123',{u:'uP',j:true,at:1},true],['P','w','pids/pc-new123',{u:'uP',j:'x',at:1},false],['P','w','pids/pc-new123',{gone:true,at:2},false]])F(st,x);
    const g=JSON.parse(JSON.stringify(f));g.players={'pc-pla123':PL({clubs:{mkcc:'m1'}}),'pc-wil111':PL()};
    for(const x of [['A','w','players/pc-pla123/clubs/mkcc',null,true],['BA','w','players/pc-pla123/clubs/mkcc',null,false],['C','w','players/pc-pla123/clubs/mkcc',null,false],['A','w','players/pc-pla123/clubs/mkcc','m9',false],['A','w','players/pc-pla123',null,false],['P','w','players/pc-pla123',null,true],['Will','w','playerpics/pc-wil111',IMG,true],['Will','w','playerpics/pc-wil111','http://x/y.png',false],['Will','w','playerpics/pc-pla123',IMG,false],['P','r','playerpics/pc-wil111',null,true],['anon','r','playerpics/pc-wil111',null,false]])F(g,x)}
  // phone notifications (1.32.1-ah45): your own switches and phones only; notices need the permission of that club; nobody reads the queue
  const PH={t:'x'.repeat(40),k:'web',n:'iPhone',at:1},PS=(o)=>Object.assign({start:true,wkt:false,res:true,avail:true,d:{d1:PH}},o||{}),PQ=(o)=>Object.assign({c:'mkcc',k:'wkt',m:'abc',t:'Wicket!',b:'40-3',by:'uP',at:1},o||{});
  const pu='clubs/mkcc/push/uP',busy=JSON.parse(JSON.stringify(db));busy.pushq={q1:PQ(),q2:PQ({by:'uA'})};busy.clubs.mkcc.push={uP:PS(),uR:PS()};busy.clubs.mkcc.asked={f1:{at:1,n:2}};
  for(const [w,op,p,v,exp] of [['P','w',pu,PS(),true],['P','w',pu,null,true],['P','r',pu,null,true],['P','w',pu+'/wkt',true,true],['P','w',pu+'/wkt','yes',false],['P','w',pu+'/d/d2',PH,true],['P','w',pu+'/d/d1',null,true],['P','w',pu+'/d/d2',{t:'short',k:'web',at:1},false],
    ['P','w',pu+'/d/d2',Object.assign({},PH,{k:'fax'}),false],['P','w',pu+'/d/d2',Object.assign({},PH,{x:1}),false],['P','w',pu,PS({m:true}),false],['P','w',pu,PS({mid:'m2'}),false],['M','w','clubs/mkcc/push/uM',PS({m:true}),true],
    ['A','r',pu,null,false],['A','w',pu,PS(),false],['A','r','clubs/mkcc/push',null,false],['N','w','clubs/mkcc/push/uN',PS(),false],['X','w','clubs/mkcc/push/uX',PS(),false],['R','w','clubs/mkcc/push/uR',PS(),false],['R','w','clubs/mkcc/push/uR',null,true],['BP','w','clubs/mkcc/push/uBP',PS(),false],['anon','r',pu,null,false],
    ['P','r','clubs/mkcc/asked',null,true],['N','r','clubs/mkcc/asked',null,false],['A','w','clubs/mkcc/asked/f1',{at:1,n:0},false],['P','r','pushinfo',null,true],['anon','r','pushinfo',null,false],['A','w','pushinfo',{at:1},false],
    ['P','w','pushq/n1',PQ(),true],['P','w','pushq/n1',PQ({by:'uA'}),false],['T','w','pushq/n1',PQ({by:'uT'}),false],['N','w','pushq/n1',PQ({by:'uN'}),false],['BP','w','pushq/n1',PQ({by:'uBP'}),false],['BP','w','pushq/n1',PQ({by:'uBP',c:'bcc'}),true],['anon','w','pushq/n1',PQ(),false],
    ['P','w','pushq/n1',PQ({k:'avail',fx:'f1'}),false],['C','w','pushq/n1',PQ({k:'avail',fx:'f1',by:'uC'}),true],['P','w','pushq/n1',PQ({k:'spam'}),false],['P','w','pushq/n1',PQ({t:'x'.repeat(81)}),false],['P','w','pushq/n1',PQ({b:'x'.repeat(161)}),false],['P','w','pushq/n1',PQ({auto:true}),false],
    ['P','w','pushq/test-uP',PQ({k:'test'}),true],['P','w','pushq/test-uA',PQ({k:'test'}),false],['T','w','pushq/test-uT',PQ({k:'test',by:'uT'}),false],
    ['P','w','pushq/q1',null,true],['P','w','pushq/q1',PQ({t:'Changed'}),true],['P','w','pushq/q2',null,false],['P','w','pushq/q2',PQ(),false],['A','w','pushq',null,false],['P','r','pushq',null,false],['A','r','pushq/q2',null,false],['S','w','pushq/n1',PQ({by:'uS',c:'susp'}),false]]){
    const got=op==='r'?canRead(busy,A[w],p):canWrite(busy,A[w],p,v);PNN++;if(got!==exp){bad++;console.log('FAIL notifications',w,op,p,JSON.stringify(v),'expected',exp,'got',got)}}
  {const bz=JSON.parse(JSON.stringify(busy));bz.banned={uP:{n:'P',at:1},uC:{n:'C',at:1}};// shut out: nothing goes in the queue and nothing is turned on, but turning off still works (1.32.1-ah48)
    for(const [w,p,v,exp] of [['P','pushq/n1',PQ(),false],['P','pushq/test-uP',PQ({k:'test'}),false],['C','pushq/n1',PQ({k:'avail',fx:'f1',by:'uC'}),false],['P',pu,PS(),false],['P',pu,null,true]]){const got=canWrite(bz,A[w],p,v);PNN++;if(got!==exp){bad++;console.log('FAIL notifications, shut out',w,p,'expected',exp,'got',got)}}}
  // events, team selection, attendance, away dates, calendar links (1.32.1-ah72)
  {const M='clubs/mkcc/',EV=o=>Object.assign({k:'nets',title:'Nets',date:'2027-01-05',time:'18:00',who:'all',at:1,by:'pc-cap123'},o||{}),TM=o=>Object.assign({p:{m1:{o:1,c:true},m2:{o:2,w:true}},at:1,by:'pc-cap123'},o||{}),AT={v:'y',at:1,by:'pc-cap123'},AW=o=>Object.assign({f:'2027-07-01',t:'2027-07-14',at:1,by:'pc-pla123'},o||{}),CK={k:'a'.repeat(32),at:1};
   const d=JSON.parse(JSON.stringify(db));Object.assign(d.clubs.mkcc,{events:{e1:EV()},xi:{f1:TM()},xid:{f1:TM()},attend:{e1:{m1:AT}},away:{m1:{a:AW()},m2:{a:AW()}},cals:{uP:CK}});
   for(const [w,op,p,v,exp] of [
    ['C','w','events/e2',EV(),true],['P','w','events/e2',EV(),false],['T','w','events/e2',EV(),false],['BA','w','events/e2',EV(),false],['S','w','events/e2',EV(),false],['P','r','events',null,true],['N','r','events',null,false],['R','r','events',null,false],['anon','r','events',null,false],['BP','r','events',null,false],
    ['C','w','events/f1',{k:'match',meet:'12:00',place:'Campbell Park',at:1,by:'pc-cap123'},true],['C','w','events/e1',null,true],['P','w','events/e1',null,false],['C','w','events/e2',EV({sid:'s1',rep:7,off:true,mv:2,end:'20:00',meet:'17:45',notes:'x'}),true],
    ['C','w','events/e2',EV({k:'party'}),false],['C','w','events/e2',EV({date:'5 Jan'}),false],['C','w','events/e2',EV({time:'6pm'}),false],['C','w','events/e2',EV({who:'everyone'}),false],['C','w','events/e2',EV({by:'c@x'}),false],['C','w','events/e2',EV({x:1}),false],['C','w','events/e2',EV({title:''}),false],['C','w','events/e2',EV({title:null}),false],['C','w','events/e2',EV({notes:'x'.repeat(401)}),false],['C','w','events/e2',EV({rep:1}),false],
    ['C','w','xid/f1',TM(),true],['C','r','xid',null,true],['P','r','xid',null,false],['P','r','xid/f1',null,false],['P','w','xid/f1',TM(),false],['C','w','xi/f1',TM(),true],['P','r','xi',null,true],['BP','r','xi',null,false],['anon','r','xi',null,false],['P','w','xi/f1',TM(),false],['P','w','xi/f1/p/m1',null,false],['C','w','xi/f1',TM({by:'c@x'}),false],['C','w','xi/f1',TM({p:{m1:{c:true}}}),false],['C','w','xi/f1',null,true],
    ['C','w','attend/e1/m2',AT,true],['P','w','attend/e1/m1',AT,false],['P','r','attend',null,false],['C','r','attend',null,true],['C','w','attend/e1/m2',{v:'x',at:1},false],['C','w','attend/e1/m2',null,true],
    ['P','w','away/m1/b',AW(),true],['P','w','away/m2/b',AW(),false],['C','w','away/m2/b',AW({by:'pc-cap123'}),true],['P','w','away/m1/a',null,true],['P','w','away/m1/b',AW({t:'2027-06-01'}),false],['P','w','away/m1/b',AW({by:'p@x'}),false],['P','r','away',null,true],['BP','r','away',null,false],
    ['P','w','cals/uP',CK,true],['P','r','cals/uP',null,true],['A','r','cals/uP',null,false],['A','r','cals',null,false],['A','w','cals/uP',CK,false],['P','w','cals/uP',{k:'short',at:1},false],['P','w','cals/uP',Object.assign({m:true},CK),false],['M','w','cals/uM',Object.assign({m:true},CK),true],['N','w','cals/uN',CK,false],['R','w','cals/uR',CK,false],['P','w','cals/uP',null,true],
    ['P','w','avail/e1/m1',{v:'yes',n:'can only bat',at:1},true],['P','w','avail/e1/m1',{v:'yes',n:'x'.repeat(81),at:1},false],['P','w','avail/e1/m2',{v:'yes',at:1},false]]){
     const got=op==='r'?canRead(d,A[w],M+p):canWrite(d,A[w],M+p,v);PNN++;if(got!==exp){bad++;console.log('FAIL events',w,op,p,JSON.stringify(v),'expected',exp,'got',got)}}
   for(const [w,v,exp] of [['C',PQ({k:'sel',fx:'f1',by:'uC'}),true],['C',PQ({k:'ev',fx:'e1',by:'uC'}),true],['P',PQ({k:'sel',fx:'f1'}),false],['P',PQ({k:'ev',fx:'e1'}),false],['BP',PQ({k:'ev',fx:'e1',by:'uBP'}),false]]){const got=canWrite(d,A[w],'pushq/n1',v);PNN++;if(got!==exp){bad++;console.log('FAIL event notices',w,JSON.stringify(v))}}
   {const got=canWrite(d,A.P,pu+'/sel',false);PNN++;if(!got){bad++;console.log('FAIL team news switch')}}}
  for(const x of X)T.push(x);
  for(const [w,op,p,v,exp] of T){const auth=A[w];const got=op==='r'?canRead(db,auth,p):canWrite(db,auth,p,v);if(got!==exp){bad++;console.log('FAIL',w,op,p,JSON.stringify(v),'expected',exp,'got',got)}}
  // admin limited by own perms: make an admin role without 'clear' then admin tries to give clear
  const db2=JSON.parse(JSON.stringify(db));db2.clubs.mkcc.roles.admin.p.clear=false;
  const g=canWrite(db2,A.A,'clubs/mkcc/roles/rnew',{name:'X',p:P({clear:true})});if(g!==false){bad++;console.log('FAIL escalation clear')}
  console.log(T.length+Y3.length+OSX.length+RPX.length+fn+PNN+4,'checks,',bad,'failed');process.exit(bad?1:0)
}

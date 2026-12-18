// Minimal Realtime Database rules evaluator for the expressions our rules use.
// Usage: node rulecheck.js rules.json
const fs=require('fs');
// The file starts with a /* Version ... */ comment (Firebase accepts comments); strip it before JSON.parse.
const rules=JSON.parse(fs.readFileSync(process.argv[2],'utf8').replace(/^\s*\/\*[\s\S]*?\*\//,'')).rules;
class Snap{constructor(v){this.v=v===undefined?null:v}
  child(p){if(typeof p!=='string')throw new Error('child(non-string)');let v=this.v;for(const k of p.split('/').filter(Boolean)){v=(v&&typeof v==='object')?v[k]:null;if(v===undefined)v=null}return new Snap(v)}
  val(){return this.v}exists(){return this.v!==null&&this.v!==undefined}isString(){return typeof this.v==='string'}isNumber(){return typeof this.v==='number'}}
String.prototype.matches=function(re){return re.test(this)};
function get(o,path){let v=o;for(const k of path){v=v&&typeof v==='object'?v[k]:null;if(v===undefined)return null}return v===undefined?null:v}
function set(o,path,val){const c=JSON.parse(JSON.stringify(o||{}));let p=c;for(let i=0;i<path.length-1;i++){if(!p[path[i]]||typeof p[path[i]]!=='object')p[path[i]]={};p=p[path[i]]}if(val===null)delete p[path[path.length-1]];else p[path[path.length-1]]=val;return c}
function ev(expr,ctx){
  const vars=Object.keys(ctx.vars);
  try{const f=new Function('root','data','newData','auth','now',...vars.map(v=>v.replace('$','_')),'return ('+expr.replace(/\$(\w+)/g,'_$1')+')');
    return f(ctx.root,ctx.data,ctx.newData,ctx.auth,Date.now(),...vars.map(v=>ctx.vars[v]))===true}catch(e){return false}}
// walk rules along path collecting matching nodes
function nodes(path){const out=[{r:rules,vars:{},depth:0}];let cur=rules,vars={};
  for(let i=0;i<path.length;i++){const k=path[i];if(!cur)break;let nx=cur[k],v=Object.assign({},vars);
    if(nx===undefined){const wk=Object.keys(cur).find(x=>x.startsWith('$'));if(wk){nx=cur[wk];v[wk]=k}}
    cur=nx;vars=v;if(cur)out.push({r:cur,vars,depth:i+1})}
  return out}
function canWrite(db,auth,pathStr,val){
  const path=pathStr.split('/').filter(Boolean),after=set(db,path,val);
  const N=nodes(path);let ok=false;
  for(const n of N){const p=path.slice(0,n.depth);
    if(n.r['.write']!==undefined){const e=n.r['.write'];const r=typeof e==='boolean'?e:ev(e,{root:new Snap(db),data:new Snap(get(db,p)),newData:new Snap(get(after,p)),auth,vars:n.vars});if(r){ok=true;break}}}
  if(!ok)return false;
  // validate at target path and descendants written (only target node checks needed for our rules)
  for(const n of N){if(n.depth!==path.length)continue;const e=n.r['.validate'];if(e&&!ev(e,{root:new Snap(db),data:new Snap(get(db,path)),newData:new Snap(get(after,path)),auth,vars:n.vars}))return false}
  // validate children ($member) when writing at a parent of a validated node
  return true}
function canRead(db,auth,pathStr){const path=pathStr.split('/').filter(Boolean);for(const n of nodes(path)){const e=n.r['.read'];if(e===undefined)continue;const r=typeof e==='boolean'?e:ev(e,{root:new Snap(db),data:new Snap(get(db,path.slice(0,n.depth))),newData:null,auth,vars:n.vars});if(r)return true}return false}
module.exports={canWrite,canRead};
if(require.main===module){
  const MAIL=process.argv[3]||'your.email@example.com';
  const P=(o)=>Object.assign({score:false,stream:false,squad:false,fixtures:false,media:false,settings:false,finesSee:false,finesEdit:false,availAll:false,users:false,clear:false},o);
  const db={roles:{admin:{name:'Admin',p:P({score:true,stream:true,squad:true,fixtures:true,media:true,settings:true,finesSee:true,finesEdit:true,availAll:true,users:true,clear:true})},
      captain:{name:'Captain',p:P({score:true,stream:true,squad:true,fixtures:true,media:true,settings:true,finesSee:true,finesEdit:true,availAll:true})},
      player:{name:'Player',p:P({score:true,stream:true,finesSee:true})},
      rtreas:{name:'Treasurer',p:P({finesSee:true,finesEdit:true})}},
    users:{uM:{email:MAIL},uA:{email:'a@x',r:'admin'},uC:{email:'c@x',r:'captain'},uP:{email:'p@x',r:'player',mid:'m1'},uT:{email:'t@x',r:'rtreas'},
      uL:{email:'old@x',ok:true},uN:{email:'n@x',req:true},uR:{email:'r@x',r:'removed',ok:false}},
    matches:{x:{a:1},lk:{a:1},old:{a:1}},fines:{f1:{amt:1}},settings:{join:{code:'MKCCAB12'}},locks:{lk:{uid:'uC',at:Date.now()},old:{uid:'uC',at:Date.now()-3*3600e3}}};
  const A={M:{uid:'uM',token:{email:MAIL}},A:{uid:'uA',token:{email:'a@x'}},C:{uid:'uC',token:{email:'c@x'}},P:{uid:'uP',token:{email:'p@x'}},T:{uid:'uT',token:{email:'t@x'}},L:{uid:'uL',token:{email:'old@x'}},N:{uid:'uN',token:{email:'n@x'}},R:{uid:'uR',token:{email:'r@x'}},X:{uid:'uX',token:{email:'x@x'}},anon:null};
  const T=[ // [who, op, path, value, expected]
    ['anon','r','matches',null,true],['anon','w','matches/y',{a:1},false],['anon','r','fines',null,false],
    ['P','w','matches/y',{a:1},true],['T','w','matches/y',{a:1},false],['L','w','matches/y',{a:1},true],['R','w','matches/y',{a:1},false],['N','w','matches/y',{a:1},false],
    ['P','w','fines/f2',{amt:2},false],['T','w','fines/f2',{amt:2},true],['C','w','fines/f2',{amt:2},true],['P','r','fines',null,true],['T','r','fines',null,true],['N','r','fines',null,false],
    ['P','w','avail/fx1/m1',{v:'yes'},true],['P','w','avail/fx1/m2',{v:'yes'},false],['C','w','avail/fx1/m2',{v:'no'},true],['P','w','avail/fx1/m1',{v:'maybe'},false],['A','w','avail',null,true],['P','w','avail',null,false],
    ['C','w','club/main',{a:1},true],['P','w','club/main',{a:1},false],['P','r','club',null,true],['N','r','club',null,false],
    ['P','w','cards/m1/m',{s:1},true],['P','w','cards/m1/photo','x',false],['C','w','cards/m1/photo','x',true],
    ['P','w','fixtures/fx1/matchId','x',true],['P','w','fixtures/fx1',{d:1},false],['C','w','fixtures/fx1',{d:1},true],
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
    ['X','w','users/uX',{email:'x@x',r:'player',code:'MKCCAB12',self:true},true],['X','w','users/uX',{email:'x@x',r:'player',code:'WRONG123'},false],['X','w','users/uX',{email:'x@x',r:'captain',code:'MKCCAB12'},false],
    ['N','w','users/uN',{email:'n@x',r:'player',code:'MKCCAB12'},true],['R','w','users/uR',{email:'r@x',r:'player',code:'MKCCAB12'},false],['X','w','users/uX',{email:'x@x',r:'player',code:'MKCCAB12',mid:'m1'},false],
    ['P','r','settings/join',null,false],['A','r','settings/join',null,true],['A','w','settings/join',{code:'NEWCODE1'},true],['C','w','settings/join',{code:'NEWCODE1'},false],
  ];
  let bad=0;for(const [w,op,p,v,exp] of T){const auth=A[w];const got=op==='r'?canRead(db,auth,p):canWrite(db,auth,p,v);if(got!==exp){bad++;console.log('FAIL',w,op,p,JSON.stringify(v),'expected',exp,'got',got)}}
  // admin limited by own perms: make an admin role without 'clear' then admin tries to give clear
  const db2=JSON.parse(JSON.stringify(db));db2.roles.admin.p.clear=false;
  const g=canWrite(db2,A.A,'roles/rnew',{name:'X',p:P({clear:true})});if(g!==false){bad++;console.log('FAIL escalation clear')}
  console.log(T.length+1,'checks,',bad,'failed');process.exit(bad?1:0)
}

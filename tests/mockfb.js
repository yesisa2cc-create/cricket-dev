(function(){
const KEY='mockdb';
const load=()=>{try{return JSON.parse(localStorage.getItem(KEY)||'{}')}catch(e){return{}}};
let data=load();const listeners=[];
// Multi-club (1.32.1-ah7): unless a test sets localStorage 'mockclubs', clubs/mkcc/... is stored at the top (as older tests seed it),
// and anyone with an MKCC users record counts as an MKCC member (as after the one-time copy).
const CLUBS=()=>!!localStorage.getItem('mockclubs');
const MAP=p=>CLUBS()?p:p==='clubs/mkcc'?'':p.replace(/^clubs\/mkcc\//,'');
const get0=(p)=>p.split('/').filter(Boolean).reduce((o,k)=>o==null?undefined:o[k],data);
const get=(p)=>{p=MAP(p);let v=get0(p);const m=!CLUBS()&&p.match(/^members\/([^/]+)$/);if(m&&v==null&&get0('users/'+m[1]))v={c:'mkcc'};if(v==null&&/^terms\/[^/]+$/.test(p)&&!localStorage.getItem('mockterms'))v={v:1,at:1};return v};
const clean=v=>v==null?null:JSON.parse(JSON.stringify(v,(k,x)=>x===null?undefined:x));
function setp(p,v){p=MAP(p);try{data=JSON.parse(localStorage.getItem(KEY)||'{}')||{}}catch(e){}const ks=p.split('/');let o=data;for(let i=0;i<ks.length-1;i++){o[ks[i]]=o[ks[i]]||{};o=o[ks[i]]}o[ks.at(-1)]=clean(v);localStorage.setItem(KEY,JSON.stringify(data));fire()}
function snapOf(v,key){return{exists:()=>v!==undefined&&v!==null,val:()=>v===undefined?null:JSON.parse(JSON.stringify(v)),key,forEach:fn=>{if(v&&typeof v==='object')Object.keys(v).forEach(k=>v[k]!=null&&fn(snapOf(v[k],k)))}}}
function fire(){listeners.forEach(l=>l.emit())}
addEventListener('storage',e=>{if(e.key===KEY){data=load();fire()}});
// localStorage 'mocklog' ('[]' to start): every write in order, to check against the rules (tests/delete_rules.js)
const log=o=>{const l=localStorage.getItem('mocklog');if(l)localStorage.setItem('mocklog',JSON.stringify(JSON.parse(l).concat([o])))};
// No signal (1.32.1-ah43): __net(false) cuts this page off, __net(true) brings it back. Like Firebase: reads and writes wait (and are lost if the page
// closes), listeners stop, and '.info/connected' says which. localStorage 'mockoffline' = '1' starts the next page with no signal.
let conn=true;// goOffline(): the app itself closed the live connection (1.32.1-ah46)
let up=!localStorage.getItem('mockoffline'),waiting=[];const whenUp=()=>up?Promise.resolve():new Promise(r=>waiting.push(r));
Object.defineProperty(navigator,'onLine',{get:()=>up,configurable:true});
window.__net=on=>{up=on;if(on){localStorage.removeItem('mockoffline');data=load();const w=waiting;waiting=[];w.forEach(f=>f())}else localStorage.setItem('mockoffline','1');netL.forEach(f=>f());if(on)setTimeout(fire,20)};
const netL=[],NETREF={on:(ev,cb)=>{const f=()=>cb(snapOf(up&&conn,'connected'));netL.push(f);setTimeout(f,5);return cb},off(){},once:()=>Promise.resolve(snapOf(up&&conn,'connected'))};
function ref(p){if(p==='.info/connected')return NETREF;const r=ref0(p);return Object.assign(r,wait(r))}
const wait=r=>{const s=r.set,o=r.once;const u=r.update;return{set:v=>up?s(v):whenUp().then(()=>s(v)),update:v=>up?u(v):whenUp().then(()=>u(v)),once:e=>up?o(e):whenUp().then(()=>o(e))}};
function ref0(p){const r={
  // like Firebase: fn gets what is there now, returning undefined changes nothing. __txlost: saved, but the reply never arrives; __slowlock: ms before a lock is answered (tests only)
  transaction:fn=>whenUp().then(()=>/\/locks\//.test(p)&&window.__slowlock?new Promise(r=>setTimeout(r,window.__slowlock)):0).then(()=>{const dw=localStorage.getItem('mockdenywrite');if(dw&&new RegExp(dw).test(p))return Promise.reject({code:'PERMISSION_DENIED'});
    data=load();const c=get(p),v=fn(c===undefined?null:clean(c));if(v===undefined)return{committed:false,snapshot:snapOf(get(p))};log({[p]:v});setp(p,v);
    if(window.__txlost)return Promise.reject(new Error('disconnect'));return{committed:true,snapshot:snapOf(get(p))}}),
  set:v=>{log({[p]:v===undefined?null:v});const dw=localStorage.getItem('mockdenywrite');if(dw&&new RegExp(dw).test(p))return Promise.reject({code:'PERMISSION_DENIED'});setp(p,v);return Promise.resolve()},   // mockdenywrite: a regex of paths the fake database refuses (tests only)
  update:o=>{log(o);const dw=localStorage.getItem('mockdenywrite');if(dw&&Object.keys(o).some(k=>new RegExp(dw).test(k)))return Promise.reject({code:'PERMISSION_DENIED'});Object.entries(o).forEach(([k,v])=>setp(k,v));return Promise.resolve()},
  orderByChild:k=>{r._k=k;return r},equalTo:v=>({once:()=>{const o=get(p)||{};return Promise.resolve(snapOf(Object.fromEntries(Object.entries(o).filter(([,x])=>x&&x[r._k]===v)),p.split('/').at(-1)))}}),limitToLast:n=>{r._n=n;return r},
  once:ev=>{const rl=localStorage.getItem('mockrole'),dr=localStorage.getItem('mockdenyread');if(dr&&new RegExp(dr).test(p))return Promise.reject({code:'PERMISSION_DENIED'});if(rl&&rl!=='master'&&((MAP(p)==='users'&&!localStorage.getItem('mockowner'))||p==='settings/master'||(CLUBS()&&!localStorage.getItem('mockowner')&&/^clubs\/[^/]+\/users$/.test(p))))return Promise.reject({code:'PERMISSION_DENIED'});return Promise.resolve(snapOf(get(p),p.split('/').at(-1)))},
  on:(ev,cb,er)=>{const dr=localStorage.getItem('mockdenyread');if(dr&&new RegExp(dr).test(p)){setTimeout(()=>er&&er({code:'PERMISSION_DENIED'}),10);return cb}const l={cb,emit:()=>{if(!up)return;let v=get(p);if(r._n&&v){const ks=Object.keys(v).filter(k=>v[k]!=null).sort((a,b)=>(v[a].created||0)-(v[b].created||0)).slice(-r._n);const o={};ks.forEach(k=>o[k]=v[k]);v=o}cb(snapOf(v,p.split('/').at(-1)))}};listeners.push(l);setTimeout(l.emit,10);return cb},
  off:(ev,cb)=>{const i=listeners.findIndex(l=>l.cb===cb);if(i>=0)listeners.splice(i,1)}};return r}
const user={email:sessionStorage.getItem('mockemail')||'me@test.com',uid:sessionStorage.getItem('mockuid')||'u1'};
// sessionStorage 'mockout': start signed out; signing in or creating an account signs that email in (tests only)
const cur=()=>sessionStorage.getItem('mockout')?null:user;
// a new account's email is unconfirmed until a test removes sessionStorage 'mockunver' and the app reloads the user
Object.assign(user,{emailVerified:!sessionStorage.getItem('mockunver'),displayName:sessionStorage.getItem('mockname')||'',getIdToken:()=>Promise.resolve('t'),providerData:[{providerId:sessionStorage.getItem('mockprov')||'password'}],
  reload(){this.emailVerified=user.emailVerified=!sessionStorage.getItem('mockunver');return Promise.resolve()},updateProfile(o){this.displayName=user.displayName=o.displayName;sessionStorage.setItem('mockname',o.displayName);return Promise.resolve()},
  // like Firebase (checked on mkcc-dev, 26 Dec 2026): a return address that isn't allowed is refused, and every try starts a 60 s wait
  sendEmailVerification(o){const n=Date.now(),last=window.__vat||0;if(sessionStorage.getItem('mockmailfail'))return Promise.reject({code:'auth/network-request-failed'});
    if(n-last<60000)return Promise.reject({code:'auth/too-many-requests'});window.__vat=n;if(o&&o.url)return Promise.reject({code:'auth/unauthorized-continue-uri'});window.__vmail=(window.__vmail||0)+1;return Promise.resolve()}});
// deleting an account (1.32.1-ah41): the password 'wrong' is refused; localStorage 'mockdelfail' makes the last step fail once
Object.assign(user,{providerData:[{providerId:sessionStorage.getItem('mockprov')||'password'}],reauthenticateWithCredential:c=>c.pw==='wrong'?Promise.reject({code:'auth/wrong-password'}):Promise.resolve({}),
  reauthenticateWithPopup:p=>{window.__pop=(window.__pop||[]).concat(p.providerId);return Promise.resolve({credential:{accessToken:'apple-token'}})},
  delete(){if(localStorage.getItem('mockdelfail')){localStorage.removeItem('mockdelfail');return Promise.reject({code:'auth/network-request-failed'})}localStorage.setItem('mockdeleted',user.uid);sessionStorage.setItem('mockout','1');setTimeout(()=>window.__authcb&&window.__authcb(null),10);return Promise.resolve()}});
function signIn(em){user.emailVerified=!sessionStorage.getItem('mockunver');sessionStorage.removeItem('mockout');user.email=em;sessionStorage.setItem('mockemail',em);setTimeout(()=>window.__authcb&&window.__authcb(user),10)}
window.firebase={initializeApp(){},database:()=>({ref,goOffline(){conn=false;window.__rtdb=false;netL.forEach(f=>f())},goOnline(){conn=true;window.__rtdb=true;netL.forEach(f=>f())}}),auth:Object.assign(()=>({onAuthStateChanged:cb=>{window.__authcb=cb;setTimeout(()=>cb(cur()),5)},setPersistence(){window.__sp=(window.__sp||0)+1;setTimeout(()=>window.__authcb&&window.__authcb(cur()&&Object.assign({},user)),20);return Promise.resolve()},_delegate:{revokeAccessToken:t=>{localStorage.setItem('mockrevoked',t);return Promise.resolve()}},sendPasswordResetEmail(){return Promise.resolve()},signOut(){},
  // Google and Apple (tests only). localStorage 'mockoa': JSON {email, name, isNew} or {code} to fail with
  signInWithPopup(p){const o=JSON.parse(localStorage.getItem('mockoa')||'{}');window.__pop=(window.__pop||[]).concat(p.providerId);if(o.code)return Promise.reject({code:o.code});sessionStorage.setItem('mockprov',p.providerId);user.providerData=[{providerId:p.providerId}];
    if(o.isNew!==false&&o.name){user.displayName=o.name;sessionStorage.setItem('mockname',o.name)}signIn(o.email||'g@x.org');return new Promise(r=>setTimeout(()=>r({user,additionalUserInfo:{isNewUser:o.isNew!==false}}),40))},
  signInWithEmailAndPassword(em){if(!cur())signIn(em);return Promise.resolve()},
  createUserWithEmailAndPassword(em,pw){window.__made=(window.__made||0)+1;if(/^taken@/.test(em))return Promise.reject({code:'auth/email-already-in-use'});if(/^offline@/.test(em))return Promise.reject({code:'auth/network-request-failed'});sessionStorage.setItem('mockunver','1');signIn(em);return Promise.resolve({user})}}),{EmailAuthProvider:{credential:(em,pw)=>({em,pw})},GoogleAuthProvider:class{constructor(){this.providerId='google.com'}setCustomParameters(){}addScope(){}},OAuthProvider:class{constructor(id){this.providerId=id}setCustomParameters(){}addScope(){}},Auth:{Persistence:{LOCAL:'local',SESSION:'session'}}})};
// plain web requests to the database (1.32.1-ah46): what a signed-out visitor uses. window.__rest lists the paths asked for;
// 'mockrestfail' makes them fail. Only what the rules let anyone read is answered.
const PUBLIC=/^(clubIndex|clubs\/[^/]+\/(live|matches|fixtures|league|nets|cards|profile\/pub)(\/.*)?)$/,realFetch=window.fetch;window.__rest=[];
window.fetch=(u,o)=>{const x=String(u);if(!x.startsWith('https://mock.invalid/'))return realFetch.call(window,u,o);
  const U=new URL(x),p=decodeURIComponent(U.pathname.slice(1)).replace(/\.json$/,''),q=U.searchParams;window.__rest.push(p+U.search);
  if(localStorage.getItem('mockrestfail'))return Promise.reject(new TypeError('Failed to fetch'));
  if(!PUBLIC.test(p))return Promise.resolve({ok:false,status:401,json:()=>Promise.resolve({error:'Permission denied'})});
  data=load();let v=clean(get(p));
  if(v&&q.get('orderBy')==='"$key"'){const from=+JSON.parse(q.get('startAt'));v=Object.fromEntries(Object.entries(v).filter(([k])=>+k>=from));if(!Object.keys(v).length)v=null}
  else if(v&&q.get('limitToLast')){const by=JSON.parse(q.get('orderBy'));v=Object.fromEntries(Object.entries(v).sort((a,b)=>(a[1][by]||0)-(b[1][by]||0)).slice(-q.get('limitToLast')))}
  return Promise.resolve({ok:true,status:200,json:()=>Promise.resolve(v)})};
})();

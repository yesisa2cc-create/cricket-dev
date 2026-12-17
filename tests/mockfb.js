(function(){
const KEY='mockdb';
const load=()=>{try{return JSON.parse(localStorage.getItem(KEY)||'{}')}catch(e){return{}}};
let data=load();const listeners=[];
const get=(p)=>p.split('/').reduce((o,k)=>o==null?undefined:o[k],data);
const clean=v=>v==null?null:JSON.parse(JSON.stringify(v,(k,x)=>x===null?undefined:x));
function setp(p,v){try{data=JSON.parse(localStorage.getItem(KEY)||'{}')||{}}catch(e){}const ks=p.split('/');let o=data;for(let i=0;i<ks.length-1;i++){o[ks[i]]=o[ks[i]]||{};o=o[ks[i]]}o[ks.at(-1)]=clean(v);localStorage.setItem(KEY,JSON.stringify(data));fire()}
function snapOf(v,key){return{exists:()=>v!==undefined&&v!==null,val:()=>v===undefined?null:JSON.parse(JSON.stringify(v)),key,forEach:fn=>{if(v&&typeof v==='object')Object.keys(v).forEach(k=>fn(snapOf(v[k],k)))}}}
function fire(){listeners.forEach(l=>l.emit())}
addEventListener('storage',e=>{if(e.key===KEY){data=load();fire()}});
function ref(p){const r={
  set:v=>{setp(p,v);return Promise.resolve()},
  orderByChild:()=>r,limitToLast:n=>{r._n=n;return r},
  once:ev=>{const rl=localStorage.getItem('mockrole');if(rl&&rl!=='master'&&(p==='users'||p==='settings/master'))return Promise.reject({code:'PERMISSION_DENIED'});return Promise.resolve(snapOf(get(p),p.split('/').at(-1)))},
  on:(ev,cb)=>{const l={cb,emit:()=>{let v=get(p);if(r._n&&v){const ks=Object.keys(v).sort((a,b)=>(v[a].created||0)-(v[b].created||0)).slice(-r._n);const o={};ks.forEach(k=>o[k]=v[k]);v=o}cb(snapOf(v,p.split('/').at(-1)))}};listeners.push(l);setTimeout(l.emit,10);return cb},
  off:(ev,cb)=>{const i=listeners.findIndex(l=>l.cb===cb);if(i>=0)listeners.splice(i,1)}};return r}
const user={email:sessionStorage.getItem('mockemail')||'me@test.com',uid:sessionStorage.getItem('mockuid')||'u1'};
window.firebase={initializeApp(){},database:()=>({ref}),auth:Object.assign(()=>({onAuthStateChanged:cb=>{window.__authcb=cb;setTimeout(()=>cb(user),5)},setPersistence(){window.__sp=(window.__sp||0)+1;setTimeout(()=>window.__authcb&&window.__authcb(Object.assign({},user)),20);return Promise.resolve()},signOut(){},signInWithEmailAndPassword(){return Promise.resolve()}}),{Auth:{Persistence:{LOCAL:'local',SESSION:'session'}}})};
})();

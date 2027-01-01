// Delete my account (1.32.1-ah41): replays every write test_delete_account.py saw against database.rules.json, in order, as that person,
// then checks the same rules can't be used on anyone else. With RTDB=http://127.0.0.1:9000 (Google's Realtime Database emulator, which reads
// the rules exactly as Firebase does) it uses that instead of the small evaluator in rulecheck.js.
// Usage: node delete_rules.js database.rules.json delete_runs.json
const fs=require('fs'),R=require('./rulecheck.js'),EMU=process.env.RTDB;
const runs=JSON.parse(fs.readFileSync(process.argv[3])),txt=fs.readFileSync(process.argv[2],'utf8').replace(/^\s*\/\*[\s\S]*?\*\//,'');
let bad=0,n=0;const no=(...a)=>{bad++;console.log('FAIL',...a)};
const clone=x=>JSON.parse(JSON.stringify(x));
const NS='?ns=deltest',b64=o=>Buffer.from(JSON.stringify(o)).toString('base64url');
const call=async(m,p,body,tok)=>{const r=await fetch(EMU+'/'+p+'.json'+NS+(tok?'&auth='+tok:''),{method:m,headers:tok?{}:{Authorization:'Bearer owner'},body:JSON.stringify(body)});if(!r.ok&&r.status!==401)no('emulator',r.status,(await r.text()).slice(0,200));return r.ok};
const tokOf=a=>b64({alg:'none',typ:'JWT'})+'.'+b64({sub:a.uid,user_id:a.uid,email:a.token.email,email_verified:true,aud:'deltest',iss:'https://securetoken.google.com/deltest',iat:1,exp:4e9,firebase:{sign_in_provider:'password'}})+'.';
class Db{constructor(d){this.d=clone(d)}
  async init(){if(EMU){await call('PUT','.settings/rules',JSON.parse(txt));await call('PUT','',this.d)}return this}
  /** One write of one or more paths. True if allowed (and then done). */
  async write(a,o){n++;if(EMU)return call('PATCH','',o,tokOf(a));const r=R.canUpdate(this.d,a,o);if(r)this.d=r;return !!r}}
/** Reading p, or only the records whose k is v */
const reads=async(D,a,p,k,v)=>{n++;if(!EMU)return R.canRead(D.d,a,p,k?{orderByChild:k,equalTo:v}:null);const r=await fetch(EMU+'/'+p+'.json'+NS+'&auth='+tokOf(a)+(k?'&orderBy='+encodeURIComponent(JSON.stringify(k))+'&equalTo='+encodeURIComponent(JSON.stringify(v)):''));if(!r.ok&&r.status!==401)no('emulator read',r.status,await r.text());return r.ok};
const optional=o=>Object.keys(o).every(k=>/profile\/priv\/(sec|offs\/\d+)$/.test(k));   // tries places it can't see: a no is fine
(async()=>{
  for(const r of runs){const a={uid:r.uid,token:{email:r.email,email_verified:true}},D=await new Db(r.db).init();
    // 1.32.1-ah40's follow and public player records, and ah45's notifications and ah47's terms and blocks, have their own rules, in those builds
    for(const w of r.writes){const o=Object.fromEntries(Object.entries(w).filter(([k])=>!/^(terms|blocks|follows|people|players|playerpics)\/|\/push\//.test(k)));if(!Object.keys(o).length)continue;
      if(!await D.write(a,o)&&!optional(o)){let w1=[];if(!EMU)w1=Object.keys(o).filter(k=>!R.canUpdate(D.d,a,{[k]:o[k]}));no(r.uid,'refused',(w1.length?w1:Object.keys(o)).slice(0,6).join(' '))}}}
  // someone who has started leaving, trying to touch other people. Their role here may do nothing, so only the leaving rules can say yes
  runs[0].db.clubs.mkcc.roles.player.p={};
  const r=runs[0],a={uid:'uP',token:{email:r.email,email_verified:true}},K='clubs/mkcc/',at=1,me={c:'mkcc',at,mid:'m2',i:'1',n:'Pat Hill'};
  const t=async(name,lv,o,exp)=>{const D=await new Db(r.db).init();if(lv&&!await D.write(a,{'leaving/uP':lv})){if(exp!=='lv')no('could not start leaving:',name);return}
    if(exp==='lv')return no('allowed to leave as someone else:',name);if(await D.write(a,o)!==exp)no(name,'expected',exp)};
  await t('someone else\'s squad name',{c:'mkcc',at,mid:'m1'},null,'lv');
  await t('a wrong name',Object.assign({},me,{n:'Olive Own'}),null,'lv');await t('a wrong place in the squad',Object.assign({},me,{i:'0'}),null,'lv');
  await t('another family\'s junior',{c:'mkcc',at,mid:'m5',j:'j3'},null,'lv');await t('a junior with the wrong squad name',{c:'mkcc',at,mid:'m1',j:'j1'},null,'lv');
  await t('another club',{c:'oth',at,mid:'m2'},null,'lv');await t('extra fields',{c:'mkcc',at,x:1},null,'lv');
  const T=K+'matches/a1/teams/0/players/';
  for(const [name,o,exp] of [
    ['own name to Former player',{[T+'1']:'Former player 1'},true],['own name to a new name',{[T+'1']:'Pat Smith'},false],['own name removed',{[T+'1']:null},false],
    ['someone else\'s name',{[T+'0']:'Former player 1'},false],['own runs',{[K+'matches/a1/ev']:[]},false],['delete a match',{[K+'matches/a1']:null},false],
    ['report: name taken out',{[K+'matches/a1/rep/notes']:'Former player was superb'},true],['report: rewritten',{[K+'matches/a1/rep/notes']:'Former player was dreadful'},false],
    ['own squad entry',{[K+'club/main/members/1']:null},true],['another squad entry',{[K+'club/main/members/0']:null},false],['own squad entry renamed',{[K+'club/main/members/1/name']:'X'},false],
    ['another card',{[K+'cards/m1']:null},false],['another availability',{[K+'avail/f1/m1']:null},false],['another\'s attendance',{[K+'attend/e1/m1']:null},false],['another\'s away dates',{[K+'away/m1']:null},false],['another in the team',{[K+'xi/f1/p/m1']:null},false],['own place in the team',{[K+'xi/f1/p/m2']:null},true],['another payment',{[K+'memb/2026/m1']:null},false],['own payment changed',{[K+'memb/2026/m2/paid']:999},false],
    ['fine name',{[K+'fines/x1/name']:'Former member'},true],['fine amount',{[K+'fines/x1/amt']:0},false],['delete own fine',{[K+'fines/x1']:null},false],['another fine',{[K+'fines/x2/name']:'Former member'},false],
    ['another user',{[K+'users/uA']:null},false],['another profile',{[K+'profiles/uA']:null},false],['own role raised',{[K+'users/uP/r']:'admin'},false],['another family\'s junior',{[K+'juniors/uB/j3']:null},false],['their flags',{[K+'jflags/j3']:null},false],
    ['another contact',{[K+'profile/pub/contacts/0']:null},false],['own contact',{[K+'profile/pub/contacts/1']:null},true],['the secretary',{[K+'profile/priv/sec']:null},false],['take over the club',{'clubIndex/mkcc':Object.assign({},r.db.clubIndex.mkcc,{by:'uP'})},false],
    ['another leaving record',{'leaving/uA':{at}},false],['another tournament admin',{'clubs/oth/tournaments/tt01/admins/uQ':null},false]])await t(name,me,o,exp);
  await t('nothing without starting to leave: name',null,{[T+'1']:'Former player 1'},false);await t('nothing without starting to leave: account',null,{[K+'users/uP']:null},false);
  await t('the email on a match they started',me,{[K+'matches/a1/by']:''},true);await t('the email on someone else\'s match',me,{[K+'matches/a3/by']:''},false);await t('their email changed to another',me,{[K+'matches/a1/by']:'x@x.org'},false);
  // access removed (1.32.1-ah50): what they can ask for, before and after starting to leave, and never anyone else's
  {const g=runs.find(x=>x.uid==='uR'),b={uid:'uR',token:{email:g.email,email_verified:true}},D=await new Db(g.db).init(),lists=['avail','fines','ytnets','locks','jflags','club/main/members','settings/ytsb'];
    const see=async(nm,p,k,v,e)=>{if(await reads(D,b,K+p,k,v)!==e)no('reading',nm,'expected',e)};
    for(const p of lists)await see(p,p,null,null,false);
    for(const [p,k,m,x] of [['fines','by',b.token.email,'o@x.org'],['ytnets','by',b.token.email,'pat@x.org'],['avail/f1','by',b.token.email,'pat@x.org'],['locks','uid','uR','uP']]){await see('own '+p,p,k,m,true);await see('other '+p,p,k,x,false)}
    await see('own squad entry too early','club/main/members/3',null,null,false);await see('own fines too early','fines','mid','m4',false);
    if(await D.write(b,{'leaving/uR':{c:'mkcc',at,mid:'m2'}}))no('allowed to leave as someone else after removal');
    if(!await D.write(b,{'leaving/uR':{c:'mkcc',at,mid:'m4'}}))no('could not start leaving after removal');
    await see('own squad entry','club/main/members/3',null,null,true);await see('another squad entry','club/main/members/0',null,null,false);await see('own fines','fines','mid','m4',true);await see('other fines','fines','mid','m2',false);
    for(const p of lists)await see(p+' while leaving',p,null,null,false)}
  // an owner has to hand the club over first, and only to someone who manages users
  const O={uid:'uO',token:{email:'o@x.org',email_verified:true}},ix=(({email,...x})=>x)(r.db.clubIndex.mkcc),own=async(name,o,exp)=>{const D=await new Db(r.db).init();await D.write(O,{'leaving/uO':{c:'mkcc',at}});if(await D.write(O,o)!==exp)no(name,'expected',exp)};
  await own('owner leaves without handing over',{[K+'users/uO']:null},false);await own('to an Admin',{'clubIndex/mkcc':Object.assign({},ix,{by:'uA'})},true);
  await own('to the team',{'clubIndex/mkcc':Object.assign({},ix,{by:''})},true);await own('to a player',{'clubIndex/mkcc':Object.assign({},ix,{by:'uP'})},false);
  await own('club renamed on the way',{'clubIndex/mkcc':Object.assign({},ix,{by:'uA',status:'suspended'})},false);
  console.log(EMU?'Firebase emulator:':'rulecheck:',runs.length,'deletions,',n,'writes tried,',bad,'wrong');process.exit(bad?1:0)
})();

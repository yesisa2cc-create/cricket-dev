// Club history data layer (1.32.1-ah22): runs the SAME functions as the app (the block between the
// "club history data layer" markers in index.html) in Node, against the made-up files in fixtures_hist/.
// With HIST_DIR=<folder of MKCC Play-Cricket CSVs> it also checks the real MKCC totals (the CSVs stay off GitHub,
// because the repo is public and they hold junior names): 103,450 runs, 5,455 wickets, 2,544 victims, 6,197 scorecard wickets as exported
// (5,955 after 1.32.1-ah25 leaves out 242 that were our own batters, in 45 innings Play-Cricket labelled "opposition").
// Usage: node tests/hist_unit.js   (prints FAILED: none when every check passes)
const fs=require('fs'),path=require('path');
const html=fs.readFileSync(path.join(__dirname,'..','index.html'),'utf8');
const a=html.indexOf('/* ---------- club history data layer ---------- */'),b=html.indexOf('/* ---------- end club history data layer ---------- */');
if(a<0||b<0){console.log('FAILED: data layer markers not found');process.exit(1)}
new Function(html.slice(a,b))();
const H=globalThis.HIST;const bad=[];
const eq=(t,got,want)=>{const ok=JSON.stringify(got)===JSON.stringify(want);console.log((ok?'ok   ':'FAIL ')+t+': '+JSON.stringify(got)+(ok?'':' expected '+JSON.stringify(want)));if(!ok)bad.push(t)};
function read(dir){const out=[];(function walk(d){for(const f of fs.readdirSync(d).sort()){const p=path.join(d,f);if(fs.statSync(p).isDirectory())walk(p);else if(/\.csv$/i.test(f))out.push({name:f,text:fs.readFileSync(p,'utf8')})}})(dir);return out}
// CSV reader
eq('csv quotes and CRLF',H.csv('a,b\r\n"x, y","he said ""hi"""\r\n'),[['a','b'],['x, y','he said "hi"']]);
eq('values',['12','3(11.11%)','-','','103*','4.5'].map(H.val),[12,3,null,null,'103*',4.5]);
eq('junior public name',H.short('Sam Khan'),'Sam K');eq('capitals to name',H.title('SAM O\'NEIL-KHAN'),"Sam O'Neil-Khan");
// made-up club
const F=read(path.join(__dirname,'fixtures_hist'));
const r1=H.build(F,{at:1,by:'u'}),R=r1.report,D=r1.D;
eq('totals',[R.totals.runs,R.totals.wkts,R.totals.vic],[1169,70,22]);
eq('players all/current/ex/juniors',[R.n.all,R.n.cur,R.n.ex,R.n.jr],[6,4,2,2]);
eq('every check passes',R.checks.filter(c=>!c.ok).map(c=>c.t),[]);
eq('number of checks',R.checks.length,13);
eq('listed twice in one file is added up',H.bySeason(D,'bat')['2025'],410+90+75+44+8);
eq('current + ex runs',[H.career(D,'bat',null,H.isCur(D)),H.career(D,'bat',null,H.isEx(D))],[1014,155]);
eq('runs by category',H.byCat(D,'bat'),{senior:1117,junior:52});
eq('junior shown as first name and initial',[D.players['104'][0],D.players['106'][0],D.players['101'][0]],['Dev E','Gus H','Alan Brook']);
eq('full junior names only in the admin part',JSON.parse(r1.club.full),{'104':'Dev Evans','106':'Gus Hale'});
eq('scorecard runs 1-11 by game type',H.scRunsByGt(D),{league:67,friendly:59});
eq('scorecard wickets: unsure, unmatched, review list',[R.totals.scWkts,R.unsure,R.unres,JSON.parse(r1.club.review)],[3,1,1,[['B Cart',1]]]);
eq('no names of club batters with an id in public scorecard rows',D.sc.rows.filter(x=>x[3]==='c'&&x[5]&&x[6]).length,0);
eq('file left out',R.ignored,['notes.csv']);
eq('seasons',R.seasons,[2024,2025,2]);
// same files in another order, and twice over, give the same result (nothing counted twice)
const r2=H.build(F.slice().reverse().concat(F),{at:2,by:'v'});
eq('same files again: same check code',r2.pub.meta.hash,r1.pub.meta.hash);
eq('same files again: same totals',r2.report.totals,R.totals);
// stored copy reads back the same
eq('load(pub) gives the same data',JSON.stringify(H.load(JSON.parse(JSON.stringify(r1.pub))).bat)===JSON.stringify(D.bat),true);
// a missing season makes a check fail (so nothing is saved)
const r3=H.build(F.filter(f=>f.name!=='2024-standard-batting.csv'),{});
eq('missing season file is caught',r3.report.checks.filter(c=>!c.ok).map(c=>c.t),['Runs: seasons add up to the career total']);
// Club Analytics (1.32.1-ah23): filters, headline figures, leaders, records
eq('analytics: all players',[H.kpis(D,{}).runs,H.kpis(D,{}).wkts,H.kpis(D,{}).vic,H.kpis(D,{}).players],[1169,70,22,6]);
eq('analytics: current players',[H.kpis(D,{st:'cur'}).runs,H.kpis(D,{st:'cur'}).players],[1014,4]);
eq('analytics: one season uses the season tables',[H.kpis(D,{sea:'2024'}).runs,H.kpis(D,{sea:'2024'}).src],[542,'season']);
eq('analytics: choices',[H.choices(D).seasons,H.choices(D).teams.map(t=>t.n),H.choices(D).n],[[2025,2024],['1st XI','Under 13s'],{all:6,cur:4,ex:2}]);
eq('analytics: top run scorers',H.leaders(D,{},'runs',3).rows.map(r=>[r.name,r.v]),[['Alan Brook',730],['Bill Carter',240],['Chris Dale',135]]);
eq('analytics: records',[H.records(D,{}).hs.v,H.records(D,{}).bb.v,H.records(D,{}).wkts.name],['243','3/20','Bill Carter']);
eq('analytics: longest serving',H.servants(D,{},1).map(x=>[x.name,x.seasons,x.first,x.last]),[['Alan Brook',2,2024,2025]]);
eq('analytics: Pairs cricketers',H.pathway(D,{}).pairs,1);
eq('analytics: batting position 1',H.byPosition(D,{})[0],{pos:1,runs:103,outs:3,fours:11,sixes:1,inns:3,avg:103/3,bound:12});
eq('analytics: how batters were out',H.dismissals(D,{}),{bowled:2,caught:2});
// Opposition names and matches scored in the app (1.32.1-ah30)
{const bi=D.scw.cols.indexOf('batter');eq('opposition batters kept as first name and initial',D.scw.rows.map(r=>r[bi]),['Opp O','Opp T#2','Opp T']);
 eq('no full opposition batter name anywhere in the shared part',['Opp One','Opp Two','Opp Three'].filter(n=>JSON.stringify(r1.pub).includes(n)),[]);
 eq('the "#2" that keeps two people apart is not shown',H.player(D,'102').victims.map(x=>/#/.test(x.name)),H.player(D,'102').victims.map(()=>false));
 const DD={players:{},inn:{cols:['season','match','inn','date','comp','venue','result','side','extras','total','gt'],rows:[[2025,1,1,'3 MAY 2025','','','','c','','180 ( 40 Overs )',''],[2025,1,2,'3 MAY 2025','','','','o','','150 ( 38 Overs )',''],[2025,2,1,'4 MAY 2025','','','','c','','','']]},
  sc:{cols:D.sc.cols,rows:[[2025,1,1,'c',1,'101',null,'bowled',30,20,1,0,'league']]},scw:{cols:D.scw.cols,rows:[]},sbw:{rows:[[2025,1,2,'105',30,0,20,1,0,0,0]]}};
 const day=Date.UTC(2025,4,3),day2=Date.UTC(2025,4,4),same=(p,x)=>H.sameMatch(DD,p,x);
 eq('same match: the player is on the card that day (batting or bowling)',[same('101',{day,our:90,opp:91}),same('105',{day,our:90,opp:91})],[true,true]);
 eq('same match: same scores, player not on the card',same('103',{day,our:178,opp:155}),true);
 eq('another club team played that day: a different match',same('103',{day,our:90,opp:91}),false);
 eq('a day with no Play-Cricket match',same('101',{day:Date.UTC(2025,4,10),our:180,opp:150}),false);
 eq('a card with no totals counts as the same match',same('103',{day:day2,our:90,opp:91}),true);
 eq('the Play-Cricket match id settles it',[same('101',{day,pc:'1'}),same('101',{day,pc:'99999'})],[true,false])}
// Player pages (1.32.1-ah24)
eq('player list (current, has Standard figures)',H.playerList(D).map(p=>[p.pid,p.cur,p.std]),[['101',true,true],['102',true,true],['103',false,true],['104',true,true],['105',false,true],['106',true,false]]);
{const P=H.player(D,'101');eq('player: career',[P.car.games,P.car.runs,P.car.hs,P.car.wkts,P.car.bb,P.car.vic],[5,730,243,6,'3/20',8]);
 eq('player: seasons and teams',[P.seasons,P.first,P.last,P.teams.map(t=>t.name)],[2,2024,2025,['1st XI']]);
 eq('player: form from scorecards, oldest first (9003 is a card with both innings marked opposition: ours is found by names)',P.form.map(x=>x.v),[55,30,18]);
 eq('player: batting position 1',P.pos[0],{pos:1,inns:3,runs:103,avg:103/3});
 eq('player: how out',P.how,{bowled:2,caught:1});
 eq('player: next milestone',P.ms[0],['Runs',{v:730,to:1000,left:270,pct:73}]);}
{const r=H.radar(D,'101','all');eq('player: under the minimums nothing is ranked, figures kept',[r.runs,r.det.runs.raw,r.det.runs.need],[null,730,'10 innings']);}
Object.assign(H.RK_MIN,{inns:1,overs:0,games:0});// the made-up players have few innings: rank everyone for the next checks
eq('player: radar percentiles',H.radar(D,'101','all'),{runs:90,avg:90,sr:50,bound:10,wkts:38,field:63});
eq('player: badges (small group: the leader gets one)',H.badges(D,'101','all').map(b=>[b.k,b.top]),[['runs',20],['avg',20],['sr',20]]);
Object.assign(H.RK_MIN,{inns:10,overs:20,games:10});
eq('player: junior with no Standard figures',[H.player(D,'106').std,H.player(D,'106').seasons],[false,0]);
eq('player: unknown id',H.player(D,'999'),null);
eq('Play-Cricket date',H.pcDate('19 JULY 2025'),Date.UTC(2025,6,19));
// Game type follows every figure (1.32.1-ah26): leaders come from the scorecards of that game type, not from the season tables
{const L=(D,f)=>H.leaders(D,f,'runs',5).rows.map(x=>x.name+' '+x.v);
 eq('League 2025 leaders use League matches only',L(D,{sea:'2025',gt:'league'}),['Alan Brook 55','Dev E 12']);
 eq('Friendly 2025 leaders use friendlies only',L(D,{sea:'2025',gt:'friendly'}).includes('Alan Brook 55'),false);
 eq('League headline figures match the leaders',H.kpis(D,{sea:'2025',gt:'league'}).runs,67);
 eq('no game type: season tables as before',H.kpis(D,{sea:'2025'}).src,'season');
 // team with a season: placed from the team tables; a stand or innings can't be in two teams
 {const t=H.choices(D).teams.map(x=>H.kpis(D,{sea:'2025',team:x.id}).runs).reduce((a,b)=>a+b,0);eq('teams in one season never add up to more than the season',t<=H.kpis(D,{sea:'2025',gt:'league'}).runs+H.kpis(D,{sea:'2025',gt:'friendly'}).runs,true);}
 // balls read as runs, a batter with only an initial, and a pairs match
 const row=(m,o,pid,n,runs,balls,sr,comp)=>`2025,${m},1,MKCC,${o},${o},${pid},${n},,unknown,,,${runs},${balls},0,0,${sr},24 MAY 2025,${comp},`;
 const X=F.map(f=>/^scorecard-batting\.csv$/.test(f.name)?{name:f.name,text:f.text.trimEnd()+'\n'+[row(9101,1,'','A Brook                 28',49,67,'57.14','Division 3'),row(9101,2,102,'Someone Else',5,9,'55.56','Division 3'),row(9110,1,101,'Alan Brook',40,30,'133.33','U11 North')].join('\n')+'\n'}:f);
 X.push({name:'scorecard-innings.csv',text:'season,match_id,innings,date,competition,venue,result,batting_side,batter_rows,mkcc_index_batters,extras,total,rule_type_id,source_file\n2025,9101,1,24 MAY 2025,Division 3,,,MKCC,2,2,,,1,\n2025,9110,1,24 MAY 2025,U11 North,,,MKCC,1,1,,,1,\n'});
 eq('pairs competitions',['U11 North','Bucks u10 D2N','U12 North','Bucks u12 Div2N','U15 North','Division 3'].map(H.isPairs),[true,true,true,false,false,false]);
 const Y=H.build(X,{at:1,by:'u'}),q=Y.D.sc.rows.find(r=>r[1]===9101&&r[4]===1);
 eq('runs in the name cell are put back, and the batter is linked by initial',[q[5],q[8],q[9]],['101',28,49]);
 eq('pairs matches stay out of League figures',L(Y.D,{sea:'2025',gt:'league'})[0],'Alan Brook 83');}
// real MKCC files (local only)
if(process.env.HIST_DIR){
  const t=Date.now(),m=H.build(read(process.env.HIST_DIR),{at:1,by:'u'}),M=m.report,MD=m.D;
  console.log('MKCC build ms',Date.now()-t,'public size',Object.values(m.pub.d).reduce((a,v)=>a+v.length,0));
  eq('MKCC runs / wickets / victims / player-games',[M.totals.runs,M.totals.wkts,M.totals.vic,M.totals.games],[103450,5455,2544,8552]);
  eq('MKCC players all / current / ex',[M.n.all,M.n.cur,M.n.ex],[654,102,552]);
  eq('MKCC current',[H.career(MD,'bat',null,H.isCur(MD)),H.career(MD,'bowl',null,H.isCur(MD)),H.career(MD,'field',null,H.isCur(MD))],[32413,1675,839]);
  eq('MKCC ex',[H.career(MD,'bat',null,H.isEx(MD)),H.career(MD,'bowl',null,H.isEx(MD)),H.career(MD,'field',null,H.isEx(MD))],[71037,3780,1705]);
  eq('MKCC categories',H.byCat(MD,'bat'),{senior:81474,social:18740,junior:3236});
  const bt=H.byTeam(MD,'bat');eq('MKCC 1st XI runs / wickets',[bt['22471'],H.byTeam(MD,'bowl')['22471']],[42206,2247]);
  eq('MKCC scorecard runs by game type',H.scRunsByGt(MD),{friendly:22815,league:80911,other:190,cup:904});
  eq('MKCC scorecard wickets by game type',H.scWktsByGt(MD),{friendly:1256,league:4596,cup:81,other:8});
  eq('MKCC scorecard: matches, unsure, unmatched, names to review',[M.totals.matches,M.unsure,M.unres,M.reviewNames],[1212,616,151,71]);
  const A=(f)=>{const k=H.kpis(MD,f);return[k.runs,k.wkts,k.vic,k.players]};
  eq('MKCC analytics all / current / 1st XI / current 1st XI',[A({}),A({st:'cur'}),A({team:'1st XI'}),A({st:'cur',team:'1st XI'})],[[103450,5455,2544,654],[32413,1675,839,102],[42206,2247,1141,302],[7212,427,204,38]]);
  eq('MKCC analytics longest serving',H.servants(MD,{},1).map(x=>[x.name,x.seasons]),[['Keith Brady',23]]);
  eq('MKCC analytics Pairs to Standard',[H.pathway(MD,{}).pairs,H.pathway(MD,{}).on.length,H.pathway(MD,{}).on.some(x=>x.pid==='6573751')],[84,21,false]);
  eq('MKCC analytics 1st XI results',H.results(MD,{team:'1st XI'}).tot,{p:456,w:184,d:44,l:202,t:4,nr:22});
  {const P=H.player(MD,'930598');eq('MKCC player 930598',[P.car.runs,P.car.wkts,P.car.hs,P.car.bb,P.seasons,P.first,P.last],[4024,246,144,'6/36',16,2004,2019]);
   eq('MKCC player 930598 badges',H.badges(MD,'930598','all').map(b=>b.k+' '+b.top),['runs 3','wkts 3']);
   eq('MKCC player list',H.playerList(MD).length,654);}
  {const pp=H.playerParts(MD,'6573751'),mc=H.matchCard(MD,pp[0].mid),bt=mc.inns.find(i=>i.ours).bat;
   eq('MKCC partnership scorecard found (236* with Hassan Kayani, 9 May 2026)',[pp[0].runs,pp[0].mid,bt.filter(x=>x.pid==='6573751'||x.pid==='6568682').map(x=>x.runs)],[236,7364182,[98,101]]);
   eq('MKCC partnerships matched to a scorecard',MD.part.rows.filter(r=>H.partMatch(MD,r)).length,521);
   eq('MKCC by team has bowling and fielding',H.playerTeams(MD,'930598',0).some(t=>t.bowl.w>0&&t.field.vic>0),true);}
  eq('MKCC 2026 League top 10 batters (checked by hand 25 Dec 2026)',H.leaders(MD,{sea:'2026',gt:'league'},'runs',10).rows.map(x=>x.v),[632,526,416,336,233,211,197,193,166,151]);
  {const G=['league','friendly','cup','other'].map(g=>H.scopeRows(MD,{sea:'2026',gt:g}).rows.bat),T=H.scopeRows(MD,{sea:'2026'}).rows.bat,run=(r)=>+H.cv('bat',r,'runs')||0;
   eq('MKCC 2026: game types add up to the season table for the top 10 run scorers',H.leaders(MD,{sea:'2026'},'runs',10).rows.map(x=>G.reduce((a,g)=>a+run(g[x.pid]),0)-run(T[x.pid])),[0,-7,0,0,0,0,0,0,0,-12]);}
  // every filter combines (1.32.1-ah26): the team of each match is worked out, and the parts add up to the whole
  {const K=f=>{const k=H.kpis(MD,f);return [k.runs,k.wkts,k.vic,k.games]},add=l=>l.reduce((a,b)=>a.map((x,i)=>x+b[i])),C=H.choices(MD),bad=[];
   for(const st of ['all','cur','ex'])for(const sea of ['2016','2021','2023','2024','2025','2026']){const g=add(C.gts.map(gt=>K({st,sea,gt}))),c=add(C.cats.map(cat=>K({st,sea,cat}))),t=add(C.teams.map(x=>K({st,sea,team:x.id})));if(''+g!==''+c||''+c!==''+t)bad.push([st,sea,g,c,t])}
   eq('MKCC categories, teams and game types each add up to the same season',bad,[]);
   eq('MKCC 2026 Senior teams, top 5 run scorers',H.leaders(MD,{sea:'2026',cat:'senior'},'runs',5).rows.map(x=>x.v),[837,671,512,345,294]);
   const T=H.teamOf(MD),n={};for(const [k,t] of Object.entries(T))if(H.matchInfo(MD)[k.split('|')[0]].season===2026)n[t]=(n[t]||0)+1;
   eq('MKCC 2026 matches per team, as in Play-Cricket team summaries',[n['1st XI'],n['2nd XI'],n['Friendly XI'],n['MKCC Outlaws']],[20,20,22,6]);
   const near=['1st XI','2nd XI','Friendly XI','Sunday 1st XI','MKCC Outlaws'].filter(t=>{const a=add(H.ERAS.filter(e=>e[0]).map(e=>K({era:e[0],team:t})))[0],b=K({team:t})[0];return Math.abs(a-b)>b*.015});
   eq('MKCC every senior and social team is within 1.5% of its Play-Cricket table',near,[]);}
  eq('MKCC every check passes',M.checks.filter(c=>!c.ok).map(c=>c.t),[]);
}else console.log('(set HIST_DIR to also check the real MKCC files)');
console.log('FAILED: '+(bad.length?bad.join('; '):'none'));process.exit(bad.length?1:0);

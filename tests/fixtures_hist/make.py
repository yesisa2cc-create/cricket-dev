"""Makes the small made-up Play-Cricket history used by tests/hist_unit.js and tests/test_hist_import.py (1.32.1-ah22).
Names are invented. Two seasons, two teams (1st XI senior, Under 13s junior), one player listed twice in a file,
one row with no player id, a registered squad, Pairs batting and a few scorecard rows. Run: python3 make.py"""
import csv,os
H=os.path.dirname(os.path.abspath(__file__))
BAT='season,rule_type,rank,player_id,player_name,games,innings,not_outs,runs,high_score,average,fifties,hundreds,strike_rate,fours,sixes,ducks,bowled,caught,lbw,stumped,run_out,did_not_bat,games_won,games_lost,games_drawn,team_runs_pct'.split(',')
BOWL='season,rule_type,rank,player_id,player_name,overs,maidens,runs,wickets,best_bowling,five_wicket_haul,economy_rate,strike_rate,average'.split(',')
FLD='season,rule_type,rank,player_id,player_name,wicket_keeping_catches,stumpings,total_wicket_keeping_wickets,fielding_catches,run_outs,total_fielding_wickets,total_catches,total_victims'.split(',')
# player: (id, name, {(season, team): (runs, wkts, victims)})
P=[('101','Alan Brook',{('2024','11'):(320,4,3),('2025','11'):(410,2,5)}),
   ('102','Bill Carter',{('2024','11'):(150,18,2),('2025','11'):(90,22,1)}),
   ('103','Chris Dale',{('2024','11'):(60,9,6),('2025','11'):(75,11,4)}),
   ('104','Dev Evans',{('2025','12'):(44,3,1)}),            # junior-only (Under 13s)
   ('105','Ed Foster',{('2024','11'):(12,0,0)}),            # ex-player
   ('','Fred Gale',{('2025','12'):(8,1,0)})]                 # no player id on Play-Cricket
TEAMS={'11':'Test 1st XI','12':'Under 13s'}
def w(name,head,rows):
  with open(os.path.join(H,name),'w',newline='') as f:
    x=csv.writer(f);x.writerow(head);[x.writerow(r) for r in rows]
def bat(season,pid,nm,r,team=None):
  row=[season,'Standard',1]+([team,TEAMS[team]] if team else [])+[pid,nm,5,5,1,r,max(r//3,1),round(r/4,2),0,0,'80.0',r//10,1,0,1,2,1,0,0,'0(0.00%)','3(60.00%)','2(40.00%)','0(0.00%)','10.0']
  return row
def bowl(season,pid,nm,wk,team=None):
  return [season,'Standard',1]+([team,TEAMS[team]] if team else [])+[pid,nm,'20.0',2,80,wk,'3/20',0,'4.0','20.0','6.0']
def fld(season,pid,nm,v,team=None):
  return [season,'Standard',1]+([team,TEAMS[team]] if team else [])+[pid,nm,0,0,0,v,0,v,v,v]
TH=lambda h:h[:3]+['team_id','team_name']+h[3:]
for s in ['2024','2025']:
  rb,rw,rf=[],[],[]
  for pid,nm,d in P:
    t=[v for (ss,tt),v in d.items() if ss==s]
    if not t: continue
    r=sum(x[0] for x in t);k=sum(x[1] for x in t);v=sum(x[2] for x in t)
    if pid=='101' and s=='2025': # Play-Cricket lists him twice this season: 300 + 110
      rb+= [bat(s,pid,nm,300),bat(s,pid,nm,110)]
    else: rb.append(bat(s,pid,nm,r))
    if k: rw.append(bowl(s,pid,nm,k))
    if v: rf.append(fld(s,pid,nm,v))
  w(f'{s}-standard-batting.csv',BAT,rb);w(f'{s}-standard-bowling.csv',BOWL,rw);w(f'{s}-standard-fielding.csv',FLD,rf)
cb,cw,cf=[],[],[]
for pid,nm,d in P:
  r=sum(x[0] for x in d.values());k=sum(x[1] for x in d.values());v=sum(x[2] for x in d.values())
  cb.append(bat('all',pid,nm,r))
  if k: cw.append(bowl('all',pid,nm,k))
  if v: cf.append(fld('all',pid,nm,v))
w('all-seasons-standard-batting.csv',BAT,cb);w('all-seasons-standard-bowling.csv',BOWL,cw);w('all-seasons-standard-fielding.csv',FLD,cf)
for tid in TEAMS:
  tb,tw,tf=[],[],[]
  for pid,nm,d in P:
    t=[v for (ss,tt),v in d.items() if tt==tid]
    if not t: continue
    r=sum(x[0] for x in t);k=sum(x[1] for x in t);v=sum(x[2] for x in t)
    tb.append(bat('all',pid,nm,r,tid))
    if k: tw.append(bowl('all',pid,nm,k,tid))
    if v: tf.append(fld('all',pid,nm,v,tid))
  w(f'{tid}-standard-batting.csv',TH(BAT),tb);w(f'{tid}-standard-bowling.csv',TH(BOWL),tw);w(f'{tid}-standard-fielding.csv',TH(FLD),tf)
w('registered-players.csv',['player_name','play_cricket_player_id','teams'],[['ALAN BROOK','101','1st XI'],['BILL CARTER','102','1st XI'],['DEV EVANS','104','Under 13s'],['GUS HALE','106','Under 11s']])
w('team-categories.csv',['team_key','team_label','team_category','play_cricket_team_id','play_cricket_team_name','note'],[['t1','1st XI','senior','11','Test 1st XI',''],['u13','Under 13s','junior','12','Under 13s','']])
w('all-pairs-batting.csv',['season','rule_type','rank','player_id','player_name','games','inns','runs','times_out','net_runs','high_score','avg','50s','100s','strike_rate','4s','6s','ducks'],[['all','Pairs',1,'106','Gus Hale',3,3,21,2,11,9,'5.5',0,0,'60.0',2,0,0]])
SC='season,match_id,innings,batting_side,batting_position,row_order,player_id,batter,dismissal,wicket_type,fielder,bowler,runs,balls,fours,sixes,sr,date,competition,rule_type_id'.split(',')
w('scorecard-batting.csv',SC,[['2025','9001','1','MKCC','1','1','101','Alan Brook','b Xavier Quinn','bowled','','Xavier Quinn',55,40,6,1,'','3 MAY 2025','Division 3',1],
  ['2025','9001','1','MKCC','2','2','104','Dev Evans','not out','','','',12,15,1,0,'','3 MAY 2025','Division 3',1],
  ['2025','9001','2','opposition','1','1','','Opp One','b Bill Carter','bowled','','Bill Carter',20,25,2,0,'','3 MAY 2025','Division 3',1],
  ['2025','9002','1','MKCC','1','1','101','Alan Brook','c Y b Xavier Quinn','caught','Y','Xavier Quinn',30,28,3,0,'','10 MAY 2025','FRIENDLY',1],
  ['2025','9002','1','MKCC','','12','103','Chris Dale','did not bat','','','',0,0,0,0,'','10 MAY 2025','FRIENDLY',1],
  # 9003: a PDF-style card. Both innings say "opposition"; ours has no IDs, short names and figures run into the name cell
  ['2025','9003','1','opposition','1','1','','A Brook                         18            20            2             0          90.00','b Zed Opp','bowled','','Zed Opp','','','','','','17 MAY 2025','FRIENDLY',1],
  ['2025','9003','1','opposition','2','2','','B Carter','c Q b Zed Opp','caught','Q','Zed Opp',7,9,1,0,'','17 MAY 2025','FRIENDLY',1],
  ['2025','9003','1','opposition','3','3','','C Dale','not out','','','',3,4,0,0,'','17 MAY 2025','FRIENDLY',1],
  ['2025','9003','1','opposition','4','4','','D Evans','not out','','','',1,2,0,0,'','17 MAY 2025','FRIENDLY',1],
  ['2025','9003','2','opposition','1','1','','Opp Four','b Bill Carter','bowled','','Bill Carter',2,5,0,0,'','17 MAY 2025','FRIENDLY',1],
  ['2025','9003','2','opposition','2','2','','Opp Five','not out','','','',40,30,5,0,'','17 MAY 2025','FRIENDLY',1]])
w('scorecard-bowler-wickets-resolved.csv',SC+['bowler_player_id','bowler_resolution','bowler_confidence','fielder_player_id','fielder_resolution','fielder_confidence'],
  [['2025','9001','2','opposition','1','1','','Opp One','b Bill Carter','bowled','','Bill Carter',20,25,2,0,'','3 MAY 2025','Division 3',1,'102','match_xi','high','','blank',''],
   ['2025','9001','2','opposition','2','2','','Opp Two','c Chris Dale b B Cart','caught','Chris Dale','B Cart',4,6,0,0,'','3 MAY 2025','Division 3',1,'','unresolved','','103','match_xi','high'],
   ['2025','9002','2','opposition','1','1','','Opp Three','b Unsure','bowled','','Unsure',9,10,1,0,'','10 MAY 2025','FRIENDLY',1,'','unsure','','','blank',''],
   ['2025','9003','1','opposition','1','1','','A Brook','b Zed Opp','bowled','','Zed Opp',18,20,2,0,'','17 MAY 2025','FRIENDLY',1,'','unresolved','','','blank','']])
w('game-types.csv',['competition','game_type','innings_rows','rule'],[['Division 3','league',3,''],['FRIENDLY','friendly',2,'']])
w('partnerships-top20.csv',['season','rank_in_season','wicket','runs','players_involved','team','match_date','opposition'],
  [['2025','1','1','120*','Alan Brook & Bill Carter','Test CC - 1st XI','03 May 2025','Opp CC - 1st XI'],['2024','1','3','64','Bill Carter & Someone Else','Test CC - 1st XI','11 May 2024','Opp CC - 2nd XI']])
w('scorecard-bowling.csv',['season','match_id','innings','batting_side','bowler','overs','maidens','runs','wickets','wides','noballs','econ','date'],
  [['2025','9001','2','opposition','Bill Carter','8.3','2','21','5','1','0','2.47','3 MAY 2025'],['2025','9002','2','opposition','Bill Carter','6','0','30','2','0','1','5.0','10 MAY 2025'],
   ['2025','9001','1','MKCC','Xavier Quinn','10','1','40','1','0','0','4.0','3 MAY 2025']])
w('notes.csv',['anything','else'],[['x','y']])  # not a stats file: left out
print('ok')

import json,sys
# Usage: python3 gen_rules.py <master email> <out file> <version, e.g. 1.32.1-ah9>
# Multi-club (1.32.1-ah7): every club's data lives under clubs/$club and every check reads that club's own users and roles.
MAIL=sys.argv[1]; out=sys.argv[2]; VER=sys.argv[3] if len(sys.argv)>3 else 'UNSET'
E=f"auth.token.email == '{MAIL}'"
def CL(club="$club"): return f"root.child('clubs').child({club})"
def U(club="$club"): return f"{CL(club)}.child('users').child(auth.uid)"
def RV(club="$club"): return f"{U(club)}.child('r')"
def LEG(club="$club"): return f"(!{RV(club)}.exists() && ({U(club)}.child('ok').val() === true || {U(club)}.child('pl').val() === true))"
def has(x,club="$club"): return f"({RV(club)}.exists() && {CL(club)}.child('roles').child({RV(club)}.val()).child('p').child('{x}').val() === true) || ({LEG(club)} && {CL(club)}.child('roles').child('player').child('p').child('{x}').val() === true)"
APPROVED=f"({RV()}.exists() && {CL()}.child('roles').child({RV()}.val()).exists()) || {LEG()}"
ST="root.child('clubIndex').child($club).child('status').val()"
# someone a Master has shut out of the app (1.32.1-ah47) can do nothing in any club; put NOTBAN on every write that isn't behind NOTSUSP
NOTBAN="!root.child('banned').child(auth.uid).exists()"
NOTSUSP=f"{ST} !== 'suspended' && {NOTBAN}"
ACTIVE=f"{ST} === 'active'"
OWN="root.child('clubIndex').child($club).child('by').val() === auth.uid"
def A(*xs): return "auth != null && (" + E + " || (" + NOTSUSP + " && (" + " || ".join([f"({has(x)})" for x in xs]) + ")))"
APP=f"auth != null && ({E} || ({NOTSUSP} && ({APPROVED})))"
PK=['score','stream','squad','fixtures','media','settings','finesSee','finesEdit','availAll','users','clear','juniors','members']
def NR(child): # role referenced by a data snapshot child has no 'users' perm
    return f"(!{child}.exists() || {CL()}.child('roles').child({child}.val()).child('p').child('users').val() !== true)"
NRD=NR("data.child('r')");NRN=NR("newData.child('r')")
role_esc=" && ".join([f"(newData.child('p').child('{x}').val() !== true || ({has(x)}))" for x in PK])
# asking to join and registering a club need a confirmed email, and the record must carry that same email (1.32.1-ah28)
VERIF="auth.token.email_verified === true"
CLUBID="$club.matches(/^[a-z0-9][a-z0-9-]{1,18}[a-z0-9]$/)"
def USERS_IN(snap): # signed-in person may manage users in the club named by snap's 'c'
    c=f"{snap}.child('c').val()"
    return f"({c} !== null && root.child('clubIndex').child({c}).child('status').val() !== 'suspended' && {NOTBAN} && ({has('users',c)}))"
# Player profiles (1.32.1-ah9): the player and the club's user managers only; fixed choices; profile id must belong to this login
def OPT(k,re): return f"(!newData.child('{k}').exists() || (newData.child('{k}').isString() && newData.child('{k}').val().matches({re})))"
def STR(k,n): return f"(!newData.child('{k}').exists() || (newData.child('{k}').isString() && newData.child('{k}').val().length <= {n}))"
PROF_V=("!newData.exists() || ("
  "(!newData.child('pid').exists() || root.child('pids').child(newData.child('pid').val()).child('u').val() === $uid)"
  " && (!data.child('pid').exists() || newData.child('pid').val() === data.child('pid').val())"
  f" && {STR('first',40)} && {STR('last',40)} && {OPT('dob','/^[0-9]{4}-[0-9]{2}-[0-9]{2}$/')} && {OPT('gender','/^(m|f|o|x)$/')}"
  f" && {OPT('post','/^[A-Z0-9 ]{2,9}$/')} && {OPT('prole','/^(bat|bowl|ar|wkbat)$/')} && {OPT('bat','/^(rhb|lhb)$/')}"
  f" && (!newData.child('hid').exists() || newData.child('hid').isBoolean()) && {OPT('bowl','/^(none|raf|ram|laf|lam|rob|rlb|lao|law)$/')} && (!newData.child('photo').exists() || (newData.child('photo').isString() && newData.child('photo').val().beginsWith('data:image/'))) && {STR('photo',300000)})")
# Juniors (1.32.1-ah11): under-18s are added by a parent or guardian (no junior logins). Details: that guardian + Juniors/Users permission only.
# Only the fields below may be stored (no photo, postcode, email or medical details). Profile id must be reserved to the guardian and never changes.
JR_V=("!newData.exists() || ("
  "newData.child('first').isString() && newData.child('first').val().length >= 1 && newData.child('first').val().length <= 40"
  " && newData.child('last').isString() && newData.child('last').val().length >= 1 && newData.child('last').val().length <= 40"
  " && newData.child('dob').isString() && newData.child('dob').val().matches(/^[0-9]{4}-[0-9]{2}-[0-9]{2}$/)"
  f" && {OPT('gender','/^(m|f|o|x)$/')} && newData.child('rel').isString() && newData.child('rel').val().matches(/^(parent|guardian|carer)$/)"
  f" && {STR('gname',80)} && {OPT('phone','/^[0-9+ ]{6,20}$/')} && {STR('cby',120)}"
  " && newData.child('c').child('name').isBoolean() && newData.child('c').child('stream').isBoolean() && newData.child('c').child('photo').isBoolean()"
  " && (!newData.child('pid').exists() || root.child('pids').child(newData.child('pid').val()).child('u').val() === $g)"
  " && (!data.child('pid').exists() || newData.child('pid').val() === data.child('pid').val()))")
JR_KEYS=['first','last','dob','gender','rel','gname','phone','c','cat','cby','pid','at','upd','by']
JR_NODE={k:{".validate":True} for k in JR_KEYS};JR_NODE['$other']={".validate":False}
JF_V=("!newData.exists() || (newData.child('g').isString() && (!newData.child('mid').exists() || newData.child('mid').isString())"
  " && newData.child('name').isBoolean() && newData.child('stream').isBoolean() && newData.child('photo').isBoolean())")
# Club profile (1.32.1-ah10): pub = public club page (club owner, settings or users permission);
# priv = secretary and officials' contact details: club owner and user managers (admins) only.
CPED=f"({A('settings','users')}) || (auth != null && {OWN} && {NOTSUSP})"
CPRD=f"({A('users')}) || (auth != null && {OWN})"
CPRW=f"({A('users')}) || (auth != null && {OWN} && {NOTSUSP})"
# Old statistics (1.32.1-ah34): a club may load some only while a Master has it open, for the answers the club sent (see oldstats below)
HOPEN="root.child('oldstats').child($club).child('ok').child('open').val() === true"
HC=f"($club === 'test-ah' || {HOPEN})"
HV=f"!newData.exists() || {HC}"
OSK=['perm','told','u18','agree','law']
def TXT(k,lo,hi): return f"newData.child('{k}').isString() && newData.child('{k}').val().length >= {lo} && newData.child('{k}').val().length <= {hi}"
OSASK=f"!newData.exists() || ({TXT('country',2,60)} && {TXT('src',3,120)} && {' && '.join(TXT(k,10,500) for k in OSK)} && newData.child('at').isNumber() && newData.child('by').val() === auth.uid)"
OSOK=(f"!newData.exists() || (newData.child('ask').isNumber() && newData.child('open').isBoolean() && {TXT('who',2,20)} && {STR('note',300)} && newData.child('at').isNumber() && newData.child('by').isString()"
  f" && {' && '.join(f"newData.child('{k}').isBoolean()" for k in OSK)}"
  ")")
# the import can be open only when all five are ticked for the answers as they are now
OSOPEN=f"newData.val() === false || (newData.val() === true && {' && '.join(f"newData.parent().child('{k}').val() === true" for k in OSK)} && newData.parent().child('ask').val() === root.child('oldstats').child($club).child('ask').child('at').val())"
OSNODE=lambda ks: {**{k:{".validate":True} for k in ks},"$other":{".validate":False}}
# Report and block (1.32.1-ah47). A report needs its sender's record first (reporters), so none is anonymous, but only Masters can read who sent it.
# reports/<club>: that club's user managers read it and mark it dealt with, but not one about themselves; reports/_team: Masters only.
RPT="root.child('reporters').child($box).child($id).child('u').val() === auth.uid"
RPSAME=" && ".join(f"newData.child('{k}').val() === data.child('{k}').val()" for k in ['k','t','n','c','why','note','at'])
RPA=f"({has('users','$box')}) && root.child('clubIndex').child($box).child('status').val() !== 'suspended' && {NOTBAN}"
RPT_W=(f"auth != null && ((!data.exists() && newData.child('st').val() === 'open' && !newData.child('act').exists() && !newData.child('doneBy').exists() && {NOTBAN} && {RPT})"
  f" || (data.exists() && newData.exists() && {RPA} && !(data.child('k').val() === 'player' && data.child('t').val() === {U('$box')}.child('mid').val()) && {RPSAME}))")
RPT_V=("!newData.exists() || (newData.child('k').isString() && newData.child('k').val().matches(/^(player|club|tour)$/) && newData.child('why').isString() && newData.child('why').val().matches(/^(photo|junior|abuse|sexual|fake|copy|private|other)$/)"
  " && newData.child('st').isString() && newData.child('st').val().matches(/^(open|done)$/) && newData.child('at').isNumber() && newData.child('t').isString() && newData.child('t').val().length <= 60 && newData.child('n').isString() && newData.child('n').val().length <= 80"
  " && newData.child('c').isString() && root.child('clubIndex').child(newData.child('c').val()).exists() && ($box === '_team' || (newData.child('c').val() === $box && newData.child('k').val() !== 'club'))"
  f" && {STR('note',500)} && {STR('act',200)} && {STR('doneBy',80)} && (!newData.child('doneAt').exists() || newData.child('doneAt').isNumber()))")
HEX="/^#[0-9a-fA-F]{6}$/"
CPUB_V=("!newData.exists() || ("
  f"{STR('bio',300)} && {OPT('c1',HEX)} && {OPT('c2',HEX)} && {STR('email',120)} && {STR('county',80)} && {STR('crest',200000)}"
  " && (!newData.child('crest').exists() || newData.child('crest').val().beginsWith('data:image/')))")
# tournaments (1.32.1-ah12)
TOUR_HOST=f"({A('fixtures')}) || (auth != null && {OWN})"
TOUR_CO=f"({TOUR_HOST}) || (auth != null && {NOTSUSP} && {CL()}.child('tournaments').child($tour).child('admins').child(auth.uid).exists())"
TROOT=f"{CL()}.child('tournaments').child($tour)"
TQ_CO=f"({TOUR_HOST}) || (auth != null && {TROOT}.child('admins').child(auth.uid).exists())"
TIMG="!newData.exists() || (newData.isString() && newData.val().beginsWith('data:image/') && newData.val().length <= 300000)"
IMG_OK="true"
club={
 "profile":{"pub":{".read":True,".write":CPED,".validate":CPUB_V},"priv":{".read":CPRD,".write":CPRW}},
 "live":{".read":True,".write":A('score','stream')},
 "matches":{".read":True,".indexOn":["created"],".write":A('clear'),
   "$match":{".write":f"({A('score')}) && (!{CL()}.child('locks').child($match).exists() || {CL()}.child('locks').child($match).child('uid').val() === auth.uid || {CL()}.child('locks').child($match).child('at').val() < now - 2700000)"}},
 "locks":{".read":APP,"$match":{".write":A('score'),".validate":"!newData.exists() || (newData.child('uid').val() === auth.uid && newData.child('at').isNumber())"}},
 "nets":{".read":True,".write":A('score')},
 "league":{".read":True,".write":APP},
 "cards":{".read":True,".write":A('squad'),"$member":{"m":{".write":A('score','stream','squad')},
   # one photo (1.32.1-ai7): a player may set or remove the career-card photo of their own linked squad name, from their profile
   # user managers may take a photo down after a report (1.32.1-ah47), not put one up
   "photo":{".write":f"(auth != null && {NOTSUSP} && ({APPROVED}) && {U()}.child('mid').val() === $member) || (({A('users')}) && !newData.exists())",
     ".validate":"!newData.exists() || (newData.isString() && newData.val().beginsWith('data:image/') && newData.val().length <= 300000)"}}},
 "sounds":{".read":True,".write":A('media')},
 "sponsors":{".read":True,".write":A('media')},
 "logos":{".read":True,".write":A('media')},
 "fixtures":{".read":True,".write":A('fixtures'),"$fixture":{"matchId":{".write":A('score')}}},
 # tournaments (1.32.1-ah12): the host club keeps them (fixtures permission or the club owner can always step in);
 # tournament co-admins (admins/<uid>, any signed-in login) run that tournament only, but can't change the co-admin list or creator;
 # a scorer may only link the match they start to a fixture
 "tournaments":{".read":True,".write":TOUR_HOST,
   "$tour":{".validate":"!newData.exists() || (newData.child('name').isString() && newData.child('name').val().length >= 3 && newData.child('name').val().length <= 60)",
     "admins":{".write":TOUR_HOST},"by":{".write":TOUR_HOST},"uid":{".write":TOUR_HOST},"host":{".write":TOUR_HOST},
     "$k":{".write":TOUR_CO,".validate":IMG_OK},
     "logo":{".write":TOUR_CO,".validate":TIMG},"banner":{".write":TOUR_CO,".validate":TIMG},
     "fx":{".write":TOUR_CO,"$fx":{"matchId":{".write":A('score'),".validate":"newData.isString() && newData.val().length <= 40"}}}}},
 # requests to enter a team (join link): the person sees and withdraws their own; tournament admins see and decide all of them
 "treq":{".read":TOUR_HOST,
   "$tour":{".read":TQ_CO,".write":TQ_CO,
     "$uid":{".read":"auth != null && auth.uid === $uid",
       "$rid":{".write":f"auth != null && auth.uid === $uid && {NOTBAN} && ("
           f"(newData.child('status').val() === 'pending' && (!data.exists() || data.child('status').val() === 'withdrawn' || data.child('status').val() === 'declined') && newData.child('code').val() === {TROOT}.child('join').val() && {TROOT}.child('joinOff').val() !== true)"
           " || (data.child('status').val() === 'pending' && newData.child('status').val() === 'withdrawn' && newData.child('team').val() === data.child('team').val()))",
         ".validate":"!newData.exists() || (newData.child('team').isString() && newData.child('team').val().length >= 2 && newData.child('team').val().length <= 60 && newData.child('status').val().matches(/^(pending|approved|declined|withdrawn)$/))"}}}},
 "settings":{"join":{".read":A('users'),".write":A('users')},"memb":{".read":APP,".write":A('members','users')},"dls":{".read":True,".write":A('settings')},"pc":{".read":APP,".write":A('settings')},
   # standby stream privacy per channel (1.32.1-ai31): stream permission writes, approved users read
   "ytsb":{".read":APP,".write":A('stream'),".validate":"newData.child('at').isNumber() && newData.child('by').isString() && newData.child('by').val().length <= 100 && (!newData.child('p1').exists() || newData.child('p1').val() === 'public' || newData.child('p1').val() === 'unlisted') && (!newData.child('p2').exists() || newData.child('p2').val() === 'public' || newData.child('p2').val() === 'unlisted')"}},
 "club":{".read":APP,".write":f"({A('squad')}) || (auth != null && {OWN} && !data.exists())"},
 "teams":{".read":APP,".write":A('score','squad')},
 "avail":{".read":APP,".write":A('availAll'),
   "$fixture":{"$member":{".write":f"auth != null && {NOTSUSP} && ({APPROVED}) && {U()}.child('mid').val() === $member",
     ".validate":"!newData.exists() || newData.child('v').val().matches(/^(yes|no|yesh|backup)$/)"}}},
 "fines":{".read":A('finesSee','finesEdit'),".write":A('finesEdit')},
 # membership (1.32.1-ai9): Membership or Users permission (admins) sees and edits all; a player can read their own record only
 # YouTube streams made by the scheduler (1.32.1-ai17): only the scheduler (service account) writes; approved users read
 "ytsched":{".read":APP,".write":False},
 # nets streams planned in the app (1.32.1-ai36): stream permission writes, approved users read; the scheduler makes the YouTube stream
 "ytnets":{".read":APP,".write":A('stream'),
   "$id":{".validate":"!newData.exists() || ($id.matches(/^[A-Za-z0-9_-]{1,30}$/) && newData.child('date').isString() && newData.child('date').val().matches(/^20[0-9][0-9]-[01][0-9]-[0-3][0-9]$/) && newData.child('time').isString() && newData.child('time').val().matches(/^[0-2][0-9]:[0-5][0-9]$/) && (newData.child('ch').val() === 1 || newData.child('ch').val() === 2) && (newData.child('priv').val() === 'public' || newData.child('priv').val() === 'unlisted') && newData.child('at').isNumber() && newData.child('by').isString() && newData.child('by').val().length <= 100 && (!newData.child('title').exists() || (newData.child('title').isString() && newData.child('title').val().length <= 60)))",
     "date":{},"time":{},"ch":{},"priv":{},"at":{},"by":{},"title":{},"$other":{".validate":False}}},
 # club history (1.32.1-ah22): pub = records and player figures (under-18s as first name + initial); club = full junior names, the
 # bowler review list. Old statistics from another platform (GDPR), so only two places can hold any:
 # the test area test-ah, Master only (1.32.1-ah32), and a club a Master has opened after its six checks, oldstats/<club> (1.32.1-ah34).
 # .validate stops the Master too. Once open, approved users read pub; the owner and user managers read club and load files.
 # Closing it stops all reading at once; the owner and user managers can still delete the whole of hist.
 "hist":{".write":f"auth != null && ({E} || (({CPRW}) && ({HOPEN} || !newData.exists())))",".validate":HV,
   "club":{".read":f"({CPRW}) && {HOPEN}",".validate":HV},
   "pub":{".read":f"({APP}) && {HOPEN}",
     ".validate":HC+" && newData.hasChildren(['meta','d']) && newData.child('meta').child('hash').isString() && newData.child('meta').child('at').isNumber()",
     "d":{"$k":{".validate":HC+" && newData.isString()"}}}},
 "memb":{".read":A('members','users'),".write":A('members','users'),
   "$season":{
     "$member":{".read":f"auth != null && {NOTSUSP} && ({APPROVED}) && {U()}.child('mid').val() === $member",
       ".validate":"!newData.exists() || ($season.matches(/^20[0-9][0-9]$/) && newData.child('at').isNumber() && newData.child('by').isString()"
         " && (!newData.child('type').exists() || (newData.child('type').isString() && newData.child('type').val().length <= 24))"
         " && (!newData.child('due').exists() || (newData.child('due').isNumber() && newData.child('due').val() >= 0 && newData.child('due').val() <= 10000))"
         " && (!newData.child('paid').exists() || (newData.child('paid').isNumber() && newData.child('paid').val() >= 0 && newData.child('paid').val() <= 10000))"
         " && (!newData.child('ex').exists() || newData.child('ex').isBoolean())"
         " && (!newData.child('method').exists() || (newData.child('method').isString() && newData.child('method').val().matches(/^(bank|cash|card|other)$/)))"
         " && (!newData.child('date').exists() || (newData.child('date').isString() && newData.child('date').val().matches(/^20[0-9][0-9]-[01][0-9]-[0-3][0-9]$/)))"
         " && (!newData.child('note').exists() || (newData.child('note').isString() && newData.child('note').val().length <= 200)))"}}},
 "roles":{".read":APP,
   ".write":f"auth != null && {OWN} && !data.exists()",
   "$role":{".write":f"auth != null && {NOTSUSP} && (({OWN}) || (({has('users')}) && $role !== 'admin' && data.child('p').child('users').val() !== true && newData.child('p').child('users').val() !== true && {role_esc}))"}},
 "profiles":{".read":A('users'),
   "$uid":{".read":"auth != null && auth.uid === $uid",
     ".write":f"(auth != null && auth.uid === $uid && {NOTSUSP} && ({APPROVED})) || ({A('users')})",
     ".validate":PROF_V}},
 "juniors":{".read":A('users','juniors'),
   "$g":{".read":"auth != null && auth.uid === $g",
     "$jid":dict({".write":f"(auth != null && auth.uid === $g && {NOTSUSP} && ({APPROVED})) || ({A('users','juniors')})",".validate":JR_V},**JR_NODE)}},
 # consent flags + squad link only (no names): approved users read them for the scorer's warnings; the guardian can't change the squad link
 "jflags":{".read":APP,
   "$jid":{".write":f"(auth != null && {NOTSUSP} && ({APPROVED}) && ((!newData.exists() && data.child('g').val() === auth.uid) || (newData.child('g').val() === auth.uid && (!data.exists() || data.child('g').val() === auth.uid) && newData.child('mid').val() === data.child('mid').val() && {CL()}.child('juniors').child(auth.uid).child($jid).exists()))) || ({A('users','juniors')})",
     ".validate":JF_V}},
 "users":{".read":A('users'),
   "$uid":{".read":f"auth != null && auth.uid === $uid",
     ".write":"auth != null && ("
       f"(auth.uid === $uid && !data.exists() && {OWN} && !{CL()}.child('users').exists() && newData.child('r').val() === 'admin')"
       f" || (auth.uid === $uid && !data.exists() && newData.exists() && {VERIF} && {NOTBAN} && newData.child('email').val() === auth.token.email && {ACTIVE} && !newData.child('r').exists() && newData.child('ok').val() !== true && newData.child('pl').val() !== true && !newData.child('mid').exists())"
       # take back an unanswered request (1.32.1-ah28); sign-up codes are gone, so nobody can make themselves a player
       " || (auth.uid === $uid && data.exists() && !newData.exists() && !data.child('r').exists() && !data.child('ok').exists() && !data.child('pl').exists() && !data.child('owner').exists())"
       f" || (auth.uid === $uid && {NOTSUSP} && data.exists() && newData.child('r').val() === data.child('r').val() && newData.child('ok').val() === data.child('ok').val() && newData.child('pl').val() === data.child('pl').val() && newData.child('owner').val() === data.child('owner').val() && ({has('users')}))"
       f" || (auth.uid !== $uid && {NOTSUSP} && ({has('users')}) && data.child('email').val() !== '{MAIL}' && !data.child('owner').exists() && !newData.child('owner').exists() && (({OWN}) || ({NRD} && {NRN})))"
     ")"}}
}
rules={"rules":{
 ".read":f"auth != null && {E}",
 ".write":f"auth != null && {E}",
 "settings":{"master":{".read":f"auth != null && {E}"}},
 "clubIndex":{".read":True,
   "$club":{".write":"auth != null && ("
       f"(!data.exists() && {CLUBID} && {VERIF} && {NOTBAN} && newData.child('email').val() === auth.token.email && newData.child('by').val() === auth.uid && newData.child('status').val() === 'pending' && !root.child('members').child(auth.uid).exists())"
       f" || (data.exists() && newData.exists() && newData.child('status').val() === data.child('status').val() && newData.child('by').val() === data.child('by').val() && {NOTSUSP} && (({OWN}) || ({has('users')})))"
     ")",
     # club ID (1.32.1-ah10): must be reserved for this club in cids/ and never changes
     ".validate":"!newData.exists() || (newData.child('name').isString() && newData.child('name').val().length >= 3 && newData.child('name').val().length <= 60 && newData.child('status').val().matches(/^(pending|active|suspended)$/) && newData.child('by').isString()"
       " && (!newData.child('short').exists() || (newData.child('short').isString() && newData.child('short').val().length <= 8))"
       " && (!newData.child('cid').exists() || root.child('cids').child(newData.child('cid').val()).child('c').val() === $club)"
       " && (!data.child('cid').exists() || newData.child('cid').val() === data.child('cid').val()))"}},
 # club IDs cl-abc123 (1.32.1-ah10): unique across all clubs; the club owner or its user managers reserve one; never removed
 "cids":{"$cid":{".read":"auth != null",
   ".write":"auth != null && !data.exists() && newData.child('c').isString() && (root.child('clubIndex').child(newData.child('c').val()).child('by').val() === auth.uid || "+USERS_IN('newData')+")",
   ".validate":"$cid.matches(/^cl-[a-z]{3}[0-9]{3}$/) && newData.child('at').isNumber()"}},
 "codes":{"$code":{".read":True,
   ".write":f"auth != null && (!data.exists() || {USERS_IN('data')}) && (!newData.exists() || {USERS_IN('newData')})",
   ".validate":"!newData.exists() || (newData.child('c').isString() && $code.length >= 6 && $code.matches(/^[A-Z0-9]+$/))"}},
 "pids":{"$pid":{".read":"auth != null",
   # yourself, or (club user managers) a login that has a users record in your club
   ".write":"auth != null && ((!data.exists() && (newData.child('u').val() === auth.uid || ("+USERS_IN('newData')+" && newData.child('u').isString() && root.child('clubs').child(newData.child('c').val()).child('users').child(newData.child('u').val()).exists()))) || (data.child('u').val() === auth.uid && !newData.exists()))",
   ".validate":"!newData.exists() || ($pid.matches(/^pc-[a-z]{3}[0-9]{3}$/) && newData.child('at').isNumber() && newData.child('u').isString() && (!newData.child('c').exists() || newData.child('c').isString()))"}},
 "members":{"$uid":{".read":"auth != null && auth.uid === $uid",
   ".write":"auth != null && auth.uid === $uid && (!newData.exists() || (newData.child('c').isString() && root.child('clubs').child(newData.child('c').val()).child('users').child(auth.uid).exists()))"}},
 # the six checks before a club may load old statistics (1.32.1-ah34). ask = the club's five answers: its owner or user managers, club active,
 # not while the import is open. Every change carries a later time and the answers can't be deleted (then sent again with the old time), so ticks can't
 # pass to answers the Master hasn't seen. gone = ids of players whose names were taken out: only ever added to, so it outlives deleting hist. ok = the Master's ticks for exactly those answers and the sixth check, open: Master only (the rule at the
 # top), and never true unless all five are ticked. Everyone approved in the club can read ok/open, so the app knows what to show.
 "oldstats":{"$club":{
   "ask":{".read":CPRD,".write":f"({CPRW}) && {ACTIVE} && !({HOPEN}) && newData.exists() && (!data.exists() || newData.child('at').val() > data.child('at').val())",".validate":OSASK,**OSNODE(['country','src','at','by']+OSK)},
   "ok":{".read":CPRD,"open":{".read":APP,".validate":OSOPEN},".validate":OSOK,**{k:{".validate":True} for k in ['ask','who','note','at','by']+OSK},"$other":{".validate":False}},
   "gone":{".read":CPRD,"$pid":{".write":f"({CPRW}) && newData.val() === true",".validate":"newData.val() === true"}},
   "$other":{".validate":False}}},
 "reports":{"$box":{".read":f"auth != null && {RPA}","$id":{".write":RPT_W,".validate":RPT_V,**{k:{".validate":True} for k in ['k','t','n','c','why','note','at','st','act','doneAt','doneBy']},"$other":{".validate":False}}}},
 "reporters":{"$box":{"$id":{".write":f"auth != null && !data.exists() && newData.child('u').val() === auth.uid && {NOTBAN}",
   ".validate":f"!newData.exists() || (newData.child('u').isString() && newData.child('at').isNumber() && {STR('e',120)})","u":{".validate":True},"e":{".validate":True},"at":{".validate":True},"$other":{".validate":False}}}},
 # who I have blocked, and the version of the terms I accepted: only me
 "blocks":{"$uid":{".read":"auth != null && auth.uid === $uid",".write":"auth != null && auth.uid === $uid",
   "$who":{".validate":f"!newData.exists() || ({TXT('n',1,80)} && newData.child('at').isNumber())"}}},
 "terms":{"$uid":{".read":"auth != null && auth.uid === $uid",".write":"auth != null && auth.uid === $uid",".validate":"!newData.exists() || (newData.child('v').isNumber() && newData.child('at').isNumber())"}},
 # shut out of the app: Masters only (the rule at the top); the person may see that they are
 "banned":{"$uid":{".read":"auth != null && auth.uid === $uid"}},
 # each person's own choices (1.32.1-ah20, ah25, ah26)
 "prefs":{"$uid": {".read": "auth != null && auth.uid === $uid", ".write": "auth != null && auth.uid === $uid", ".validate": "!newData.exists() || (newData.hasChildren(['favs', 'tabs', 'at']) && newData.child('favs').isString() && newData.child('favs').val().length <= 4000 && newData.child('tabs').isString() && newData.child('tabs').val().length <= 200 && newData.child('at').isNumber() && (!newData.child('ptiles').exists() || (newData.child('ptiles').isString() && newData.child('ptiles').val().length <= 400)) && (!newData.child('htiles').exists() || (newData.child('htiles').isString() && newData.child('htiles').val().length <= 400)))", "favs": {}, "tabs": {}, "ptiles": {}, "htiles": {}, "at": {}, "$other": {".validate": False}}},
 "clubs":{"$club":club}
}}
with open(out,'w') as f:
  f.write(f'/* Pitch Comedians Pavilion · Firebase rules · Version {VER} */\n')
  json.dump(rules,f,indent=2)
print(len(open(out).read()),'bytes')

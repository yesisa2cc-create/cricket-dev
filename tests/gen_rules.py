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
# who did something is saved as their ID (1.32.1-ah52): no email may be put in a record the public can read. One already there may stay until a Master replaces it,
# so an old match can still be scored
NOAT="newData.val() === data.val() || (newData.isString() && !newData.val().contains('@'))"
OWN="root.child('clubIndex').child($club).child('by').val() === auth.uid"
def A(*xs): return "auth != null && (" + E + " || (" + NOTSUSP + " && (" + " || ".join([f"({has(x)})" for x in xs]) + ")))"
APP=f"auth != null && ({E} || ({NOTSUSP} && ({APPROVED})))"
PNK=['start','wkt','res','avail','sel']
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
  f" && (!newData.child('hid').exists() || newData.child('hid').isBoolean()) && {OPT('bowl','/^(none|raf|ram|laf|lam|rob|rlb|lao|law)$/')} && (!newData.child('photo').exists() || (newData.child('photo').isString() && newData.child('photo').val().beginsWith('data:image/'))) && {STR('photo',300000)} && {STR('bio',300)})")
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
  " && newData.child('c').isString() && (root.child('clubIndex').child(newData.child('c').val()).exists() || ($box === '_team' && newData.child('c').val() === '_' && newData.child('k').val() === 'player' && root.child('pids').child(newData.child('t').val()).exists())) && ($box === '_team' || (newData.child('c').val() === $box && newData.child('k').val() !== 'club'))"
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
SELF="auth != null && auth.uid === $uid"
SELFOK=f"{SELF} && (!newData.exists() || {NOTBAN})" # someone shut out may still delete their own (1.32.1-ah47)
PIDREC="root.child('pids').child($pid)"
PIDOWN="auth != null && root.child('pids').child($pid).child('u').val() === auth.uid"
# A public player page needs a saved date of birth of 18 or over (1.32.1-ah50): the one in the club that opens for them, else their profile without a club.
# Rules can't turn a date into a number, so this goes by the year: it opens on 1 January of the year they turn 18. The app checks the exact day.
import datetime
def ADULT(d):
    ys=" || ".join(f"({d}.val() < '{y+1}' && now >= {int(datetime.datetime(y+18,1,1,tzinfo=datetime.timezone.utc).timestamp()*1000)})" for y in range(2009,2041))
    return f"({d}.isString() && ({d}.val() < '2009' || {ys}))"
DOBC="root.child('clubs').child(root.child('members').child(auth.uid).child('c').val()).child('profiles').child(auth.uid).child('dob')"
DOBP="root.child('people').child(auth.uid).child('dob')"
INCLUB="root.child('members').child(auth.uid).child('c').isString()"
GROWN=f"({E} || ({INCLUB} && {DOBC}.exists() && {ADULT(DOBC)}) || ((!{INCLUB} || !{DOBC}.exists()) && {ADULT(DOBP)}))"
# Delete my account (1.32.1-ah41). The app first saves leaving/<uid>: the club, then one person at a time (the login's own squad name, or a junior
# they look after) as mid, with their place (i) and name (n) in the squad list. Its .validate checks that person really is theirs, so the rules
# below only ever let someone take out their own details. It works for removed people and in suspended clubs too: anyone may leave.
LV="root.child('leaving').child(auth.uid)"
GOING=f"auth != null && {LV}.exists()"
LVC=f"auth != null && {LV}.child('c').val() === $club"
def MINE(m): return f"{LVC} && {LV}.child('mid').isString() && {LV}.child('mid').val() === {m}"
GONE="!newData.exists()"
# the squad name an admin's removal took off this login (1.32.1-ah50): it can still be deleted, but gives no other access
def EXM(cl): return f"{cl}.child('exlinks').child($uid).child('m').val()"
# someone whose access was removed can't read the lists, only ask for the records that carry their own email or login
def ASK(k,v): return f"(auth != null && query.orderByChild === '{k}' && query.equalTo !== null && query.equalTo === {v})"
ASKBY=ASK('by','auth.token.email')
FORMER="newData.isString() && newData.val().matches(/^Former player( [0-9]+)?$/)"
MYMAIL=f"data.val() === auth.token.email"
UNSIGN=f"{GOING} && {MYMAIL} && newData.val() === ''"   # "added by" emails
MYCONTACT=f"{LVC} && {GONE} && data.child('e').val() === auth.token.email"
BY72="newData.isString() && newData.val().length <= 40 && !newData.val().contains('@')"
XI72={".validate":"!newData.exists() || (newData.child('at').isNumber() && newData.child('by').isString())",
  "p":{"$member":{".write":f"{GONE} && {MINE('$member')}",".validate":"!newData.exists() || newData.child('o').isNumber()","o":{".validate":True},"c":{".validate":"newData.val() === true"},"w":{".validate":"newData.val() === true"},"$other":{".validate":False}}},
  "at":{".validate":True},"by":{".validate":BY72},"$other":{".validate":False}}
LV_CLUB="root.child('clubs').child(newData.parent().child('c').val())"
LV_V={".read":"auth != null && auth.uid === $uid",".write":"auth != null && auth.uid === $uid",
  ".validate":"!newData.exists() || newData.child('at').isNumber()","at":{},
  "c":{".validate":"newData.isString() && newData.val().length > 0"},
  "j":{".validate":"newData.isString() && newData.val().length > 0"},
  # the login's own squad name (set by the club's admins), or the squad name linked to a junior this login looks after
  "mid":{".validate":"newData.isString() && newData.val().length > 0 && newData.parent().child('c').isString() && ("
    f"(!newData.parent().child('j').exists() && ({LV_CLUB}.child('users').child($uid).child('mid').val() === newData.val() || (!{LV_CLUB}.child('users').child($uid).child('mid').exists() && {EXM(LV_CLUB)} === newData.val())))"
    f" || (newData.parent().child('j').isString() && {LV_CLUB}.child('jflags').child(newData.parent().child('j').val()).child('g').val() === $uid && {LV_CLUB}.child('jflags').child(newData.parent().child('j').val()).child('mid').val() === newData.val()))"},
  "i":{".validate":"newData.isString() && newData.val().length > 0"},
  "n":{".validate":f"newData.isString() && newData.val().length > 0 && newData.parent().child('mid').isString() && newData.parent().child('i').isString() && {LV_CLUB}.child('club/main/members').child(newData.parent().child('i').val()).child('id').val() === newData.parent().child('mid').val() && {LV_CLUB}.child('club/main/members').child(newData.parent().child('i').val()).child('name').val() === newData.val()"},
  "$other":{".validate":False}}
# the owner hands the club to someone who manages users there, or to nobody (the Masters look after it until they pick someone)
NBY="newData.child('by').val()"
HANDOVER=(f"({LVC} && {OWN} && newData.exists() && newData.child('name').val() === data.child('name').val() && newData.child('status').val() === data.child('status').val()"
  f" && !newData.child('email').exists() && ({NBY} === '' || ({NBY} !== '' && {NBY} !== auth.uid && {CL()}.child('roles').child({CL()}.child('users').child({NBY}).child('r').val()).child('p').child('users').val() === true)))")
club={
 "profile":{"pub":{".read":True,".write":CPED,".validate":CPUB_V,"contacts":{"$i":{".write":MYCONTACT}},"email":{".write":f"{LVC} && {GONE} && {MYMAIL}"}},"priv":{".read":CPRD,".write":CPRW,"sec":{".write":MYCONTACT},"offs":{"$i":{".write":MYCONTACT}}}},
 "live":{".read":True,".write":A('score','stream')},
 "matches":{".read":True,".indexOn":["created","by"],".write":A('clear'),
   "$match":{".write":f"({A('score')}) && (!{CL()}.child('locks').child($match).exists() || {CL()}.child('locks').child($match).child('uid').val() === auth.uid || {CL()}.child('locks').child($match).child('at').val() < now - 2700000)",
   "by":{".write":UNSIGN,".validate":NOAT},
   # someone leaving: their own name only, and only to "Former player"
   "teams":{"$t":{"players":{"$p":{".write":f"{LVC} && {FORMER} && ((data.parent().parent().child('pids').child($p).isString() && data.parent().parent().child('pids').child($p).val() !== '' && {MINE("data.parent().parent().child('pids').child($p).val()")}) || ((!data.parent().parent().child('pids').child($p).exists() || data.parent().parent().child('pids').child($p).val() === '') && data.isString() && data.val() === {LV}.child('n').val()))"}}}},
   "rep":{"$f":{".write":f"{LVC} && {LV}.child('n').isString() && data.isString() && data.val().contains({LV}.child('n').val()) && newData.isString() && newData.val() === data.val().replace({LV}.child('n').val(), 'Former player')"}}}},
 # everyone who scored a match, by ID (inside the match until 1.32.1-ah58, where saving the match could take someone off). A login adds its own ID,
 # once; and nobody in the club changes or removes one: the list only goes when all matches are cleared. The Masters, who may write anywhere, fill in old matches
 "scorers":{".read":APP,".write":f"({A('clear')}) && {GONE}","$match":{"$pid":{
   ".write":f"!data.exists() && newData.exists() && root.child('pids').child($pid).child('j').val() !== true && ({A('score')}) && root.child('pids').child($pid).child('u').val() === auth.uid",
   ".validate":"newData.isNumber() && root.child('pids').child($pid).exists()"}}},
 "locks":{".read":f"({APP}) || {ASK('uid','auth.uid')}",".indexOn":["uid"],"$match":{".write":f"({A('score')}) || ({LVC} && {GONE} && data.child('uid').val() === auth.uid)",".validate":"!newData.exists() || (newData.child('uid').val() === auth.uid && newData.child('at').isNumber())"}},
 "nets":{".read":True,".write":A('score'),"$n":{"ev":{"$e":{"name":{".write":f"{LVC} && {FORMER} && data.isString() && data.val() === {LV}.child('n').val()"}}}}},
 "league":{".read":True,".write":APP},
 "cards":{".read":True,".write":A('squad'),"$member":{".write":f"{GONE} && {MINE('$member')}","m":{".write":A('score','stream','squad')},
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
     "admins":{".write":TOUR_HOST,"$a":{".write":f"{GOING} && {GONE} && $a === auth.uid","name":{".validate":NOAT}}},"by":{".write":f"({TOUR_HOST}) || ({UNSIGN})",".validate":NOAT},"uid":{".write":f"({TOUR_HOST}) || ({GOING} && data.val() === auth.uid && newData.val() === '')"},"adj":{".write":TOUR_CO,"$j":{"by":{".write":UNSIGN,".validate":NOAT}}},"host":{".write":TOUR_HOST},
     "$k":{".write":TOUR_CO,".validate":IMG_OK},
     "logo":{".write":TOUR_CO,".validate":TIMG},"banner":{".write":TOUR_CO,".validate":TIMG},
     "fx":{".write":TOUR_CO,"$fx":{"matchId":{".write":A('score'),".validate":"newData.isString() && newData.val().length <= 40"}}}}},
 # requests to enter a team (join link): the person sees and withdraws their own; tournament admins see and decide all of them
 "treq":{".read":TOUR_HOST,
   "$tour":{".read":TQ_CO,".write":TQ_CO,
     "$uid":{".read":"auth != null && auth.uid === $uid",".write":f"{GOING} && {GONE} && auth.uid === $uid",
       "$rid":{".write":f"auth != null && auth.uid === $uid && {NOTBAN} && ("
           f"(newData.child('status').val() === 'pending' && (!data.exists() || data.child('status').val() === 'withdrawn' || data.child('status').val() === 'declined') && newData.child('code').val() === {TROOT}.child('join').val() && {TROOT}.child('joinOff').val() !== true)"
           " || (data.child('status').val() === 'pending' && newData.child('status').val() === 'withdrawn' && newData.child('team').val() === data.child('team').val()))",
         ".validate":"!newData.exists() || (newData.child('team').isString() && newData.child('team').val().length >= 2 && newData.child('team').val().length <= 60 && newData.child('status').val().matches(/^(pending|approved|declined|withdrawn)$/))"}}}},
 "settings":{"join":{".read":A('users'),".write":A('users')},"memb":{".read":APP,".write":A('members','users')},"dls":{".read":True,".write":A('settings')},"pc":{".read":APP,".write":A('settings')},
   # standby stream privacy per channel (1.32.1-ai31): stream permission writes, approved users read
   "ytsb":{".read":APP,".write":A('stream'),"by":{".read":f"auth != null && {MYMAIL}",".write":UNSIGN},".validate":"newData.child('at').isNumber() && newData.child('by').isString() && newData.child('by').val().length <= 100 && (!newData.child('p1').exists() || newData.child('p1').val() === 'public' || newData.child('p1').val() === 'unlisted') && (!newData.child('p2').exists() || newData.child('p2').val() === 'public' || newData.child('p2').val() === 'unlisted')"}},
 "club":{".read":APP,".write":f"({A('squad')}) || (auth != null && {OWN} && !data.exists())",
   "main":{"members":{"$i":{".read":f"auth != null && data.child('id').isString() && (data.child('id').val() === {U()}.child('mid').val() || ({MINE("data.child('id').val()")}))",".write":f"{GONE} && {MINE("data.child('id').val()")}"}}}},
 "teams":{".read":APP,".write":A('score','squad')},
 # club events (1.32.1-ah72): nets, training, socials, meetings; an entry under a fixture's id (k match) adds a meet time, place and notes to it. Members only.
 # Someone deleting their account may read the list, to find their own answers.
 "events":{".read":f"({APP}) || ({LVC})",".write":A('fixtures'),
   "$id":{".validate":"!newData.exists() || ($id.length <= 60 && newData.child('at').isNumber() && newData.child('by').isString() && newData.child('k').isString() && (newData.child('k').val() === 'match' || (newData.child('title').isString() && newData.child('date').isString() && newData.child('who').isString())))",
     "k":{".validate":"newData.val().matches(/^(match|nets|training|social|meeting)$/)"},"title":{".validate":"newData.val().length > 0 && newData.val().length <= 60"},
     "date":{".validate":"newData.val().matches(/^20[0-9][0-9]-[01][0-9]-[0-3][0-9]$/)"},**{k:{".validate":"newData.isString() && newData.val().matches(/^[0-2][0-9]:[0-5][0-9]$/)"} for k in ('time','end','meet')},
     "place":{".validate":"newData.isString() && newData.val().length <= 120"},"notes":{".validate":"newData.isString() && newData.val().length <= 400"},"who":{".validate":"newData.val().matches(/^(all|jun|[0-9]{1,2})$/)"},
     "sid":{".validate":"newData.isString() && newData.val().length <= 40"},"rep":{".validate":"newData.val() === 7 || newData.val() === 14"},"off":{".validate":"newData.val() === true"},"mv":{".validate":"newData.isNumber()"},
     "at":{".validate":True},"by":{".validate":BY72},"$other":{".validate":False}}},
 # the captain's draft team (xid: captains and admins only) and the published one (xi)
 "xid":{".read":A('availAll','fixtures'),".write":A('availAll','fixtures'),"$fixture":XI72},
 "xi":{".read":APP,".write":A('availAll','fixtures'),"$fixture":XI72},
 # who came: y came, l late, n missed. Captains and admins only
 "attend":{".read":A('availAll','fixtures'),".write":A('availAll','fixtures'),
   "$id":{"$member":{".write":f"{GONE} && {MINE('$member')}",".validate":"!newData.exists() || (newData.child('v').isString() && newData.child('v').val().matches(/^[yln]$/) && newData.child('at').isNumber())",
     "v":{".validate":True},"at":{".validate":True},"by":{".validate":BY72},"$other":{".validate":False}}}},
 # "I'm away" dates: your own, or anyone's with availAll
 "away":{".read":APP,".write":A('availAll'),
   "$member":{".write":f"(auth != null && {NOTSUSP} && ({APPROVED}) && {U()}.child('mid').val() === $member) || ({GONE} && {MINE('$member')})",
     "$id":{".validate":"!newData.exists() || (newData.child('f').isString() && newData.child('f').val().matches(/^20[0-9][0-9]-[01][0-9]-[0-3][0-9]$/) && newData.child('t').isString() && newData.child('t').val().matches(/^20[0-9][0-9]-[01][0-9]-[0-3][0-9]$/) && newData.child('t').val() >= newData.child('f').val() && newData.child('at').isNumber())",
       "f":{".validate":True},"t":{".validate":True},"at":{".validate":True},"by":{".validate":BY72},"$other":{".validate":False}}}},
 # the secret in someone's own calendar address. Nobody else in the club can read it; the notification sender answers the address. m: a Master, who has no users/ record here
 "cals":{"$uid":{".read":"auth != null && auth.uid === $uid",".write":f"auth != null && auth.uid === $uid && (!newData.exists() || ({NOTSUSP} && ({APPROVED})) || {E})",
   ".validate":"!newData.exists() || (newData.child('k').isString() && newData.child('k').val().matches(/^[0-9a-f]{32}$/) && newData.child('at').isNumber())",
   "k":{".validate":True},"at":{".validate":True},"m":{".validate":f"newData.val() === true && {E}"},"$other":{".validate":False}}},
 "avail":{".read":APP,".write":A('availAll'),
   "$fixture":{".read":ASKBY,".indexOn":["by"],"$member":{".write":f"auth != null && {NOTSUSP} && ({APPROVED}) && {U()}.child('mid').val() === $member || ({GONE} && {MINE('$member')})","by":{".write":UNSIGN},"n":{".validate":"newData.isString() && newData.val().length <= 80"},
     ".validate":"!newData.exists() || newData.child('v').val().matches(/^(yes|no|yesh|backup)$/)"}}},
 # phone notifications (1.32.1-ah45): each person's own switches and phones. Only they (and the Master, by the rule at the top) read it; the sender uses a service account.
 # Anyone may delete their own, even after leaving the club. asked = when a fixture's players were last asked, written by the sender only.
 "push":{"$uid":{".read":"auth != null && auth.uid === $uid",
   ".write":f"auth != null && auth.uid === $uid && (!newData.exists() || ({NOTSUSP} && ({APPROVED})) || {E})",
   **{k:{".validate":"newData.isBoolean()"} for k in PNK},"m":{".validate":f"newData.val() === true && {E}"},
   "d":{"$dev":{".validate":"!newData.exists() || ($dev.length <= 40 && newData.hasChildren(['t','k','at']))",
     "t":{".validate":"newData.isString() && newData.val().length >= 20 && newData.val().length <= 500"},"k":{".validate":"newData.isString() && newData.val().matches(/^(web|ios|android)$/)"},
     "n":{".validate":"newData.isString() && newData.val().length <= 40"},"at":{".validate":"newData.isNumber()"},"$other":{".validate":False}}},
   "$other":{".validate":False}}},
 "asked":{".read":APP,".write":False},
 "fines":{".read":f"({A('finesSee','finesEdit')}) || (auth != null && query.orderByChild === 'mid' && query.equalTo !== null && (query.equalTo === {U()}.child('mid').val() || ({MINE("query.equalTo")}))) || {ASKBY}",".write":A('finesEdit'),".indexOn":["mid","by"],
   "$fine":{"name":{".write":f"newData.val() === 'Former member' && {MINE("data.parent().child('mid').val()")}"},"by":{".write":UNSIGN}}},
 # membership (1.32.1-ai9): Membership or Users permission (admins) sees and edits all; a player can read their own record only
 # YouTube streams made by the scheduler (1.32.1-ai17): only the scheduler (service account) writes; approved users read
 "ytsched":{".read":APP,".write":False},
 # nets streams planned in the app (1.32.1-ai36): stream permission writes, approved users read; the scheduler makes the YouTube stream
 "ytnets":{".read":f"({APP}) || {ASKBY}",".indexOn":["by"],".write":A('stream'),
   "$id":{".validate":"!newData.exists() || ($id.matches(/^[A-Za-z0-9_-]{1,30}$/) && newData.child('date').isString() && newData.child('date').val().matches(/^20[0-9][0-9]-[01][0-9]-[0-3][0-9]$/) && newData.child('time').isString() && newData.child('time').val().matches(/^[0-2][0-9]:[0-5][0-9]$/) && (newData.child('ch').val() === 1 || newData.child('ch').val() === 2) && (newData.child('priv').val() === 'public' || newData.child('priv').val() === 'unlisted') && newData.child('at').isNumber() && newData.child('by').isString() && newData.child('by').val().length <= 100 && (!newData.child('title').exists() || (newData.child('title').isString() && newData.child('title').val().length <= 60)))",
     "date":{},"time":{},"ch":{},"priv":{},"at":{},"by":{".write":UNSIGN},"title":{},"$other":{".validate":False}}},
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
     "$member":{".write":f"{GONE} && {MINE('$member')}",".read":f"auth != null && {NOTSUSP} && ({APPROVED}) && {U()}.child('mid').val() === $member",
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
     ".write":f"(auth != null && auth.uid === $uid && {NOTSUSP} && ({APPROVED})) || ({A('users')}) || ({LVC} && {GONE} && auth.uid === $uid)",
     ".validate":PROF_V}},
 "juniors":{".read":A('users','juniors'),
   "$g":{".read":"auth != null && auth.uid === $g",".write":f"{LVC} && {GONE} && auth.uid === $g",
     "$jid":dict({".write":f"(auth != null && auth.uid === $g && {NOTSUSP} && ({APPROVED})) || ({A('users','juniors')})",".validate":JR_V},**JR_NODE)}},
 # consent flags + squad link only (no names): approved users read them for the scorer's warnings; the guardian can't change the squad link
 "jflags":{".read":f"({APP}) || (auth != null && query.orderByChild === 'mid' && query.equalTo !== null && {MINE('query.equalTo')})",".indexOn":["mid"],
   "$jid":{".read":"auth != null && data.child('g').val() === auth.uid",".write":f"({LVC} && {GONE} && data.child('g').val() === auth.uid) || (auth != null && {NOTSUSP} && ({APPROVED}) && ((!newData.exists() && data.child('g').val() === auth.uid) || (newData.child('g').val() === auth.uid && (!data.exists() || data.child('g').val() === auth.uid) && newData.child('mid').val() === data.child('mid').val() && {CL()}.child('juniors').child(auth.uid).child($jid).exists()))) || ({A('users','juniors')})",
     ".validate":JF_V}},
 # the squad name of someone who lost access (1.32.1-ah50), so Delete my account can still take them out. They may read and delete their own
 "exlinks":{".read":A('users'),
   "$uid":{".read":"auth != null && auth.uid === $uid",".write":f"({A('users')}) || ({LVC} && {GONE} && auth.uid === $uid)",
     ".validate":f"!newData.exists() || ({TXT('m',1,60)} && newData.child('at').isNumber())","m":{".validate":True},"at":{".validate":True},"$other":{".validate":False}}},
 "users":{".read":A('users'),
   "$uid":{".read":f"auth != null && auth.uid === $uid",
     ".write":"auth != null && ("
       f"(auth.uid === $uid && !data.exists() && {OWN} && !{CL()}.child('users').exists() && newData.child('r').val() === 'admin' && newData.child('email').val() === auth.token.email)"
       f" || (auth.uid === $uid && !data.exists() && newData.exists() && {VERIF} && {NOTBAN} && newData.child('email').val() === auth.token.email && {ACTIVE} && !newData.child('r').exists() && newData.child('ok').val() !== true && newData.child('pl').val() !== true && !newData.child('mid').exists())"
       # take back an unanswered request (1.32.1-ah28); sign-up codes are gone, so nobody can make themselves a player
       " || (auth.uid === $uid && data.exists() && !newData.exists() && !data.child('r').exists() && !data.child('ok').exists() && !data.child('pl').exists() && !data.child('owner').exists())"
       f" || (auth.uid === $uid && {NOTSUSP} && data.exists() && newData.child('r').val() === data.child('r').val() && newData.child('ok').val() === data.child('ok').val() && newData.child('pl').val() === data.child('pl').val() && newData.child('owner').val() === data.child('owner').val() && ({has('users')}))"
       f" || (auth.uid !== $uid && {NOTSUSP} && ({has('users')}) && data.child('email').val() !== '{MAIL}' && !data.child('owner').exists() && !newData.child('owner').exists() && (({OWN}) || ({NRD} && {NRN})))"
       # deleting the whole account (1.32.1-ah41); the owner hands the club over first
       f" || (auth.uid === $uid && {GONE} && {LVC} && !({OWN}))"
     ")"}}
}
# notices waiting for the sender (1.32.1-ah45): match news needs the score permission in that club, asking about availability needs availAll or fixtures,
# a test goes only to the person who asked for it. Nobody can read the queue; whoever left a notice can take it back.
PNC="newData.child('c').val()"
PNQ_OK=(f"newData.child('c').isString() && root.child('clubIndex').child({PNC}).child('status').val() !== 'suspended' && {NOTBAN} && ("
  f"(newData.child('k').val().matches(/^(start|wkt|res)$/) && ({has('score',PNC)})) || (newData.child('k').val().matches(/^(avail|sel|ev)$/) && (({has('availAll',PNC)}) || ({has('fixtures',PNC)})))"
  f" || (newData.child('k').val() === 'test' && $id === 'test-' + auth.uid && root.child('clubs').child({PNC}).child('push').child(auth.uid).exists()))")
rules={"rules":{
 ".read":f"auth != null && {E}",
 ".write":f"auth != null && {E}",
 "settings":{"master":{".read":f"auth != null && {E}"}},
 "clubIndex":{".read":True,
   "$club":{".write":"auth != null && ("
       f"(!data.exists() && {CLUBID} && {VERIF} && {NOTBAN} && !newData.child('email').exists() && newData.child('by').val() === auth.uid && newData.child('status').val() === 'pending' && !root.child('members').child(auth.uid).exists())"
       f" || (data.exists() && newData.exists() && newData.child('status').val() === data.child('status').val() && newData.child('by').val() === data.child('by').val() && {NOTSUSP} && (({OWN}) || ({has('users')})))"
       f" || {HANDOVER}"
     ")",
     # club ID (1.32.1-ah10): must be reserved for this club in cids/ and never changes
     ".validate":"!newData.exists() || (newData.child('name').isString() && newData.child('name').val().length >= 3 && newData.child('name').val().length <= 60 && newData.child('status').val().matches(/^(pending|active|suspended)$/) && newData.child('by').isString()"
       " && (!newData.child('short').exists() || (newData.child('short').isString() && newData.child('short').val().length <= 8))"
       ""
       " && (!newData.child('fol').exists() || newData.child('fol').isBoolean())"
       " && (!newData.child('cid').exists() || root.child('cids').child(newData.child('cid').val()).child('c').val() === $club)"
       " && (!data.child('cid').exists() || newData.child('cid').val() === data.child('cid').val()))",
     # the owner's email is in the club's own user list, not here (1.32.1-ah52)
     "email":{".validate":"newData.val() === data.val() || newData.val() === ''"}}},
 # club IDs cl-abc123 (1.32.1-ah10): unique across all clubs; the club owner or its user managers reserve one; never removed
 "cids":{"$cid":{".read":"auth != null",
   ".write":"auth != null && !data.exists() && newData.child('c').isString() && (root.child('clubIndex').child(newData.child('c').val()).child('by').val() === auth.uid || "+USERS_IN('newData')+")",
   ".validate":"$cid.matches(/^cl-[a-z]{3}[0-9]{3}$/) && newData.child('at').isNumber()"}},
 "codes":{"$code":{".read":True,
   ".write":f"auth != null && (!data.exists() || {USERS_IN('data')}) && (!newData.exists() || {USERS_IN('newData')})",
   ".validate":"!newData.exists() || (newData.child('c').isString() && $code.length >= 6 && $code.matches(/^[A-Z0-9]+$/))"}},
 "pids":{"$pid":{".read":"auth != null",
   # gone (1.32.1-ah52): the account was deleted. The ID stays taken, so matches it scored never point at someone else
   # only a junior's (j, 1.32.1-ah58) can be deleted outright: juniors never score, so nothing points at it
   # yourself, or (club user managers) a login that has a users record in your club
   ".write":"auth != null && ((!data.exists() && (newData.child('u').val() === auth.uid || ("+USERS_IN('newData')+" && newData.child('u').isString() && root.child('clubs').child(newData.child('c').val()).child('users').child(newData.child('u').val()).exists()))) || (data.child('u').val() === auth.uid && ((!newData.exists() && data.child('j').val() === true) || (newData.child('gone').val() === true && !newData.child('u').exists() && !newData.child('c').exists()))))",
   ".validate":"!newData.exists() || ($pid.matches(/^pc-[a-z]{3}[0-9]{3}$/) && newData.child('at').isNumber() && (newData.child('u').isString() || newData.child('gone').val() === true) && (!newData.child('c').exists() || newData.child('c').isString()) && (!newData.child('j').exists() || newData.child('j').val() === true))"}},
 "members":{"$uid":{".read":"auth != null && auth.uid === $uid",
   ".write":"auth != null && auth.uid === $uid && (!newData.exists() || (newData.child('c').isString() && root.child('clubs').child(newData.child('c').val()).child('users').child(auth.uid).exists()))",
   # l (1.32.1-ah40): every club this login has joined or asked; a club can only be added while they have a users record there
   "l":{"$c":{".validate":"newData.isNumber() && (data.val() === newData.val() || root.child('clubs').child($c).child('users').child(auth.uid).exists())"}}}},
 # following (1.32.1-ah40). follows = who this person follows; people = the profile of someone not in a club yet: their own eyes only
 "follows":{"$uid":{".read":SELF,".write":SELFOK,
   "c":{"$c":{".validate":"$c.matches(/^[a-z0-9-]{3,20}$/) && newData.isNumber()"}},
   "p":{"$pid":{".validate":"$pid.matches(/^pc-[a-z]{3}[0-9]{3}$/) && newData.isNumber()"}},
   "$other":{".validate":False}}},
 "people":{"$uid":{".read":SELF,".write":SELFOK,".validate":PROF_V,
   **{k:{".validate":True} for k in ['first','last','dob','gender','post','prole','bat','bowl','bio','photo','pid','hid','at','by']},"$other":{".validate":False}}},
 # players who let people follow them: any login may read. Only the owner of the profile id writes it, with a confirmed email or a club.
 # clubs/<c> = their squad id there: it must be the one that club's admins linked; those admins can take it off again.
 "players":{".read":"auth != null",
   "$pid":{".write":f"{PIDOWN} && (!newData.exists() || {GROWN}) && (!newData.exists() || {NOTBAN}) && (!newData.exists() || {VERIF} || root.child('members').child(auth.uid).exists())",
     ".validate":f"!newData.exists() || ({TXT('n',1,80)} && newData.child('adult').val() === true && newData.child('at').isNumber() && {STR('bio',300)} && {OPT('prole','/^(bat|bowl|ar|wkbat)$/')} && {OPT('bat','/^(rhb|lhb)$/')} && {OPT('bowl','/^(none|raf|ram|laf|lam|rob|rlb|lao|law)$/')})",
     **{k:{".validate":True} for k in ['n','adult','at','bio','prole','bat','bowl']},
     "clubs":{"$c":{".write":f"auth != null && data.exists() && !newData.exists() && ({has('users','$c')})",
       ".validate":f"!newData.exists() || (newData.isString() && (newData.val() === data.val() || newData.val() === {U('$c')}.child('mid').val()))"}},
     "$other":{".validate":False}}},
 # the photo on that page: also taken down by the user managers of the club the profile id was made in (1.32.1-ah47)
 "playerpics":{"$pid":{".read":"auth != null",".write":f"({PIDOWN} && (!newData.exists() || ({NOTBAN} && root.child('players').child($pid).exists()))) || (auth != null && data.exists() && !newData.exists() && {USERS_IN(PIDREC)})",".validate":TIMG}},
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
 "pushinfo":{".read":"auth != null",".write":False},
 "pushq":{"$id":{".write":f"auth != null && (!data.exists() || data.child('by').val() === auth.uid) && (!newData.exists() || ({PNQ_OK}))",
   ".validate":"!newData.exists() || ($id.length <= 80 && newData.hasChildren(['c','k','t','b','by','at']) && newData.child('by').val() === auth.uid)",
   "c":{".validate":"newData.isString() && newData.val().length <= 20"},"k":{".validate":"newData.isString() && newData.val().matches(/^(start|wkt|res|avail|sel|ev|test)$/)"},"t":{".validate":"newData.isString() && newData.val().length <= 80"},"b":{".validate":"newData.isString() && newData.val().length <= 160"},
   "m":{".validate":"newData.isString() && newData.val().length <= 40"},"fx":{".validate":"newData.isString() && newData.val().length <= 60"},"by":{".validate":True},"at":{".validate":"newData.isNumber()"},"$other":{".validate":False}}},
 # each person's own choices (1.32.1-ah20, ah25, ah26)
 "prefs":{"$uid": {".read": "auth != null && auth.uid === $uid", ".write": "auth != null && auth.uid === $uid", ".validate": "!newData.exists() || (newData.hasChildren(['favs', 'tabs', 'at']) && newData.child('favs').isString() && newData.child('favs').val().length <= 4000 && newData.child('tabs').isString() && newData.child('tabs').val().length <= 200 && newData.child('at').isNumber() && (!newData.child('ptiles').exists() || (newData.child('ptiles').isString() && newData.child('ptiles').val().length <= 400)) && (!newData.child('htiles').exists() || (newData.child('htiles').isString() && newData.child('htiles').val().length <= 400)))", "favs": {}, "tabs": {}, "ptiles": {}, "htiles": {}, "at": {}, "$other": {".validate": False}}},
 "leaving":{"$uid":LV_V},
 "clubs":{"$club":club}
}}
with open(out,'w') as f:
  f.write(f'/* Pitch Comedians Pavilion · Firebase rules · Version {VER} */\n')
  json.dump(rules,f,indent=2)
print(len(open(out).read()),'bytes')

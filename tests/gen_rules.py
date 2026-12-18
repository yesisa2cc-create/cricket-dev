import json,sys
# Usage: python3 gen_rules.py <master email> <out file> <version, e.g. 1.32.1-ah1>
MAIL=sys.argv[1]; out=sys.argv[2]; VER=sys.argv[3] if len(sys.argv)>3 else 'UNSET'
E=f"auth.token.email == '{MAIL}'"
U="root.child('users').child(auth.uid)"
RV=f"{U}.child('r')"
LEG=f"(!{RV}.exists() && ({U}.child('ok').val() === true || {U}.child('pl').val() === true))"
def has(x): return f"({RV}.exists() && root.child('roles').child({RV}.val()).child('p').child('{x}').val() === true) || ({LEG} && root.child('roles').child('player').child('p').child('{x}').val() === true)"
APPROVED=f"({RV}.exists() && root.child('roles').child({RV}.val()).exists()) || {LEG}"
def A(*xs): return "auth != null && (" + " || ".join([E]+[f"({has(x)})" for x in xs]) + ")"
APP=f"auth != null && ({E} || {APPROVED})"
PK=['score','stream','squad','fixtures','media','settings','finesSee','finesEdit','availAll','users','clear']
def NR(child): # role referenced by a data snapshot child has no 'users' perm
    return f"(!{child}.exists() || root.child('roles').child({child}.val()).child('p').child('users').val() !== true)"
NRD=NR("data.child('r')");NRN=NR("newData.child('r')")
role_esc=" && ".join([f"(newData.child('p').child('{x}').val() !== true || ({has(x)}))" for x in PK])
rules={"rules":{
 ".read":False,
 ".write":f"auth != null && {E}",
 "live":{".read":True,".write":A('score','stream')},
 "matches":{".read":True,".indexOn":["created"],".write":A('clear'),
   "$match":{".write":f"({A('score')}) && (!root.child('locks').child($match).exists() || root.child('locks').child($match).child('uid').val() === auth.uid || root.child('locks').child($match).child('at').val() < now - 2700000)"}},
 "locks":{".read":APP,"$match":{".write":A('score'),".validate":"!newData.exists() || (newData.child('uid').val() === auth.uid && newData.child('at').isNumber())"}},
 "nets":{".read":True,".write":A('score')},
 "league":{".read":True,".write":APP},
 "cards":{".read":True,".write":A('squad'),"$member":{"m":{".write":A('score','stream','squad')}}},
 "sounds":{".read":True,".write":A('media')},
 "sponsors":{".read":True,".write":A('media')},
 "logos":{".read":True,".write":A('media')},
 "fixtures":{".read":True,".write":A('fixtures'),"$fixture":{"matchId":{".write":A('score')}}},
 "settings":{"join":{".read":A('users'),".write":A('users')},"master":{".read":f"auth != null && {E}"},"dls":{".read":True,".write":A('settings')},"pc":{".read":APP,".write":A('settings')}},
 "club":{".read":APP,".write":A('squad')},
 "teams":{".read":APP,".write":A('score','squad')},
 "avail":{".read":APP,".write":A('availAll'),
   "$fixture":{"$member":{".write":f"auth != null && ({APPROVED}) && {U}.child('mid').val() === $member",
     ".validate":"!newData.exists() || newData.child('v').val().matches(/^(yes|no|yesh|backup)$/)"}}},
 "fines":{".read":A('finesSee','finesEdit'),".write":A('finesEdit')},
 "roles":{".read":APP,
   "$role":{".write":f"auth != null && ({has('users')}) && $role !== 'admin' && data.child('p').child('users').val() !== true && newData.child('p').child('users').val() !== true && {role_esc}"}},
 "users":{".read":A('users'),
   "$uid":{".read":f"auth != null && auth.uid === $uid",
     ".write":"auth != null && ("
       f"(auth.uid === $uid && !data.exists() && !newData.child('r').exists() && newData.child('ok').val() !== true && newData.child('pl').val() !== true && !newData.child('mid').exists())"
       f" || (auth.uid === $uid && (!data.exists() || (!data.child('r').exists() && data.child('ok').val() !== false)) && newData.child('r').val() === 'player' && newData.child('code').isString() && newData.child('code').val().length >= 6 && newData.child('code').val() === root.child('settings').child('join').child('code').val() && newData.child('ok').val() !== true && newData.child('pl').val() !== true && !newData.child('mid').exists())"
       f" || (auth.uid === $uid && data.exists() && newData.child('r').val() === data.child('r').val() && newData.child('ok').val() === data.child('ok').val() && newData.child('pl').val() === data.child('pl').val() && ({has('users')}))"
       f" || (auth.uid !== $uid && ({has('users')}) && data.child('email').val() !== '{MAIL}' && {NRD} && {NRN})"
     ")"}}
}}
with open(out,'w') as f:
  f.write(f'/* Pitch Comedians Pavilion · Firebase rules · Version {VER} */\n')
  json.dump(rules,f,indent=2)
print(len(open(out).read()),'bytes')

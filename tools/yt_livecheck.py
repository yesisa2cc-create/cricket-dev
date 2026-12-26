"""Real check of 1.32.1-ai36 nets scheduling: what is on YouTube and in ytsched now."""
import os, re, sys, json
sys.path.insert(0, os.path.dirname(__file__))
import yt_schedule as Y
yt = Y.YouTube()
cfg = open(os.path.join(os.path.dirname(__file__), '..', 'config.js')).read()
fb = Y.Firebase(re.search(r'databaseURL\s*:\s*["\']([^"\']+)', cfg).group(1), os.environ['FIREBASE_SERVICE_ACCOUNT'])
B = 'clubs/mkcc/'
print('NETS', json.dumps(fb.get(B + 'ytnets')))
rs = fb.get(B + 'ytsched') or {}
for k in sorted(rs):
    if k.startswith('nt-') or k in ('_ready', '_standby', '_ready1', '_standby1', '_idle', '_run'):
        print('REC', k, json.dumps(rs[k])[:300])
ks = yt.keys(); print('KEYS', ks)
for name, sid in ks.items():
    print('ONKEY', name, [(b['vid'], b['lc'], b['title'], 'auto' if b['auto'] else 'NOAUTO', 'STOP' if b['stop'] else 'nostop') for b in yt.on_key(sid)])
vids = [v for v in sys.argv[1:]]
r = yt.call('GET', 'liveBroadcasts', {'part': 'snippet,status,contentDetails', 'id': ','.join(vids)})
for b in r.get('items', []):
    cd = b['contentDetails']
    print('VID', b['id'], '|', b['snippet']['title'], '|', b['snippet'].get('scheduledStartTime'), '|', b['status']['privacyStatus'], '|', b['status']['lifeCycleStatus'],
          '| bound', cd.get('boundStreamId'), '| autostart', cd.get('enableAutoStart'), 'autostop', cd.get('enableAutoStop'))

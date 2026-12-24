"""Tonight's nets (24 Dec): the Channel 2 standby on MKCC 2s becomes a public stream for 9pm.
Sets settings/ytsb p2 = public so the scheduler keeps it public (it would otherwise put it back to unlisted)."""
import os, re, sys, time
sys.path.insert(0, os.path.dirname(__file__))
import yt_schedule as Y
yt = Y.YouTube()
cfg = open(os.path.join(os.path.dirname(__file__), '..', 'config.js')).read()
fb = Y.Firebase(re.search(r'databaseURL\s*:\s*["\']([^"\']+)', cfg).group(1), os.environ['FIREBASE_SERVICE_ACCOUNT'])
B = 'clubs/mkcc/'; SITE = 'https://yesisa2cc-create.github.io/cricket-dev'
sid = yt.keys()['MKCC 2s']
on = yt.on_key(sid); print('ON MKCC 2s:', [(b['vid'], b['lc'], b['title'], b['auto'], b['stop']) for b in on])
if any(b['lc'] in Y.LIVEISH for b in on): print('STOP: something is live on MKCC 2s'); sys.exit(1)
ys = fb.get(B + 'settings/ytsb') or {}
new = {k: ys[k] for k in ('p1', 'p2') if ys.get(k) in ('public', 'unlisted')}; new.update({'p2': 'public', 'at': int(time.time() * 1000), 'by': 'Claude for Aamir (nets 24 Dec)'})
fb.put(B + 'settings/ytsb', new); print('SETTING ytsb', new)
sb = fb.get(B + 'ytsched/_standby') or {}
w = [b for b in on if b['lc'] in ('created', 'ready')]
vid = sb.get('vid') if any(b['vid'] == sb.get('vid') for b in w) else (w[0]['vid'] if w else None)
start = Y.london_ms('2026-12-24', '21:00')
it = Y.standby_item(SITE, start - 5 * 60000, 2, 'public')
it.update({'title': '🏏 MKCC Indoor Nets · Thu 24 Dec 2026', 'start': start,
           'desc': 'Indoor nets with Milton Keynes CC, streamed with Pitch Comedians Pavilion.\n\nLive scores: ' + SITE + '/live'})
if vid:
    yt.update(vid, it); print('UPDATED standby', vid)
else:
    vid = yt.create(it); yt.bind(vid, sid); print('CREATED', vid)
    jpg = Y.thumbnail(it)
    if jpg:
        try: yt.thumb(vid, jpg)
        except Exception as e: print('thumb', e)
yt.fix_start(vid)
fb.put(B + 'ytsched/_standby', {'vid': vid, 'title': it['title'], 'day': Y.nice_date(int(time.time() * 1000)), 'priv': 'public', 'at': int(time.time() * 1000)})
b = yt.call('GET', 'liveBroadcasts', {'part': 'snippet,status,contentDetails', 'id': vid})['items'][0]
print('CHECK', vid, '|', b['snippet']['title'], '|', b['snippet']['scheduledStartTime'], '|', b['status']['privacyStatus'], '|', b['status']['lifeCycleStatus'],
      '| bound MKCC 2s:', b['contentDetails'].get('boundStreamId') == sid, '| autostart', b['contentDetails'].get('enableAutoStart'), 'autostop', b['contentDetails'].get('enableAutoStop'))
print('URL https://youtube.com/live/' + vid)

"""Channel 2 standby -> unlisted now (YouTube + settings/ytsb p2 + _standby/_ready records)."""
import os, re, sys, time
sys.path.insert(0, os.path.dirname(__file__))
import yt_schedule as Y
yt = Y.YouTube()
cfg = open(os.path.join(os.path.dirname(__file__), '..', 'config.js')).read()
fb = Y.Firebase(re.search(r'databaseURL\s*:\s*["\']([^"\']+)', cfg).group(1), os.environ['FIREBASE_SERVICE_ACCOUNT'])
B = 'clubs/mkcc/'; now = int(time.time() * 1000)
ys = fb.get(B + 'settings/ytsb') or {}
new = {k: ys[k] for k in ('p1', 'p2') if ys.get(k) in ('public', 'unlisted')}
new.update({'p2': 'unlisted', 'at': now, 'by': 'Claude for Aamir'}); fb.put(B + 'settings/ytsb', new); print('YTSB', new)
sb = fb.get(B + 'ytsched/_standby') or {}
v = sb.get('vid'); print('STANDBY', v, yt.status([v]).get(v) if v else None)
if v and yt.status([v]).get(v) in ('created', 'ready', 'live', 'testing'):
    yt.set_privacy(v, 'unlisted'); fb.put(B + 'ytsched/_standby', dict(sb, priv='unlisted'))
    rd = fb.get(B + 'ytsched/_ready') or {}
    if rd.get('vid') == v: fb.put(B + 'ytsched/_ready', dict(rd, priv='unlisted'))
r = yt.call('GET', 'liveBroadcasts', {'part': 'snippet,status', 'broadcastStatus': 'upcoming', 'broadcastType': 'all', 'maxResults': 50})
for b in r.get('items', []): print('BC', b['id'], '|', b['snippet']['title'], '|', b['status']['privacyStatus'])

"""Delete the hand-made upcoming 'Pitch Comedians Indoor Nets' (_vBaxMvk6K4), only if it never went live; then list upcoming."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
import yt_schedule as Y
yt = Y.YouTube()
V = '_vBaxMvk6K4'
lc = yt.status([V]).get(V)
print('BEFORE', V, lc)
if lc in ('created', 'ready'):
    yt.delete(V); print('DELETED', V)
else:
    print('NOT DELETED (not upcoming)')
ks = {v: k for k, v in yt.keys().items()}
r = yt.call('GET', 'liveBroadcasts', {'part': 'snippet,status,contentDetails', 'broadcastStatus': 'upcoming', 'broadcastType': 'all', 'maxResults': 50})
for b in r.get('items', []):
    print('BC', b['id'], '|', b['snippet']['title'], '|', b['status']['privacyStatus'], '|', b['status']['lifeCycleStatus'], '| key', ks.get(b['contentDetails'].get('boundStreamId'), '-'))

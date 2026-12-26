"""List every upcoming / live broadcast on the channel (read only)."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
import yt_schedule as Y
yt = Y.YouTube()
ks = {v: k for k, v in yt.keys().items()}
for st in ('upcoming', 'active'):
    tok = None
    while True:
        p = {'part': 'snippet,status,contentDetails', 'broadcastStatus': st, 'broadcastType': 'all', 'maxResults': 50}
        if tok: p['pageToken'] = tok
        r = yt.call('GET', 'liveBroadcasts', p)
        for b in r.get('items', []):
            print('BC', st, b['id'], '|', b['snippet']['title'], '|', b['snippet'].get('scheduledStartTime'), '|', b['status']['privacyStatus'], '|', b['status']['lifeCycleStatus'], '| key', ks.get(b['contentDetails'].get('boundStreamId'), '-'))
        tok = r.get('nextPageToken')
        if not tok: break

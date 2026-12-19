import os, sys, time
sys.path.insert(0, os.path.dirname(__file__))
from yt_schedule import YouTube
yt = YouTube()
B = '1rSaE6dUBHE'
# which key is PRISM sending on now?
act = None
for i in range(8):
    r = yt.call('GET', 'liveStreams', {'part': 'snippet,status', 'mine': 'true', 'maxResults': 10})
    for s in r.get('items', []):
        print('key', s['snippet']['title'], s['status']['streamStatus'], (s['status'].get('healthStatus') or {}).get('status'))
        if s['status']['streamStatus'] == 'active':
            act = s['id']
    if act:
        break
    time.sleep(5)
r = yt.call('GET', 'liveBroadcasts', {'part': 'snippet,status,contentDetails', 'broadcastStatus': 'active', 'broadcastType': 'all'})
for b in r.get('items', []):
    print('ALREADY LIVE', b['id'], b['snippet']['title'], b['status']['lifeCycleStatus'])
if not act:
    print('PRISM is not sending on any key'); sys.exit(0)
cur = yt.call('GET', 'liveBroadcasts', {'part': 'contentDetails,status', 'id': B})['items'][0]
if cur['contentDetails'].get('boundStreamId') != act:
    yt.call('POST', 'liveBroadcasts/bind', {'id': B, 'part': 'id', 'streamId': act}); print('re-bound to the active key')
try:
    print('transition', yt.call('POST', 'liveBroadcasts/transition', {'broadcastStatus': 'live', 'id': B, 'part': 'status'})['status']['lifeCycleStatus'])
except Exception as e:
    print('transition error', e)
for i in range(10):
    time.sleep(5)
    s = yt.call('GET', 'liveBroadcasts', {'part': 'status', 'id': B})['items'][0]['status']['lifeCycleStatus']
    print('life', s)
    if s == 'live':
        break

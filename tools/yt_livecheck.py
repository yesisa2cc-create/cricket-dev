import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from yt_schedule import YouTube
yt = YouTube()
for st in ('active', 'upcoming'):
    r = yt.call('GET', 'liveBroadcasts', {'part': 'snippet,status,contentDetails', 'broadcastStatus': st, 'broadcastType': 'all', 'maxResults': 10})
    for b in r.get('items', []):
        print(st.upper(), b['id'], '|', b['snippet']['title'], '| life', b['status']['lifeCycleStatus'], '| bound', b['contentDetails'].get('boundStreamId'))
r = yt.call('GET', 'liveStreams', {'part': 'snippet,status', 'mine': 'true', 'maxResults': 10})
for s in r.get('items', []):
    print('STREAM', s['id'][-6:], '|', s['snippet']['title'], '| status', s['status']['streamStatus'], '| health', (s['status'].get('healthStatus') or {}).get('status'))
r = yt.call('GET', 'liveBroadcasts', {'part': 'snippet,status', 'broadcastStatus': 'completed', 'broadcastType': 'all', 'maxResults': 3})
for b in r.get('items', []):
    print('DONE', b['id'], '|', b['snippet']['title'], '|', b['snippet'].get('actualStartTime'), '->', b['snippet'].get('actualEndTime'))

import os, sys, json
sys.path.insert(0, os.path.dirname(__file__))
from yt_schedule import YouTube
yt = YouTube()
print('channel', yt.channel())
for st in ('active', 'upcoming'):
    r = yt.call('GET', 'liveBroadcasts', {'part': 'snippet,status,contentDetails', 'broadcastStatus': st, 'broadcastType': 'all', 'maxResults': 10})
    for b in r.get('items', []):
        print(st.upper(), b['id'], '|', b['snippet']['title'], '| life', b['status']['lifeCycleStatus'], '| privacy', b['status']['privacyStatus'],
              '| bound stream', b['contentDetails'].get('boundStreamId'), '| start', b['snippet'].get('actualStartTime'))
r = yt.call('GET', 'liveStreams', {'part': 'snippet,status', 'mine': 'true', 'maxResults': 10})
for s in r.get('items', []):
    print('STREAM', s['id'], '|', s['snippet']['title'], '| status', s['status']['streamStatus'], '| health', (s['status'].get('healthStatus') or {}).get('status'))

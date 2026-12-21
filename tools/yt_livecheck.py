"""Read-only: the channel's stream keys (names and state only, never the key)."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from yt_schedule import YouTube
yt = YouTube()
r = yt.call('GET', 'liveStreams', {'part': 'id,snippet,status,contentDetails', 'mine': 'true', 'maxResults': 50})
for s in r.get('items', []):
    print('KEY', s['id'], '|', s['snippet'].get('title'), '|', s['status'].get('streamStatus'), '| reusable', s.get('contentDetails', {}).get('isReusable'))

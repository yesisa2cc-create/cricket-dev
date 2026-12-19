import os, sys, time, datetime as dt
sys.path.insert(0, os.path.dirname(__file__))
from yt_schedule import YouTube, thumbnail
yt = YouTube()
ST = 'OITzwpTbpsGaZKXMBbJZgg1783878403826193'
s = yt.call('GET', 'liveStreams', {'part': 'status', 'id': ST})['items'][0]['status']
print('PRISM key', s['streamStatus'], (s.get('healthStatus') or {}).get('status'))
now = dt.datetime.now(dt.timezone.utc) + dt.timedelta(seconds=30)
it = {'kind': 'fifa', 'title': '🎮 FIFA Night · Sat 19 Dec 2026 (part 2)', 'desc': 'FIFA 2v2 game night, part 2.\nTeam A in blue v Team B in red.\n\nPitch Comedians',
      'start': int(now.timestamp() * 1000), 'priv': 'public', 'lines': ['FIFA NIGHT'], 'sub': 'Part 2 · Sat 19 Dec 2026'}
vid = yt.create(it)
print('created', vid)
try:
    yt.add_to_playlist('FIFA Nights', vid)
except Exception as e:
    print('playlist', e)
try:
    j = thumbnail(it)
    if j:
        yt.thumb(vid, j)
except Exception as e:
    print('thumb', e)
r = yt.call('POST', 'liveBroadcasts/bind', {'id': vid, 'part': 'id,status,contentDetails', 'streamId': ST})
print('bound', r.get('status', {}).get('lifeCycleStatus'))
for i in range(10):
    s = yt.call('GET', 'liveBroadcasts', {'part': 'status', 'id': vid})['items'][0]['status']['lifeCycleStatus']
    if s in ('ready', 'testing'):
        break
    time.sleep(4)
try:
    print('transition', yt.call('POST', 'liveBroadcasts/transition', {'broadcastStatus': 'live', 'id': vid, 'part': 'status'})['status']['lifeCycleStatus'])
except Exception as e:
    print('transition error', e)
for i in range(10):
    time.sleep(5)
    s = yt.call('GET', 'liveBroadcasts', {'part': 'status', 'id': vid})['items'][0]['status']['lifeCycleStatus']
    print('life', s)
    if s == 'live':
        break
print('URL https://youtube.com/live/' + vid)

import os, sys, time
sys.path.insert(0, os.path.dirname(__file__))
from yt_schedule import YouTube
yt = YouTube()
B, ST = 'cXDdK1o6HjY', 'OITzwpTbpsGaZKXMBbJZgg1783878403826193'
r = yt.call('POST', 'liveBroadcasts/bind', {'id': B, 'part': 'id,status,contentDetails', 'streamId': ST})
print('bound:', r.get('contentDetails', {}).get('boundStreamId'), '| life', r.get('status', {}).get('lifeCycleStatus'))
for i in range(12):
    s = yt.call('GET', 'liveBroadcasts', {'part': 'status', 'id': B})['items'][0]['status']['lifeCycleStatus']
    print('life now', s)
    if s in ('ready', 'testing'):
        break
    time.sleep(5)
try:
    r = yt.call('POST', 'liveBroadcasts/transition', {'broadcastStatus': 'live', 'id': B, 'part': 'status'})
    print('transition ->', r.get('status', {}).get('lifeCycleStatus'))
except Exception as e:
    print('transition error:', e)
for i in range(8):
    time.sleep(5)
    s = yt.call('GET', 'liveBroadcasts', {'part': 'status', 'id': B})['items'][0]['status']['lifeCycleStatus']
    print('life now', s)
    if s == 'live':
        break

import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from yt_schedule import YouTube, london_ms, iso
yt = YouTube()
ST = 'OITzwpTbpsGaZKXMBbJZgg1783878403826193'  # the "MKCC 2s" key PRISM sends on
start = london_ms('2026-12-20', '20:00')
body = {'snippet': {'title': '🏏 MKCC Nets · Sun 20 Dec 2026',
                    'description': 'MKCC indoor nets, live with the Pitch Comedians Pavilion overlay.\n\nPitch Comedians',
                    'scheduledStartTime': iso(start)},
        'status': {'privacyStatus': 'unlisted', 'selfDeclaredMadeForKids': False},
        'contentDetails': {'enableAutoStart': True, 'enableAutoStop': True, 'enableDvr': True, 'recordFromStart': True,
                           'monitorStream': {'enableMonitorStream': False}}}
r = yt.call('POST', 'liveBroadcasts', {'part': 'snippet,status,contentDetails'}, body)
vid = r['id']
print('created', vid, '| autostart', r['contentDetails'].get('enableAutoStart'))
b = yt.call('POST', 'liveBroadcasts/bind', {'id': vid, 'part': 'id,status,contentDetails', 'streamId': ST})
print('bound to MKCC 2s:', b.get('contentDetails', {}).get('boundStreamId') == ST, '| status', b.get('status', {}).get('lifeCycleStatus'))
try:
    yt.add_to_playlist('MKCC Cricket', vid)
    print('playlist ok')
except Exception as e:
    print('playlist', e)
print('URL https://youtube.com/live/' + vid)

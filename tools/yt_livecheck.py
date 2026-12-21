"""Read-only: is each key receiving video, and what is on it."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
import yt_schedule as Y
yt = Y.YouTube(); ids = yt.keys()
for name in ('MKCC 2s', 'MKCC 1s'):
    sid = ids[name]
    s = yt.call('GET', 'liveStreams', {'part': 'status,cdn', 'id': sid})['items'][0]
    st = s['status']; c = s['cdn']
    print('KEY %s | receiving=%s | health=%s | %s %s' % (name, st.get('streamStatus'), (st.get('healthStatus') or {}).get('status'), c.get('resolution'), c.get('frameRate')))
    for b in yt.on_key(sid):
        print('   on key: %s | %s | %s | autostart=%s autostop=%s' % (b['vid'], b['title'], b['lc'], b['auto'], b['stop']))

import os, sys, json
sys.path.insert(0, os.path.dirname(__file__))
from yt_schedule import YouTube
yt = YouTube()
print('channel', yt.channel())
# all streams (keys) on the channel - names and state only, never the key itself
r = yt.call('GET', 'liveStreams', {'part': 'id,snippet,status,cdn', 'mine': 'true', 'maxResults': 50})
for s in r.get('items', []):
    st = s.get('status', {}); c = s.get('cdn', {})
    print('STREAM', s['id'], '|', s['snippet'].get('title'), '| status', st.get('streamStatus'), '| health', (st.get('healthStatus') or {}).get('status'),
          '| reusable', s.get('contentDetails', {}).get('isReusable'), '| res', c.get('resolution'), c.get('frameRate'), c.get('ingestionType'))
for bs in ('all',):
    tok = None; n = 0
    while n < 3:
        q = {'part': 'id,snippet,status,contentDetails', 'mine': 'true', 'maxResults': 50, 'broadcastType': 'all'}
        if tok: q['pageToken'] = tok
        r = yt.call('GET', 'liveBroadcasts', q)
        for b in r.get('items', []):
            sn, st, cd = b['snippet'], b['status'], b['contentDetails']
            print('BC', b['id'], '|', sn.get('title')[:45], '| sched', sn.get('scheduledStartTime'), '| start', sn.get('actualStartTime'), '| end', sn.get('actualEndTime'),
                  '|', st.get('lifeCycleStatus'), st.get('privacyStatus'), '| bound', cd.get('boundStreamId'), '| auto', cd.get('enableAutoStart'), cd.get('enableAutoStop'))
        tok = r.get('nextPageToken'); n += 1
        if not tok: break

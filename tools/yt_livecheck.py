"""End-to-end test on the real channel: unlisted TEST stream on the MKCC 2s key,
auto start ON, auto stop OFF; send a test signal, drop it for 150 s, send again.
The stream key is read from the API, masked, and never printed."""
import os, sys, time, subprocess
sys.path.insert(0, os.path.dirname(__file__))
from yt_schedule import YouTube, iso
yt = YouTube()
KEYID = 'OITzwpTbpsGaZKXMBbJZgg1783878403826193'
s = yt.call('GET', 'liveStreams', {'part': 'id,cdn,status', 'id': KEYID})['items'][0]
ing = s['cdn']['ingestionInfo']; key = ing['streamName']
print('::add-mask::' + key)
url = ing['ingestionAddress'].rstrip('/') + '/' + key
def bstat(vid):
    b = yt.call('GET', 'liveBroadcasts', {'part': 'status,snippet', 'id': vid})['items']
    return b[0]['status']['lifeCycleStatus'] if b else 'gone'
def sstat():
    x = yt.call('GET', 'liveStreams', {'part': 'status', 'id': KEYID})['items'][0]['status']
    return x.get('streamStatus') + '/' + (x.get('healthStatus') or {}).get('status', '?')
# nothing else may be live or waiting on this key
r = yt.call('GET', 'liveBroadcasts', {'part': 'id,status,contentDetails', 'mine': 'true', 'maxResults': 50, 'broadcastType': 'all'})
busy = [b['id'] for b in r['items'] if b['contentDetails'].get('boundStreamId') == KEYID and b['status']['lifeCycleStatus'] not in ('complete', 'revoked')]
print('other streams waiting/live on MKCC 2s:', busy)
if any(bstat(v) in ('live', 'testing', 'liveStarting') for v in busy):
    print('something is live - stopping'); sys.exit(1)
body = {'snippet': {'title': 'TEST - please ignore (Pavilion check)', 'scheduledStartTime': iso(int(time.time() * 1000) + 60000)},
        'status': {'privacyStatus': 'unlisted', 'selfDeclaredMadeForKids': False},
        'contentDetails': {'enableAutoStart': True, 'enableAutoStop': False, 'enableDvr': True, 'recordFromStart': True,
                           'monitorStream': {'enableMonitorStream': False}}}
vid = yt.call('POST', 'liveBroadcasts', {'part': 'snippet,status,contentDetails'}, body)['id']
yt.call('POST', 'liveBroadcasts/bind', {'id': vid, 'part': 'id', 'streamId': KEYID})
print('test stream', vid, bstat(vid))
def send(secs):
    p = subprocess.Popen(['ffmpeg', '-loglevel', 'error', '-re', '-f', 'lavfi', '-i', 'testsrc2=size=1280x720:rate=30',
                          '-f', 'lavfi', '-i', 'sine=frequency=440', '-t', str(secs), '-c:v', 'libx264', '-preset', 'veryfast',
                          '-b:v', '2500k', '-maxrate', '2500k', '-bufsize', '5000k', '-g', '60', '-pix_fmt', 'yuv420p',
                          '-c:a', 'aac', '-b:a', '128k', '-f', 'flv', url], stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    return p
def watch(label, secs, p=None):
    t0 = time.time()
    while time.time() - t0 < secs:
        time.sleep(15)
        print('  %-10s t+%3ds  stream=%s  broadcast=%s' % (label, time.time() - t0, sstat(), bstat(vid)))
    if p:
        p.wait()
        err = (p.stderr.read() or b'').decode(errors='replace').replace(key, '***')
        if err.strip(): print('  ffmpeg:', err.strip()[:300])
ok = True
try:
    p = send(120); watch('send 1', 120, p)
    a = bstat(vid); print('after first send:', a); ok &= a == 'live'
    watch('drop-out', 150)
    b = bstat(vid); print('after 150s drop-out:', b); ok &= b == 'live'
    p = send(90); watch('send 2', 90, p)
    c = bstat(vid); print('after sending again:', c); ok &= c == 'live'
    v = yt.call('GET', 'videos', {'part': 'liveStreamingDetails', 'id': vid})['items'][0]['liveStreamingDetails']
    print('actualStart', v.get('actualStartTime'), 'actualEnd', v.get('actualEndTime'))
finally:
    try:
        if bstat(vid) == 'live':
            yt.call('POST', 'liveBroadcasts/transition', {'id': vid, 'broadcastStatus': 'complete', 'part': 'status'})
            print('ended by API:', bstat(vid))
    except Exception as e: print('end', e)
    time.sleep(5)
    try: yt.call('DELETE', 'liveBroadcasts', {'id': vid}); print('test stream deleted')
    except Exception as e: print('delete', e)
print('RESULT', 'PASS' if ok else 'FAIL')
sys.exit(0 if ok else 1)

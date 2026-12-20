"""Real-channel test of the 1.32.1-ai29 scheduler, against the Dev database."""
import os, re, sys, time, subprocess
sys.path.insert(0, os.path.dirname(__file__))
import yt_schedule as Y
yt = Y.YouTube()
print('channel', yt.channel())
cfg = open(os.path.join(os.path.dirname(__file__), '..', 'config.js')).read()
fb = Y.Firebase(re.search(r'databaseURL\s*:\s*["\']([^"\']+)', cfg).group(1), os.environ['FIREBASE_SERVICE_ACCOUNT'])
SITE, BASE = 'https://yesisa2cc-create.github.io/cricket-dev', 'clubs/mkcc/'
ok = True
def chk(n, c):
    global ok
    print(('PASS ' if c else 'FAIL ') + n); ok &= bool(c)
def run(label):
    logs = []
    e = Y.run(fb, yt, 'mkcc', SITE, None, logs.append)
    print('--- run', label, 'errors', e); [print('   ', l) for l in logs]
    return e, fb.get(BASE + 'ytsched') or {}
s = yt.call('GET', 'liveStreams', {'part': 'cdn', 'id': Y.STREAM_ID})['items'][0]['cdn']['ingestionInfo']
key = s['streamName']; print('::add-mask::' + key); url = s['ingestionAddress'].rstrip('/') + '/' + key
def lc(v):
    i = yt.call('GET', 'liveBroadcasts', {'part': 'status', 'id': v})['items']
    return i[0]['status']['lifeCycleStatus'] if i else 'gone'
def send(secs):
    p = subprocess.run(['ffmpeg', '-loglevel', 'error', '-re', '-f', 'lavfi', '-i', 'testsrc2=size=1280x720:rate=30', '-f', 'lavfi', '-i', 'sine=frequency=440',
                        '-t', str(secs), '-c:v', 'libx264', '-preset', 'veryfast', '-b:v', '2500k', '-maxrate', '2500k', '-bufsize', '5000k', '-g', '60',
                        '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '128k', '-f', 'flv', url], stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    e = (p.stderr or b'').decode(errors='replace').replace(key, '***').strip()
    if e: print('ffmpeg:', e[:300])
# 0. helper methods on a throwaway stream
t = yt.call('POST', 'liveBroadcasts', {'part': 'snippet,status,contentDetails'}, {'snippet': {'title': 'TEST - please ignore (settings)', 'scheduledStartTime': Y.iso(int(time.time()*1000)+3600000)},
    'status': {'privacyStatus': 'private', 'selfDeclaredMadeForKids': False},
    'contentDetails': {'enableAutoStart': False, 'enableAutoStop': True, 'monitorStream': {'enableMonitorStream': False}}})['id']
yt.fix_start(t)
cd = yt.call('GET', 'liveBroadcasts', {'part': 'contentDetails', 'id': t})['items'][0]['contentDetails']
chk('fix_start puts old settings right (auto start on, auto stop off)', cd.get('enableAutoStart') and not cd.get('enableAutoStop'))
yt.delete(t)
# 1. first real run makes the standby on MKCC 2s
e, r = run('1')
rd, sb = r.get('_ready', {}), (r.get('_standby') or {}).get('vid')
onk = yt.on_key(Y.STREAM_ID)
chk('no errors', e == 0)
chk('standby ready, bound to MKCC 2s, auto start on, auto stop off',
    sb and rd.get('vid') == sb and any(b['vid'] == sb and b['auto'] and not b['stop'] for b in onk))
chk('exactly one stream waiting on the key', len([b for b in onk if b['lc'] in ('created', 'ready')]) == 1)
e, r = run('2 (should change nothing)')
chk('second run: same standby, nothing new', (r.get('_standby') or {}).get('vid') == sb and e == 0)
# 2. PRISM goes live (test signal) and drops out
send(75)
chk('video arrives: standby went live by itself', lc(sb) == 'live')
e, r = run('3 (live)')
chk('app record says live', r.get('_ready', {}).get('st') == 'live')
time.sleep(60)
e, r = run('4 (drop-out)')
chk('drop-out: still live, noted', lc(sb) == 'live' and (r.get('_idle') or {}).get('vid') == sb)
send(45)
chk('video again: same stream still live', lc(sb) == 'live')
e, r = run('5')
chk('drop-out cleared', '_idle' not in r and lc(sb) == 'live')
# 3. stream ends (as the 90-minute rule would): a new standby takes its place
yt.end(sb); time.sleep(8)
chk('ended', lc(sb) == 'complete')
e, r = run('6 (after it ended)')
sb2 = (r.get('_standby') or {}).get('vid')
chk('a new standby is ready on the key', sb2 and sb2 != sb and r.get('_ready', {}).get('vid') == sb2 and lc(sb2) == 'ready')
try:
    yt.delete(sb); print('test video deleted', sb)
except Exception as x: print('delete test video:', x)
print('standby left ready for real use: https://youtube.com/live/' + str(sb2))
print('RESULT', 'PASS' if ok else 'FAIL'); sys.exit(0 if ok else 1)

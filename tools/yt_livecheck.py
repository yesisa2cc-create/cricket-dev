"""Real-channel test of 1.32.1-ai30 (two keys, two phones at once), Dev database."""
import os, re, sys, time, subprocess
sys.path.insert(0, os.path.dirname(__file__))
import yt_schedule as Y
yt = Y.YouTube(); print('channel', yt.channel())
cfg = open(os.path.join(os.path.dirname(__file__), '..', 'config.js')).read()
fb = Y.Firebase(re.search(r'databaseURL\s*:\s*["\']([^"\']+)', cfg).group(1), os.environ['FIREBASE_SERVICE_ACCOUNT'])
SITE, BASE = 'https://yesisa2cc-create.github.io/cricket-dev', 'clubs/mkcc/'
ok = True; tidy = []
def chk(n, c):
    global ok
    print(('PASS ' if c else 'FAIL ') + n); ok &= bool(c)
def run(label):
    logs = []; e = Y.run(fb, yt, 'mkcc', SITE, None, logs.append)
    print('--- run', label, 'errors', e); [print('   ', l) for l in logs if 'ready on' in l or 'standby' in l or 'key' in l or 'ERROR' in l or 'ended' in l]
    return e, fb.get(BASE + 'ytsched') or {}
def lc(v):
    i = yt.call('GET', 'liveBroadcasts', {'part': 'status', 'id': v})['items']
    return i[0]['status']['lifeCycleStatus'] if i else 'gone'
k0 = yt.keys(); print('keys before:', sorted(k0))
e, r = run('1')
ids = yt.keys(); k1, k2 = ids.get('MKCC 1s'), ids.get('MKCC 2s')
chk('MKCC 1s key exists now, MKCC 2s unchanged', k1 and k2 == Y.STREAM_ID)
s1, s2 = (r.get('_standby1') or {}).get('vid'), (r.get('_standby') or {}).get('vid')
chk('a standby on each key', s1 and s2 and s1 != s2 and lc(s1) == 'ready' and lc(s2) == 'ready'
    and [b['vid'] for b in yt.on_key(k1)] == [s1] and [b['vid'] for b in yt.on_key(k2)] == [s2])
chk('no errors', e == 0)
e, r = run('2 (nothing should change)')
chk('second run: same standbys, no extra key', (r.get('_standby1') or {}).get('vid') == s1 and (r.get('_standby') or {}).get('vid') == s2 and len(yt.keys()) == len(ids))
urls = {}
for name, sid in (('1', k1), ('2', k2)):
    ing = yt.call('GET', 'liveStreams', {'part': 'cdn', 'id': sid})['items'][0]['cdn']['ingestionInfo']
    print('::add-mask::' + ing['streamName']); urls[name] = (ing['ingestionAddress'].rstrip('/') + '/' + ing['streamName'], ing['streamName'])
def send(name, secs, hz):
    u, key = urls[name]
    return subprocess.Popen(['ffmpeg', '-loglevel', 'error', '-re', '-f', 'lavfi', '-i', 'testsrc2=size=1280x720:rate=30', '-f', 'lavfi', '-i', 'sine=frequency=%d' % hz,
        '-t', str(secs), '-c:v', 'libx264', '-preset', 'veryfast', '-b:v', '2000k', '-maxrate', '2000k', '-bufsize', '4000k', '-g', '60', '-pix_fmt', 'yuv420p',
        '-c:a', 'aac', '-b:a', '128k', '-f', 'flv', u], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
p2 = send('2', 260, 660)          # phone 2 streams the whole time
p1 = send('1', 80, 440); p1.wait()  # phone 1 streams 80 s, then drops out
chk('both phones at once: both standbys live, separate videos', lc(s1) == 'live' and lc(s2) == 'live')
e, r = run('3 (phone 1 dropped out, phone 2 still sending)')
chk('phone 1 drop-out noted for Channel 1 only', (r.get('_idle1') or {}).get('vid') == s1 and '_idle' not in r and r['_ready1']['st'] == 'live' and r['_ready']['st'] == 'live')
time.sleep(30)
chk('after the drop-out: both still live', lc(s1) == 'live' and lc(s2) == 'live')
p1 = send('1', 60, 440); time.sleep(45)
e, r = run('4 (phone 1 back)')
chk('phone 1 back: same stream, drop-out cleared; phone 2 unaffected', lc(s1) == 'live' and '_idle1' not in r and lc(s2) == 'live')
p1.wait(); p2.wait(); time.sleep(5)
# 90-minute rule on Channel 1 (pretend the video stopped 95 minutes ago); Channel 2 ended by hand
fb.put(BASE + 'ytsched/_idle1', {'vid': s1, 'since': int(time.time() * 1000) - 95 * 60000})
yt.end(s2); time.sleep(8)
e, r = run('5 (Channel 1 idle 95 min; Channel 2 ended)')
n1, n2 = (r.get('_standby1') or {}).get('vid'), (r.get('_standby') or {}).get('vid')
chk('Channel 1: ended by the 90-minute rule, and a new standby put on MKCC 1s in the same run', lc(s1) == 'complete' and n1 and n1 != s1 and lc(n1) == 'ready')
chk('Channel 2: a new standby on MKCC 2s', n2 and n2 != s2 and lc(n2) == 'ready')
chk('exactly one waiting on each key', [b['vid'] for b in yt.on_key(k1)] == [n1] and [b['vid'] for b in yt.on_key(k2)] == [n2])
for v in (s1, s2):
    try: yt.delete(v); print('test video deleted', v)
    except Exception as x: print('delete', v, x)
print('left ready: Ch1 https://youtube.com/live/%s  Ch2 https://youtube.com/live/%s' % (n1, n2))
print('RESULT', 'PASS' if ok else 'FAIL'); sys.exit(0 if ok else 1)

"""How long YouTube keeps saying 'receiving video' after a phone stops (MKCC 1s, unlisted test)."""
import os, sys, time, subprocess
sys.path.insert(0, os.path.dirname(__file__))
import yt_schedule as Y
yt = Y.YouTube(); k1 = yt.keys()['MKCC 1s']
ing = yt.call('GET', 'liveStreams', {'part': 'cdn', 'id': k1})['items'][0]['cdn']['ingestionInfo']
print('::add-mask::' + ing['streamName']); u = ing['ingestionAddress'].rstrip('/') + '/' + ing['streamName']
t = yt.call('POST', 'liveBroadcasts', {'part': 'snippet,status,contentDetails'}, {'snippet': {'title': 'TEST - please ignore (timing)', 'scheduledStartTime': Y.iso(int(time.time()*1000)+60000)},
    'status': {'privacyStatus': 'unlisted', 'selfDeclaredMadeForKids': False}, 'contentDetails': dict(Y.CD)})['id']
waiting = [b['vid'] for b in yt.on_key(k1)]
for v in waiting: yt.unbind(v)
yt.bind(t, k1)
subprocess.run(['ffmpeg', '-loglevel', 'error', '-re', '-f', 'lavfi', '-i', 'testsrc2=size=1280x720:rate=30', '-f', 'lavfi', '-i', 'sine', '-t', '60',
    '-c:v', 'libx264', '-preset', 'veryfast', '-b:v', '2000k', '-g', '60', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-f', 'flv', u], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
t0 = time.time()
while time.time() - t0 < 240:
    print('  %3ds after stop: receiving video = %s' % (time.time() - t0, yt.key_active(k1)))
    if not yt.key_active(k1): break
    time.sleep(10)
try:
    yt.end(t); time.sleep(5); yt.delete(t); print('test deleted')
except Exception as e: print('tidy', e)
for v in waiting: yt.bind(v, k1); print('standby put back', v)

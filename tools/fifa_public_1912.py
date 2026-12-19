"""One-off: set tonight's (19 Dec 2026) FIFA night(s) to Public in mkcc-dev, then the scheduler updates the YouTube stream."""
import os, re, sys, time
sys.path.insert(0, os.path.dirname(__file__))
from yt_schedule import Firebase, london_ms
fb = Firebase(re.search(r'databaseURL\s*:\s*["\']([^"\']+)', open('config.js').read()).group(1), os.environ['FIREBASE_SERVICE_ACCOUNT'])
B = 'clubs/mkcc/'
lo, hi = london_ms('2026-12-19', '00:00'), london_ms('2026-12-20', '06:00')
plans = fb.get(B + 'fifa/plan') or {}
recs = fb.get(B + 'ytsched') or {}
n = 0
for pid, p in plans.items():
    if isinstance(p, dict) and lo <= (p.get('start') or 0) < hi:
        r = recs.get('ff-' + pid) or {}
        print('night', pid, p.get('name'), p.get('priv'), '| YouTube', r.get('st'), r.get('url'))
        if p.get('priv') != 'public':
            fb.put(B + 'fifa/plan/%s/priv' % pid, 'public'); n += 1
print('set to public:', n)

"""YouTube scheduler (1.32.1-ai17), with a fake YouTube and a fake Firebase: which fixtures get a stream, updates when details change, deletion only before a stream starts, link written
back to the fixture, and the thumbnails it draws."""
import os, pathlib, sys
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'tools'))
import yt_schedule as Y

try:
    import PIL  # noqa
    HAVE_PIL = True
except Exception:
    HAVE_PIL = False
    print('Pillow not installed here: thumbnails not drawn (the scheduler workflow installs it)')
NOW = Y.london_ms('2027-04-01', '12:00')
fails = []
def check(name, ok):
    print(name, bool(ok))
    if not ok:
        fails.append(name)

class FakeFB:
    def __init__(self, d): self.d = d
    def _walk(self, path, make=False):
        p = self.d; ks = path.split('/')
        for k in ks[:-1]:
            if k not in p:
                if not make: return None, ks[-1]
                p[k] = {}
            p = p[k]
        return p, ks[-1]
    def get(self, path):
        p, k = self._walk(path); return None if p is None else p.get(k)
    def put(self, path, v):
        p, k = self._walk(path, True); p[k] = v
    def delete(self, path):
        p, k = self._walk(path)
        if p is not None: p.pop(k, None)

class FakeYT:
    def __init__(self): self.b = {}; self.n = 0; self.pl = []; self.th = []
    def status(self, vids): return {v: (self.b[v]['lc'] if v in self.b else None) for v in vids}
    def create(self, it): self.n += 1; v = 'v%d' % self.n; self.b[v] = dict(it, lc='created'); return v
    def update(self, v, it): self.b[v].update(it)
    def delete(self, v): del self.b[v]
    def thumb(self, v, jpg): self.th.append((v, len(jpg)))
    def add_to_playlist(self, t, v): self.pl.append((t, v))
    def videos(self, vids):
        return {v: {'snippet': {'title': self.b[v]['title'], 'description': self.b[v]['desc'], 'categoryId': '20'},
                    'liveStreamingDetails': self.b[v].get('ld', {})} for v in vids if v in self.b}
    def set_description(self, v, video, d): self.b[v]['desc'] = d
    def set_privacy(self, v, p): self.b[v]['priv'] = p
    def on_key(self, sid): return [{'vid': v, 'lc': b['lc'], 'auto': True, 'stop': False, 'title': b['title']} for v, b in self.b.items() if b.get('bound') == sid and b['lc'] not in ('complete', 'revoked')]
    def key_active(self, sid): return False
    def keys(self): return {'MKCC 2s': 's2', 'MKCC 1s': 's1'}
    def make_key(self, name): raise AssertionError('no key should be made')
    def bind(self, v, sid): self.b[v]['bound'] = sid; self.b[v]['lc'] = 'ready'
    def unbind(self, v): self.b[v]['bound'] = False
    def fix_start(self, v): pass
    def end(self, v): self.b[v]['lc'] = 'complete'

fx = {'f1': {'date': '2027-05-08', 'time': '13:00', 'team': '2nd XI', 'venue': 'Home', 'opp': 'ATCC 2nd XI', 'comp': 'Cherwell League', 'ytAuto': 'public'},
      'f2': {'date': '2027-05-15', 'time': '12:00', 'team': '2nd XI', 'venue': 'Away', 'opp': 'Olney 2nd XI', 'ytAuto': 'unlisted'},
      'f3': {'date': '2027-05-22', 'time': '13:00', 'team': '2nd XI', 'opp': 'TBC', 'ytAuto': 'public'},
      'f4': {'date': '2027-05-29', 'time': '13:00', 'team': '2nd XI', 'opp': 'Bletchley'},
      'f5': {'date': '2027-03-01', 'time': '13:00', 'team': '2nd XI', 'opp': 'Past CC', 'ytAuto': 'public'},
      'f6': {'date': '2027-06-05', 'time': '13:00', 'team': '2nd XI', 'opp': 'Has Link', 'ytAuto': 'public', 'yt': 'https://youtube.com/live/mine'}}
db = {'clubs': {'mkcc': {'club': {'main': {'name': 'Milton Keynes CC', 'short': 'MKCC'}}, 'fixtures': fx,
      'fifa': {'plan': {'p1': {'name': 'FIFA Night', 'start': Y.london_ms('2027-04-01', '20:00'), 'priv': 'unlisted'}}}}}}
fb, yt = FakeFB(db), FakeYT()
err = Y.run(fb, yt, 'mkcc', 'https://example.test/cricket-dev', NOW, lambda s: None)
rec = db['clubs']['mkcc']['ytsched']
check('no errors', err == 0)
check('streams for the fixtures set to Unlisted/Public (FIFA nights ignored)', sorted(k for k in rec if not k.startswith('_')) == ['fx-f1', 'fx-f2', 'fx-f6'])
check('plus a standby stream waiting on each key', rec['_ready']['kind'] == 'standby' and rec['_standby']['vid'] in yt.b and rec['_ready1']['key'] == 'MKCC 1s' and rec['_standby1']['vid'] in yt.b)
check('TBC opponent, not-scheduled and past fixtures skipped', not any(k in rec for k in ('fx-f3', 'fx-f4', 'fx-f5')))
b1 = yt.b[rec['fx-f1']['vid']]
check('home title and UK time to UTC (13:00 BST = 12:00Z)', b1['title'] == '🏏 MKCC 2nd XI v ATCC 2nd XI · Sat 8 May 2027' and Y.iso(b1['start']) == '2027-05-08T12:00:00Z')
b2 = yt.b[rec['fx-f2']['vid']]
check('away title puts the home side first, unlisted kept', b2['title'].startswith('🏏 Olney 2nd XI v MKCC 2nd XI') and b2['priv'] == 'unlisted')
check('description has the live scores link', 'https://example.test/cricket-dev/live' in b1['desc'])
check('all into MKCC Cricket', sorted(t for t, v in yt.pl) == ['MKCC Cricket'] * 3)
check('a thumbnail for each (and the standby)', len([v for v, n in yt.th if v not in (rec['_standby']['vid'], rec['_standby1']['vid'])]) == (3 if HAVE_PIL else 0))
check('link written to fixtures with no link', fx['f1']['yt'] == rec['fx-f1']['url'])
check('a link someone typed in is kept', fx['f6']['yt'] == 'https://youtube.com/live/mine')
check('last run recorded', rec['_run']['n'] == 3 and rec['_run']['errors'] == 0)
n0 = yt.n; logs2 = []  # (yt.n counts the standby too)
Y.run(fb, yt, 'mkcc', 'x', NOW, logs2.append)
check('second run makes no new streams', yt.n == n0)
fx['f1']['time'] = '12:00'
Y.run(fb, yt, 'mkcc', 'x', NOW, lambda s: None)
check('time change updates the same stream', yt.n == n0 and Y.iso(yt.b[rec['fx-f1']['vid']]['start']) == '2027-05-08T11:00:00Z')
v2 = rec['fx-f2']['vid']; fx['f2']['ytAuto'] = ''
Y.run(fb, yt, 'mkcc', 'x', NOW, lambda s: None)
check('switched-off fixture: stream deleted, record gone', v2 not in yt.b and 'fx-f2' not in rec)
v6 = rec['fx-f6']['vid']; yt.b[v6]['lc'] = 'live'; fx['f6']['ytAuto'] = ''
Y.run(fb, yt, 'mkcc', 'x', NOW, lambda s: None)
check('a live stream is never deleted', v6 in yt.b and 'fx-f6' in rec)
v1 = rec['fx-f1']['vid']; del yt.b[v1]
Y.run(fb, yt, 'mkcc', 'x', NOW, lambda s: None)
check('deleted on YouTube is noted, not remade', rec['fx-f1']['st'] == 'deleted' and yt.n == n0)
fx['f1']['comp'] = 'Cup'
Y.run(fb, yt, 'mkcc', 'x', NOW, lambda s: None)
check('...but is made again once the fixture changes', rec['fx-f1']['st'] == 'upcoming' and rec['fx-f1']['vid'] != v1)
# late Go Live: 1pm match not live at 1:30 or by evening -> kept; removed 12 hours after the start
fx2 = {'g1': {'date': '2027-05-08', 'time': '13:00', 'team': '2nd XI', 'opp': 'Olney', 'ytAuto': 'unlisted'}}
fb2, yt2 = FakeFB({'clubs': {'mkcc': {'club': {'main': {'short': 'MKCC'}}, 'fixtures': fx2}}}), FakeYT()
r2 = fb2.d['clubs']['mkcc']
Y.run(fb2, yt2, 'mkcc', 'x', Y.london_ms('2027-05-08', '09:00'), lambda s: None)
vn = r2['ytsched']['fx-g1']['vid']
Y.run(fb2, yt2, 'mkcc', 'x', Y.london_ms('2027-05-08', '13:30'), lambda s: None)
check('not live yet at 1:30: the 1pm stream is kept', vn in yt2.b and r2['ytsched']['fx-g1']['st'] == 'upcoming')
fx2['g1']['ytAuto'] = 'public'
Y.run(fb2, yt2, 'mkcc', 'x', Y.london_ms('2027-05-08', '13:40'), lambda s: None)
check('after its start time, switching to Public still changes who can watch', yt2.b[vn]['priv'] == 'public')
Y.run(fb2, yt2, 'mkcc', 'x', Y.london_ms('2027-05-09', '02:00'), lambda s: None)
check('never went live: removed 12 hours after the start', vn not in yt2.b)
# thumbnail renders
out = HERE / '_build'; out.mkdir(exist_ok=True)
if HAVE_PIL:
    it = list(Y.sources({'short': 'MKCC'}, {'f': dict(fx['f1'], ytAuto='public')}, 'x', NOW).values())[0]
    jpg = Y.thumbnail(it)
    check('thumbnail is a JPEG under 2 MB', jpg and jpg[:2] == b'\xff\xd8' and len(jpg) < 2_000_000)
    (out / 'yt_thumb_cricket.jpg').write_bytes(jpg or b'')
print('FAILED:', ', '.join(fails) or 'none')
print('page errors', [])

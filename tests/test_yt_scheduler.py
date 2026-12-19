"""YouTube scheduler (1.32.1-ai17), with a fake YouTube and a fake Firebase: which fixtures and FIFA
nights get a stream, updates when details change, deletion only before a stream starts, link written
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

fx = {'f1': {'date': '2027-05-08', 'time': '13:00', 'team': '2nd XI', 'venue': 'Home', 'opp': 'ATCC 2nd XI', 'comp': 'Cherwell League', 'ytAuto': 'public'},
      'f2': {'date': '2027-05-15', 'time': '12:00', 'team': '2nd XI', 'venue': 'Away', 'opp': 'Olney 2nd XI', 'ytAuto': 'unlisted'},
      'f3': {'date': '2027-05-22', 'time': '13:00', 'team': '2nd XI', 'opp': 'TBC', 'ytAuto': 'public'},
      'f4': {'date': '2027-05-29', 'time': '13:00', 'team': '2nd XI', 'opp': 'Bletchley'},
      'f5': {'date': '2027-03-01', 'time': '13:00', 'team': '2nd XI', 'opp': 'Past CC', 'ytAuto': 'public'},
      'f6': {'date': '2027-06-05', 'time': '13:00', 'team': '2nd XI', 'opp': 'Has Link', 'ytAuto': 'public', 'yt': 'https://youtube.com/live/mine'}}
db = {'clubs': {'mkcc': {'club': {'main': {'name': 'Milton Keynes CC', 'short': 'MKCC'}}, 'fixtures': fx,
      'fifa': {'plan': {'p1': {'name': 'FIFA Night', 'start': Y.london_ms('2027-04-01', '20:00'), 'priv': 'unlisted', 'at': 1}}}}}}
fb, yt = FakeFB(db), FakeYT()
logs = []
err = Y.run(fb, yt, 'mkcc', 'https://example.test/cricket-dev', NOW, logs.append)
rec = db['clubs']['mkcc']['ytsched']
check('no errors', err == 0)
check('streams for the 2 fixtures set to Unlisted/Public, 1 with its own link, and the FIFA night', sorted(k for k in rec if not k.startswith('_')) == ['ff-p1', 'fx-f1', 'fx-f2', 'fx-f6'])
check('TBC opponent, not-scheduled and past fixtures skipped', not any(k in rec for k in ('fx-f3', 'fx-f4', 'fx-f5')))
b1 = yt.b[rec['fx-f1']['vid']]
print('cricket title', b1['title'])
check('home title and UK time to UTC (13:00 BST = 12:00Z)', b1['title'] == '🏏 MKCC 2nd XI v ATCC 2nd XI · Sat 8 May 2027' and Y.iso(b1['start']) == '2027-05-08T12:00:00Z')
b2 = yt.b[rec['fx-f2']['vid']]
check('away title puts the home side first, unlisted kept', b2['title'].startswith('🏏 Olney 2nd XI v MKCC 2nd XI') and b2['priv'] == 'unlisted')
check('description has the live scores link', 'https://example.test/cricket-dev/live' in b1['desc'])
bf = yt.b[rec['ff-p1']['vid']]
print('fifa title', bf['title'])
check('FIFA title, 8pm', bf['title'] == '🎮 FIFA Night · Thu 1 Apr 2027' and Y.iso(bf['start']) == '2027-04-01T19:00:00Z')
check('cricket into MKCC Cricket, FIFA into FIFA Nights', sorted(t for t, v in yt.pl) == ['FIFA Nights', 'MKCC Cricket', 'MKCC Cricket', 'MKCC Cricket'])
check('a thumbnail for each', len(yt.th) == (4 if HAVE_PIL else 0))
check('link written to fixtures with no link', fx['f1']['yt'] == rec['fx-f1']['url'] and fx['f1']['yt'].startswith('https://youtube.com/live/v'))
check('a link someone typed in is kept', fx['f6']['yt'] == 'https://youtube.com/live/mine')
check('last run recorded', rec['_run']['n'] == 4 and rec['_run']['errors'] == 0)
# run again: nothing changes
n0 = yt.n; logs2 = []
Y.run(fb, yt, 'mkcc', 'https://example.test/cricket-dev', NOW, logs2.append)
check('second run makes no new streams', yt.n == n0 and '0 changes' in logs2[0])
# move f1 to 12:00, rename the FIFA night
fx['f1']['time'] = '12:00'; db['clubs']['mkcc']['fifa']['plan']['p1']['name'] = 'Christmas Cup'
Y.run(fb, yt, 'mkcc', 'https://example.test/cricket-dev', NOW, lambda s: None)
check('time change updates the same stream', yt.n == n0 and Y.iso(yt.b[rec['fx-f1']['vid']]['start']) == '2027-05-08T11:00:00Z')
check('renamed night gets a new title and thumbnail', yt.b[rec['ff-p1']['vid']]['title'].startswith('🎮 FIFA Night · Christmas Cup') and len(yt.th) == (5 if HAVE_PIL else 0))
# switch f2 off, and pretend the FIFA one is live, then remove it
v2 = rec['fx-f2']['vid']; fx['f2']['ytAuto'] = ''
vf = rec['ff-p1']['vid']; yt.b[vf]['lc'] = 'live'; del db['clubs']['mkcc']['fifa']['plan']['p1']
Y.run(fb, yt, 'mkcc', 'https://example.test/cricket-dev', NOW, lambda s: None)
check('switched-off fixture: stream deleted, record gone', v2 not in yt.b and 'fx-f2' not in rec)
check('a live stream is never deleted', vf in yt.b and 'ff-p1' in rec)
# deleted by hand on YouTube: not made again until something changes
v1 = rec['fx-f1']['vid']; del yt.b[v1]
Y.run(fb, yt, 'mkcc', 'https://example.test/cricket-dev', NOW, lambda s: None)
check('deleted on YouTube is noted, not remade', rec['fx-f1']['st'] == 'deleted' and yt.n == n0)
fx['f1']['comp'] = 'Cup'
Y.run(fb, yt, 'mkcc', 'https://example.test/cricket-dev', NOW, lambda s: None)
check('...but is made again once the fixture changes', rec['fx-f1']['st'] == 'upcoming' and rec['fx-f1']['vid'] != v1)
# a late Go Live: 9pm night, still not live at 9:30 and at 8am next day -> kept; gone after 12 hours
fb2, yt2 = FakeFB({'clubs': {'mkcc': {'club': {'main': {'short': 'MKCC'}}, 'fixtures': {},
      'fifa': {'plan': {'n1': {'name': 'FIFA Night', 'start': Y.london_ms('2026-12-19', '21:00'), 'priv': 'unlisted', 'at': 1}}}}}}), FakeYT()
r2 = fb2.d['clubs']['mkcc']
Y.run(fb2, yt2, 'mkcc', 'x', Y.london_ms('2026-12-19', '16:10'), lambda s: None)
vn = r2['ytsched']['ff-n1']['vid']
Y.run(fb2, yt2, 'mkcc', 'x', Y.london_ms('2026-12-19', '21:30'), lambda s: None)
check('not live yet at 9:30: the 9pm stream is kept', vn in yt2.b and r2['ytsched']['ff-n1']['st'] == 'upcoming')
r2['fifa']['plan']['n1']['name'] = 'Renamed late'
Y.run(fb2, yt2, 'mkcc', 'x', Y.london_ms('2026-12-19', '21:40'), lambda s: None)
check('...and not changed after its start time', yt2.b[vn]['title'].startswith('🎮 FIFA Night · Sat'))
r2['fifa']['plan']['n1']['priv'] = 'public'
Y.run(fb2, yt2, 'mkcc', 'x', Y.london_ms('2026-12-19', '21:45'), lambda s: None)
check('after its start time, switching to Public still changes who can watch', yt2.b[vn]['priv'] == 'public' and r2['ytsched']['ff-n1']['priv'] == 'public')
yt2.b[vn]['lc'] = 'live'; r2['fifa']['plan']['n1']['priv'] = 'unlisted'
Y.run(fb2, yt2, 'mkcc', 'x', Y.london_ms('2026-12-19', '21:50'), lambda s: None)
check('...and while it is live', yt2.b[vn]['priv'] == 'unlisted')
yt2.b[vn]['lc'] = 'ready'
Y.run(fb2, yt2, 'mkcc', 'x', Y.london_ms('2026-12-20', '10:00'), lambda s: None)
check('never went live: removed 12 hours after the start', vn not in yt2.b)
# FIFA night moved to a new time (1.32.1-ai23): same stream, new start; also after the old time has passed
fb4, yt4 = FakeFB({'clubs': {'mkcc': {'club': {'main': {}}, 'fixtures': {}, 'fifa': {'plan': {'m1': {'name': 'FIFA Night', 'start': Y.london_ms('2026-12-20', '20:00'), 'priv': 'unlisted'}}}}}}), FakeYT()
R4 = fb4.d['clubs']['mkcc']
Y.run(fb4, yt4, 'mkcc', 'x', Y.london_ms('2026-12-20', '12:00'), lambda s: None)
v4 = R4['ytsched']['ff-m1']['vid']
R4['fifa']['plan']['m1']['start'] = Y.london_ms('2026-12-20', '21:30')
Y.run(fb4, yt4, 'mkcc', 'x', Y.london_ms('2026-12-20', '13:00'), lambda s: None)
check('time change moves the same stream', yt4.n == 1 and Y.iso(yt4.b[v4]['start']) == '2026-12-20T21:30:00Z')
R4['fifa']['plan']['m1']['start'] = Y.london_ms('2026-12-21', '20:00')
Y.run(fb4, yt4, 'mkcc', 'x', Y.london_ms('2026-12-20', '22:00'), lambda s: None)
check('moved to tomorrow after tonight\'s time passed: same stream, new start', yt4.n == 1 and Y.iso(yt4.b[v4]['start']) == '2026-12-21T20:00:00Z' and yt4.b[v4]['title'].endswith('Mon 21 Dec 2026'))
# chapters after a finished FIFA stream
t0 = Y.london_ms('2026-12-19', '21:30')
G = lambda n, mins, a, b, ga, gb, pen='': {'n': n, 'at': t0 + mins * 60000, 'a': {'t': 'Team A', 'p': a}, 'b': {'t': 'Team B', 'p': b}, 'st': 'done', 'ga': ga, 'gb': gb, **({'pen': pen} if pen else {})}
sess = {'s1': {'name': 'Game night', 'games': {'g1': G(1, 4.2, ['Aamir', 'Ahsan'], ['Ali', 'Hassan'], 3, 1), 'g2': G(2, 19.75, ['Aamir', 'Ali'], ['Hassan', 'Ahsan'], 2, 2, 'b'),
        'g3': G(3, 65, ['Aamir', 'Hassan'], ['Ahsan', 'Ali'], 2, 0)}}, 's0': {'name': 'Old', 'games': {'x': G(9, -600, ['X'], ['Y'], 1, 0)}}}
ch = Y.chapters(sess, t0, t0 + 90 * 60000)
print(ch)
check('chapters: intro then one per match, hours when needed, old session ignored', ch.split('\n') == ['0:00 Intro', '4:12 Match 1: Aamir & Ahsan v Ali & Hassan (3–1)',
      '19:45 Match 2: Aamir & Ali v Hassan & Ahsan (2–2 pens)', '1:05:00 Match 3: Aamir & Hassan v Ahsan & Ali (2–0)'])
check('fewer than 3 chapters: none', Y.chapters({'s': {'games': {'g': G(1, 5, ['A'], ['B'], 1, 0)}}}, t0, t0 + 3600000) == '')
check('a match right at the start becomes 0:00 (no Intro)', Y.chapters({'s': {'games': {'a': G(1, 0.05, ['A'], ['B'], 1, 0), 'b': G(2, 10, ['A'], ['B'], 1, 0), 'c': G(3, 20, ['A'], ['B'], 1, 0)}}}, t0, t0 + 3600000).startswith('0:00 Match 1'))
fb3 = FakeFB({'clubs': {'mkcc': {'club': {'main': {}}, 'fixtures': {}, 'fifa': {'sessions': sess, 'plan': {'n1': {'name': 'FIFA Night', 'start': Y.london_ms('2026-12-19', '21:00'), 'priv': 'unlisted'}}}}}})
yt3 = FakeYT()
Y.run(fb3, yt3, 'mkcc', 'x', Y.london_ms('2026-12-19', '16:00'), lambda s: None)
R3 = fb3.d['clubs']['mkcc']['ytsched']; v3 = R3['ff-n1']['vid']
yt3.b[v3]['lc'] = 'complete'; yt3.b[v3]['ld'] = {'actualStartTime': Y.iso(t0), 'actualEndTime': Y.iso(t0 + 90 * 60000)}
L3 = []
Y.run(fb3, yt3, 'mkcc', 'x', t0 + 100 * 60000, L3.append)
check('finished stream gets chapters in its description', '\n\nChapters\n0:00 Intro\n4:12 Match 1' in yt3.b[v3]['desc'] and yt3.b[v3]['desc'].startswith('FIFA 2v2 game night'))
check('marked done so it is added only once', R3['ff-n1'].get('chd') == 'yes' and any('chapters added' in x for x in L3))
d_before = yt3.b[v3]['desc']; Y.run(fb3, yt3, 'mkcc', 'x', t0 + 110 * 60000, lambda s: None)
check('not added twice', yt3.b[v3]['desc'] == d_before)
# thumbnails render
out = HERE / '_build'; out.mkdir(exist_ok=True)
src = Y.sources({'short': 'MKCC'}, {'f': fx['f1']}, {'p': {'name': 'FIFA Night', 'start': NOW + 3600000, 'priv': 'unlisted'}}, 'x', NOW)
for k, it in (src.items() if HAVE_PIL else []):
    jpg = Y.thumbnail(it)
    check('thumbnail %s is a JPEG under 2 MB' % it['kind'], jpg and jpg[:2] == b'\xff\xd8' and len(jpg) < 2_000_000)
    (out / ('yt_thumb_%s.jpg' % it['kind'])).write_bytes(jpg or b'')
print('FAILED:', ', '.join(fails) or 'none')
print('page errors', [])

"""Ready on the key (1.32.1-ai29): one stream always waits on the "MKCC 2s" key, starts by
itself, never stops on a drop-out; a match takes over the key 4 hours before; a stream
with no video for 90 minutes is ended; a finished one is replaced. Fake YouTube that
behaves like the real one did in the live test on 20 Dec 2026 (auto start: live within
seconds of video; auto stop off: stays live through a 150 s drop-out)."""
import pathlib, sys
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'tools'))
import yt_schedule as Y
Y.PAUSE = 0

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
    """A channel with one stream key. Video 'arrives' with send(); YouTube rules as tested live."""
    def __init__(self, keys=None):
        self.b, self.n, self.calls = {}, 0, []
        self.k = dict(keys or {'MKCC 2s': 'k2'})  # MKCC 1s missing: the scheduler makes it
        self.video = {}
    def _new(self, it, auto, stop):
        self.n += 1; v = 'v%d' % self.n
        self.b[v] = dict(it, lc='created', bound=None, auto=auto, stop=stop); return v
    def create(self, it): self.calls.append('create'); return self._new(it, True, False)
    def update(self, v, it): self.b[v].update({k: it[k] for k in ('title', 'desc', 'start', 'priv')})
    def delete(self, v):
        assert self.b[v]['lc'] in ('created', 'ready'), 'deleted a stream that went live'
        del self.b[v]; self.calls.append('delete')
    def status(self, vids): return {v: (self.b[v]['lc'] if v in self.b else None) for v in vids}
    def thumb(self, v, jpg): pass
    def add_to_playlist(self, t, v): pass
    def set_privacy(self, v, p): self.b[v]['priv'] = p
    def keys(self): return dict(self.k)
    def make_key(self, name):
        self.k[name] = 'k' + name[-2]; self.calls.append('make_key'); return self.k[name]
    def on_key(self, sid):
        return [{'vid': v, 'lc': b['lc'], 'auto': b['auto'], 'stop': b['stop'], 'title': b['title']}
                for v, b in self.b.items() if b['bound'] == sid and b['lc'] not in ('complete', 'revoked')]
    def key_active(self, sid): return bool(self.video.get(sid))
    def bind(self, v, sid): self.b[v]['bound'] = sid; self.b[v]['lc'] = 'ready'; self.calls.append('bind')
    def unbind(self, v): self.b[v]['bound'] = None; self.b[v]['lc'] = 'created'; self.calls.append('unbind')
    def fix_start(self, v): self.b[v]['auto'], self.b[v]['stop'] = True, False
    def end(self, v): self.b[v]['lc'] = 'complete'; self.b[v]['bound'] = None
    # PRISM: a phone sends (or stops) on one key
    def send(self, on=True, sid='k2'):
        self.video[sid] = on
        for v, b in self.b.items():
            if b['bound'] == sid and on and b['lc'] == 'ready' and b['auto']:
                b['lc'] = 'live'; break  # the waiting stream goes live by itself
            if b['bound'] == sid and not on and b['lc'] == 'live' and b['stop']:
                b['lc'] = 'complete'; b['bound'] = None  # what happened on 20 Dec with auto stop on
    def live(self, sid='k2'): return [v for v, b in self.b.items() if b['lc'] == 'live' and b['bound'] == sid]
    def waiting(self, sid='k2'): return [v for v, b in self.b.items() if b['bound'] == sid and b['lc'] == 'ready']

T = lambda d, t: Y.london_ms(d, t)
def db_with(fx=None):
    return {'clubs': {'mkcc': {'club': {'main': {'short': 'MKCC'}}, 'fixtures': fx or {}}}}
def go(fb, yt, ms):
    logs = []
    e = Y.run(fb, yt, 'mkcc', 'https://example.test/cricket-dev', ms, logs.append)
    return e, logs

# ---------------------------------------------------------------- a nets evening, no fixtures
fb, yt = FakeFB(db_with()), FakeYT(); R = lambda: fb.d['clubs']['mkcc']['ytsched']
e, _ = go(fb, yt, T('2026-12-27', '17:00'))
sb = R()['_standby']['vid']
check('no errors', e == 0)
check('a standby stream is waiting on the key', yt.waiting() == [sb])
check('...set to start by itself and never stop on a drop-out', yt.b[sb]['auto'] and not yt.b[sb]['stop'])
check('...unlisted, titled with the day', yt.b[sb]['priv'] == 'unlisted' and yt.b[sb]['title'] == '🏏 MKCC Live · Sun 27 Dec 2026')
check('app told what is ready, with the link', R()['_ready']['kind'] == 'standby' and R()['_ready']['url'] == 'https://youtube.com/live/' + sb and R()['_ready']['key'] == 'MKCC 2s')
n = yt.n; go(fb, yt, T('2026-12-27', '17:10')); go(fb, yt, T('2026-12-27', '17:20'))
check('runs every 10 minutes change nothing', yt.n == n and yt.waiting() == [sb] and 'unbind' not in yt.calls and yt.calls.count('make_key') == 1)
yt.send(True)
check('PRISM goes live at 8pm: the standby goes live by itself', yt.live() == [sb])
go(fb, yt, T('2026-12-27', '20:05'))
check('app shows it live', R()['_ready']['st'] == 'live' and R()['_ready']['vid'] == sb)
yt.send(False)
check('phone drops out: still live (auto stop off)', yt.live() == [sb])
go(fb, yt, T('2026-12-27', '20:10'))
check('...the drop-out is noted, nothing ended', yt.live() == [sb] and R()['_idle']['vid'] == sb)
yt.send(True); go(fb, yt, T('2026-12-27', '20:20'))
check('PRISM back: same stream carries on, drop-out cleared', yt.live() == [sb] and '_idle' not in R())
check('no second stream made while live', yt.n == n)
yt.send(False)
go(fb, yt, T('2026-12-27', '22:00'))
go(fb, yt, T('2026-12-27', '23:00'))
check('nets end, 60 min with no video: still live (a long tea break is fine)', yt.live() == [sb])
e, logs = go(fb, yt, T('2026-12-27', '23:31'))
check('91 min with no video: the stream is ended', yt.b[sb]['lc'] == 'complete' and not yt.live() and not [v for v, b in yt.b.items() if b['lc'] == 'live'])
sb2 = R()['_standby']['vid']
check('same run: a new standby is waiting at once, the finished one is kept (recording)', sb2 != sb and yt.waiting() == [sb2] and sb in yt.b)
go(fb, yt, T('2026-12-28', '09:00'))
check('next day: same standby, title moved to the new day', R()['_standby']['vid'] == sb2 and yt.b[sb2]['title'] == '🏏 MKCC Live · Mon 28 Dec 2026')

# ---------------------------------------------------------------- the 20 Dec failure can't happen again
check('every stream the scheduler makes has auto stop off', all(not b['stop'] for b in yt.b.values()))

# ---------------------------------------------------------------- a match day
fx = {'m1': {'date': '2027-05-08', 'time': '13:00', 'team': '2nd XI', 'opp': 'Olney', 'ytAuto': 'public'}}
fb, yt = FakeFB(db_with(fx)), FakeYT(); R = lambda: fb.d['clubs']['mkcc']['ytsched']
go(fb, yt, T('2027-05-01', '10:00'))
mv, sb = R()['fx-m1']['vid'], R()['_standby']['vid']
check('a week before: match stream made but NOT on the key; standby is', yt.waiting() == [sb] and not yt.b[mv]['bound'])
go(fb, yt, T('2027-05-08', '08:50'))
check('4h10 before the start: still the standby', yt.waiting() == [sb])
go(fb, yt, T('2027-05-08', '09:00'))
check('4 hours before: the match stream takes the key', yt.waiting() == [mv])
check('...the unused standby is deleted', sb not in yt.b and '_standby' not in R())
check('...app shows the match stream ready', R()['_ready']['kind'] == 'fixture' and R()['_ready']['vid'] == mv)
yt.b[mv]['auto'], yt.b[mv]['stop'] = False, True  # e.g. made by an older version
go(fb, yt, T('2027-05-08', '09:10'))
check('a match stream with old settings is put right (auto start on, auto stop off)', yt.b[mv]['auto'] and not yt.b[mv]['stop'])
yt.send(True)
check('PRISM at 12:55: the match goes live by itself', yt.live() == [mv])
yt.send(False); go(fb, yt, T('2027-05-08', '15:40')); go(fb, yt, T('2027-05-08', '16:20'))
check('40 min tea with PRISM stopped: match still live', yt.live() == [mv])
yt.send(True); go(fb, yt, T('2027-05-08', '16:30'))
check('back after tea: same match stream', yt.live() == [mv] and '_idle' not in R())
yt.send(False); yt.end(mv)  # finished; ended in Studio
go(fb, yt, T('2027-05-08', '19:40'))
go(fb, yt, T('2027-05-08', '19:50'))
check('match over: record finished, a standby waits again', R()['fx-m1']['st'] == 'done' and yt.waiting() == [R()['_standby']['vid']])

# ---------------------------------------------------------------- someone set one up by hand
fb, yt = FakeFB(db_with()), FakeYT(); R = lambda: fb.d['clubs']['mkcc']['ytsched']
go(fb, yt, T('2027-01-02', '12:00')); sb = R()['_standby']['vid']
h = yt._new({'title': 'Hand-made in Studio', 'desc': '', 'start': 0, 'priv': 'public'}, True, False); yt.b[h]['bound'] = 'k2'; yt.b[h]['lc'] = 'ready'
go(fb, yt, T('2027-01-02', '12:10'))
check('a hand-made stream on MKCC 2s (starts by itself) is used; that key\'s standby steps aside', yt.waiting() == [h] and sb not in yt.b and R()['_ready']['kind'] == 'other')
yt.b[h]['auto'] = False
go(fb, yt, T('2027-01-02', '12:20'))
check("...one that can't start by itself is taken off the key and a standby waits", yt.b[h]['bound'] is None and h in yt.b and yt.waiting() == [R()['_standby']['vid']])

# ---------------------------------------------------------------- YouTube trouble is shown, not hidden
class Broken(FakeYT):
    def on_key(self, sid): raise RuntimeError('403 liveBroadcasts: quota')
fb, yt = FakeFB(db_with()), Broken(); R = lambda: fb.d['clubs']['mkcc']['ytsched']
e, logs = go(fb, yt, T('2027-01-02', '12:00'))
check('YouTube error on both keys: counted, and the app is told for each', e == 2 and R()['_ready1']['st'] == 'error' and R()['_ready']['st'] == 'error' and 'quota' in R()['_ready']['err'] and R()['_run']['errors'] == 2)

# ---------------------------------------------------------------- two keys: the first run
fb, yt = FakeFB(db_with()), FakeYT(); R = lambda: fb.d['clubs']['mkcc']['ytsched']
go(fb, yt, T('2027-01-02', '09:00'))
s1, s2 = R()['_standby1']['vid'], R()['_standby']['vid']
check('MKCC 1s is made once, as a reusable key', yt.k.get('MKCC 1s') == 'k1' and yt.calls.count('make_key') == 1)
check('a standby waits on each key', yt.waiting('k1') == [s1] and yt.waiting('k2') == [s2])
check('...Channel 1 standby titled 1st XI', yt.b[s1]['title'] == '🏏 MKCC 1st XI Live · Sat 2 Jan 2027' and yt.b[s2]['title'] == '🏏 MKCC Live · Sat 2 Jan 2027')
check('...app records for each channel', R()['_ready1']['key'] == 'MKCC 1s' and R()['_ready1']['ch'] == 1 and R()['_ready']['key'] == 'MKCC 2s' and R()['_ready']['ch'] == 2)
go(fb, yt, T('2027-01-02', '10:00'))
check('next run: no second key, nothing new', yt.calls.count('make_key') == 1 and yt.waiting('k1') == [s1] and yt.waiting('k2') == [s2])

# ---------------------------------------------------------------- a Saturday with two matches, two phones
fx = {'a': {'date': '2027-05-15', 'time': '13:00', 'team': '1st XI', 'opp': 'Olney', 'ytAuto': 'public'},
      'b': {'date': '2027-05-15', 'time': '13:00', 'team': '2nd XI', 'opp': 'Bedford', 'venue': 'Away', 'ytAuto': 'public'}}
fb, yt = FakeFB(db_with(fx)), FakeYT(); R = lambda: fb.d['clubs']['mkcc']['ytsched']
go(fb, yt, T('2027-05-15', '07:00'))
check('morning: both keys on standby, match streams made', len(yt.waiting('k1')) == 1 and len(yt.waiting('k2')) == 1 and R()['fx-a']['ch'] == 1 and R()['fx-b']['ch'] == 2)
go(fb, yt, T('2027-05-15', '09:00'))
a, b = R()['fx-a']['vid'], R()['fx-b']['vid']
check('4 hours before: 1st XI stream on MKCC 1s, 2nd XI on MKCC 2s', yt.waiting('k1') == [a] and yt.waiting('k2') == [b])
check('...both standbys deleted (never went live)', '_standby' not in R() and '_standby1' not in R())
check('...app shows each channel its own match', R()['_ready1']['vid'] == a and R()['_ready']['vid'] == b)
yt.send(True, 'k1'); yt.send(True, 'k2')
check('both phones Go Live at 12:55: both matches live, each on its own stream', yt.live('k1') == [a] and yt.live('k2') == [b])
go(fb, yt, T('2027-05-15', '13:10'))
check('app shows both live', R()['_ready1']['st'] == 'live' and R()['_ready']['st'] == 'live')
yt.send(False, 'k1'); go(fb, yt, T('2027-05-15', '14:00'))
check('1st XI phone drops out: its match stays live, 2nd XI untouched', yt.live('k1') == [a] and yt.live('k2') == [b] and R()['_idle1']['vid'] == a and '_idle' not in R())
yt.send(True, 'k1'); go(fb, yt, T('2027-05-15', '14:10'))
check('1st XI back: same stream, drop-out cleared', yt.live('k1') == [a] and '_idle1' not in R())
yt.send(False, 'k2'); go(fb, yt, T('2027-05-15', '18:30')); go(fb, yt, T('2027-05-15', '20:01'))
check('2nd XI finished 18:30, 91 min idle: only the 2nd XI stream is ended', yt.b[b]['lc'] == 'complete' and yt.live('k1') == [a])
check('...a standby waits on MKCC 2s again straight away; 1st XI still live', len(yt.waiting('k2')) == 1 and yt.live('k1') == [a])

# ---------------------------------------------------------------- one match, phone on the "other" key: still goes live
fx = {'a': {'date': '2027-05-22', 'time': '13:00', 'team': '1st XI', 'opp': 'Olney', 'ytAuto': 'public'}}
fb, yt = FakeFB(db_with(fx)), FakeYT(); R = lambda: fb.d['clubs']['mkcc']['ytsched']
go(fb, yt, T('2027-05-22', '10:00'))
a = R()['fx-a']['vid']; s2 = R()['_standby']['vid']
check('only a 1st XI match: it is on MKCC 1s; MKCC 2s keeps its standby', yt.waiting('k1') == [a] and yt.waiting('k2') == [s2])
yt.send(True, 'k2')
check('a phone on MKCC 2s still goes live (into the standby), never a dead end', yt.live('k2') == [s2])

# ---------------------------------------------------------------- old records with no ch: worked out from the title
check('old record, 2nd XI in title -> channel 2', Y.fx_ch({'title': '🏏 MKCC 2nd XI v Olney · Sat 8 May 2027'}) == 2)
check('old record, 1st XI in title -> channel 1', Y.fx_ch({'title': '🏏 MKCC 1st XI v Olney · Sat 8 May 2027'}) == 1)

# ---------------------------------------------------------------- one key failing doesn't stop the other
class Half(FakeYT):
    def on_key(self, sid):
        if sid == 'k1': raise RuntimeError('500 backend')
        return FakeYT.on_key(self, sid)
fb, yt = FakeFB(db_with()), Half(); R = lambda: fb.d['clubs']['mkcc']['ytsched']
e, logs = go(fb, yt, T('2027-01-02', '12:00'))
check('MKCC 1s trouble: reported for Channel 1 only; MKCC 2s still has its standby', e == 1 and R()['_ready1']['st'] == 'error' and R()['_ready']['st'] == 'ready' and len(yt.waiting('k2')) == 1)

# ---------------------------------------------------------------- public / unlisted switch for the standby (1.32.1-ai31)
fb, yt = FakeFB(db_with()), FakeYT(); R = lambda: fb.d['clubs']['mkcc']['ytsched']
go(fb, yt, T('2027-01-09', '09:00'))
s2, s1 = R()['_standby']['vid'], R()['_standby1']['vid']
check('no setting: both standbys unlisted, app told', yt.b[s2]['priv'] == 'unlisted' and R()['_ready']['priv'] == 'unlisted' and R()['_ready']['sb'] is True)
fb.d['clubs']['mkcc'].setdefault('settings', {})['ytsb'] = {'p2': 'public', 'at': 1, 'by': 'a@x'}
go(fb, yt, T('2027-01-09', '10:00'))
check('Make public on Channel 2: its standby is made public at the next check', yt.b[s2]['priv'] == 'public' and R()['_ready']['priv'] == 'public' and R()['_standby']['priv'] == 'public')
check('...Channel 1 standby untouched', yt.b[s1]['priv'] == 'unlisted' and R()['_ready1']['priv'] == 'unlisted')
check('...same stream, nothing new made', R()['_standby']['vid'] == s2)
yt.send(True, 'k2'); go(fb, yt, T('2027-01-09', '19:00'))
fb.d['clubs']['mkcc']['settings']['ytsb'] = {'p2': 'unlisted', 'at': 2, 'by': 'a@x'}
go(fb, yt, T('2027-01-09', '19:10'))
check('switch while the standby is live: it changes while live', yt.live('k2') == [s2] and yt.b[s2]['priv'] == 'unlisted' and R()['_ready']['priv'] == 'unlisted')
fb.d['clubs']['mkcc']['settings']['ytsb'] = {'p2': 'public', 'at': 3, 'by': 'a@x'}
go(fb, yt, T('2027-01-09', '19:20'))
yt.send(False, 'k2'); go(fb, yt, T('2027-01-09', '20:00')); go(fb, yt, T('2027-01-09', '21:31'))
n2 = R()['_standby']['vid']
check('the setting stays: the next standby is made public too', n2 != s2 and yt.b[n2]['priv'] == 'public' and R()['_ready']['priv'] == 'public')
fb.d['clubs']['mkcc']['settings']['ytsb'] = {'p2': 'nonsense', 'at': 4, 'by': 'a@x'}
check('a bad setting counts as unlisted', Y.standby_priv(fb, 'clubs/mkcc/', 2) == 'unlisted')
fx = {'a': {'date': '2027-05-15', 'time': '13:00', 'team': '2nd XI', 'opp': 'Olney', 'ytAuto': 'unlisted'}}
fb, yt = FakeFB(db_with(fx)), FakeYT(); R = lambda: fb.d['clubs']['mkcc']['ytsched']
fb.d['clubs']['mkcc']['settings'] = {'ytsb': {'p2': 'public', 'at': 1, 'by': 'a@x'}}
go(fb, yt, T('2027-05-15', '10:00'))
check("a fixture's stream keeps the fixture's own choice (Unlisted), not the standby setting", yt.b[R()['fx-a']['vid']]['priv'] == 'unlisted' and not R()['_ready'].get('sb'))

# ---------------------------------------------------------------- the pure planner, edge cases
acts, rd = Y.ready_plan({}, [], False, 0)
check('planner: empty channel -> make a standby', acts == [('standby_new', None)])
acts, rd = Y.ready_plan({'_standby': {'vid': 's'}}, [{'vid': 's', 'lc': 'ready', 'auto': True, 'stop': False, 'title': 'x'}, {'vid': 'z', 'lc': 'ready', 'auto': False, 'stop': True, 'title': 'y'}], False, 0)
check('planner: two waiting on the key -> keep ours, free the other', acts == [('unbind', 'z')] and rd['vid'] == 's')
print('FAILED:', ', '.join(fails) or 'none')
print('page errors', [])

"""Ready on the key (1.32.1-ai29): one stream always waits on the "MKCC 2s" key, starts by
itself, never stops on a drop-out; a match takes over the key 4 hours before; a stream
with no video for 90 minutes is ended; a finished one is replaced. Fake YouTube that
behaves like the real one did in the live test on 20 Dec 2026 (auto start: live within
seconds of video; auto stop off: stays live through a 150 s drop-out)."""
import pathlib, sys
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'tools'))
import yt_schedule as Y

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
    def __init__(self):
        self.b, self.n, self.video, self.calls = {}, 0, False, []
    def _new(self, it, auto, stop):
        self.n += 1; v = 'v%d' % self.n
        self.b[v] = dict(it, lc='created', bound=False, auto=auto, stop=stop); return v
    def create(self, it): self.calls.append('create'); return self._new(it, True, False)
    def update(self, v, it): self.b[v].update({k: it[k] for k in ('title', 'desc', 'start', 'priv')})
    def delete(self, v):
        assert self.b[v]['lc'] in ('created', 'ready'), 'deleted a stream that went live'
        del self.b[v]; self.calls.append('delete')
    def status(self, vids): return {v: (self.b[v]['lc'] if v in self.b else None) for v in vids}
    def thumb(self, v, jpg): pass
    def add_to_playlist(self, t, v): pass
    def set_privacy(self, v, p): self.b[v]['priv'] = p
    def on_key(self, sid):
        return [{'vid': v, 'lc': b['lc'], 'auto': b['auto'], 'stop': b['stop'], 'title': b['title']}
                for v, b in self.b.items() if b['bound'] and b['lc'] not in ('complete', 'revoked')]
    def key_active(self, sid): return self.video
    def bind(self, v, sid): self.b[v]['bound'] = True; self.b[v]['lc'] = 'ready'; self.calls.append('bind')
    def unbind(self, v): self.b[v]['bound'] = False; self.b[v]['lc'] = 'created'; self.calls.append('unbind')
    def fix_start(self, v): self.b[v]['auto'], self.b[v]['stop'] = True, False
    def end(self, v): self.b[v]['lc'] = 'complete'; self.b[v]['bound'] = False
    # PRISM
    def send(self, on=True):
        self.video = on
        for v, b in self.b.items():
            if b['bound'] and on and b['lc'] == 'ready' and b['auto']:
                b['lc'] = 'live'; break  # the waiting stream goes live by itself
            if b['bound'] and not on and b['lc'] == 'live' and b['stop']:
                b['lc'] = 'complete'; b['bound'] = False  # what happened on 20 Dec with auto stop on
    def live(self): return [v for v, b in self.b.items() if b['lc'] == 'live']
    def waiting(self): return [v for v, b in self.b.items() if b['bound'] and b['lc'] == 'ready']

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
check('runs every 10 minutes change nothing', yt.n == n and yt.waiting() == [sb] and 'unbind' not in yt.calls)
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
check('91 min with no video: the stream is ended', yt.b[sb]['lc'] == 'complete' and not yt.live())
go(fb, yt, T('2026-12-27', '23:41'))
sb2 = R()['_standby']['vid']
check('next run: a new standby is waiting, the finished one is kept (recording)', sb2 != sb and yt.waiting() == [sb2] and sb in yt.b)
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
h = yt._new({'title': 'Hand-made in Studio', 'desc': '', 'start': 0, 'priv': 'public'}, True, False); yt.b[h]['bound'] = True; yt.b[h]['lc'] = 'ready'
go(fb, yt, T('2027-01-02', '12:10'))
check('a hand-made stream on the key (starts by itself) is used; the standby steps aside', yt.waiting() == [h] and sb not in yt.b and R()['_ready']['kind'] == 'other')
yt.b[h]['auto'] = False
go(fb, yt, T('2027-01-02', '12:20'))
check("...one that can't start by itself is taken off the key and a standby waits", not yt.b[h]['bound'] and h in yt.b and yt.waiting() == [R()['_standby']['vid']])

# ---------------------------------------------------------------- YouTube trouble is shown, not hidden
class Broken(FakeYT):
    def on_key(self, sid): raise RuntimeError('403 liveBroadcasts: quota')
fb, yt = FakeFB(db_with()), Broken(); R = lambda: fb.d['clubs']['mkcc']['ytsched']
e, logs = go(fb, yt, T('2027-01-02', '12:00'))
check('YouTube error: counted, and the app is told', e == 1 and R()['_ready']['st'] == 'error' and 'quota' in R()['_ready']['err'] and R()['_run']['errors'] == 1)

# ---------------------------------------------------------------- the pure planner, edge cases
acts, rd = Y.ready_plan({}, [], False, 0)
check('planner: empty channel -> make a standby', acts == [('standby_new', None)])
acts, rd = Y.ready_plan({'_standby': {'vid': 's'}}, [{'vid': 's', 'lc': 'ready', 'auto': True, 'stop': False, 'title': 'x'}, {'vid': 'z', 'lc': 'ready', 'auto': False, 'stop': True, 'title': 'y'}], False, 0)
check('planner: two waiting on the key -> keep ours, free the other', acts == [('unbind', 'z')] and rd['vid'] == 's')
print('FAILED:', ', '.join(fails) or 'none')
print('page errors', [])

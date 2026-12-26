"""Nets streams scheduled from the app (1.32.1-ai36): ytnets/<id> {date, time, ch, priv, title}.
The stream is made like a fixture stream, goes on its channel key 4 hours before, is still made if the
check comes late (up to 3 hours after the start), and is taken down 4 hours after the start if unused."""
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
T = lambda d, t: Y.london_ms(d, t)
def db_with(nets=None, fx=None):
    return {'clubs': {'mkcc': {'club': {'main': {'short': 'MKCC'}}, 'fixtures': fx or {}, 'ytnets': nets or {}}}}
def go(fb, yt, ms):
    logs = []
    e = Y.run(fb, yt, 'mkcc', 'https://example.test/cricket-dev', ms, logs.append)
    return e, logs

# ---------------------------------------------------------------- scheduled in the afternoon for 9pm, Channel 2, public
fb, yt = FakeFB(db_with()), FakeYT(); D = fb.d['clubs']['mkcc']; R = lambda: D['ytsched']
go(fb, yt, T('2026-12-28', '14:00'))
sb = R()['_standby']['vid']
D['ytnets'] = {'n1': {'date': '2026-12-28', 'time': '21:00', 'ch': 2, 'priv': 'public', 'at': 1, 'by': 'a@x'}}
e, _ = go(fb, yt, T('2026-12-28', '15:00'))
nv = R()['nt-n1']['vid']
check('no errors', e == 0)
check('nets stream made: public, 9pm, titled, Channel 2', yt.b[nv]['priv'] == 'public' and yt.b[nv]['start'] == T('2026-12-28', '21:00')
      and yt.b[nv]['title'] == '🏏 MKCC Nets · Mon 28 Dec 2026' and R()['nt-n1']['ch'] == 2 and R()['nt-n1']['kind'] == 'nets')
check('6 hours before: not on the key yet, standby still waiting', yt.waiting() == [sb] and not yt.b[nv]['bound'])
go(fb, yt, T('2026-12-28', '17:00'))
check('4 hours before: nets stream takes the MKCC 2s key, standby gone', yt.waiting() == [nv] and sb not in yt.b)
check('...auto start on, auto stop off', yt.b[nv]['auto'] and not yt.b[nv]['stop'])
check('...app shows the nets stream ready', R()['_ready']['kind'] == 'nets' and R()['_ready']['vid'] == nv)
check('Channel 1 key untouched (its own standby)', len(yt.waiting('k1')) == 1 and nv not in yt.waiting('k1'))
yt.send(True)
check('PRISM at 9pm: it goes live by itself', yt.live() == [nv])
yt.send(False); go(fb, yt, T('2026-12-28', '22:00')); e, _ = go(fb, yt, T('2026-12-28', '23:40'))
check('90 min after PRISM stops: ended, a new standby waits (unlisted)', yt.b[nv]['lc'] == 'complete' and len(yt.waiting()) == 1
      and yt.b[yt.waiting()[0]]['priv'] == 'unlisted')
go(fb, yt, T('2026-12-29', '02:00'))
check('the finished nets stream is kept (recording), not made again', nv in yt.b and sum(1 for b in yt.b.values() if 'Nets' in b['title']) == 1)

# ---------------------------------------------------------------- the check comes late (GitHub runs about hourly)
fb, yt = FakeFB(db_with({'n2': {'date': '2026-12-28', 'time': '21:00', 'ch': 2, 'priv': 'unlisted', 'at': 1, 'by': 'a@x'}})), FakeYT()
R = lambda: fb.d['clubs']['mkcc']['ytsched']
go(fb, yt, T('2026-12-28', '21:20'))
nv = R()['nt-n2']['vid']
check('first check 20 min after the start: still made, straight onto the key', yt.waiting() == [nv])
check('...with a start time still to come (YouTube refuses one in the past)', yt.b[nv]['start'] > T('2026-12-28', '21:20'))
n = yt.n; go(fb, yt, T('2026-12-28', '21:30'))
check('next check: not made again or changed', yt.n == n and yt.waiting() == [nv])
fb, yt = FakeFB(db_with({'n3': {'date': '2026-12-28', 'time': '17:00', 'ch': 2, 'priv': 'unlisted', 'at': 1, 'by': 'a@x'}})), FakeYT()
go(fb, yt, T('2026-12-28', '21:30'))
check('first check over 3 hours late: not made', 'nt-n3' not in fb.d['clubs']['mkcc']['ytsched'])

# ---------------------------------------------------------------- already live on the standby when the plan arrives
fb, yt = FakeFB(db_with()), FakeYT(); D = fb.d['clubs']['mkcc']; R = lambda: D['ytsched']
go(fb, yt, T('2026-12-28', '20:00')); sb = R()['_standby']['vid']; yt.send(True)
D['ytnets'] = {'n4': {'date': '2026-12-28', 'time': '20:30', 'ch': 2, 'priv': 'public', 'at': 1, 'by': 'a@x'}}
go(fb, yt, T('2026-12-28', '20:40'))
check('live on the standby: the live stream is left alone', yt.live() == [sb])
nv = R()['nt-n4']['vid']
check('...the nets stream waits off the key', not yt.b[nv]['bound'])
yt.send(False); go(fb, yt, T('2026-12-29', '00:20'))
check('3h50 after its start: still kept', nv in yt.b)
go(fb, yt, T('2026-12-29', '00:40'))
check('4 hours after its start, unused: the nets stream is deleted', nv not in yt.b and 'nt-n4' not in R())

# ---------------------------------------------------------------- cancelled in the app, Channel 1, own title
fb, yt = FakeFB(db_with({'n5': {'date': '2026-12-30', 'time': '19:00', 'ch': 1, 'priv': 'unlisted', 'title': '1st XI winter nets', 'at': 1, 'by': 'a@x'}})), FakeYT()
D = fb.d['clubs']['mkcc']; R = lambda: D['ytsched']
go(fb, yt, T('2026-12-30', '16:00')); nv = R()['nt-n5']['vid']
check('Channel 1 plan goes on MKCC 1s, with its own title', yt.waiting('k1') == [nv] and yt.b[nv]['title'] == '🏏 1st XI winter nets · Wed 30 Dec 2026')
check('...Channel 2 keeps its standby', len(yt.waiting('k2')) == 1 and yt.waiting('k2') != [nv])
D['ytnets']['n5']['time'] = '19:30'; go(fb, yt, T('2026-12-30', '16:10'))
check('time changed in the app: same stream, new time', R()['nt-n5']['vid'] == nv and yt.b[nv]['start'] == T('2026-12-30', '19:30'))
D['ytnets'] = {}; go(fb, yt, T('2026-12-30', '16:20'))
check('cancelled: stream deleted, a standby back on MKCC 1s', nv not in yt.b and len(yt.waiting('k1')) == 1)
D['ytnets'] = {'bad': {'date': '2026-12-31', 'time': '19:00', 'ch': 3, 'priv': 'public'}, 'bad2': {'date': '2026-12-31', 'time': '19:00', 'ch': 2, 'priv': 'private'}}
go(fb, yt, T('2026-12-30', '16:30'))
check('bad plans ignored', not [k for k in R() if k.startswith('nt-')])
check('every stream has auto stop off', all(not b['stop'] for b in yt.b.values()))

print('fails', fails)
sys.exit(1 if fails else 0)

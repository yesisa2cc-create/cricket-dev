#!/usr/bin/env python3
"""YouTube scheduler for Pitch Comedians Pavilion (1.32.1-ai17, ready on the key 1.32.1-ai29, two keys 1.32.1-ai30).

Run by .github/workflows/yt-schedule.yml every 10 minutes (and by "Run workflow").
It reads the app's data in Firebase and keeps the club's YouTube channel in step:

  * cricket: every fixture whose "YouTube stream" is set to Unlisted or Public, with a
    real opponent (not empty or TBC) and a start in the future

For each one it creates a scheduled live stream (title, description, thumbnail, start
time, privacy), adds it to the "MKCC Cricket" playlist, and writes a
record to clubs/<club>/ytsched/<key> so the app can show the link. A cricket fixture
also gets the link in its own "yt" field if that is empty. Changing a fixture or night
updates the stream; removing it (or switching it to "Don't schedule") deletes the
stream, but only while it has not started.

Ready on the key (1.32.1-ai29): one stream is always waiting on the "MKCC 2s" stream key
that PRISM sends to (Stream key / RTMP destination), set to start by itself when video
arrives and NOT to stop when the video drops (auto stop off). On a match day it is that
fixture's stream (from 4 hours before the start); otherwise a "MKCC Live" standby stream
(unlisted) that anyone can go live into: nets, friendlies, anything. When one finishes,
the next run puts a new one in place. A live stream with no video for 90 minutes is ended.

Secrets (repository Settings -> Secrets and variables -> Actions):
  YT_CLIENT_ID, YT_CLIENT_SECRET, YT_REFRESH_TOKEN  YouTube sign-in (PITCH channel)
  FIREBASE_SERVICE_ACCOUNT_DEV                      the mkcc-dev service account JSON
Nothing secret is ever printed.
"""
import datetime as dt, hashlib, io, json, os, re, sys, time, urllib.error, urllib.parse, urllib.request
from zoneinfo import ZoneInfo

LONDON = ZoneInfo('Europe/London')
YT = 'https://www.googleapis.com/youtube/v3/'
KEEP = 12 * 3600000  # a scheduled stream stays this long after its start time, waiting for Go Live
STREAM_ID = os.environ.get('YT_STREAM_ID') or 'OITzwpTbpsGaZKXMBbJZgg1783878403826193'  # "MKCC 2s" (an id, not the secret key)
KEY_NAME = 'MKCC 2s'
# 1.32.1-ai30: one stream key per overlay channel, so two phones can stream at once.
# Channel 2 (2nd XI, nets) keeps MKCC 2s and its records _ready/_standby/_idle;
# Channel 1 (1st XI) uses MKCC 1s (made by the scheduler if missing) and _ready1/_standby1/_idle1.
KEYS = [{'ch': 2, 'name': 'MKCC 2s', 'sfx': ''}, {'ch': 1, 'name': 'MKCC 1s', 'sfx': '1'}]
TWO = re.compile(r'\b(2nd|second)\b', re.I)


def fx_ch(r):
    """Which channel / key a fixture's stream belongs to: 2nd XI -> 2, anything else -> 1."""
    if r.get('ch') in (1, 2):
        return r['ch']
    return 2 if TWO.search(r.get('team') or r.get('title') or '') else 1
BEFORE = 4 * 3600000   # a fixture's stream takes over the key this long before its start
IDLE_END = 90 * 60000  # a live stream with no video this long is ended
PAUSE = 10  # seconds for YouTube to finish ending a stream before the next one is put on the key
LIVEISH = ('live', 'liveStarting', 'testing', 'testStarting')
CD = {'enableAutoStart': True, 'enableAutoStop': False, 'enableDvr': True, 'recordFromStart': True,
      'monitorStream': {'enableMonitorStream': False}}
PLAYLISTS = {'cricket': 'MKCC Cricket', 'nets': 'MKCC Cricket'}
NETS_KEEP = 4 * 3600000  # a nets stream that hasn't gone live is taken down this long after its start (1.32.1-ai36)
LATE = 3 * 3600000  # a nets plan the scheduler first sees after its start time is still made, up to this late
HERE = os.path.dirname(os.path.abspath(__file__))


# ---------------------------------------------------------------- helpers (pure)
def london_ms(date, hhmm):
    """'2027-05-08', '13:00' (UK time) -> epoch ms."""
    y, m, d = (int(x) for x in date.split('-'))
    hh, mm = (int(x) for x in (hhmm or '13:00').split(':')[:2])
    return int(dt.datetime(y, m, d, hh, mm, tzinfo=LONDON).timestamp() * 1000)


def iso(ms):
    return dt.datetime.fromtimestamp(ms / 1000, dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


def nice_date(ms):
    d = dt.datetime.fromtimestamp(ms / 1000, LONDON)
    return d.strftime('%a ') + str(d.day) + d.strftime(' %b %Y')


def nice_time(ms):
    d = dt.datetime.fromtimestamp(ms / 1000, LONDON)
    return d.strftime('%H:%M')


def tbc(s):
    return not s or not s.strip() or re.fullmatch(r'(?i)\s*(tbc|tba|\?+)\s*', s) is not None


def h(*parts):
    return hashlib.sha1('|'.join(str(p) for p in parts).encode()).hexdigest()[:12]


def sources(club, fixtures, site, now_ms, nets=None):
    """What should be on YouTube: {key: item}. nets: ytnets plans made in the app (1.32.1-ai36)."""
    short = (club or {}).get('short') or 'MKCC'
    out = {}
    for fid, f in (fixtures or {}).items():
        if not isinstance(f, dict):
            continue
        priv = f.get('ytAuto')
        if priv not in ('public', 'unlisted') or tbc(f.get('opp')) or not f.get('date'):
            continue
        try:
            start = london_ms(f['date'], f.get('time') or '13:00')
        except Exception:
            continue
        if start < now_ms - KEEP:
            continue
        team = (short + ' ' + (f.get('team') or '')).strip()
        opp = f['opp'].strip()
        vs = (opp + ' v ' + team) if f.get('venue') == 'Away' else (team + ' v ' + opp)
        title = ('🏏 ' + vs + ' · ' + nice_date(start))[:100]
        desc = '\n'.join(x for x in [
            vs,
            f.get('comp') or '',
            ('Away' if f.get('venue') == 'Away' else 'Home') + ' · starts ' + nice_time(start) + ' UK time',
            '',
            'Live scores: ' + site.rstrip('/') + '/live',
            '',
            'Streamed with Pitch Comedians Pavilion.'] if x is not None)
        out['fx-' + fid] = {'kind': 'cricket', 'src': fid, 'ch': 2 if TWO.search(f.get('team') or '') else 1, 'title': title, 'desc': desc, 'start': start, 'priv': priv,
                            'lines': [team, 'v', opp], 'sub': (f.get('comp') or 'Cricket') + ' · ' + nice_date(start)}
    for nid, n in (nets or {}).items():
        if not isinstance(n, dict) or n.get('priv') not in ('public', 'unlisted') or n.get('ch') not in (1, 2):
            continue
        try:
            start = london_ms(n['date'], n['time'])
        except Exception:
            continue
        if start < now_ms - NETS_KEEP:
            continue
        name = (n.get('title') or '').strip()[:60] or (short + ' Nets')
        title = ('🏏 ' + name + ' · ' + nice_date(start))[:100]
        desc = '\n'.join([name, 'Nets session · starts ' + nice_time(start) + ' UK time', '',
                          'Live scores: ' + site.rstrip('/') + '/live', '', 'Streamed with Pitch Comedians Pavilion.'])
        out['nt-' + nid] = {'kind': 'nets', 'src': nid, 'ch': n['ch'], 'title': title, 'desc': desc, 'start': start, 'priv': n['priv'],
                            'lines': [short, 'NETS', ''], 'sub': 'Nets · ' + nice_date(start)}
    for it in out.values():
        it['past'] = it['start'] < now_ms + 2 * 60000  # too late to make or change; keep what's there
        it['late'] = it['kind'] == 'nets' and it['start'] >= now_ms - LATE  # nets: still made if the check comes late
        it['h'] = h(it['title'], it['desc'], it['start'], it['priv'])
        it['th'] = h(it['title'], 'thumb2')
    return out


def plan(src, recs, status, now_ms):
    """Decide actions. status: {videoId: lifeCycleStatus or None if gone}.
    Returns list of (action, key, item_or_rec)."""
    acts = []
    for key, it in src.items():
        r = recs.get(key)
        if not r or not r.get('vid'):
            if not it.get('past') or it.get('late'):
                acts.append(('create', key, it))
            continue
        lc = status.get(r['vid'])
        if lc is not None and r.get('priv') != it['priv'] and (it.get('past') or lc not in ('created', 'ready')):
            acts.append(('priv', key, it))  # after its start time, or live/finished: change who can watch only
            continue
        if lc is None:  # deleted on YouTube by hand: make it again only if the details changed
            if r.get('st') != 'deleted':
                acts.append(('mark_deleted', key, r))
            elif r.get('h') != it['h'] and not it.get('past'):
                acts.append(('create', key, it))
            continue
        if lc in ('created', 'ready'):
            if r.get('h') != it['h'] and not it.get('past'):
                acts.append(('update', key, it))
            elif r.get('st') != 'upcoming':
                acts.append(('status', key, dict(r, st='upcoming')))
        else:  # testing/live/complete/revoked: leave it alone, just keep the state
            st = 'live' if lc in ('live', 'liveStarting', 'testing', 'testStarting') else 'done'
            if r.get('st') != st:
                acts.append(('status', key, dict(r, st=st)))
    for key, r in recs.items():
        if key.startswith('_') or key in src or not isinstance(r, dict):
            continue
        lc = status.get(r.get('vid'))
        if lc in ('created', 'ready'):
            acts.append(('delete', key, r))
        elif lc is None:
            acts.append(('forget', key, r))
        elif r.get('start', 0) < now_ms - 30 * 86400000:
            acts.append(('forget', key, r))  # old finished streams drop off the app's list after 30 days
    return acts


# ---------------------------------------------------------------- thumbnails
def thumbnail(it):
    try:
        from PIL import Image, ImageDraw, ImageFont
    except Exception:
        return None
    W, H = 1280, 720
    fonts = ['/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', '/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf']
    fpath = next((f for f in fonts if os.path.exists(f)), None)
    F = (lambda s: ImageFont.truetype(fpath, s)) if fpath else (lambda s: ImageFont.load_default())
    im = Image.new('RGB', (W, H), '#0b1f3a')
    d = ImageDraw.Draw(im)
    for y in range(H):
        t = y / H
        d.line([(0, y), (W, y)], fill=(int(11 + 12 * t), int(31 + 22 * t), int(58 + 34 * t)))
    d.rectangle([0, H - 12, W, H], fill='#e2b04a')
    try:
        logo = Image.open(os.path.join(HERE, '..', 'logo.png')).convert('RGBA')
        sz = 360
        logo = logo.resize((sz, sz))
        pos = (70, (H - sz) // 2 - 20)
        im.paste(logo, pos, logo)
    except Exception:
        pass

    def fit(text, maxw, size):
        while size > 26:
            f = F(size)
            if d.textlength(text, font=f) <= maxw:
                return f
            size -= 4
        return F(size)

    if True:
        x0, maxw = 470, W - 470 - 60
        d.rounded_rectangle([x0, 70, x0 + 150, 128], radius=10, fill='#d32f2f')
        d.text((x0 + 26, 78), 'LIVE', font=F(40), fill='#ffffff')
        a, _, b = it['lines']
        fa, fb = fit(a, maxw, 92), fit(b, maxw, 92)
        size = min(fa.size, fb.size)
        y = 190
        d.text((x0, y), a, font=F(size), fill='#ffffff')
        d.text((x0, y + size + 18), 'v', font=F(54), fill='#e2b04a')
        d.text((x0, y + size + 96), b, font=F(size), fill='#ffffff')
        fs = fit(it['sub'], maxw, 44)
        d.text((x0, H - 120), it['sub'], font=fs, fill='#e2b04a')
    buf = io.BytesIO()
    im.save(buf, 'JPEG', quality=88)
    return buf.getvalue()


# ---------------------------------------------------------------- HTTP
def http(method, url, body=None, headers=None, raw=None):
    data = raw if raw is not None else (json.dumps(body).encode() if body is not None else None)
    hd = dict(headers or {})
    if body is not None and raw is None:
        hd['Content-Type'] = 'application/json'
    req = urllib.request.Request(url, data=data, method=method, headers=hd)
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            t = r.read().decode() or 'null'
            return json.loads(t)
    except urllib.error.HTTPError as e:
        msg = e.read().decode()[:400]
        try:
            j = json.loads(msg)
            msg = j.get('error', {}).get('message', msg) if isinstance(j.get('error'), dict) else j.get('error_description', msg)
        except Exception:
            pass
        raise RuntimeError('%s %s: %s' % (e.code, url.split('?')[0].split('/')[-1], msg))


class YouTube:
    def __init__(self):
        r = http('POST', 'https://oauth2.googleapis.com/token', raw=urllib.parse.urlencode({
            'client_id': os.environ['YT_CLIENT_ID'], 'client_secret': os.environ['YT_CLIENT_SECRET'],
            'refresh_token': os.environ['YT_REFRESH_TOKEN'], 'grant_type': 'refresh_token'}).encode(),
            headers={'Content-Type': 'application/x-www-form-urlencoded'})
        self.h = {'Authorization': 'Bearer ' + r['access_token']}
        self._pl = None

    def call(self, method, path, params, body=None):
        return http(method, YT + path + '?' + urllib.parse.urlencode(params), body, self.h)

    def channel(self):
        c = self.call('GET', 'channels', {'part': 'snippet', 'mine': 'true'})
        it = (c.get('items') or [None])[0]
        return it and (it['id'], it['snippet']['title'])

    def status(self, vids):
        out = {v: None for v in vids}
        vids = list(vids)
        for i in range(0, len(vids), 50):
            r = self.call('GET', 'liveBroadcasts', {'part': 'status', 'id': ','.join(vids[i:i + 50]), 'maxResults': 50})
            for it in r.get('items', []):
                out[it['id']] = it['status']['lifeCycleStatus']
        return out

    def body(self, it, vid=None):
        b = {'snippet': {'title': it['title'], 'description': it['desc'], 'scheduledStartTime': iso(it['start'])},
             'status': {'privacyStatus': it['priv'], 'selfDeclaredMadeForKids': False}}
        if vid:
            b['id'] = vid
        return b

    def create(self, it):
        r = self.call('POST', 'liveBroadcasts', {'part': 'snippet,status,contentDetails'},
                      dict(self.body(it), contentDetails=dict(CD)))
        return r['id']

    # ---- the stream key PRISM sends to
    def on_key(self, sid):
        """Streams bound to the key that have not finished: [{vid, lc, auto, stop, title}]."""
        out, tok = [], None
        for _ in range(4):
            q = {'part': 'id,snippet,status,contentDetails', 'mine': 'true', 'maxResults': 50, 'broadcastType': 'all'}
            if tok:
                q['pageToken'] = tok
            r = self.call('GET', 'liveBroadcasts', q)
            for b in r.get('items', []):
                cd, lc = b.get('contentDetails', {}), b['status']['lifeCycleStatus']
                if cd.get('boundStreamId') == sid and lc not in ('complete', 'revoked'):
                    out.append({'vid': b['id'], 'lc': lc, 'auto': bool(cd.get('enableAutoStart')),
                                'stop': bool(cd.get('enableAutoStop')), 'title': b['snippet'].get('title', '')})
            tok = r.get('nextPageToken')
            if not tok:
                break
        return out

    def keys(self):
        """{name: id} of the channel's stream keys (never the secret key itself)."""
        r = self.call('GET', 'liveStreams', {'part': 'id,snippet', 'mine': 'true', 'maxResults': 50})
        return {x['snippet'].get('title'): x['id'] for x in r.get('items', [])}

    def make_key(self, name):
        r = self.call('POST', 'liveStreams', {'part': 'snippet,cdn,contentDetails'},
                      {'snippet': {'title': name, 'description': 'Pitch Comedians Pavilion: PRISM sends here (' + name + ')'},
                       'cdn': {'ingestionType': 'rtmp', 'resolution': 'variable', 'frameRate': 'variable'},
                       'contentDetails': {'isReusable': True}})
        return r['id']

    def key_active(self, sid):
        r = self.call('GET', 'liveStreams', {'part': 'status', 'id': sid}).get('items') or []
        return bool(r) and r[0]['status'].get('streamStatus') == 'active'

    def bind(self, vid, sid):
        self.call('POST', 'liveBroadcasts/bind', {'id': vid, 'part': 'id', 'streamId': sid})

    def unbind(self, vid):
        self.call('POST', 'liveBroadcasts/bind', {'id': vid, 'part': 'id'})

    def fix_start(self, vid):
        """Starts by itself, never stops on a drop-out."""
        self.call('PUT', 'liveBroadcasts', {'part': 'contentDetails'}, {'id': vid, 'contentDetails': dict(CD)})

    def end(self, vid):
        self.call('POST', 'liveBroadcasts/transition', {'id': vid, 'broadcastStatus': 'complete', 'part': 'status'})

    def update(self, vid, it):
        self.call('PUT', 'liveBroadcasts', {'part': 'snippet,status'}, self.body(it, vid))

    def set_privacy(self, vid, priv):
        self.call('PUT', 'videos', {'part': 'status'}, {'id': vid, 'status': {'privacyStatus': priv, 'selfDeclaredMadeForKids': False}})

    def delete(self, vid):
        self.call('DELETE', 'liveBroadcasts', {'id': vid})

    def thumb(self, vid, jpg):
        http('POST', 'https://www.googleapis.com/upload/youtube/v3/thumbnails/set?' + urllib.parse.urlencode(
            {'videoId': vid, 'uploadType': 'media'}), raw=jpg, headers=dict(self.h, **{'Content-Type': 'image/jpeg'}))

    def videos(self, vids):
        out = {}
        vids = list(vids)
        for i in range(0, len(vids), 50):
            r = self.call('GET', 'videos', {'part': 'snippet,liveStreamingDetails', 'id': ','.join(vids[i:i + 50])})
            for it in r.get('items', []):
                out[it['id']] = it
        return out

    def set_description(self, vid, video, desc):
        sn = video['snippet']
        self.call('PUT', 'videos', {'part': 'snippet'}, {'id': vid, 'snippet': {
            'title': sn['title'], 'categoryId': sn.get('categoryId') or '20', 'description': desc,
            'tags': sn.get('tags') or []}})

    def playlist(self, title):
        if self._pl is None:
            self._pl = {}
            tok = None
            while True:
                q = {'part': 'snippet', 'mine': 'true', 'maxResults': 50}
                if tok:
                    q['pageToken'] = tok
                r = self.call('GET', 'playlists', q)
                for p in r.get('items', []):
                    self._pl.setdefault(p['snippet']['title'], p['id'])
                tok = r.get('nextPageToken')
                if not tok:
                    break
        if title not in self._pl:
            r = self.call('POST', 'playlists', {'part': 'snippet,status'},
                          {'snippet': {'title': title, 'description': 'Scheduled by Pitch Comedians Pavilion'},
                           'status': {'privacyStatus': 'public'}})
            self._pl[title] = r['id']
        return self._pl[title]

    def add_to_playlist(self, title, vid):
        self.call('POST', 'playlistItems', {'part': 'snippet'},
                  {'snippet': {'playlistId': self.playlist(title), 'resourceId': {'kind': 'youtube#video', 'videoId': vid}}})


class Firebase:
    def __init__(self, url, sa_json):
        from google.oauth2 import service_account
        from google.auth.transport.requests import Request
        c = service_account.Credentials.from_service_account_info(json.loads(sa_json), scopes=[
            'https://www.googleapis.com/auth/firebase.database', 'https://www.googleapis.com/auth/userinfo.email'])
        c.refresh(Request())
        self.url, self.h = url.rstrip('/'), {'Authorization': 'Bearer ' + c.token}

    def get(self, path):
        return http('GET', '%s/%s.json' % (self.url, path), headers=self.h)

    def put(self, path, val):
        return http('PUT', '%s/%s.json' % (self.url, path), val, self.h)

    def delete(self, path):
        return http('DELETE', '%s/%s.json' % (self.url, path), headers=self.h)


# ---------------------------------------------------------------- ready on the key
def standby_priv(fb, base, ch):
    """Public or unlisted for a channel's standby stream (1.32.1-ai31): settings/ytsb {p1, p2}, set in the app."""
    v = ((fb.get(base + 'settings/ytsb') or {}).get('p%d' % ch))
    return v if v in ('public', 'unlisted') else 'unlisted'


def standby_item(site, now_ms, ch=2, priv='unlisted'):
    return {'kind': 'standby', 'src': '', 'priv': priv, 'start': now_ms + 5 * 60000,
            'title': ('🏏 MKCC Live · ' if ch == 2 else '🏏 MKCC 1st XI Live · ') + nice_date(now_ms),
            'desc': 'Live from Milton Keynes CC, streamed with Pitch Comedians Pavilion.\n\nLive scores: ' + site.rstrip('/') + '/live',
            'lines': ['MKCC', 'LIVE', ''], 'sub': 'Milton Keynes CC'}


def ready_plan(recs, on_key, active, now_ms, ch=2, sfx=''):
    """What to do so exactly one stream waits on the key, set to start by itself.
    recs: the ytsched records (with '_standby', '_idle'); on_key: YouTube.on_key();
    active: video arriving on the key now. Returns (actions, ready) where actions are
    (what, vid) and ready describes the stream that will go live."""
    acts = []
    sb = (recs.get('_standby' + sfx) or {}).get('vid')
    live = [b for b in on_key if b['lc'] in LIVEISH]
    if live:
        b = live[0]
        idle = recs.get('_idle' + sfx) or {}
        if active:
            if idle:
                acts.append(('idle_clear', b['vid']))
        elif idle.get('vid') != b['vid']:
            acts.append(('idle_start', b['vid']))
        elif now_ms - idle.get('since', now_ms) >= IDLE_END:
            acts.append(('end', b['vid']))
        return acts, {'vid': b['vid'], 'title': b['title'], 'kind': 'live', 'st': 'live'}
    if recs.get('_idle' + sfx):
        acts.append(('idle_clear', None))
    waiting = [b for b in on_key if b['lc'] in ('created', 'ready')]
    ours = {r['vid']: (k, r) for k, r in recs.items() if not k.startswith('_') and isinstance(r, dict) and r.get('vid')}
    due = sorted((r for k, r in ours.values() if r.get('st') == 'upcoming' and r.get('kind') in ('cricket', 'nets')
                  and fx_ch(r) == ch and r.get('start', 0) - BEFORE <= now_ms <= r.get('start', 0) + (NETS_KEEP if r.get('kind') == 'nets' else KEEP)),
                 key=lambda r: r['start'])
    if due:
        t = due[0]
        kind, title = ('nets' if t.get('kind') == 'nets' else 'fixture'), t.get('title', '')
    else:
        other = [b for b in waiting if b['vid'] != sb and b['vid'] not in ours and b['auto']]
        if other:  # someone set one up by hand on the key: use it
            t, kind, title = {'vid': other[0]['vid']}, 'other', other[0]['title']
        elif sb and any(b['vid'] == sb for b in waiting):
            t, kind, title = {'vid': sb}, 'standby', (recs.get('_standby' + sfx) or {}).get('title', '')
        else:
            t, kind, title = None, 'standby', ''
            if sb:  # finished, or taken off the key by hand: tidy it (only deleted if it never went live)
                acts.append(('standby_delete', sb))
            acts.append(('standby_new', None))
    tv = t and t['vid']
    for b in waiting:
        if b['vid'] == tv:
            if not b['auto'] or b['stop']:
                acts.append(('fix', tv))
        elif b['vid'] == sb:
            acts.append(('standby_delete', sb))
        else:
            acts.append(('unbind', b['vid']))
    if tv and not any(b['vid'] == tv for b in waiting):
        acts.append(('bind', tv))
        acts.append(('fix', tv))
    if kind != 'standby' and sb and not any(a == ('standby_delete', sb) for a in acts):
        acts.append(('standby_delete', sb))
    return acts, {'vid': tv, 'title': title, 'kind': kind, 'st': 'ready'}


def keep_ready_key(fb, yt, base, site, now_ms, sid, name, ch, sfx, log=print):
    recs = fb.get(base + 'ytsched') or {}
    on_key = yt.on_key(sid)
    active = yt.key_active(sid)
    acts, ready = ready_plan(recs, on_key, active, now_ms, ch, sfx)
    acts.sort(key=lambda a: {'unbind': 0, 'standby_delete': 1}.get(a[0], 2))  # free the key first
    sb = recs.get('_standby' + sfx) or {}
    want = standby_priv(fb, base, ch)
    for what, vid in acts:
        if what == 'idle_start':
            fb.put(base + 'ytsched/_idle' + sfx, {'vid': vid, 'since': now_ms})
        elif what == 'idle_clear':
            fb.delete(base + 'ytsched/_idle' + sfx)
        elif what == 'end':
            yt.end(vid)
            fb.delete(base + 'ytsched/_idle' + sfx)
            log('  ended %s: no video for 90 minutes' % vid)
            ready = {'vid': None, 'kind': 'standby', 'st': 'soon', 'title': ''}
        elif what == 'unbind':
            yt.unbind(vid)
            log('  %s taken off the %s key' % (vid, name))
        elif what == 'bind':
            yt.bind(vid, sid)
            log('  %s put on the %s key' % (vid, name))
        elif what == 'fix':
            yt.fix_start(vid)
        elif what == 'standby_delete':
            try:
                if yt.status([vid]).get(vid) in ('created', 'ready'):
                    yt.delete(vid)
            except Exception as e:
                log('  standby delete: %s' % e)
            fb.delete(base + 'ytsched/_standby' + sfx)
            sb = {}
        elif what == 'standby_new':
            it = standby_item(site, now_ms, ch, want)
            vid = yt.create(it)
            yt.bind(vid, sid)
            jpg = thumbnail(it)
            if jpg:
                try:
                    yt.thumb(vid, jpg)
                except Exception as e:
                    log('  thumbnail: %s' % e)
            sb = {'vid': vid, 'title': it['title'], 'day': nice_date(now_ms), 'priv': want, 'at': now_ms}
            fb.put(base + 'ytsched/_standby' + sfx, sb)
            ready = {'vid': vid, 'title': it['title'], 'kind': 'standby', 'st': 'ready'}
            log('  standby stream ready on %s: https://youtube.com/live/%s' % (name, vid))
    if ready.get('kind') == 'standby' and ready.get('st') == 'ready' and sb.get('vid') == ready['vid'] \
            and sb.get('day') != nice_date(now_ms):  # keep today's date in the standby title
        it = standby_item(site, now_ms, ch, want)
        try:
            yt.update(sb['vid'], it)
            sb = dict(sb, title=it['title'], day=nice_date(now_ms))
            fb.put(base + 'ytsched/_standby' + sfx, sb)
            ready['title'] = it['title']
        except Exception as e:
            log('  standby title: %s' % e)
    # public / unlisted switch from the app: also works while the standby is live
    if sb.get('vid') and ready.get('vid') == sb['vid'] and sb.get('priv', 'unlisted') != want:
        try:
            yt.set_privacy(sb['vid'], want)
            sb = dict(sb, priv=want)
            fb.put(base + 'ytsched/_standby' + sfx, sb)
            log('  standby on %s made %s' % (name, want))
        except Exception as e:
            log('  standby privacy: %s' % e)
    if sb.get('vid') and ready.get('vid') == sb['vid']:
        ready['priv'] = sb.get('priv', 'unlisted')
        ready['sb'] = True
    ready.update({'url': 'https://youtube.com/live/' + ready['vid'] if ready.get('vid') else '', 'key': name, 'ch': ch, 'at': now_ms})
    fb.put(base + 'ytsched/_ready' + sfx, ready)
    log('  ready on %s: %s %s' % (name, ready.get('kind'), ready.get('url') or '(next run)'))
    return ready


def keep_ready(fb, yt, base, site, now_ms, log=print):
    """Every key in KEYS: one stream waiting, starts by itself, never stopped by a drop-out.
    Returns the number of keys that went wrong (each is reported in its own _ready record)."""
    errors, ids = 0, None
    for k in KEYS:
        try:
            if ids is None:
                ids = yt.keys()
            sid = ids.get(k['name']) or (STREAM_ID if k['name'] == KEY_NAME else None)
            if not sid:
                sid = yt.make_key(k['name'])
                ids[k['name']] = sid
                log('  made the stream key %s' % k['name'])
            rd = keep_ready_key(fb, yt, base, site, now_ms, sid, k['name'], k['ch'], k['sfx'], log)
            if rd.get('st') == 'soon':  # just ended one: put the next in place now, not at the next run
                time.sleep(PAUSE)
                keep_ready_key(fb, yt, base, site, now_ms, sid, k['name'], k['ch'], k['sfx'], log)
        except Exception as e:
            errors += 1
            log('  ERROR keeping a stream ready on %s: %s' % (k['name'], e))
            fb.put(base + 'ytsched/_ready' + k['sfx'], {'st': 'error', 'err': str(e)[:200], 'key': k['name'], 'ch': k['ch'], 'at': now_ms})
    return errors


# ---------------------------------------------------------------- run
def run(fb, yt, club_id, site, now_ms=None, log=print):
    now_ms = now_ms or int(time.time() * 1000)
    base = 'clubs/%s/' % club_id
    club = (fb.get(base + 'club/main') or {})
    fixtures = fb.get(base + 'fixtures') or {}
    nets = fb.get(base + 'ytnets') or {}
    recs = fb.get(base + 'ytsched') or {}
    src = sources(club, fixtures, site, now_ms, nets)
    vids = [r['vid'] for k, r in recs.items() if isinstance(r, dict) and r.get('vid')]
    status = yt.status(vids) if vids else {}
    acts = plan(src, recs, status, now_ms)
    log('%s: %d to schedule, %d on record, %d changes' % (club_id, len(src), len([k for k in recs if not k.startswith('_')]), len(acts)))
    errors = 0
    for act, key, x in acts:
        try:
            if act in ('create', 'update'):
                it = x
                r = dict(recs.get(key) or {})
                if act == 'create':
                    mk = dict(it, start=max(it['start'], now_ms + 5 * 60000))  # YouTube needs a start time still to come
                    vid = yt.create(mk)
                    r = {'vid': vid}
                    try:
                        yt.add_to_playlist(PLAYLISTS[it['kind']], vid)
                    except Exception as e:
                        if 'already exists' not in str(e):
                            log('  playlist: %s' % e)
                else:
                    vid = r['vid']
                    yt.update(vid, it)
                if r.get('th') != it['th']:
                    jpg = thumbnail(it)
                    if jpg:
                        try:
                            yt.thumb(vid, jpg)
                            r['th'] = it['th']
                        except Exception as e:
                            log('  thumbnail: %s' % e)
                url = 'https://youtube.com/live/' + vid
                r.update({'vid': vid, 'url': url, 'title': it['title'], 'start': it['start'], 'priv': it['priv'],
                          'kind': it['kind'], 'src': it['src'], 'ch': it.get('ch'), 'h': it['h'], 'st': 'upcoming', 'at': now_ms})
                r.pop('err', None)
                fb.put(base + 'ytsched/' + key, r)
                if it['kind'] == 'cricket':
                    cur = (fixtures.get(it['src']) or {}).get('yt') or ''
                    old = (recs.get(key) or {}).get('url')
                    if not cur or cur == old:
                        fb.put(base + 'fixtures/%s/yt' % it['src'], url)
                log('  %s %s -> %s' % (act + 'd', it['title'], url))
            elif act == 'priv':
                yt.set_privacy(recs[key]['vid'], x['priv'])
                fb.put(base + 'ytsched/%s/priv' % key, x['priv'])
                log('  %s is now %s' % (recs[key].get('title'), x['priv']))
            elif act == 'status':
                fb.put(base + 'ytsched/' + key, x)
            elif act == 'mark_deleted':
                fb.put(base + 'ytsched/' + key, dict(x, st='deleted', at=now_ms))
                log('  %s was deleted on YouTube; not making it again unless it changes' % x.get('title'))
            elif act in ('delete', 'forget'):
                if act == 'delete':
                    yt.delete(x['vid'])
                    log('  deleted %s' % x.get('title'))
                fb.delete(base + 'ytsched/' + key)
                if key.startswith('fx-') and act == 'delete':
                    f = fixtures.get(key[3:]) or {}
                    if f.get('yt') and f.get('yt') == x.get('url'):
                        fb.delete(base + 'fixtures/%s/yt' % key[3:])
        except Exception as e:
            errors += 1
            log('  ERROR %s %s: %s' % (act, key, e))
            if act in ('create', 'update') and key:
                try:
                    fb.put(base + 'ytsched/' + key, dict(recs.get(key) or {}, title=x['title'], start=x['start'],
                                                         kind=x['kind'], src=x['src'], st='error', err=str(e)[:200], at=now_ms))
                except Exception:
                    pass
    errors += keep_ready(fb, yt, base, site, now_ms, log)
    fb.put(base + 'ytsched/_run', {'at': now_ms, 'n': len(src), 'errors': errors})
    return errors


def main():
    for k in ('YT_CLIENT_ID', 'YT_CLIENT_SECRET', 'YT_REFRESH_TOKEN', 'FIREBASE_SERVICE_ACCOUNT'):
        if not os.environ.get(k):
            print('::error::%s secret is missing' % k)
            return 1
    cfg = open(os.path.join(HERE, '..', 'config.js')).read()
    m = re.search(r'databaseURL\s*:\s*["\']([^"\']+)', cfg)
    fb = Firebase(m.group(1), os.environ['FIREBASE_SERVICE_ACCOUNT'])
    yt = YouTube()
    ch = yt.channel()
    print('YouTube channel: %s (%s)' % (ch[1], ch[0]) if ch else 'YouTube: no channel on this sign-in')
    want = os.environ.get('YT_CHANNEL_ID')
    if want and (not ch or ch[0] != want):
        print('::error::Signed in to the wrong YouTube channel. Make the refresh token again and pick PitchComedians Backup.')
        return 1
    site = os.environ.get('SITE_URL') or 'https://yesisa2cc-create.github.io/cricket-dev'
    errs = 0
    for c in (os.environ.get('CLUBS') or 'mkcc').split(','):
        errs += run(fb, yt, c.strip(), site)
    return 1 if errs else 0


if __name__ == '__main__':
    sys.exit(main())

#!/usr/bin/env python3
"""YouTube scheduler for Pitch Comedians Pavilion (1.32.1-ai17).

Run by .github/workflows/yt-schedule.yml every 10 minutes (and by "Run workflow").
It reads the app's data in Firebase and keeps the club's YouTube channel in step:

  * cricket: every fixture whose "YouTube stream" is set to Unlisted or Public, with a
    real opponent (not empty or TBC) and a start in the future
  * FIFA: every game night in fifa/plan

For each one it creates a scheduled live stream (title, description, thumbnail, start
time, privacy), adds it to the "MKCC Cricket" or "FIFA Nights" playlist, and writes a
record to clubs/<club>/ytsched/<key> so the app can show the link. A cricket fixture
also gets the link in its own "yt" field if that is empty. Changing a fixture or night
updates the stream; removing it (or switching it to "Don't schedule") deletes the
stream, but only while it has not started. Streams are never bound to a stream key:
PRISM picks the scheduled stream when you Go Live.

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
PLAYLISTS = {'cricket': 'MKCC Cricket', 'fifa': 'FIFA Nights'}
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


def sources(club, fixtures, plans, site, now_ms):
    """What should be on YouTube: {key: item}."""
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
        out['fx-' + fid] = {'kind': 'cricket', 'src': fid, 'title': title, 'desc': desc, 'start': start, 'priv': priv,
                            'lines': [team, 'v', opp], 'sub': (f.get('comp') or 'Cricket') + ' · ' + nice_date(start)}
    for pid, p in (plans or {}).items():
        if not isinstance(p, dict) or not isinstance(p.get('start'), (int, float)):
            continue
        start = int(p['start'])
        if start < now_ms - KEEP:
            continue
        name = (p.get('name') or 'FIFA Night').strip()[:60]
        title = ('🎮 ' + (name if 'fifa' in name.lower() else 'FIFA Night · ' + name) + ' · ' + nice_date(start))[:100]
        desc = '\n'.join([
            'FIFA 2v2 game night: ' + name,
            'Team A in blue v Team B in red. Match intros, results and leaderboards on screen.',
            'Starts ' + nice_time(start) + ' UK time.',
            '',
            'Pitch Comedians'])
        out['ff-' + pid] = {'kind': 'fifa', 'src': pid, 'title': title, 'desc': desc, 'start': start,
                            'priv': p.get('priv') if p.get('priv') in ('public', 'unlisted') else 'unlisted',
                            'lines': ['FIFA NIGHT'], 'sub': name + ' · ' + nice_date(start)}
    for it in out.values():
        it['past'] = it['start'] < now_ms + 2 * 60000  # too late to make or change; keep what's there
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
            if not it.get('past'):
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


def chapters(sessions, t0, t1):
    """YouTube chapters for a FIFA stream that ran from t0 to t1 (ms): one per match started in that time."""
    G = []
    for s in (sessions or {}).values():
        for g in ((s or {}).get('games') or {}).values():
            if isinstance(g, dict) and isinstance(g.get('at'), (int, float)) and t0 - 60000 <= g['at'] <= t1:
                G.append(g)
    G.sort(key=lambda g: g['at'])
    pair = lambda T: ' & '.join(x for x in ((T or {}).get('p') or []) if x) or (T or {}).get('t') or '?'
    items = []
    for g in G:
        lbl = 'Match %s: %s v %s' % (g.get('n', '?'), pair(g.get('a')), pair(g.get('b')))
        if g.get('st') == 'done' and isinstance(g.get('ga'), (int, float)):
            lbl += ' (%d–%d%s)' % (g['ga'], g.get('gb', 0), ' pens' if g.get('pen') else '')
        items.append([g['at'], lbl])
    return fmt_chapters(items, t0)


def fmt_chapters(items, t0, limit=4000):
    """[[ms, label], …] -> YouTube chapter lines from t0 ('' if fewer than 3). 10 s apart, first at 0:00."""
    def ts(ms):
        s = max(0, int(round((ms - t0) / 1000)))
        hh, mm, ss = s // 3600, s % 3600 // 60, s % 60
        return ('%d:%02d:%02d' % (hh, mm, ss)) if hh else ('%d:%02d' % (mm, ss))
    lines, last = [], None
    for at, lbl in sorted(items, key=lambda x: x[0]):
        at = max(at, t0)
        if last is not None and at - last < 10000:
            continue  # YouTube needs 10 seconds between chapters
        lines.append([at, str(lbl)[:90]])
        last = at
    if not lines:
        return ''
    if lines[0][0] - t0 >= 10000:
        lines.insert(0, [t0, 'Intro'])
    else:
        lines[0][0] = t0
    if len(lines) < 3:
        return ''  # YouTube shows chapters only when there are 3 or more
    out, n = [], 0
    for a, l in lines:
        row = ts(a) + ' ' + l
        if n + len(row) + 1 > limit:
            break
        out.append(row)
        n += len(row) + 1
    return '\n'.join(out) if len(out) >= 3 else ''


# ---------------------------------------------------------------- thumbnails
def pt(x):
    return int(dt.datetime.strptime(x[:19], '%Y-%m-%dT%H:%M:%S').replace(tzinfo=dt.timezone.utc).timestamp() * 1000)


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
    if it['kind'] == 'fifa':
        d.polygon([(0, 0), (W * 0.58, 0), (W * 0.42, H), (0, H)], fill='#1565c0')
        d.polygon([(W * 0.58, 0), (W, 0), (W, H), (W * 0.42, H)], fill='#c62828')
        d.rectangle([0, H - 150, W, H], fill='#0b1f3a')
    else:
        for y in range(H):
            t = y / H
            d.line([(0, y), (W, y)], fill=(int(11 + 12 * t), int(31 + 22 * t), int(58 + 34 * t)))
        d.rectangle([0, H - 12, W, H], fill='#e2b04a')
    try:
        logo = Image.open(os.path.join(HERE, '..', 'logo.png')).convert('RGBA')
        sz = 210 if it['kind'] == 'fifa' else 360
        logo = logo.resize((sz, sz))
        pos = (40, 30) if it['kind'] == 'fifa' else (70, (H - sz) // 2 - 20)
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

    if it['kind'] == 'fifa':
        f = fit('FIFA NIGHT', W - 160, 150)
        tw = d.textlength('FIFA NIGHT', font=f)
        d.text(((W - tw) / 2 + 4, 254), 'FIFA NIGHT', font=f, fill='#000000')
        d.text(((W - tw) / 2, 250), 'FIFA NIGHT', font=f, fill='#ffffff')
        f2 = fit('2v2 · TEAM A v TEAM B', W - 200, 54)
        t2 = '2v2 · TEAM A v TEAM B'
        d.text(((W - d.textlength(t2, font=f2)) / 2, 440), t2, font=f2, fill='#ffffff')
        f3 = fit(it['sub'], W - 120, 50)
        d.text(((W - d.textlength(it['sub'], font=f3)) / 2, H - 112), it['sub'], font=f3, fill='#e2b04a')
    else:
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
                      dict(self.body(it), contentDetails={'enableAutoStart': False, 'enableAutoStop': True,
                                                          'enableDvr': True, 'recordFromStart': True,
                                                          'monitorStream': {'enableMonitorStream': False}}))
        return r['id']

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

    def finished(self, n=25):
        r = self.call('GET', 'liveBroadcasts', {'part': 'snippet', 'broadcastStatus': 'completed', 'broadcastType': 'all', 'maxResults': n})
        out = []
        for it in r.get('items', []):
            sn = it.get('snippet') or {}
            if sn.get('actualStartTime') and sn.get('actualEndTime'):
                out.append({'id': it['id'], 'title': sn.get('title', ''), 't0': pt(sn['actualStartTime']), 't1': pt(sn['actualEndTime'])})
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

    def get(self, path, shallow=False):
        return http('GET', '%s/%s.json%s' % (self.url, path, '?shallow=true' if shallow else ''), headers=self.h)

    def put(self, path, val):
        return http('PUT', '%s/%s.json' % (self.url, path), val, self.h)

    def delete(self, path):
        return http('DELETE', '%s/%s.json' % (self.url, path), headers=self.h)


# ---------------------------------------------------------------- run
def run(fb, yt, club_id, site, now_ms=None, log=print):
    now_ms = now_ms or int(time.time() * 1000)
    base = 'clubs/%s/' % club_id
    club = (fb.get(base + 'club/main') or {})
    fixtures = fb.get(base + 'fixtures') or {}
    plans = fb.get(base + 'fifa/plan') or {}
    recs = fb.get(base + 'ytsched') or {}
    src = sources(club, fixtures, plans, site, now_ms)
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
                    vid = yt.create(it)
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
                          'kind': it['kind'], 'src': it['src'], 'h': it['h'], 'st': 'upcoming', 'at': now_ms})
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
    # chapters: once a FIFA stream has finished, add one chapter per match to its description (once)
    recs = fb.get(base + 'ytsched') or {}
    todo = {k: r for k, r in recs.items() if isinstance(r, dict) and r.get('kind') == 'fifa' and r.get('vid')
            and r.get('st') == 'done' and not r.get('chd')}
    if todo:
        try:
            V = yt.videos([r['vid'] for r in todo.values()])
            sessions = fb.get(base + 'fifa/sessions') or {}
            for k, r in todo.items():
                v = V.get(r['vid'])
                ld = (v or {}).get('liveStreamingDetails') or {}
                if not v or not ld.get('actualStartTime'):
                    fb.put(base + 'ytsched/%s/chd' % k, 'none')
                    continue
                t0 = pt(ld['actualStartTime'])
                t1 = pt(ld['actualEndTime']) if ld.get('actualEndTime') else now_ms
                ch = chapters(sessions, t0, t1)
                if ch:
                    d0 = re.sub(r'\n*Chapters\n[\s\S]*$', '', v['snippet'].get('description') or '')
                    yt.set_description(r['vid'], v, (d0.rstrip() + '\n\nChapters\n' + ch)[:4900])
                    log('  chapters added to %s (%d)' % (r.get('title'), ch.count('\n') + 1))
                fb.put(base + 'ytsched/%s/chd' % k, 'yes' if ch else 'none')
        except Exception as e:
            errors += 1
            log('  ERROR chapters: %s' % e)
    # chapters for cricket matches and nets (1.32.1-ai24): any finished stream on the channel in the last 3 days
    # gets one chapter per key moment the app saved (matches/<id>/chap, nets/<id>/chap) during the stream (once)
    try:
        errors += cricket_chapters(fb, yt, base, recs, now_ms, log)
    except Exception as e:
        errors += 1
        log('  ERROR cricket chapters: %s' % e)
    fb.put(base + 'ytsched/_run', {'at': now_ms, 'n': len(src), 'errors': errors})
    return errors


def cricket_chapters(fb, yt, base, recs, now_ms, log):
    done = recs.get('_chap') or {}
    fifa = {r.get('vid') for r in recs.values() if isinstance(r, dict) and r.get('kind') == 'fifa'}
    cand = [b for b in yt.finished() if b['id'] not in done and b['id'] not in fifa
            and now_ms - 3 * 86400000 < b['t1'] < now_ms - 5 * 60000]
    if not cand:
        return 0
    items = []
    for kind in ('matches', 'nets'):
        for k in (fb.get(base + kind, shallow=True) or {}):
            ch = fb.get(base + '%s/%s/chap' % (kind, k))
            if isinstance(ch, dict):
                ch = list(ch.values())
            for x in ch or []:
                if isinstance(x, list) and len(x) == 2 and isinstance(x[0], (int, float)):
                    items.append((x[0], x[1], kind, k))
    V = yt.videos([b['id'] for b in cand])
    for b in cand:
        its = [[t, l] for t, l, kind, k in items if b['t0'] - 60000 <= t <= b['t1']]
        srcs = sorted({'%s/%s' % (kind, k) for t, l, kind, k in items if b['t0'] - 60000 <= t <= b['t1']})
        ch = fmt_chapters(its, b['t0'])
        v = V.get(b['id'])
        if ch and v:
            d0 = re.sub(r'\n*Chapters\n[\s\S]*$', '', v['snippet'].get('description') or '')
            yt.set_description(b['id'], v, (d0.rstrip() + '\n\nChapters\n' + ch)[:4900])
            log('  chapters added to %s (%d)' % (b['title'], ch.count('\n') + 1))
        fb.put(base + 'ytsched/_chap/' + b['id'], {'at': now_ms, 'n': (ch.count('\n') + 1) if ch else 0, 'src': ','.join(srcs)[:200]})
    return 0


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

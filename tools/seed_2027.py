"""One-off: add the 2027 placeholder fixtures (opponents TBC) to the mkcc-dev database. Skips any that exist."""
import datetime as dt, json, os, re, sys
sys.path.insert(0, os.path.dirname(__file__))
from yt_schedule import Firebase
cfg = open('config.js').read()
fb = Firebase(re.search(r'databaseURL\s*:\s*["\']([^"\']+)', cfg).group(1), os.environ['FIREBASE_SERVICE_ACCOUNT'])
B = 'clubs/mkcc/'
club = fb.get(B + 'club/main') or {}
teams = club.get('teams') or ['1st XI']
team = next((t for t in teams if '2nd' in t), teams[0])
print('club', club.get('short'), 'teams', teams, '-> using', team)
fx = fb.get(B + 'fixtures') or {}
print('fixtures already there:', len(fx))
days = [('2027-04-17', 'Pre-season friendly (date TBC)'), ('2027-04-24', 'Pre-season friendly'), ('2027-05-01', 'Pre-season friendly')]
d = dt.date(2027, 5, 8)
for i in range(18):
    days.append(((d + dt.timedelta(7 * i)).isoformat(), 'Cherwell League'))
n = 0
for date, comp in days:
    fid = 'tbc27-' + date[5:7] + date[8:]
    if fid in fx or any(isinstance(f, dict) and f.get('date') == date and f.get('team') == team for f in fx.values()):
        print('skip', date); continue
    fb.put(B + 'fixtures/' + fid, {'date': date, 'time': '13:00', 'team': team, 'venue': 'Home', 'opp': 'TBC', 'overs': 45, 'comp': comp})
    n += 1
print('added', n, 'placeholder fixtures')

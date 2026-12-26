"""Clear test data: remove old statistics too (1.32.1-ai39). Unticked: Play-Cricket starting figures
(members[].base) and career-card figures (cards/<id>/m) stay. Ticked (Master): both go, card photos stay,
old Analytics statistics (hist, oldstats) go. Ticked without being Master: hist stays and it says why."""
import asyncio, json, os, pathlib
from playwright.async_api import async_playwright
HERE = pathlib.Path(__file__).resolve().parent
U = (HERE / '_build' / 'index.html').as_uri()
CHROME = os.environ.get('CHROME', '/usr/bin/google-chrome')
os.chdir(HERE / '_build')
BASE = {'asOf': '2026-09-30', 'm': 40, 'inn': 35, 'r': 900, 'hs': '98*', 'ov': '120', 'bw': 30}
def db():
    return {'club': {'main': {'name': 'Milton Keynes CC', 'short': 'MKCC', 'teams': ['1st XI', '2nd XI', 'Outlaws'], 'members': [
        {'id': 'a', 'name': 'Keep One', 'role': 'Batter', 'team': '0', 'base': dict(BASE)},
        {'id': 'b', 'name': 'Keep Two', 'role': 'Bowler', 'team': 'both', 'base': dict(BASE)},
        {'id': 'c', 'name': 'Keep Three', 'role': 'Batter', 'team': '1'},
        {'id': 'd', 'name': 'Outlaw Guy', 'role': 'Batter', 'team': '2', 'base': dict(BASE)}]}},
        'matches': {'m1': {'id': 'm1', 'created': 1, 'teams': [{'name': 'A', 'players': ['a']}, {'name': 'B', 'players': ['b']}]}},
        'cards': {'a': {'photo': 'data:image/jpeg;base64,AA', 'm': {'name': 'Keep One', 's': {'bat': {'r': 900}}}}, 'b': {'m': {'name': 'Keep Two', 's': {'bat': {'r': 5}}}}},
        'hist': {'club': {'x': 1}, 'pub': {'p1': {'r': 100}}}, 'oldstats': {'chk': {'a': 1}}}
fails = []
def chk(n, ok):
    print(n, bool(ok))
    if not ok: fails.append(n)
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path=CHROME)
        async def run(tick, d=None, role=None):
            ctx = await b.new_context(viewport={'width': 420, 'height': 900}, accept_downloads=True); pg = await ctx.new_page(); errs = []
            pg.on('pageerror', lambda e: errs.append(str(e)))
            await pg.goto(U + '#home'); await pg.evaluate("localStorage.clear();localStorage.setItem('mockdb',%s)" % json.dumps(json.dumps(d or db())))
            if role: await pg.evaluate("localStorage.setItem('mockrole',%s)" % json.dumps(role))
            await pg.goto(U + '#cleardata'); await pg.reload(); await pg.wait_for_timeout(1200)
            txt = await pg.evaluate("document.querySelector('#app').innerText"); await pg.screenshot(path='clr_old_before.png', full_page=True)
            if tick: await pg.check("#clr_old")
            await pg.fill('#clr_ok', 'CLEAR')
            async with pg.expect_download(): await pg.click('[data-a=clrgo]')
            await pg.wait_for_timeout(1200)
            x = await pg.evaluate("JSON.parse(localStorage.getItem('mockdb'))")
            done = await pg.evaluate("document.querySelector('#app').innerText")
            await pg.screenshot(path='clr_old_%s.png' % ('tick' if tick else 'untick'), full_page=True)
            await ctx.close(); return txt, x, done, errs
        txt, x, done, errs = await run(False)
        chk('page: tick box, unticked to start, with the count of players with starting figures', 'Also remove old statistics imported from Play-Cricket' in txt and 'Starting figures of 3 players' in txt)
        mem = {m['name']: m for m in x['club']['main']['members']}
        chk('unticked: starting figures kept', mem['Keep One'].get('base') == BASE and mem['Keep Two'].get('base') == BASE)
        chk('...career-card figures kept', (x['cards'].get('a') or {}).get('m') and (x['cards'].get('b') or {}).get('m'))
        chk('...old Analytics statistics kept', x.get('hist') and x.get('oldstats'))
        chk('...matches cleared as before, Outlaws member removed', not x.get('matches') and 'Outlaw Guy' not in mem)
        chk('...Done message says nothing about old statistics', 'Old statistics removed' not in done)
        e1 = errs
        txt, x, done, errs = await run(True)
        mem = {m['name']: m for m in x['club']['main']['members']}
        chk('ticked (Master): starting figures removed from every kept member, rest of each member kept',
            all('base' not in m for m in mem.values()) and mem['Keep One']['role'] == 'Batter' and set(mem) == {'Keep One', 'Keep Two', 'Keep Three'})
        chk('...career-card figures removed, photo kept', not (x['cards'].get('a') or {}).get('m') and x['cards']['a'].get('photo') == 'data:image/jpeg;base64,AA' and not (x['cards'].get('b') or {}).get('m'))
        chk('...old Analytics statistics removed', not x.get('hist') and not x.get('oldstats'))
        chk('...Done message lists it and mentions the backup copy', 'Old statistics removed: starting figures of 3 players and the figures on 2 career cards' in done and 'backup file' in done)
        e2 = errs
        d = db(); d['users'] = {'u1': {'email': 'me@test.com', 'r': 'admin'}}  # an Admin has Clear but isn't the Master
        txt, x, done, errs = await run(True, d, role='x')
        mem = {m['name']: m for m in x['club']['main']['members']}
        chk('ticked, not Master: starting figures and card figures removed', all('base' not in m for m in mem.values()) and not (x['cards'].get('a') or {}).get('m'))
        chk('...old Analytics statistics left, and it says only a Master can remove them', x.get('hist') and 'can only be removed by a Master' in done)
        h = (HERE.parent / 'index.html').read_text()
        chk("Help: What's new line", "{v:'1.32.1-ai39'" in h)
        print('FAILED:', ', '.join(fails) or 'none')
        print('page errors', e1 + e2 + errs)
        await b.close()
asyncio.run(main())

"""Fixture import (1.32.1-ai32): Import from league (Cherwell League site through the relay) and
CSV template / upload. One preview, one merge: matched by team + date (or team + opponent +
home/away when the league moves a date); updated, never doubled; nothing deleted; YouTube
setting, links and started matches kept. The relay is faked with test copies of the real pages."""
import asyncio, json, os, pathlib, urllib.parse
from playwright.async_api import async_playwright
HERE = pathlib.Path(__file__).resolve().parent
U = (HERE / '_build' / 'index.html').as_uri()
CHROME = os.environ.get('CHROME', '/usr/bin/google-chrome')
LGD = HERE / 'fixtures_lg'
club = {'main': {'name': 'Milton Keynes CC', 'short': 'MKCC', 'teams': ['1st XI', '2nd XI'], 'members': []}}
BASE_FIX = {
    'tbc27-0508': {'date': '2027-05-08', 'time': '13:00', 'team': '2nd XI', 'venue': 'Home', 'opp': 'TBC', 'overs': 45, 'comp': '', 'ytAuto': 'public'},
    'fxw': {'date': '2027-06-12', 'time': '13:00', 'team': '2nd XI', 'venue': 'Away', 'opp': 'Westcott 2nd XI', 'overs': 45, 'comp': 'Cherwell League', 'pc': 'https://mkcc.play-cricket.com/x'},
    'fxs': {'date': '2027-05-29', 'time': '13:00', 'team': '1st XI', 'venue': 'Away', 'opp': 'Brackley 2nd XI', 'overs': 45, 'comp': '', 'matchId': 'm_started'},
    'fxf': {'date': '2027-04-24', 'time': '13:00', 'team': '2nd XI', 'venue': 'Home', 'opp': 'Friendly XI', 'overs': 40, 'comp': 'Friendly'},
}
fails = []
def chk(n, ok):
    print(n, bool(ok))
    if not ok: fails.append(n)
def dbfix(saved):
    root = (saved.get('clubs') or {}).get('mkcc') or saved
    return root.get('fixtures') or {}
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path=CHROME)
        ctx = await b.new_context(viewport={'width': 400, 'height': 900}, accept_downloads=True)
        pg = await ctx.new_page(); errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        pages = {'empty': False}
        async def relay(route):
            u = urllib.parse.parse_qs(urllib.parse.urlparse(route.request.url).query).get('u', [''])[0]
            if 'clubdetails.php' in u: f = 'club.html'
            elif 'DivisionID=59' in u: f = 'div59_empty.html' if pages['empty'] else 'div59.html'
            elif 'DivisionID=55' in u: f = 'div59_empty.html' if pages['empty'] else 'div55.html'
            else: await route.fulfill(status=404, body='not found'); return
            await route.fulfill(status=200, content_type='text/html', body=(LGD / f).read_text())
        await ctx.route('https://relay.test/**', relay)
        async def load(fx, view='fixtures', worker=True):
            d = {'club': club, 'fixtures': fx, 'settings': {'pc': {'worker': 'https://relay.test'}} if worker else {}}
            await pg.goto(U + '#home')
            await pg.evaluate("localStorage.clear();sessionStorage.clear();localStorage.setItem('mockdb',%s)" % json.dumps(json.dumps(d)))
            await pg.goto(U + '#' + view); await pg.reload(); await pg.wait_for_timeout(1200)
        async def card():
            return await pg.evaluate("(document.querySelector('#fxi')||{}).innerText||''")
        async def saved():
            return dbfix(await pg.evaluate("JSON.parse(localStorage.getItem('mockdb'))"))

        # ---- buttons
        await load(BASE_FIX)
        bt = await pg.evaluate("[...document.querySelectorAll('[data-a=fximport],[data-a=fxtemplate],input[data-fxcsv]')].length")
        chk('Fixtures page has Import from league, Upload CSV and CSV template', bt == 3)

        # ---- league not published yet (the real page today)
        pages['empty'] = True
        await pg.click('[data-a=fximport]'); await pg.wait_for_timeout(1500)
        t = await card()
        chk('league not published: says so for each team, nothing to save', 'no 2027 fixtures published yet' in t and '0 new' in t and 'Save' not in t.split('skipped')[-1].split('\n')[-1])
        await pg.screenshot(path=str(HERE / '_build' / 'fximp_empty.png'), full_page=True)
        await pg.click('[data-a=fxicancel]')

        # ---- league published
        pages['empty'] = False
        await pg.click('[data-a=fximport]'); await pg.wait_for_timeout(1500)
        t = await card()
        await pg.screenshot(path=str(HERE / '_build' / 'fximp_league.png'), full_page=True)
        print('   card:', t.replace('\n', ' / ')[:900])
        chk('reads both teams: 2nd XI home and away, 1st XI', '2nd XI v Chinnor 2nd XI' in t and '2nd XI @ Fringford 1st XI' in t and '1st XI v Bicester & North Oxford 3rd XI' in t)
        chk('a cell with two dates gives two fixtures', 'Sat, 5 Jun 2027' in t and 'Sat, 21 Aug 2027' in t)
        chk('"Sat 22 May" with 12:30 under it is 22 May at 12:30', 'Sat, 22 May 2027 12:30' in t and '12 May' not in t)
        chk('time from the cell (12:30), Win-Lose-Draw from the cell colour', '12:30' in t and 'Thame Town 3rd XI · Win-Lose-Draw' in t)
        chk("other clubs' games ignored (Chinnor v Thame)", 'Chinnor 2nd XI @' not in t and '@ Chinnor' not in t and t.count('v Chinnor 2nd XI') == 1)
        chk('TBC placeholder on 8 May is updated with the real opponent', 'opponent: TBC → Chinnor 2nd XI' in t)
        chk('Westcott away moved 12 Jun → 19 Jun is shown as Moved, not new', 'Moved' in t and 'date: Sat, 12 Jun 2027 → Sat, 19 Jun 2027' in t and '20 Jun' not in t)
        chk('1st XI fixture already there (29 May @ Brackley) is matched, not doubled', t.count('Brackley') == 1)
        chk('summary line: nothing is deleted, settings kept', 'Nothing is deleted' in t and 'YouTube setting' in t)
        await pg.click('[data-a=fxisave]'); await pg.wait_for_timeout(1200)
        F = await saved()
        chk('saved: 5 new + 3 updated (TBC, moved, 1st XI); friendly untouched', len(F) == 4 + 5 and F['fxf']['opp'] == 'Friendly XI' and F['fxf']['overs'] == 40)
        chk('TBC fixture now Chinnor, keeps YouTube Public', F['tbc27-0508']['opp'] == 'Chinnor 2nd XI' and F['tbc27-0508'].get('ytAuto') == 'public')
        chk('Westcott fixture moved to 19 Jun, keeps its Play-Cricket link, same record', F['fxw']['date'] == '2027-06-19' and F['fxw'].get('pc') == 'https://mkcc.play-cricket.com/x')
        chk('started 1st XI match keeps its matchId', F['fxs'].get('matchId') == 'm_started')
        chk('league fixtures: 13:00 default, overs 45, competition and tier set', all(f.get('time') == '13:00' and f.get('overs') == 45 and f.get('tier') for f in F.values() if str(f.get('comp', '')).startswith('Cherwell League ·') and f['opp'] != 'Thame Town 3rd XI') and any(f.get('comp') == 'Cherwell League · Div 7C' and f.get('tier') == 't5-7' for f in F.values()))
        chk('no two fixtures share team and date', len({(f['team'], f['date']) for f in F.values()}) == len(F))
        await pg.reload(); await pg.wait_for_timeout(1000)
        await pg.click('[data-a=fximport]'); await pg.wait_for_timeout(1500)
        t = await card()
        chk('import again: everything already up to date, nothing to save', '0 new' in t and '0 to update' in t and not await pg.evaluate("!!document.querySelector('[data-a=fxisave]')"))
        await pg.click('[data-a=fxicancel]')

        # ---- no relay set
        await load(BASE_FIX, worker=False)
        await pg.click('[data-a=fximport]'); await pg.wait_for_timeout(1200)
        toast = await pg.evaluate("document.body.innerText")
        chk('no relay address: clear message, nothing saved', 'Relay address not set' in toast and len(await saved()) == 4)

        # ---- CSV template
        await load(BASE_FIX)
        async with pg.expect_download() as dl:
            await pg.click('[data-a=fxtemplate]')
        d = await dl.value; path = await d.path(); tpl = open(path, encoding='utf-8-sig').read()
        chk('template: headings row, an example and help lines starting with #', tpl.startswith('Date,Start time,Team,Opponent,Home/Away,Competition,Overs,Format,YouTube,Play-Cricket link') and '\n# Example' in tpl.replace('"', ''))
        chk('template file name', d.suggested_filename == 'mkcc-fixtures-template.csv')
        # the template uploaded untouched adds nothing
        await pg.set_input_files('input[data-fxcsv]', path); await pg.wait_for_timeout(800)
        t = await card()
        chk('the empty template uploaded: nothing to add', '0 new' in t and '0 to update' in t)
        await pg.click('[data-a=fxicancel]')

        # ---- CSV upload
        csv = (tpl.split('\n')[0] + '\n'
               '17/04/2027,12:30,2nd XI,Olney 2nd XI,Home,Friendly,40,,Unlisted,\n'
               '24/04/2027,2pm,2nd XI,Friendly XI,Home,Friendly,40,,,\n'          # same team+date as fxf: time change
               '1/5/27,13:00,1st,"Stony Stratford, 1st XI",Away,Cup,35,Win-Lose-Draw,Public,https://mkcc.play-cricket.com/m/1\n'
               '31/02/2027,13:00,2nd XI,Bad Date CC,Home,,,,,\n'
               '08/09/2027,13:00,3rd XI,Nobody,Home,,,,,\n'
               '11/09/2027,13:00,2nd XI,Wolves,Somewhere,,,,Maybe,\n'
               '17/04/2027,13:00,2nd XI,Olney again,Home,,,,,\n'
               '# a comment line\n\n')
        fn = HERE / '_build' / 'upload_test.csv'; fn.write_text(csv)
        await pg.set_input_files('input[data-fxcsv]', str(fn)); await pg.wait_for_timeout(800)
        t = await card()
        await pg.screenshot(path=str(HERE / '_build' / 'fximp_csv.png'), full_page=True)
        print('   card:', t.replace('\n', ' / ')[:900])
        chk('CSV: 2 new, 1 update, 4 skipped with reasons', '2 new' in t and '1 to update' in t and '4 skipped' in t)
        chk('...bad date, unknown team, bad Home/Away and YouTube explained by row', 'Row 5: date "31/02/2027" not understood' in t and 'Row 6: team "3rd XI"' in t and 'Row 7: Home/Away "Somewhere"' in t and 'YouTube "Maybe"' in t)
        chk('...a second row for the same team and date is skipped', 'Same team and date twice' in t)
        chk('...2pm read as 14:00 on the friendly update', 'start: 13:00 → 14:00' in t)
        chk('...quoted name with a comma, 1/5/27, "1st" all read', 'Stony Stratford, 1st XI' in t and 'Sat, 1 May 2027' in t)
        await pg.click('[data-a=fxisave]'); await pg.wait_for_timeout(1200)
        F = await saved()
        ss = [f for f in F.values() if f['opp'] == 'Stony Stratford, 1st XI']
        chk('saved: cup fixture with Win-Lose-Draw, YouTube Public, link, 35 overs', len(ss) == 1 and ss[0]['rules'] == 'ccl-wld' and ss[0].get('ytAuto') == 'public' and ss[0]['overs'] == 35 and ss[0]['team'] == '1st XI' and ss[0]['date'] == '2027-05-01')
        chk('saved: friendly time updated in place (same record)', F['fxf']['time'] == '14:00' and F['fxf']['opp'] == 'Friendly XI')
        chk('saved: Olney unlisted; nothing else touched; 6 fixtures', any(f['opp'] == 'Olney 2nd XI' and f.get('ytAuto') == 'unlisted' for f in F.values()) and len(F) == 6 and F['fxs'].get('matchId') == 'm_started')

        # ---- Excel file instead of CSV
        xl = HERE / '_build' / 'fixtures.xlsx'; xl.write_bytes(b'PK\x03\x04 not really excel')
        await pg.set_input_files('input[data-fxcsv]', str(xl)); await pg.wait_for_timeout(600)
        body = await pg.evaluate("document.body.innerText")
        chk('an .xlsx file: told to save as CSV, nothing changed', 'Save As' in body and 'CSV' in body and len(await saved()) == 6)
        # semicolon CSV (some Excel set-ups)
        fn2 = HERE / '_build' / 'semi.csv'; fn2.write_text('Date;Start time;Team;Opponent;Home/Away\n18/09/2027;13:00;2nd XI;Semi CC;Away\n')
        await pg.set_input_files('input[data-fxcsv]', str(fn2)); await pg.wait_for_timeout(600)
        t = await card()
        chk('semicolon-separated CSV works too', '1 new' in t and 'Semi CC' in t)
        await pg.click('[data-a=fxicancel]')
        # headings missing
        fn3 = HERE / '_build' / 'nohead.csv'; fn3.write_text('17/04/2027,12:30,2nd XI,Olney,Home\n')
        await pg.set_input_files('input[data-fxcsv]', str(fn3)); await pg.wait_for_timeout(600)
        body = await pg.evaluate("document.body.innerText")
        chk('a CSV without the headings row: says so', 'Row 1 must be the headings' in body)

        # ---- no other page touched: overlay still renders (shared code)
        await pg.goto(U + '?ov=1&ch=2#overlay'); await pg.wait_for_timeout(1500)
        chk('overlay still loads with no errors', 'CH2' in await pg.evaluate("document.body.innerText"))
        # ---- Help
        h = (HERE.parent / 'index.html').read_text()
        chk('FAQs and What\'s new mention the import', "How do I load the season" in h and "Will importing fixtures again make duplicates" in h)
        await pg.goto(U + '#help'); await pg.wait_for_timeout(500)
        chk("What's new leads with 1.32.1-ai32", await pg.evaluate("HELPMAP.newest()") == '1.32.1-ai32')
        print('FAILED:', ', '.join(fails) or 'none')
        print('page errors', errs)
        await b.close()
asyncio.run(main())

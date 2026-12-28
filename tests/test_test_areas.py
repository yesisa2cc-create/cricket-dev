"""Test areas (1.32.1-ai35). A preview (window.PREVIEW_CLUB='test-ai') works in its own club space:
set up copies the Dev club's squad, fixtures, logos... (never matches, accounts, profiles, juniors,
payments, private contacts); nets, overlays and live channels stay in the test area; reset copies again
and clears the area; the Dev club (mkcc) is never written; the main Dev site has no test area.
"""
import asyncio, copy, json, os, pathlib, re, time
from playwright.async_api import async_playwright
HERE = pathlib.Path(__file__).resolve().parent
B = HERE / '_build'
CHROME = os.environ.get('CHROME', '/usr/bin/google-chrome')
src = (B / 'index.html').read_text()
pv = re.sub(r'(<head(?:\s[^>]*)?>)', lambda m: m.group(1) + '<script>window.PREVIEW_CLUB="test-ai";window.PREVIEW_WHO="Aamir"</script>', src, count=1)
(B / 'pv_ai.html').write_text(pv)
pv2 = pv.replace('window.PREVIEW_CLUB="test-ai";window.PREVIEW_WHO="Aamir"', 'window.PREVIEW_CLUB="test-ah";window.PREVIEW_WHO="Ahsan"')
(B / 'pv_ah.html').write_text(pv2)
bad = pv.replace('window.PREVIEW_CLUB="test-ai"', 'window.PREVIEW_CLUB="mkcc"')
(B / 'pv_bad.html').write_text(bad)
(B / 'blank.html').write_text('<!DOCTYPE html><title>blank</title>')  # seed the fake database with no app running
now = int(time.time() * 1000)
MK = {
    'club': {'main': {'name': 'Milton Keynes CC', 'short': 'MKCC', 'teams': ['1st XI', '2nd XI'], 'members': [{'id': 'm1', 'name': 'Kam Panchal', 'team': '2nd XI'}, {'id': 'm2', 'name': 'BK Don', 'team': '2nd XI'}]}},
    'fixtures': {'f1': {'date': '2027-05-08', 'time': '13:00', 'team': '2nd XI', 'venue': 'Home', 'opp': 'Chinnor 2nd XI', 'overs': 45, 'matchId': 'mreal', 'ytAuto': 'public'}},
    'logos': {'l1': {'name': 'Chinnor', 'img': 'data:image/png;base64,AA'}}, 'sponsors': {'s1': {'name': 'Autopoint MK'}},
    'cards': {'m1': {'style': 'gold'}}, 'roles': {'player': {'name': 'Player', 'p': {'score': True}}}, 'teams': {'t1': {'name': 'MKCC 2nd XI', 'players': ['Kam Panchal']}},
    'league': {'cfg': {'clubId': 154, 'our': 'Milton Keynes', 'base': 'https://www.cherwellcricketleague.com'}},
    'profile': {'pub': {'bio': 'Club bio'}, 'priv': {'sec': {'n': 'Secretary Name', 'e': 'sec@example.com'}}},
    'settings': {'pc': {'worker': 'https://relay.test'}, 'join': {'code': 'MKCCAB12'}, 'memb': {'fees': [{'id': 'a', 'n': 'Adult', 'a': 100}]}},
    'matches': {'mreal': {'id': 'mreal', 'created': now - 9e6, 'teams': [{'name': 'MKCC 2nd XI', 'players': []}, {'name': 'Chinnor', 'players': []}], 'ev': []}},
    'live': {'ch2': {'mode': 'nets', 'netsId': 'nreal', 'theme': {'top': '#0b4169'}}, 'current': {'matchId': 'mreal'}},
    'nets': {'nreal': {'id': 'nreal', 'title': 'Real Dev nets', 'created': now - 3e6, 'ev': [{'k': 'bat', 'name': 'Kam Panchal', 't': now - 3e6}]}},
    'users': {'uP': {'r': 'player', 'mid': 'm1', 'email': 'p@x'}}, 'profiles': {'uP': {'first': 'Kam', 'last': 'Panchal', 'post': 'MK1 1AA'}},
    'juniors': {'uG': {'j1': {'first': 'Junior', 'dob': '2015-01-01'}}}, 'memb': {'2027': {'m1': {'paid': 50}}},
    'fines': {'x': {'mid': 'm1', 'amt': 2}}, 'avail': {'f1': {'m1': {'v': 'yes'}}},
    'ytsched': {'_ready': {'vid': 'v5', 'kind': 'standby', 'st': 'ready', 'key': 'MKCC 2s'}},
}
DB = {'clubIndex': {'mkcc': {'name': 'Milton Keynes CC', 'short': 'MKCC', 'status': 'active', 'by': 'uM', 'cid': 'cl-abc123'}},
      'clubs': {'mkcc': MK}, 'settings': {'master': True}}
fails = []
def chk(n, ok):
    print(n, bool(ok))
    if not ok: fails.append(n)
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path=CHROME)
        ctx = await b.new_context(viewport={'width': 400, 'height': 900}); pg = await ctx.new_page(); errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        async def fresh(page='index.html', view='home'):
            await pg.goto((B / 'blank.html').as_uri())
            await pg.evaluate("localStorage.clear();sessionStorage.clear();localStorage.setItem('mockclubs','1');localStorage.setItem('mockdb',%s)" % json.dumps(json.dumps(DB)))
            await pg.goto((B / page).as_uri() + '#' + view); await pg.reload(); await pg.wait_for_timeout(1300)
        async def go(page, view):
            f, _, q = page.partition('?')
            await pg.goto((B / f).as_uri() + ('?' + q if q else '') + '#' + view); await pg.wait_for_timeout(1200)
        async def D():
            return await pg.evaluate("JSON.parse(localStorage.getItem('mockdb'))")

        # ---- main Dev site: no test area at all
        await fresh('index.html')
        chk('main Dev site: Dev club, no test area card', await pg.evaluate("clubParam()") == '' and not await pg.evaluate("!!document.querySelector('#tacard')"))
        chk('main Dev site: overlay link has no club parameter (unchanged)', 'club=' not in await pg.evaluate("ovLink(2)"))
        # ---- a preview with a bad value can't point at the Dev club
        await go('pv_bad.html', 'home')
        chk('preview told "mkcc" is ignored (only test-xx allowed)', await pg.evaluate("clubParam()") == '' and not await pg.evaluate("!!document.querySelector('#tacard')"))

        # ---- Aamir's preview, empty test area
        await go('pv_ai.html', 'home')
        chk('preview: works in test-ai', await pg.evaluate("clubParam()") == 'club=test-ai')
        t = await pg.evaluate("(document.querySelector('#tacard')||{}).innerText||''")
        await pg.screenshot(path=str(B / 'ta_empty.png'), full_page=True)
        chk('preview Home: test area card says empty, offers Set up', 'Test area · Aamir' in t and 'It is empty' in t and 'Set up my test area' in t)
        before = copy.deepcopy((await D())['clubs']['mkcc'])
        await pg.click('[data-a=tasetup]'); await pg.wait_for_timeout(2500)
        d = await D(); ta = d['clubs'].get('test-ai', {}); ci = d['clubIndex'].get('test-ai', {})
        chk('set up: test-ai club made, active, marked test, from mkcc', ci.get('status') == 'active' and ci.get('test') is True and ci.get('from') == 'mkcc' and ci.get('name') == 'Test area · Aamir' and 'cid' not in ci)
        chk('...copied: squad, fixtures, logos, sponsors, cards, roles, squads, league, public page, relay, fee types',
            ta.get('club') == MK['club'] and set(ta.get('fixtures', {})) == {'f1'} and ta.get('logos') == MK['logos'] and ta.get('sponsors') == MK['sponsors'] and ta.get('cards') == MK['cards']
            and ta.get('roles') == MK['roles'] and ta.get('teams') == MK['teams'] and ta.get('league') == MK['league'] and ta.get('profile', {}).get('pub') == MK['profile']['pub']
            and ta.get('settings', {}).get('pc') == MK['settings']['pc'] and ta.get('settings', {}).get('memb') == MK['settings']['memb'])
        chk('...no official club ID given to a test area', 'cid' not in ci and not any(v.get('c') == 'test-ai' for v in (d.get('cids') or {}).values()))
        chk('...fixture copied without its link to the real Dev match', 'matchId' not in ta.get('fixtures', {}).get('f1', {'matchId': 1}) and ta['fixtures']['f1']['opp'] == 'Chinnor 2nd XI')
        chk('...NOT copied: matches, nets, live, accounts, profiles, juniors, payments, fines, availability, private contacts, join code, YouTube records',
            all(not ta.get(k) for k in ('matches', 'nets', 'live', 'users', 'juniors', 'memb', 'fines', 'avail', 'ytsched')) and not ta.get('profile', {}).get('priv') and not ta.get('settings', {}).get('join')
            and all(set(x) <= {'first', 'last', 'pid', 'at', 'by', 'upd'} and d['pids'][x['pid']]['u'] == u for u, x in ta.get('profiles', {}).items()) and len(ta.get('profiles', {})) <= 1)  # only the Master's own ID (1.32.1-ah52)
        chk('...the Dev club is exactly as it was', d['clubs']['mkcc'] == before and d['clubIndex']['mkcc'] == DB['clubIndex']['mkcc'])
        await pg.wait_for_timeout(800)
        t = await pg.evaluate("(document.querySelector('#tacard')||{}).innerText||''")
        await pg.screenshot(path=str(B / 'ta_ready.png'), full_page=True)
        chk('after set up: card says copied, offers Reset', 'Copied from the Dev club' in t and 'Reset my test area' in t)

        # ---- nets in the preview stay in the test area
        await go('pv_ai.html', 'nets')
        await pg.evaluate("(()=>{const s=document.querySelector('#nt_ch');if(s){s.value='2';s.dispatchEvent(new Event('change',{bubbles:true}))}const t=document.querySelector('#nt_title');if(t)t.value='Preview nets'})()")
        await pg.click('[data-a=ntstart]'); await pg.wait_for_timeout(1000)
        if await pg.evaluate("/Tap again/.test(document.body.innerText)"):
            await pg.click('[data-a=ntstart]'); await pg.wait_for_timeout(1000)
        d = await D()
        tl = d['clubs']['test-ai'].get('live', {}); ml = d['clubs']['mkcc']['live']
        chk('nets started in the preview: test area live channel set', any((v or {}).get('mode') == 'nets' and (v or {}).get('netsId') != 'nreal' for v in tl.values()))
        chk('...Dev club live channels and nets untouched', ml == MK['live'] and d['clubs']['mkcc']['nets'] == MK['nets'])
        ov = await pg.evaluate("ovLink(2)")
        chk('overlay link copied in the preview points at the test area', 'club=test-ai' in ov)
        # the preview's overlay shows the test area's nets, the Dev overlay still shows Dev's
        await go('pv_ai.html?ov=1&ch=2&club=test-ai', 'overlay')
        to = await pg.evaluate("document.body.innerText")
        await go('index.html?ov=1&ch=2', 'overlay')
        do = await pg.evaluate("document.body.innerText")
        chk("preview overlay shows the preview's nets; the Dev overlay still shows the Dev nets (Kam Panchal)", 'Kam Panchal' not in to and 'Kam Panchal' in do)

        # ---- another developer's preview is a different area
        await go('pv_ah.html', 'home')
        t = await pg.evaluate("(document.querySelector('#tacard')||{}).innerText||''")
        chk("Ahsan's preview: his own empty area, not Aamir's", await pg.evaluate("clubParam()") == 'club=test-ah' and 'Test area · Ahsan' in t and 'It is empty' in t)

        # ---- reset
        await go('pv_ai.html', 'home'); await pg.wait_for_timeout(500)
        await pg.click('[data-a=tareset]'); await pg.wait_for_timeout(300)
        chk('reset asks for a second tap', 'Tap again to reset' in await pg.evaluate("document.body.innerText"))
        await pg.evaluate("render()"); await pg.wait_for_timeout(200)   # Home redraws (live score, weather) must not lose the first tap
        chk('...and still asks after Home redraws', 'Tap again to reset' in await pg.evaluate("document.body.innerText"))
        await pg.click('[data-a=tareset]'); await pg.wait_for_timeout(2500)
        d = await D()
        chk('reset: test area nets and live cleared, Dev data copied again', not d['clubs']['test-ai'].get('nets') and not d['clubs']['test-ai'].get('live') and d['clubs']['test-ai']['club'] == MK['club'])
        chk('...Dev club still exactly as it was', d['clubs']['mkcc'] == before)
        # ---- one part refused by the database: the rest is still copied and the message names the part
        await pg.evaluate("localStorage.setItem('mockdenywrite','^clubs/test-ai/sponsors$')")
        await go('pv_ai.html', 'home'); await pg.wait_for_timeout(600)
        await pg.click('[data-a=tareset]'); await pg.wait_for_timeout(300); await pg.click('[data-a=tareset]'); await pg.wait_for_timeout(2500)
        t = await pg.evaluate("document.body.innerText")
        d = await D()
        chk('refused part named, rest still copied', 'copy sponsors (PERMISSION_DENIED)' in t and d['clubs']['test-ai'].get('roles') == MK.get('roles'))
        await pg.evaluate("localStorage.removeItem('mockdenywrite')")
        # ---- an area with a club ID keeps it on reset (the rules refuse an index entry that drops its cid)
        # the earlier reset may still be saving on a slow machine and would write over the change: set the ID, reload, and check it stuck
        for _ in range(5):
            await pg.wait_for_timeout(1500)
            await pg.evaluate("(()=>{const d=JSON.parse(localStorage.getItem('mockdb'));d.clubIndex['test-ai'].cid='cl-tst001';localStorage.setItem('mockdb',JSON.stringify(d))})()")
            await pg.reload(); await pg.wait_for_timeout(1800)   # a real reload: opening the same address again keeps the page, and its old copy of the database
            if (await D())['clubIndex']['test-ai'].get('cid') == 'cl-tst001': break
        await pg.click('[data-a=tareset]'); await pg.wait_for_timeout(300); await pg.click('[data-a=tareset]')
        await pg.wait_for_timeout(3000)
        d = await D()
        chk('reset keeps the area club ID', d['clubIndex']['test-ai'].get('cid') == 'cl-tst001')

        # ---- test areas never appear in club lists; the Master's list marks them
        await go('index.html', 'home')
        chk('club lists leave test areas out', await pg.evaluate("clubsReal([{id:'mkcc',name:'MKCC',status:'active'},{id:'test-ai',name:'Test area',status:'active',test:true}]).map(c=>c.id).join()") == 'mkcc')
        # ---- only a Master can set up
        await pg.evaluate("localStorage.setItem('mockrole','scorer')")
        await go('pv_ah.html', 'home'); await pg.wait_for_timeout(500)
        t = await pg.evaluate("(document.querySelector('#tacard')||{}).innerText||''")
        body = await pg.evaluate("document.querySelector('#app').innerText")
        chk('not a Master: no set-up button, nothing written (needs a Master, as all four of you are)', not await pg.evaluate("!!document.querySelector('[data-a=tasetup]')") and not (await D())['clubIndex'].get('test-ah'))
        await pg.evaluate("localStorage.removeItem('mockrole')")
        # ---- Help
        h = (HERE.parent / 'index.html').read_text()
        chk("What's new has the test area line", "{v:'1.32.1-ai35'" in h)
        print('FAILED:', ', '.join(fails) or 'none')
        print('page errors', errs)
        await b.close()
asyncio.run(main())

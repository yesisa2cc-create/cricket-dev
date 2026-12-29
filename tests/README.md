# Tests

These run the app in headless Chrome against a **fake database** (`mockfb.js`), so they never touch Dev or Live.

```bash
pip install playwright && playwright install chromium   # once
bash tests/run_all.sh
```

`build_test_page.py` copies `../index.html` to `_build/index.html`, swapping the 3 Firebase script lines and `config.js` for `mockfb.js`. Run it again after every change (run_all.sh does it for you).

| Test | Checks |
|---|---|
| test_channels.py | New match on Channel 1 / 2, live paths, footer version, scorer vs master access |
| test_supporters_page.py | `?watch=1`: no menus, live cards, YouTube buttons, live updates, match tabs |
| test_commentary_mute.py | Commentary/crowd mute buttons in matches and nets |
| test_clear_test_data.py | Clear test data: confirm word, backup download, what is kept and removed |
| test_player_insights.py | Simulates 2 full matches, then the insights list, player picker, player page and compare |
| test_availability_fines.py | Player sets own availability, captain sets others, This week view, XI picker order, fines, paid, report, CSV |
| test_roles.py | Every role's allowed and blocked pages, Roles page ticks, new/rename/delete role, Admin limits |
| test_clubs.py | Clubs: register a club, no club codes, ask to join, Master approves, MKCC one-time copy, `?club=` links |
| test_scorer_lock_signup_icons.py | Two phones: scorer lock and Take over, channel in use warning, icon per address |
| test_analytics_app.py | Club Analytics built from matches scored in the app, against a separate scorebook of the same matches: totals, leaders, records, results, filters, soft-ball matches left out, junior names, the first season that counts, and the switch on Ahsan's preview |
| test_old_stats.py | Old Statistics: a club answers five checks, a Master ticks them and opens the import, players see the figures, a name is taken out, and closing hides everything |
| test_history_off.py | With the club history off, as on Live: no pages, tiles, Help or reads of it |
| test_account_data.py | Favourites kept for each person (sign-out, slow signal, pages a role can't open); the club history is read once, kept on the phone and removed at sign-out |
| test_signup_page.py | Sign-in and sign-up pages, email confirmation, asking to join, registering a club, approving, join links |
| test_app_layout.py | Every page at 12 size/colour combinations: sideways scrolling, cut-off words, overlaps, tap size, contrast, broken figures, script errors. `SHOTS=<folder>` saves pictures |
| test_wide_screens.py | Every page fills a phone, iPad (both ways), laptop and big monitor: no narrow column, no overlapping cards |
| test_app_figures.py | Club Analytics, player pages and Home against a separate count of the Play-Cricket files. `HIST_DIR=<folder>` checks the real files |
| test_app_scoring.py | Random matches against a separately kept book: scorecards and App Match Insights. `MATCHES=25 SEED=7` for a different set (the app loads 30 matches at most) |
| test_scoring_fixes.py | Undo and Change Name after a takeover, a ball as the signal drops, corrections to another match, byes off a no-ball, partnership after a retirement, My Profile with no signal |
| test_signin_messages.py | Sign-in errors in red, Forgot password's confirmation in the normal colour, nothing that gives away whether an account exists |
| test_stumped_keeper.py | Stumped fills in the Playing XI wicketkeeper, Change picks another, the new keeper is remembered, no WK = picker as before |

**Rules checker:** `node tests/rulecheck.js database.rules.json` runs over 500 allowed/blocked checks (including cross-club checks: one club's members can't read or write another club) against the rules. It's a small stand-in for Firebase's emulator, so also try the console's Rules Playground. `tests/gen_rules.py` builds the rules file: `python3 tests/gen_rules.py you@example.com database.rules.json 1.32.1-ah7` (the last argument is the version written into the file's first line).

Each test prints its checks. The last line is the list of page errors and must be `[]`. Screenshots are saved in `_build/`.

**Fake DB tips:** data lives in `localStorage['mockdb']` (seed it with `localStorage.setItem('mockdb', JSON.stringify({...}))` then reload). Set `localStorage['mockrole']='scorer'` to act as a scorer; default is master.

**Chrome:** tests use `/usr/bin/google-chrome`. Set `CHROME=/path/to/chrome`, or delete `executable_path=CHROME` to use Playwright's own Chromium.

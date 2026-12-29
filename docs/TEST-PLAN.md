# Test plan: before the new look and analytics go into Dev

A change is ready for Dev when every automatic case passes, the club's real files show no differences, and the by-hand cases pass on a real phone, iPad and computer.

## How to run it

| Step | What | Command or place | Pass means |
|---|---|---|---|
| 1 | Every automatic test | `bash tests/run_all.sh` (GitHub runs the same tests on the PR) | every file ends `FAILED: none` or `[]` |
| 2 | Real figures | `HIST_DIR=<Play-Cricket folder> python3 tests/test_app_figures.py` and `HIST_DIR=<folder> node tests/hist_unit.js` | `0 differences`, `FAILED: none` |
| 3 | Real names on every page | `HIST_DIR=<folder> SHOTS=<folder> python3 tests/test_app_layout.py`, then look through the pictures | `FAILED: none` |
| 4 | More random matches | `MATCHES=25 SEED=<any number> python3 tests/test_app_scoring.py` | `0 differences` |
| 5 | Database rules | `node tests/rulecheck.js database.rules.json` | `0 failed` |
| 6 | By hand on the preview | the HAND cases below | every box ticked |

Never put the real Play-Cricket files on GitHub: the repo is public and they hold junior names.

## Automatic cases

Sizes: 320, 360, 390 and 430 px phones, iPad Air 2 both ways up (768 x 1024 and 1024 x 768), 1440 px computer; light and dark; plus the plain-colour fallback that iPadOS 15 gets. Every page a Master can open is visited at 12 combinations.

| Case | Area | What must be true | Test |
|---|---|---|---|
| NAV-01 | Layout | Every page opens and isn't blank | test_app_layout |
| LAY-01 | Layout | No page scrolls sideways | test_app_layout |
| LAY-02 | Layout | Nothing runs past the edge of the screen | test_app_layout |
| LAY-03 | Layout | No words are cut off, even long names | test_app_layout |
| LAY-04 | Layout | No button sits on top of another | test_app_layout |
| LAY-05 | Layout | Nothing is stuck behind the bottom bar | test_app_layout |
| LAY-06 | Layout | Every picture loads | test_app_layout |
| LAY-07 | Look | Tiles on a section page are all one size | test_tile_sizes |
| LAY-08 | Layout | No word is split over two lines by a squeezed column | test_app_layout |
| LAY-09 | Layout | The header always says something, also after leaving scoring mode | test_app_layout |
| RES-01 | Responsive | Buttons and links are at least 24 px each way (A to Z letters excepted) | test_app_layout |
| RES-02 | Responsive | Bottom bar on phones; the same sliding menu and top bar on every screen | test_nav_layout |
| LOK-01 | Look | Writing meets WCAG AA contrast (writing over a photo isn't measured) | test_app_layout |
| LOK-02 | Look | Light, Dark, Follow phone and the ten themes | test_theme_mode, test_themes |
| FIG-01 | Figures | No page shows NaN, undefined or null | test_app_layout |
| FIG-02 | Figures | The Play-Cricket files read in with every check passing | test_app_figures |
| FIG-03 | Figures | Headline runs, wickets and victims, by season and All / Current / Ex | test_app_figures |
| FIG-04 | Figures | Record Book, by season and All / Current / Ex | test_app_figures |
| FIG-05 | Figures | Leaders top 10 on every tab | test_app_figures |
| FIG-06 | Figures | Career tiles on every player's page | test_app_figures |
| FIG-07 | Figures | Home at a Glance | test_app_figures |
| FIG-08 | Figures | Filters on Club Analytics work together | test_club_analytics, hist_unit.js |
| FIG-10 | Scoring | Every batter's line on the scorecard | test_app_scoring |
| FIG-11 | Scoring | Every bowler's line on the scorecard | test_app_scoring |
| FIG-12 | Scoring | Totals, extras and result | test_app_scoring |
| FIG-13 | Scoring | App Match Insights totals | test_app_scoring |

## By-hand cases

These need a real device: the automatic tests use Chrome, not Safari.

| Case | Device | Do this | Expect |
|---|---|---|---|
| HAND-01 | Computer | Load the Play-Cricket files again on Admin, Club History and press Save | Loaded Now says "Read by the latest version" |
| HAND-02 | All three | Analytics: 2026, then Senior teams, then League | All three filters stay chosen |
| HAND-03 | All three | Analytics: 2026 and League only | Hassan Kayani leads with 632 runs |
| HAND-04 | iPad Air 2 | Open Home, each section page, Analytics and a player page | Cards and tiles have colours; no red error bar |
| HAND-05 | iPad Air 2 | Player page | Consistency is two across; Last 10 Innings and Batting Positions are shaded |
| HAND-06 | iPad Air 2 | Turn it round on Home, Analytics, a player page and Match Centre | Page re-arranges with nothing cut off |
| HAND-07 | Phone | Switch Light, Dark, Follow phone | All writing stays readable |
| HAND-08 | Phone | Open a past match in light mode | Back, Highlights and Match Report can be read |
| HAND-09 | Phone | Score two overs with a wide, a wicket and an Undo | Score, scorecard and Home's live tile agree |
| HAND-10 | Two devices | Start scoring, then open Score on the second device, once with the same account and once with another | Same account: the second device says **You are scoring this match on another device**. Another account: it says who is scoring. Both offer **Take over scoring**, and the first device then stops |
| HAND-11 | Phone, signed out | Open `?watch=1` during that match | Live score shows without signing in |
| HAND-12 | Computer | Open the stream overlay Preview | Overlay looks as it did before |
| HAND-13 | Phone | Add, move and remove a Home tile, then reload | Change is kept |
| HAND-14 | Phone | Sign in as a player, not a Master | No Admin pages; own availability works |

## Decisions for Ahsan to confirm before the merge

| Case | Question | Now |
|---|---|---|
| ASK-01 | Should **Import Player Card Figures** (Club page) also need the six checks on Admin → Old Statistics? | No: anyone with the squad permission can add career figures with it, as before these PRs. Left alone (Ahsan, 26 Dec: "keep it in the checks to confirm later") |

## What "100% accurate" can mean

The app can be exactly as accurate as the files it is given. Season tables match with no differences. Team, category and game type figures are added up from scorecards, and Play-Cricket's scorecards are not complete: for 2026 they hold 8,979 of 9,024 runs and 491 of 506 wickets. Junior team figures have bigger gaps.

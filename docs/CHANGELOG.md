# Changelog – Pitch Comedians Pavilion

Newest first. Add a line for every change you make: version, date, what changed.
"Live" shows which version is on the Production site.

## 2026-12

## Contributor builds (on Dev, not yet released to Live)
Every PR gets its own number: the plain version it is built on, plus the author's initials and a running count (`1.32.1-ah1`, `1.32.1-ah2`). Plain numbers (`1.33`) are Live releases only. Set the same number in the `index.html` footer and, if the rules change, the first line of `database.rules.json`. Newest first. When a Team member releases, these entries move under the new plain version.

**v1.32.1-ah72 – 31 Dec (Ahsan, events, team selection, calendar and attendance)**
- **Events** (`#events`, `#event-<id>`, Match Centre): one list built by `csAll()`. Fixtures are in it as matches by themselves; nets, training, socials and meetings are records at `events/<id>`. A repeat is one record a week with the same `sid`, so one week can change alone (**Only this one** / **This one and all after it**). `events/<fixture id>` adds a meet time, place and notes to a match, for members only.
- **Answers** for events use `avail/<id>` like matches, with an optional note (`n`, up to 80). `csRec()` works out what counts: the later of the answer and an **I'm Away** period (`away/<squad id>`); an answer from before the event moved (`mv`) no longer counts. Every count, the week page, Home and the New Match picker read answers through `avRec()` / `avV()`.
- **Team selection:** draft at `xid/<fixture>` (staff only), published at `xi/<fixture>`. It reuses the New Match picker (`xiPanel('sel')`) with answers, notes and "In 2nd XI" clashes. New Match starts with the published team. Player cards and rows are one size on every screen, with the answer under the name (`#selxi` styles). Rows of page buttons (`.cebs`: Events, Availability, This week, Attendance) are one shape and size with even gaps. **Share as a picture** draws 1080 x 1350 (`ceTeamCanvas()`), or as text; a junior without name consent is shortened in both.
- **Attendance:** `attend/<id>/<squad id>`, marked on the day or after, added up on `#attendance`, with a CSV.
- **Calendar:** an `.ics` file now (`csIcs()`), and a link that keeps itself up to date once the notification sender has `PUBLIC_URL` set (`/cal/<club>/<login>/<secret>.ics`, secret at `cals/<uid>`).
- **Notifications:** new switch **Team and events** (`sel`, on unless switched off): team picked or changed, event moved or cancelled. Guardians hear about their juniors. The 6 pm question covers events too and leaves out people who are away.
- The block between `/*cs-start` and `cs-end*/` is the same in `index.html` and `tools/push/worker.mjs`; `tests/push_unit.mjs` fails if they differ.
- **Rules change** (header ah72): new `events`, `xid`, `xi`, `attend`, `away`, `cals`; `avail` note; `pushq` kinds `sel` and `ev`; `push` switch `sel`. No new permission: events need `fixtures`; teams, attendance and anyone's away dates need `availAll` (or `fixtures` for the first two). Delete my account takes all of it out.
- Privacy Notice updated. New test `tests/test_events.py`; `rulecheck.js` has 72 more checks.

**v1.32.1-ah71 – 30 Dec (Ahsan, match and scorer IDs while scoring)**
- `idMatch()` now also shows at the bottom of the Scorecard tab in Score, and on the page someone sees while another device is scoring. Members only, as on the scorecard page.
- `scorersOf()` listens to the match on screen instead of reading its list once, so a scorer who takes over shows without a reload. It stops when another match is shown or on signing out (`scoStop()`).
- New test `tests/test_scoring_ids.py`. No rules change. Holds PRs #102 to #107.

**v1.32.1-ah70 – 30 Dec (Ahsan, Resume scoring takes the lock)**
- **Cause:** opening Score asked nobody. The lock was only written with the first ball, so with no lock, or one quiet for 45 minutes, two accounts could both press Resume scoring and both get the keys.
- **Opening Score now holds the lock before the keys show** (`lockHold()`). `lockTx()` takes it in one database transaction, so of two devices asking together only one gets it; the other sees who is scoring and Take over scoring. The keys need `lockMine()`, not just a free lock.
- While it asks, Score says Checking who is scoring. With no answer in 5 seconds, or no signal, the scorer can start (`LKSOFT`), and those balls ask who is scoring before they are sent (`chk` in `outPut()`, like `off`). A refusal shows Try again and Take over scoring instead of the keys.
- A device that was watching someone else score never takes a quiet match by itself: it says Nobody is scoring this match now, with a Resume scoring button (`lkWatch`).
- `lockBeat()` keeps the lock fresh every 5 minutes while Score is on screen. `lockTouch()` uses the same transaction, so a phone that wakes up can't take the match back from someone who took over. `lockSub()` listens again after an error.
- New test `tests/test_lock_on_resume.py`. Also tried with two accounts on the Firebase emulator with the real rules. No rules change. Holds PRs #102 to #106.

**v1.32.1-ah68 – 30 Dec (Ahsan, tap the exact spot on the scoring field)**
- **Tap anywhere:** `dirWheel()` is one tap target (`dirtap`) with no position names. `dirSpot()` turns the tap into an angle and a distance, and works out the area and ring from them, so stand totals and names keep working. The position still shows in the green label outside the field. Its inner circle is the same share of the rope as on `chWagon()` (`RINGI`, 56/92), and the field itself is bigger.
- **Saved alongside, nothing changed:** the `fix` event keeps `d` and `dr` and gains `a` (0 to 359, from the batter's own side, as `DIRZ`) and `l` (share of the way to the rope). `compute()` passes them on as `f.a`, `f.l`. Shots without them are drawn as before.
- **Match charts** draws a shot at its own angle and distance. A 4 always ends on the rope, a 6 past it, anything else short of it (`shotLen()`).
- Switching Right / Left after a tap keeps that ball where it is and renames the position.
- Keyboard and screen reader users choose a position by name (`dirKeys()`), out of sight until a key reaches it; that saves the area with no spot.
- No rules change. `test_score_pad.py` and `test_live_visuals.py` updated.
**v1.32.1-ah67 – 30 Dec (Ahsan, confirm the end of each over)**
- After the last ball of an over the scoring page went straight to "New Over: Who Is Bowling?", so that ball's shot could not be put on the field. Now `overEnd()` shows **End of Over** (runs off the over, score) with the field, **End Over** and **Undo Last**. The new batter (after a wicket) and the new bowler are asked for only after End Over.
- Undo on the bowler question goes back to End of Over first and keeps the ball; Undo again takes the ball off.
- The field also stays after the last ball of an innings, beside "Overs complete", "All out" or "Target reached".
- Nothing new is saved with a match: `OVOK` is this phone's own note, so a phone opened or taking over between overs asks once more.
- No rules change. New test `test_over_end.py`; tests that score past an over now tap End Over.

**v1.32.1-ah66 – 30 Dec (Ahsan, scoring field drawn like the wagon wheel)**
- `dirWheel()`, the field tapped while scoring, is redrawn to match `chWagon()` at Ahsan's ask: inner circle and boundary line of one thickness, grass past the boundary, and the eight deep positions named in stands round it. The raised 3D look and the dashed circle are gone.
- Recording is unchanged: the same 16 positions, the same `fix` event with `d` and `dr`. A deep key is the stand and the grass in front of it. The one tapped has a gold stand, or a gold edge inside the circle.
- The ball still travels out as before; its line now has the wagon wheel's colour for those runs (1 white, 2 light blue, 3 navy, 4 yellow, 6 red with a white edge). A deep name stays readable except under a 6.
- No rules change. `test_score_pad.py` updated.

**v1.32.1-ah65 – 30 Dec (Ahsan, Take over scoring on Home)**
- **Home's live match tile** now has **Take over scoring** beside Follow scoring when another device holds the lock. It is the Score page's `locktake` button, with the same second tap; from Home it then opens Score. Before, Take over was only on the Score page.
- **A match on the other channel:** each device keeps its own channel (`pcs_ch`), and Score, Home and the scoring lock follow only that one, so a device on Channel 1 showed No live match while Channel 2 was being scored.
  `othFind()` now looks at the other channel's live match (not nets, not finished; started in the last 12 hours or still being scored). Home and Score show it in a slot of its own (`othSlot()`, `othPaint()`) with the score, who is scoring and a button (`othopen`) that moves this device to that channel and opens Score, where Take over scoring is. It shows only with the `score` permission, and never on a device that is scoring its own match.
- New test `tests/test_other_channel.py`. No rules change.

**v1.32.1-ah69 – 30 Dec (Ahsan, live matches in the theme's dark colour when signed out)**
- **First page, signed out:** cards in Live Now (`.pbc.lv`) have the theme's dark colour behind white writing, in light and dark mode, like the live tile on Home. Results and fixtures stay as they were.
- The colour is `--lvc`, set in `applyTheme()`: the tile colour if white reads well on it (contrast 7 or more), else the theme's top colour, else the tile colour made darker. So the lighter themes (Gold Rim, Floodlight Lime) stay dark and readable too.
- **No rules change.** Test: `test_public_scores.py` checks every theme.

**v1.32.1-ah64 – 29 Dec (Ahsan, fixes from the review of ah59 to ah63)**
- **Scoring lock:** Undo and Change Name asked nobody, so a phone with its cursor in a text box could still undo a ball after another device on the same login took over. `lockOk()` is now the one check for `push()`, Undo, Change Name, the batting hand and the shot direction.
- **A ball tapped in the seconds before the app notices the signal has gone** is marked `off` from the start (`outPut()` looks at the connection itself), so `outRun()` asks who is scoring before it sends it.
- **Correcting a dismissal on a match's own page** goes through `matchFix()`: refused while another device is scoring that match, kept on the phone with no signal, and sent as one change. It used to write the whole match straight to the database. It doesn't make the phone that match's scorer.
- **Byes and leg byes off a no-ball:** new `nx` (`b` or `lb`) with `xr` on a no-ball. They go to extras, not the batter or bowler. Older balls have no `nx` and read as before. Byes, leg byes and runs off a no-ball now include 5 and 6.
- **Partnership** starts again when a batter retires, hurt or out.
- **My Profile with no signal** says so in Membership and the figures, and tries a refused membership again after 20 seconds.
- Tidying: no gap beside the only tile on an unlinked login's profile; the privacy notice names the device number and has a new date; TEST-PLAN HAND-10; one wording for "scoring on another device" (`lkBy()`, `lkTook()`).
- **Sign-in page** (Ahsan, 29 Dec): errors are bold red like the sign-up page (`siSay()`), including those of Forgot password; its confirmation stays in the normal colour and reads the same whether or not the account exists. Every wrong email or password also says “New here? Create an account”. Too many tries has a plain message instead of a code. Wording corrected on sign-in, sign-up and club registration.
- Known limit: the database rules go by login, so two devices on one login are kept apart by the app, not the rules.
- No rules change. New test `test_scoring_fixes.py`; `test_app_scoring.py` now makes byes off no-balls. Help updated.

**v1.32.1-ah63 – 29 Dec (Ahsan, clearer wagon wheel)**
- `chWagon()` redrawn at Ahsan's ask, to be less busy: inner circle, rope, and a ring of eight stands round it, one for each scoring area (`DIRZ`), with its name and the runs hit there. The best stand is gold. The grass runs on past the rope. Every shot is a line in the colour of its runs (Ahsan's pick from three looks, 29 Dec): 1 white, 2 light blue, 3 navy, 4 yellow, 6 red with a white edge and a ball; checked for colour-blind readers. Both circles are one thickness, and so is every line (Ahsan, 29 Dec); a 6 keeps a thin white edge, because plain red is hard to see on green. The stripes, dark outlines and Off / Leg / Straight / Behind labels are gone.
- Still batter at the top, and mirrored when only left-handers are shown.
- `wagKey()`: the key counts each kind, and says how many runs off the bat have a direction when some don't, because the stands then add up to less than the score.
- Shots are spread a little wider inside their area (17 degrees each way, was 10), so fewer sit on top of each other.
- No rules change, nothing new is saved. Tests extended in `test_live_visuals.py` and `test_score_pad.py`. Help updated.

**v1.32.1-ah62 – 29 Dec (Ahsan, My Profile fixes from the code review)**
- The line on the panel no longer says only admins see you. Ahsan, 29 Dec: sharing is about the public; club members always see a player's name, photo and figures under Analytics. The Share pop-up and Help say the same.
- `foMe()`: a failed read of the public page means "not known", not "off". The pop-up then offers Try again. Turning sharing on is refused until the page has been read, so other clubs on it can't be lost.
- `foWait()`: sharing stops waiting after 10 seconds without an answer and says so; with no signal it says so at once.
- An unsaved date of birth in Edit is kept when sharing is switched on or off. An admin can't send a hidden profile ID by tapping it. Under-18s can show or hide their ID again.
- My Juniors shows for a login with no squad name. The favourite star is back on other people's profiles, and Back on phones under 360 px.
- Membership that can't be read says so instead of "Loading…". Closing a pop-up returns to the button that opened it, even if the page was redrawn.
- A new account made from a shared `#fp-…` link opens that page.
- No rules change. Tests added to `test_profile_panel.py`.

**v1.32.1-ah61 – 28 Dec (Ahsan, My Profile redesign and Share button)**
- My Profile is drawn as Ahsan's pick from three mock-ups, "Home panel": one panel (`pfHero()`, `.pfh`) in the theme's colour instead of the club's, with Back, Share, Edit (pencil, no longer a tab) and the favourite star, then photo, styles, club, bio and Matches, Runs, Wickets, Catches. The page people follow (`#fp-…`) uses the same panel colours.
- Overview tiles (`pfOverview()`, `.pfgr`): Recent Form (bars), Career, By Year (up to four years), Best Against (top four), Membership and My Juniors. From 768 px every tile is the same size, two across, and three across from 1,100 px. Phones: closer together, Membership and My Juniors side by side.
- The Let people follow me tile (`foShareCard()`) is gone. The Share button opens `pfShare()`: turn on, send or copy the link, turn off, show or hide the profile ID. It asks for the date of birth only when the profile has none, saves it there, and refuses under-18s. The terms are still asked first.
- Membership is passed to the tiles only on your own profile, says it is private, and never goes on a shared page. Who can read it has not changed. The tile now shows the club's own fee names.
- The club ID moved off the panel; it is under Edit → Club, on Club Profile and on Our Club.
- No rules change. New test `test_profile_panel.py`. Help and the privacy notice updated.

**v1.32.1-ah59 – 28 Dec (Ahsan, one device scores at a time)**
- Aamir's scoring lock goes by device as well as by account. Before, the same login on a phone and an iPad could score one match at once.
- `locks/<matchId>` gets `dev`, a random number each device makes once and keeps (`pcs_dev`). `lkMine()`, `lkTaken()` and `lkName()` decide everywhere, including balls scored with no signal. A lock without `dev` (older versions) still goes by account.
- Your other device says **You are scoring this match on another device**, with **Take over scoring** (tap twice). The first device then stops. The 45 minutes are unchanged.
- No rules change: the rules already allow the extra field. New test `test_device_lock.py`. Help updated.

**v1.32.1-ah58 – 28 Dec (Ahsan, fixes from the review of ah51 to ah57)**
- Built on ah57 (PR #94), so merging this one brings all of them in.
- **Who scored a match can't be changed by another scorer.** Anyone who could save a match could also take people off the list inside it, because Firebase doesn't check what a save leaves out. The list is now `clubs/<club>/scorers/<matchId>/<pc-id>`, beside the match: a login adds its own ID once, and nobody in the club can change or remove one. Only club members can read it (it was public). It is noted on the phone and sent once the change it goes with is online (`scorerAdd()`, `scorerSend()`), so it works with no signal, and a change that is refused lists nobody. Clear Test Data and Reset my test area clear it with the matches.
- **IDs are never given out twice, enforced by the rules.** Someone could delete their own `pids/<id>` directly and leave it free for another person. Now it can only be marked `{gone:true}`. A junior's ID (`j:true` from this build) can still be deleted, and can't be listed as a scorer; one made before this build is marked as taken when the junior is deleted.
- **Correcting a dismissal in a past match** adds the person to that match's list.
- **Play-Cricket Entry** on the scorecard showed a piece of code on the button. Buttons in a group now all have a symbol or none: Match Report, Watch on YouTube, Start 2nd Innings, scoring from Play-Cricket and Sound Studio.
- **Batter names on the phone scoring panel**: the whole line is a button, 44 px high. Every scoring key is still on the first screen (10 px lower).
- CLAUDE.md: the scoring lock's fields, and the two exceptions to hard rule 10. Unused code removed.
- **Rules change** (header ah58): new `scorers`, `matches/<id>/scorers` removed, `pids` as above. Until this is merged, Dev's published rules refuse the new list, so a preview shows "not recorded".
- Tests: `rulecheck.js`, `test_ids.py`, `test_layout_five.py`, `test_clear_test_data.py`, `test_delete_account.py`, `test_privacy_fixes.py`.

**v1.32.1-ah57 – 27 Dec (Ahsan, five layout fixes from the design review)**
- Built on ah56 (PR #93), so merging this one brings all of them in. Ahsan picked these five from a review of 48 pages with the design skills.
- **Scoring on a phone (under 700 px):** new `quickHtml()` panel (`.qk`): batting side, score, overs, need and required rate, both batters (still tap a name for its options), bowler and this over. The keys follow, then the full `liveInfoHtml()` panel, unchanged. The header is one short row of text with **Exit**. The keys keep their look and size.
- **Scoring on an upright iPad (820 to 1099 px):** the score column is slightly wider and its tables use the phone's spacing, so This bowler, Last 5 and This spell are not cut off.
- **Club Squad on a phone:** name, role, usual team and Card with ✕ are four boxes of one size, two across, 40 px high (Ahsan, 28 Dec). The boxes for adding a player match.
- **Drop-downs on an iPhone** were drawn shorter than the boxes beside them, because Safari ignores `min-height` on them. They now have a `height`, across the app.
- **Symbols on buttons (Ahsan, 28 Dec):** no emoji on buttons any more. `BI` holds one-colour symbols that take the colour of the button's writing: white on dark, black on light.
- **Top bar and sliding menu** say Pavilion next to the badge, signed in and out (Ahsan, 28 Dec); it said Pitch Comedians, which the badge already says.
- **After a match:** Match Report, Final Scorecard, Highlights, Add fines and Undo Last are all 3D keys with a symbol, in the same grid as the other scoring buttons.
- **Club Fines on a phone:** By Player shows name, a small line with the fines and what is paid, then Owed and Paid all.
- **Button groups on a phone:** `.row.eqb` makes every button in a group one size (`w1` first item on its own line, `e3` three across, `e1` one a line, `eq3` three across on an iPad). Use it for any new row of buttons.
- **Availability, This Week:** the Yes, No, Yes (H) and Back-up headings use the readable text colours. The whole-app layout test only sees them in a week that has a fixture, which is why it passed on Sunday and failed on Monday.
- **No rules change of its own** (the version in the first line only). Tests: new `test_layout_five.py`.

**v1.32.1-ah56 – 27 Dec (Ahsan, the whole menu slides in)**
- Built on ah55 (which holds ah53 and ah54), so merging this one brings all of them in.
- **One sliding menu on every screen** (`drwBody()`): Home, Match Centre, Analytics, Media, Settings, More, with Me at the bottom. More (the information pages, `HB`) and Me (`avRows()`) open inside it, with a way back. The sections there are always the three, whatever tabs a person picked for the phone's bottom bar. Signed out it lists the information pages only, as before.
- **The icon rail (iPad) and side menu (computer) are gone**, so pages use the whole width. `.appnav` is the phone's bottom bar only; it stays in the page, hidden, from 768 px up because the layouts look for it. The computer's lists of section pages and favourites went with it: section pages are on the section's own page, favourites on Home.
- **One bar at the top** (`appBar()`): the coloured bar of ah54, signed in too, with the gear at the right. Header tile, cards and bar line up at the same edges (`--pi`).
- **The bar is full width and stays at the top** while scrolling, on every screen and page, phones too (`.abw` holds `.abar`; Ahsan, 27 and 28 Dec; a rounded tile was tried and put back). The header of a page without the bottom bar (signed out, waiting for approval) is a tile of its own.
- **The bar is white, or a dark card in dark mode** (`--abc`, `--abi`), like the phone's bottom bar, so it stands apart from the tiles in all ten themes. A Top bar colour picked by hand (`own` in `pcs_theme`) or the club's own colour is still used (`html.topo`). The phone's status bar (`theme-color`) matches it.
- Every menu row is one class, `.drr`: 15 px, weight 600, 24 px icon, and the same tile for the page you are on.
- **About**: the text about the app is out until Ahsan writes it. Version, contact and the icons' credit stay.
- Upload CSV on Fixtures lines up with the buttons beside it.
- **No rules change of its own** (the version in the first line only). Tests: `test_app_bar.py`, `test_nav_layout.py`, `test_me_menu.py`, `test_favourites.py`.

**v1.32.1-ah55 – 27 Dec (Ahsan, our own ball on the sign-in pages)**
- Built on ah54 (PR #91). `signin-ball.webp` is replaced: two views of Ahsan's own match ball, cut out of photos Ahsan took on 27 Dec. Same size and layout as before (two balls side by side, 360 px each, clear background), so nothing else about the pages changes.
- The maker's gold lettering is painted out, so the pages don't look as if the maker backs the app.
- The credit to Ryan Dickey, whose photo was used until now (ah37), is gone from `suFoot()` and the About page, because the photo is no longer used.
- **No rules change** (only the version in the first line). Live needs no new file beyond ah37's list: `signin-ball.webp` keeps its name.

**v1.32.1-ah54 – 27 Dec (Ahsan, new first page when signed out)**
- Built on ah53 (PR #90). Ahsan picked "Match Cards" from three mockups, with Latest Results and Coming Up as swipe cards too.
- **First page** (`rPub()`): Live Now, Latest Results and Coming Up are each a row of equal cards to swipe (`pbSec()`, `pbLive()`, `pbRes()`, `pbFx()`). Dots on a phone or iPad, arrows with a mouse. Buttons at the top (`PB.f`) show all, live, results, fixtures or one club; **See all** opens a row as a grid. Clubs are round badges that open the club's page.
- Live cards show the innings break and what is needed; result cards show both scores with overs, the winner in bold. No player is named, as before.
- The card at the bottom reads "Play, Score or Manage a Cricket Club?" (Ahsan's wording, 27 Dec).
- Each part is redrawn only when it changed (`data-p`), so a new ball doesn't move a row someone is swiping.
- **Bar at the top of every signed-out page** (`appBar()`): hamburger, badge and name, and Sign in. The club and match pages no longer repeat the badge and Sign in under it.
- With no public club: the badge, why it is empty, Sign in and Create an account, and what signing in gives.
- `foSum()` rows also hold overs, team colours, who batted first and the competition, for the cards. They stay on the phone; nothing new is saved in the database.
- **No rules change of its own** (the version in the first line only). Tests: `test_public_scores.py` extended.

**v1.32.1-ah53 – 27 Dec (Ahsan, the Me section reorganised)**
- Built on ah52 (PR #89). Ahsan: Me should be about the person; admin pages behind one Admin entry; app settings out of Me; Help, FAQs, Privacy, Terms and About under a hamburger.
- **Me** (`avMenu()`): My Profile, Following, My Clubs, My Juniors, Favourites, Account Settings, one **Admin** entry (opens `#admin`, only for people with an admin page) and Sign out. Admin pages show an **Admin menu** button in their header, because phones in a browser have no Back button.
- **Hamburger and gear** (`HB`, second build, after Ahsan tried it). Phones and signed-out pages: a flat strip on top (`appBar()`), and the hamburger slides a panel in from the left (`drwOpen()`, kept outside `#app` so a redraw can't close it; tap beside it, swipe left or Escape closes). iPad and computer: no strip; **More** and **Settings** sit at the foot of the side menu above Me (`navEnd()`), and More slides the same panel in over it (third build; it was a card in the second). Main rows of the side menu, the panel and Me are one size: 15 px, weight 600, 24 px icons; the smaller lists under them are both 14 px (fourth build). The side menu's top part (`.navtop`) scrolls on its own. Not in scoring mode, on the overlay or on the supporters' page. Signed out there is no gear.
- **App Settings** (`#settings`, `rSettings()`): light or dark, App Colours, notifications (the same card as in Account Settings, `pnCard()`), weather on Home, app version. App Colours (`#colours`) is no longer in Media or Account Settings; old links and favourites to it still work.
- The test area card on a preview's Home is as wide as the panel under it.
- **Account Settings**: new Personal Information card (name, email, date of birth, postcode, with Edit), and Notifications is now Communication Preferences.
- **About** (`#about`, `rAbout()`, signed in or not). Terms is now called Terms of Use. `#help-faq`, `#help-map` and `#help-new` open one part of Help. The Help, Privacy and Terms links at the bottom of Home have gone.
- **No rules change of its own** (the version in the first line only). Nothing new is saved.
- Tests: new `test_app_bar.py`; `test_help.py`, `test_nav_layout.py`, `test_menus.py`, `test_membership.py` and `applib.py` follow the new menu.

**v1.32.1-ah52 – 27 Dec (Ahsan, IDs instead of emails)**
- Built on ah51 (PR #88). Ahsan: emails are personal data and must not be public, except the contacts a club puts on its profile; everyone, every match and every tournament has an ID, and a match lists its scorers by ID.
- **No email in public records**: `clubIndex/<club>` no longer holds the owner's email (`ciRec()`; the Masters' club list reads it from the club's private user list), and tournaments (`by`, `adj/<id>/by`, a co-admin's name) hold an ID or a name. Availability, fines, nets streams, standby privacy, juniors' consents and the scoring lock also save the ID (`myId()`); records of those saved before keep the email, which only club members can read.
- **Everyone has an ID**: `idEnsure()` gives one as soon as there is an account, before any club, in `people/<uid>`; it comes along into every club. The Masters' login has one too (one shared login, so one ID for the four). No ID is made from an email any more.
- **Scorers**: `matches/<id>/scorers/{<pc-id>: time}` lists everyone who started, scored, undid or renamed in a match (`scorerAdd()`), with no signal too. This replaces ah50's private `starters`, which is gone (never released). It was kept out of the match because public club and tournament records tied a login to an email; they no longer do.
- **Match and tournament IDs**: `ma-` and `to-` plus the key they already had. Shown at the bottom of the scorecard page and the tournament page to people in the club.
- **Admin → Look Up an ID** (`#idlook`, permission `users`): a match, tournament, person or club by its ID. Own club only; Masters every club.
- **Emails in Public Records** on Clear Test Data (Master) replaces ah50's card: puts the ID in place of each email in old matches, clubs and tournaments, or takes it out when that person has none.
- **Delete my account**: their ID stays on matches they scored; `pids/<id>` becomes `{gone:true}`, so it points at nobody and is never given out again.
- **Rules change** (header ah52): `scorers` accepts only the ID of the login writing it; an `@` is refused in `matches/<id>/by` and in tournaments (one already there may stay, so old matches can still be scored); `clubIndex` refuses an email; `starters` removed; a new club owner's user record must carry their own email.
- My Profile on very narrow phones (320 px): the Recent form circles shrink to fit instead of pushing the page sideways.
- Tests: new `test_ids.py`; `rulecheck.js` now checks every level below what is written, as Firebase does. Also checked with Google's Realtime Database emulator.

**v1.32.1-ah51 – 27 Dec (Ahsan, Home panel as wide as the tiles)**
- Built on ah50 (PR #87). On phones the coloured panel at the top of Home ran edge to edge while the tiles under it had a 16 px margin. It now has the same margin and the same corners as the tiles, with a small gap above. iPad and computer already lined up and are unchanged.
- The **Club Profile % complete** card at the bottom of Home was held to 520 px, so it was narrower than the tiles on iPad and computer. It now fills the same width.
- **No rules change of its own** (the version in the first line only). New test: `test_home_width.py`, eight screen sizes with and without a live match.

**v1.32.1-ah50 – 27 Dec (Ahsan, privacy fixes from the review of PRs 70 to 86)**
- Built on ah49 (PR #86). Fixes what the review of ah36 to ah49 found.
- **Delete my account, email on matches**: `matches/<id>/by` held the email of whoever started the match, and anyone can read matches. It is now emptied (`delPaths()`).
- **New matches no longer save the scorer's email.** Who started a match is now their login id in new `clubs/<c>/starters/<matchId>` (`{u, at}`), read by user managers only. Not in the match itself: a login id is also in public club and tournament records next to a name or email, so there it could be matched to a person. Delete my account clears it. Matches saved before keep it until a Master presses **Clear Emails** in the new card on Clear Test Data (Ahsan's decision, 27 Dec): it empties only `matches/<id>/by`, in every club, test areas and the old top-level `matches` too.
- **Delete my account, access removed**: Remove Access and Delete on the Users page took the squad link off the login, so squad entry, card, names, availability and fines stayed. The link is now kept in new `clubs/<c>/exlinks/<uid>` (`{m, at}`, `exKeep()`), used only for deleting, and forgotten when that name is linked to someone again (`exFree()`). `delLoad()` also looks in every club for a profile, juniors, link or notifications left behind. Someone removed before this build is told to ask a club admin.
- **Junior teams**: signed-out and club pages (`foJr()`, `foJrFx()`) also leave out teams marked Junior in Club Profile (`FO_JT`, `pubJt()`), whatever they are called. If that list can't be read, nothing of the club shows.
- **Block**: someone blocked before they had a club stays blocked once they join one (`blVia()`).
- **Signing out** clears the saved role and email of every club, not only the open one (`whoClear(true)`).
- **Let people follow me** asks for the terms first. Reports keep the login id of who dealt with them, not their name (`rbBy()`). Juniors' consents kept on the phone no longer include the parent's login (`keepJf()`); they are still kept, because without them full names could go into matches scored with no signal.
- **Rules change** (header ah50): new `exlinks` and `starters`; `matches/<id>/by` can be emptied by its owner; someone whose access was removed may ask for only the records with their own email or login; `players/<pid>` needs a saved date of birth in or before the year that makes them 18 (rules can't work out the exact day; the app does). New indexes on `by`, `uid` and `mid`.
- Tests: new `test_privacy_fixes.py`; more in `test_delete_account.py`, `delete_rules.js` (now reads too) and `rulecheck.js` (1,012 checks). Also checked with Google's Realtime Database emulator.

**v1.32.1-ah49 – 27 Dec (Ahsan, Undo Last symbol)**
- Built on ah48 (PR #85). Fix: when choosing a batter or bowler, **Undo Last** showed the text `${KI.undo}` instead of its arrow (`picker()`: the button was in plain quotes, so the symbol was never filled in). Since ah27.
- **No rules change** (only the version in the first line). New test: `test_button_symbols.py`, which opens each of those choices and looks for unfilled code on the page.

**v1.32.1-ah48 – 27 Dec (Ahsan, everything joined into one build for testing)**
- Holds ah46 (PR #84, which has #70, #74 to #78 and #81 to #83 in it), ah45 (PR #80, notifications) and ah44 (PR #79, links and media), on Dev's `main` at ai39. Why: a preview shows one build at a time, so these could not be tried together. Merging this one brings all of them.
- **One service worker**: `swReg()` registers `sw.js` once and notifications use that registration. `sw.js` loads `sw-push.js` outside a `try`, so a failed download is tried again instead of leaving notifications out for good. Both files must be uploaded to Live.
- **No signal and notifications**: a ball scored with no signal leaves no notice (`pnEvent()`, `pnQueue()`), so nothing old goes out as new.
- **More than one club and notifications**: a tapped notice opens `#pn-<club>__<page>` (`pnOpen()`), which switches club first if needed. Signing out or **Turn off here** removes this device in every club, and no longer waits for the database to stop notices on the phone.
- **More than one club and no signal**: My Clubs won't switch club while balls are waiting to be sent, because they only send while their own club is open.
- **Shut out and notifications**: someone a Master has shut out can't leave a notice or turn them on (rules), and the sender skips them.
- The YouTube frame on the signed-out match page uses `ytFrame()`.
- `privacy.html` shows the Pitch Comedians Gmail on Dev only, like the app; anywhere else it says to ask the club's admins until Live has its own address.
- **Rules change**: `pushq` refuses a login in `banned`. Tests: new `test_joined.py`, more cases in `rulecheck.js` and `push_unit.mjs`.

**v1.32.1-ah46 – 27 Dec (Ahsan, live scores without signing in)**
- Built on ah40 (following clubs and players) and the builds it holds (PR #81), with ah47 (PR #83, report and block) and ah43 (PR #82, no signal) merged in. The live connection being off while signed out no longer counts as a lost signal (`netSet()`, `netBack()`). Why: Apple wants public content open to everyone, and sign-in was the first screen.
- **First page when signed out** (`rPub()`, `#home`): Live Now, Coming Up, Latest Results and Clubs, with Sign in at the top. A match opens `#pm-<club>.<matchId>` (`rPubMatch()`: Live, Scorecard, Summary, Highlights and the YouTube video), and a club opens ah40's page `#fc-<club>`. Every other page still asks to sign in, and join links still open sign-up.
- **Only clubs with `clubIndex/<club>.fol` on**, the same switch as following. Its card in Club Profile now says **Open to the public** and what that shows. Players who share their figures are still only shown to people with a login.
- **Junior matches and fixtures are left out** (`foJr()`, `foJrFx()`: match category, or U13 / Under 13 / junior / colts in a team name, title or competition), as are matches left out of career stats, and matches with no ball for 12 hours are not called live.
- **Doesn't use Firebase's 100 connections**: signed-out pages read with plain web requests (`pubGet()`), which Firebase doesn't count, and the live connection is off (`netCheck()`) until someone signs in or signs up. Before this, everyone on the sign-in page held one. Scores refresh every 30 seconds, one match every 15. Only the last few balls are fetched each time (`pubMatch()`). Fixtures and results are kept on the phone for 30 minutes, without player names. The supporters' page (`?watch=1`) still uses a live connection.
- The first page asks up to 30 public clubs for live matches, and shows fixtures and results from the first 8 by name.
- `wBody()`, `wScore()` and `wFrame()` are now shared with the supporters' page. Batters' names there are no longer buttons that do nothing.
- **No rules change** (only the version in the first line): everything read was already public. Tests: new `test_public_scores.py`; `mockfb.js` answers plain web requests for public paths only.

**v1.32.1-ah47 – 27 Dec (Ahsan, report and block, and terms at sign-up)**
- Built on ah40 (PR #81), which holds #75 to #78. Why: Apple (guideline 1.2) and Google Play (User Generated Content) ask for these in any app where people add photos or text.
- **Report** (`rbBar()`): at the bottom of a player's page, the club page, a tournament, and the club and player pages people follow. Reports go to the club's user managers and the Masters. Reports about a club page, about a player without a club, and any the sender keeps from the club, go to the Masters only (`reports/_team`). Only Masters can read who sent one (`reporters/`). A club admin never sees, or closes, one about themselves.
- **Admin → Reports** (`#reports`, permission `users`) and a card on Home: remove the photo (career card, profile and the page people follow), mark as dealt with, open again. Masters can also remove a club's crest and bio, and shut someone out of the whole app (`banned/<uid>`, refused by the rules too). Someone shut out can still read the terms and delete their account.
- **Block**: on a player's page. Their photo and page go for that person only (`blocks/<uid>`); they aren't told, and their name stays on scorecards and in team figures. Unblock in Account Settings.
- **Terms** (`#terms`, `TERMS_V`): a tick box at sign-up, with Google and Apple too. Older accounts are asked once, before their first upload, profile, club page, junior or tournament save. Scoring never waits for it.
- **Word filter** (`rude()`): names, bios, club pages, match and tournament names. Whole words only, so real names pass. Photos can't be checked by the app: that is what Report is for.
- **Complaints address**: `complaints()` is the one place in the app. The Pitch Comedians Gmail shows on Dev and previews only; Live shows none until it has its own (see Waiting for Live).
- Reports and who sent them are deleted 12 months after they are dealt with, when a Master opens the page.
- On small phones on their side, the sign-in pages were tightened so they still fit with the new box and link.
- **Rules change**: new `reports`, `reporters`, `blocks`, `terms`, `banned`; a shut-out login is refused everywhere; user managers may delete a member's card photo and `playerpics`.
- Tests: new `test_report_block.py`; more cases in `rulecheck.js`; `test_signup_fit.py` now covers the name page after Google or Apple.

**v1.32.1-ah43 – 27 Dec (Ahsan, scoring and opening the app with no signal)**
- Built on ah41 (PR #78), which holds ah42 (#77), ah39 (#76) and ah37 (#75). Why: unsent balls were only in the page's memory, so a lost signal and a closed app lost them, and the app could not open without the internet.
- **Balls are kept first, then sent.** `save()` writes the match to the phone (`outPut()`, localStorage `pcs_out|<site>|<club>|<match>`) and `outRun()` sends it, trying again until it is in. It sends with a Firebase transaction (`db.tx`), which only goes in if the online event log is one this phone started from or sent itself. It sends only the parts of the match changed on this phone, so a YouTube link or name changed elsewhere stays.
- **Nobody's newer score is overwritten.** If the match was scored on another phone, taken over or deleted meanwhile, the balls are set aside (`pcs_held|…`) and Home and Score show **Which score is right?** (`outCards()`). This also covers the same login scoring on two phones. The lock itself (Aamir's) is still per login.
- **Starting a match with no signal** works: the match, lock, fixture link, saved squads and channel are written once there is a connection. A channel given to another match in the meantime is not taken over.
- **Opening with no signal**: new file `sw.js` (service worker) keeps the page, `config.js`, Firebase, fonts and sign-in pictures. The network always comes first, so new versions show at once. It leaves the overlay, the supporters' page, `live/` and `/p/` previews alone. What the app last read (`KEEPP`: live channels, matches, fixtures, squad, roles, logos and so on) is kept in IndexedDB `pcs_keep`, and the last confirmed role in `pcs_who|…`; both go at sign-out. The database rules still check every write.
- Opened with no signal, other edits are refused with a message, so an old copy can't be saved over a newer one. `outWipe(uid)` clears one login's data from the phone (used by account deletion).
- Fix: someone who signed in after the page had opened did not see that another phone was scoring until they reloaded (`lockSub()`).
- Not covered: nets sessions, and signing in, still need a connection. Not checked on a real iPhone yet.
- **No rules change** (only the version in the first line). New files: `sw.js`, `tests/test_no_signal.py`; `tests/mockfb.js` can now lose its signal (`__net(false)`). Also checked with the real Firebase SDK, sign-in and these rules on the Firebase emulator, with two phones.

**v1.32.1-ah40 – 27 Dec (Ahsan, follow clubs and players, with or without a club)**
- Built on ah39 (PR #76, League News), ah42 (PR #77, Google sign-in), ah41 (PR #78, delete my account) and ah37 (PR #75). Why: Ahsan wants people who are not in a club to log in, set up a profile and follow clubs and players, like the Stumps app, and join one or several clubs later.
- **Accounts without a club**: a fourth choice at sign-up, **Just Follow for Now** (`SU_WAYS.follow`), and **Not now** on the club step. `rFan()` draws the few pages they can open: Following (their Home), Find, My Profile with a new **About me** bio, My Clubs, Account Settings, App Colours, Help, Privacy. People waiting for an admin can use them too. Nothing inside a club opens without that club's admin.
- **Club page** `#fc-<clubId>` (`rFoClub()`, `foSum()`): record, results, team figures, league tables. It is worked out on the phone from the club's last 60 matches and kept for 30 minutes. Junior, unfinished and test matches are left out and nobody is named unless they share. Off until the owner or a user manager taps **Open to followers** on Club Profile (`clubIndex/<id>.fol`).
- **Player page** `#fp-<pc-id>` (`rFoPlayer()`): name, photo, style, bio and career figures from clubs that are open. Off until the player turns on **Let people follow me** on My Profile; needs a date of birth showing 18 or over. Turned off, unlinked or removed by an admin, it goes.
- Old statistics are never read by these pages (hard rule 10).
- **More than one club**: `#myclubs`. `members/<uid>` keeps `c` (the club that opens) and gains `l` (every club joined or asked). `memSet()`, `memElse()`. Off on previews.
- A profile made before joining, with its ID, is copied into the club that lets the person in.
- `insLoad()`'s counting is now `insCollect()`, shared with the player page. `test_clubs.py` looks for the club step's new heading.
- **Rules change**: new `follows`, `people`, `players`, `playerpics`; `members.l`; `clubIndex.fol`; `bio` in profiles. Until they are published (at the merge, on Dev) anyone but the Master sees "Saved on this phone only", and the choices go up by themselves later.
- New file: `tests/test_follow.py`; `tests/rulecheck.js` has the new paths.

**v1.32.1-ah45 – 27 Dec (Ahsan, phone notifications)**
- Built on ah41 (PR #78), which holds ah42, ah39 and ah37. **Rules change**, a new sender to set up, and two new files beside `index.html`.
- Me → Account Settings → **Notifications**: on or off for this device, four switches (match started, wickets, result, "Are you available?") and **Send me a test**. Hidden until the sender is running (`pushinfo`); a Master sees "Not ready yet". On an iPhone in Safari it explains Add to Home Screen.
- `pnEvent()` runs after each ball (`push()`) and leaves a notice at `pushq/<id>` for matches with `match.pn`. New Match has a tick box for it, ticked for fixtures and tournament matches. `match.pns` remembers that the start was announced. `pnUndo()` takes back a notice that hasn't gone.
- Availability → This week: **Ask the N who haven't answered** (`availAll` or `fixtures` permission), at most every 6 hours.
- The sender, `tools/push/worker.mjs`, is a Cloudflare Worker separate from `pc-relay`, run every minute. It also asks once by itself, at 6 pm from 5 days before a fixture. Set-up and how it works: `docs/NOTIFICATIONS.md`. Keys live only in Cloudflare.
- Uses Firebase Cloud Messaging, fetched only when someone turns notifications on. `sw.js` is the app's one service worker; `sw-push.js` holds only the notification part.
- Rules: new `clubs/<c>/push/<uid>` (own only), `clubs/<c>/asked` and `pushinfo` (written by the sender only), `pushq` (match news needs `score` in that club; nobody can read it).
- Signing out turns that device off; deleting an account (ah41) removes the choices and addresses. Privacy notice and Help updated.
- New files: `sw.js`, `sw-push.js`, `tools/push/worker.mjs`, `docs/NOTIFICATIONS.md`, `tests/test_notifications.py`, `tests/test_push_unit.py`, `tests/push_unit.mjs`.

**v1.32.1-ah42 – 27 Dec (Ahsan, sign in with Google, and Apple ready for later)**
- Built on ah37 (PR #75) and ah39 (PR #76, League News on Home). Why: Ahsan asked for Google and Apple next to email, instead of texted codes, which cost money for each text.
- **Google**: a button on the sign-in page, and on the email question when signing up (after the name and 18-or-over questions). It skips the password and the confirmation email, because Google has already confirmed the address. The club's admin still approves everyone.
- **Apple is built but hidden** until it is switched on in Firebase, which needs a paid Apple Developer account. No code change is needed then: `oaCheck()` asks the site's own Firebase project which providers are on, and whether the site's address is an authorised domain, and shows the buttons that will work (kept on the phone as `pcs_oa`). The Dev site always shows Google.
- A new Google or Apple login that starts on the sign-in page is asked its name and 18 or over first (`rOaNew()`, before `rNoClub()`). `pcs_18` on the phone remembers which login has answered.
- Account Settings says how you sign in, instead of offering a password link to someone who has no password. Privacy notice and Help updated.
- `oaGo()` opens the pop-up straight after the tap, because Safari blocks it otherwise. Not checked with real Google or Apple accounts yet.
- **No rules change** (only the version in the first line). Tests: new `test_google_apple.py` (a pretend sign-in), and `test_signup_fit.py` now runs with both buttons showing. `test_clubs.py` still looked for ah37's old club page heading and failed without the PR check noticing: it now looks for the search box, and prints `FAILED:` so the check stops on it.

**v1.32.1-ah41 – 27 Dec (Ahsan, delete my account)**
- Built on ah42 (PR #77), which holds ah39 (PR #76) and ah37 (PR #75). Why: the App Store (guideline 5.1.1(v)) and Google Play both require people to be able to delete their account in the app, and Google also wants a web link. ah40 is following clubs and players, built separately; what it saves is already covered.
- **Me → Account Settings → Delete my account** (`#delete`, `rDelete()`): lists what goes and what the club keeps, asks for the password, and deletes straight away. The same address works signed out, so `…/#delete` is the web link for the store listings. Also linked for people with no club, waiting, or removed.
- **Scorecards** (Ahsan's choice, 27 Dec): the name becomes "Former player 1", with a number of their own, in matches, nets and match reports. A tick box leaves it. Figures don't change.
- **Deleted**: login, `users`, `profiles`, `members`, `prefs`, `pids`, squad entry, career card, availability, membership payments, `treq`, tournament co-admin entry, scoring lock, their entry on the club's contact page, and their email wherever it was saved as "added by". **Kept without a name**: fines.
- **Juniors** they look after are deleted too, with their squad entry and their name on scorecards. If another parent has added the same child, the child stays.
- **Club owners** pick an Admin to take over, or the Pitch Comedians team (`clubIndex.by` is then empty). The Masters' login can't be deleted.
- How: `delRun()` signs in again (`delAuth()`: password, or a Google or Apple pop-up, cancelling Apple's token), then `delPerson()` for each squad name, then `delPaths()` in one all-or-nothing write, then the login. A lost signal part-way is safe: tapping again finishes.
- **Rules change**: new `leaving/<uid>`, and a "this is mine and I am leaving" rule on each path above. Nobody can use it on anyone else's details. It works in suspended clubs too.
- The privacy notice, `privacy.html` and Help say how.
- Tests: new `test_delete_account.py`, which replays every write against the rules (`tests/delete_rules.js`, also run by hand against Google's database emulator). `rulecheck.js` can now check several writes at once.

**v1.32.1-ah39 – 27 Dec (Ahsan, League News on Home)**
- Built on ah37 (PR #75), which holds #70 and #74. Why: Ahsan asked for a news section on Home, like Cricinfo's, from the Cherwell League's website.
- New Home tile **League News** (`news` in `HT`), wide and in the usual tiles after Coming Up. The first headline is the big one, up to four more sit beside it (below it on a phone). Each opens the league's page, PDF or booking form in a new tab. People who have already chosen their own tiles add it from **Add or change tiles**.
- `nwParse()` reads the links between the "News" heading and the next heading on the league's front page, which has no feed and no dates. Headline and link only: no story text or pictures are copied. **Added 27 Dec** is the day the app first saw a headline; headlines there the first time carry no date.
- `nwGo()` reads the page through the existing relay (no relay change) when the saved copy is over 6 hours old and someone opens Home, and saves it for the whole club. If the page can't be read or its News heading goes, the last headlines stay. Nothing shows until there is something to show.
- Cherwell League clubs only (`nwOk()`).
- Data: new `clubs/<club>/league/news` `{at, items:[{t, u, d}]}`. The existing `league` rule covers it, so the rules are the same as ah37; only the version in the first line changes.
- Tests: `test_test_areas.py` really reloads the page before checking that a reset keeps the club ID (it could fail by chance, depending on when a league save landed); `test_clubs.py` has its out-of-date check put right, as in PR #77.
- New files: `tests/test_league_news.py`, `tests/fixtures_lg/home.html` (made to match the league's front page).

**v1.32.1-ah44 – 27 Dec (Ahsan, links, commentary, YouTube and downloads ready for a phone app)**
- Built on ah37 (PR #75). Why: four things in the app plan of 25 Dec would break inside a store app. The app itself is still parked: nothing here builds it. It is written against Capacitor 9 and has not been tried on a real phone inside an app.
- `inApp()` is true only inside Capacitor. On the website it is false and the pages behave as before, apart from the fix below.
- **Links**: `siteUrl()` is the address for every link that leaves the phone (supporters' page, overlay, join, tournament, Nudge the admin). On the website it is the page's own address, so previews and Dev still link to themselves. In an app it is the public Live or Dev address, by `APP_ENV`. The overlay Preview stays inside the app.
- **Commentary** (Ahsan, 27 Dec): in an app the Sound Studio clips always play first, whatever **Use recorded clips** says (`clipsFirst()`). The computer voice only fills gaps, and only where there is one (`canSpeak()`). The Stream page says so and lists the moments with no clip (`appClipNote()`).
- **YouTube**: `?ytplay=<video id>` makes `index.html` a player and nothing else. In an app, **Watch here** shows that page from our website (`ytFrame()`), because YouTube refuses to play straight inside an app (error 153). It works only once the site it points to has this version.
- **Files**: `saveFile()` replaces the five separate download snippets (backup, tournament picture, fixtures template, membership and fines lists). In an app it opens the phone's share sheet. If the backup isn't saved there, Clear test data stops before clearing anything. `shareIt()` does the same for sharing text.
- Fix, website too: `hush()` stops the computer voice and any line still waiting. Before, a recorded clip could be talked over by the second commentator's line.
- Rules: same as ah37, only the version in the first line is new. New test `tests/test_phone_app.py`.

**v1.32.1-ah37 – 26 Dec (Ahsan, new look for signing in and up: "One Over")**
- Built on ah36 (PR #70) with Dev's `main` (Aamir's ai38 and ai39) and ah38 (PR #74, players available on Home) merged in. Why: Ahsan picked this from three clickable designs, and wants it as its own PR, so the Dev merge can go with or without it.
- **Signing up is an over**: one short question for each ball: what brings you here, name (with 18 or over), email, password, confirm the email, your club. A ball rolls in for each. Then "That's the over. All done from you" while the club's admin decides. The rules are the same as ah28: everyone confirms their email, no club codes, the admin approves everyone.
- `suPage()` draws every signed-out page and the steps after signing up (`rLogin`, `rSignup`, `rVerify`, `rNoClub`, `rPending`) as two rounded tiles, the picture (`.ovh`) and the page (`.ovb`): one above the other on a phone and an upright iPad, side by side from 900 px and on a phone on its side. The picture stays put between pages, so the balls and steam carry on. It replaces `suTop()` and `.suhd`.
- `rSignup()` is still one form (`#sf`), showing one part at a time, so password managers see the email and password together. The steps have their own addresses (`#signup-join`, `-email`, `-password`), so the phone's Back goes one ball back with nothing lost. `suGo()`, `suNext()`.
- `SUV`: the picture. The balls are a real photo; steam rises from the badge's chai cup, drawn live (WebGL). The badge has no opening animation (Ahsan, 26 Dec). With pictures missing, no WebGL or "reduce motion" on, the pages still work.
- **Every page fits the screen without scrolling**: `SUV.lay()` measures the room left under Dev's red strip and above a preview's purple one, tightens the page tile in up to three steps (`data-c`, `.c1`, `.c2`) and gives the picture the rest. It runs again when the screen turns or the words change. Pages that are long by nature (registering a club, a list of clubs) still scroll, and so may the smallest phones, or a small phone on its side.
- **Clubs are searched for, not listed** (Ahsan, 27 Dec): the club step shows a search box only. After two letters up to five matches appear as buttons (`jnFound()`, `clubpick`); the picked club then replaces the box, with **Change** (`clubunpick`). A club from a join link is picked already. Words like "cricket club" alone find nothing. The radio buttons for clubs are gone.
- **Repaired badge**: the outer gold ring was cut off at the top left of the app's logo. `PCLOGO` is a repaired copy, so Home, the live score page and the overlay's waiting screen have it too. `logo.png`, used for YouTube thumbnails, is unchanged.
- New files beside `index.html`: `signin-pitch.webp`, `signin-grass.webp`, `signin-ball.webp`, `signin-badge.webp` (about 215 KB together). They must be uploaded with the release: see Waiting for Live. To change the ball, replace `signin-ball.webp` (two balls side by side, 360 px each, clear background).
- Ball photo: "Untitled" by Ryan Dickey, https://www.flickr.com/photos/meesterdickey/432953804, CC BY 2.0, cut out, recoloured and shaded. Replaced by our own ball in ah55, so the credit is no longer needed.
- Tests: `test_signup_page.py` follows the new steps, Back, late updates, missing pictures and the tiles at eight sizes; new `test_signup_fit.py` checks that seven pages fit 16 screen sizes, with and without the strips. Rules: same as ah36, only the version in the first line is new.

**v1.32.1-ah38 – 26 Dec (Ahsan, players available on Home)**
- Built on ah36 (PR #70) with `main` up to Aamir's 1.32.1-ai39 merged in. 1.32.1-ah37 is the new sign-in design, built separately.
- Home, next fixture: `dAvN()` is a button, the same size as the others on the tile, with how many players are available (on the big tile, or the Next Fixture tile during a live match). It opens Availability, with **This week** already on that fixture's week (`weekOff()`). Each fixture under Coming Up shows its own number. The count is Yes and Yes (H), as **This week** does, and repaints when anyone's answer changes (the existing `avail` listener). Nothing shows until the answers have loaded.
- `avCount()` is the one place that counts, used by Home, the Who's Available tile and This week. Answers from people no longer in the squad are left out; Who's Available used to count them.
- An answer the database refuses goes back to what it was, so it isn't counted.
- Nothing new is saved and the rules are the same as ah36; only the version in the first line changes.
- New file: `tests/test_available_count.py`.

**v1.32.1-ai39 – 26 Dec (Aamir, Clear test data: remove old statistics too)**
- Clear test data has a tick box, **Also remove old statistics imported from Play-Cricket** (off to start with). Ticked, after the usual backup and clear it also: removes `base` (Play-Cricket starting figures) from every kept club member; sets `cards/<id>/m` (the published career-card figures) to null for every card, keeping `photo` and the card style; and, for the Master only, removes `hist` and `oldstats` (old statistics loaded for Analytics, Ahsan's PRs), reporting any refusal. The Done message lists what went and reminds that the downloaded backup still has a copy. Unticked, nothing changes from before. Data shapes unchanged; no rules change. New test `tests/test_clear_old_stats.py`.
- Fix (found by that test): opened straight from a link (`#cleardata`) before the squad had loaded, Clear test data counted no club members and would have saved an empty squad. `clrLoad()` now reads `club/main` itself when it hasn't loaded yet.

**v1.32.1-ai38 – 26 Dec (Aamir, Check YouTube now button)**
- `ytRunBtn()`: a **🔄 Check YouTube now** link to the scheduler workflow page (`YT_RUN_URL`, `.github/workflows/yt-schedule.yml`), which opens in the GitHub app for **Run workflow**. Shown with the Stream permission, on the Dev site and previews only (the scheduler reads the Dev database): on Scheduled streams, on the Nets on YouTube card while a plan isn't on YouTube yet, and in the YouTube box while a Public/Unlisted switch is waiting. No GitHub token in the app. New FAQ and What's new line. Test `tests/test_yt_check_now.py`. No rules change.

**v1.32.1-ah36 – 26 Dec (Ahsan, made-up matches for a preview's test area)**
- Built on ah35 (PR #69). Why: Club Analytics from matches scored in the app was empty on Ahsan's preview, because nobody has scored a full match there yet.
- **Home → Test area → Add Made-up Matches** (`tdAdd()`, Master, previews only): 24 finished matches over the last three seasons for the 1st XI, 2nd XI, Under 15s and Under 13s: league, cup and friendly, with a tie, a draw and a no result. They are ordinary event logs with shot directions, so every page works them out as usual. 28 invented players join the test area's squad, and each match has a past fixture, home or away.
- Juniors show as first name and last initial. One (Ruby Runrate) has a made-up consent to her full name, so both cases can be seen.
- **See Club Analytics** opens it on the matches scored in the app. **Remove Made-up Matches** (`tdRemove()`) takes out only ids starting `demo-`; matches scored by hand and the real squad stay. Reset clears them too.
- Everything is written by exact path to `clubs/test-xx`. The Dev site and Live have no button, and `tdDst()` refuses to run there.
- No rules of its own.
- Dev's `main` with Aamir's 1.32.1-ai36 (nets streams scheduled from the app) is merged in. Its card uses the dark-mode text colours; nothing else about it changes. The rules file therefore holds ai36's `ytnets` as well.
- New file: `tests/test_made_up_matches.py`. Also changed: `docs/DEV-TESTING-GUIDE.md`, `CLAUDE.md`, and `tests/mockfb.js` (lists now skip deleted records, as Firebase does).

**v1.32.1-ah35 – 26 Dec (Ahsan, fixes from the review of ah28 to ah34)**
- Built on ah34 (PR #67). Why: a review of PRs #61 to #67 found faults in privacy and consent to put right before they go into Dev.
- **Juniors in Club Analytics**: `aaBuild()` shortened a name only when a guardian's record was linked. Now everyone listed for our side in a junior match or team, or in the squad for a junior team, is first name and last initial in every match, unless their guardian has agreed to the full name. An adult who fills in for a junior team is shortened too.
- **Names taken out of old statistics** are kept in `oldstats/<club>/gone` (player ids only), not in `hist`, so they stay out after **Delete old statistics** and loading the files again. A list saved by ah34 is carried over.
- **Shared phones**: signing out, or someone else signing in, now loads the page afresh. Before, a half-filled registration form (phone, email) and the last person's profile stayed in memory, and Old Statistics said "Not asked yet" for an open club.
- **Removed members**: the copy of the old statistics on their phone is cleared the next time the app checks their account.
- **Asking to join** can be tried again after the signal drops between its two saves. Registering warns when the name or short name typed is another club's short name ("MKCC").
- **Rules change**: a club can no longer delete `oldstats/<club>/ask`, so new answers can't be sent with the old time and pick up earlier ticks. New `oldstats/<club>/gone/<player id>`: the club's owner and admins add, nobody but the Master removes.
- Old Statistics' button pairs are equal in size (`.row.eq`), the "No club history yet" page fills wide screens, and out-of-date Help, notes and comments are corrected.
- `docs/TEST-PLAN.md` has a list of decisions to confirm before the merge: whether Import Player Card Figures should need the six checks too.
- Brought up to date with `main`: Aamir's **Nets on YouTube** (1.32.1-ai36) is kept in full, in the new layout and dark mode. The rules hold both `ytnets` and this work. Also holds 1.32.1-ai37 (iPhone storage message).
- Tests: more checks in `test_analytics_app.py`, `test_old_stats.py`, `test_signup_page.py`, `test_account_data.py` and `rulecheck.js`.

**v1.32.1-ah34 – 26 Dec (Ahsan, six checks before a club loads old statistics)**
- Built on ah33 (PR #66). Why: Ahsan wants the import built, but shut for every club until it meets the legal conditions.
- **Admin → Old Statistics** (`#oldstats`, club owner and Users permission): the club answers five checks: written permission, players told, under-18s protected, an agreement with Pitch Comedians, local law checked. A Master ticks each one, adds their initials and opens the import, the sixth check. A changed answer clears the ticks. Home tells the Master when a club is waiting.
- **When open**, `histOk()` is true for everyone approved in that club: old figures, player pages and tiles appear, Club Analytics gets an **Old statistics** button (it starts on matches scored in the app), and the owner and admins can use Club History. A Master can close it, which hides everything at once and clears the copy on each phone.
- **Club History** can take a player's name out (the runs and wickets still count, and it stays out after loading again) and delete everything loaded.
- **Rules change**: new `oldstats/<club>`; `clubs/<club>/hist` is allowed only in `test-ah` or while that club is open, and an admin can always delete it. The rules check the five ticks and the answers they were for, so the app can't skip them.
- MKCC has no approval, so nothing changes for it on Dev or Live. Ahsan's preview works as before.
- The import still reads Play-Cricket's CSV files only.
- New file: `tests/test_old_stats.py`. More rule checks, which now also look at the fields inside what is written.

**v1.32.1-ah33 – 26 Dec (Ahsan, Club Analytics from matches scored in the app)**
- Built on ah32. Why: with the old Play-Cricket statistics kept off Dev and Live, Ahsan wants Club Analytics built from the season ahead.
- **Club Analytics** is now for everyone approved in the club. `aaBuild()` replays each match (`compute`) into the same tables the Play-Cricket import makes, so the totals, record book, leaders, charts and filters are the same code. It counts leather-ball matches from season `AN_FROM` (2027) that count for statistics. Previews' test areas count every season, so it can be tried now. Nothing new is saved in the database.
- It waits for the squad and the junior consents, and adds up again when they change. Under-18s without full-name consent and all opposition players show as first name and last initial. Squad members link to App Match Insights.
- On Ahsan's preview a Master can switch between **Old statistics (test only)** and **Matches scored in the app**.
- The rules are the same as ah32; only the version in the first line changes.
- New file: `tests/test_analytics_app.py`. `test_app_scoring.py` can now be imported.

**v1.32.1-ah32 – 26 Dec (Ahsan, old statistics only on Ahsan's preview)**
- Built on ah31 (PR #64), so it holds ah30 too. Why: statistics loaded from Play-Cricket hold real people's names and figures, juniors included. Ahsan wants them kept off the Dev site until the ECB and the Cherwell Cricket League have agreed to their use, and no club loading old statistics before its legal checks are done.
- **Where**: `HIST_ON` is now true only on the preview with the test area `test-ah`, and `histOk()` also needs a Master. Everywhere else (Dev site, other previews, other clubs, Live) and for everyone else, Club History, Club Analytics, player pages, My Analytics, their Home tiles, Help and app map entries are hidden, old links go to Analytics, and nothing is read from or saved to `hist`.
- **Rules change**: `clubs/<club>/hist` can be read and written by the Master only, and `.validate` refuses it in every club but `test-ah`, for the Master too. Before, any approved club user could read `hist/pub`, and the History permission could save it. The `history` permission is gone; one left in a saved role gives nothing.
- Tests: `test_history_off.py` checks where it is on, and every page as an admin, a captain and a player; more rule checks.

**v1.32.1-ah31 – 26 Dec (Ahsan, new look for Home)**
- Built on ah30 (PR #63) and ah28 (PR #61), so it holds #51 to #61 and #63 as well. Why: Ahsan asked for a more modern Home with the Pitch Comedians badge, using Emil Kowalski's design skills (PR #62, not merged; nothing from them ships in the app).
- `rHome()`: a new `<section class="hst">` holds the greeting, date, weather, tiles button, badge (`.dwm`), the waiting-to-join card and the big match tile (`#dlive` or `#dcount`). It is the one full-colour area on Home and follows the theme tile colour and tile effect. On a phone it runs edge to edge.
- Badge: 100 px on a phone (88 px under 360 px wide), 116 px on a tablet, 132 px on a computer, with a thin gold rim.
- Match buttons in the panel are 50 px high: the main one full width on a phone with two equal ones under it, three equal on wide screens. They dip slightly when pressed; hover styles only apply with a mouse. No opening animation, because Home is opened many times a day.
- `waitCard()`: inline style moved to the CSS. `wxHtml()`: "at the ground" is hidden where there is no room.
- Tile order, the tile editor, saved choices and data are unchanged. Home looks right with no club history loaded.
- **Every page fills the screen** (Ahsan, 26 Dec: "the webapp has to be responsive according to where its being accessed from"): 27 pages stopped at a fixed 560 to 960 px column. The fixed widths are gone. `.band` now goes up to 1,680 px; `.band.fc` puts cards in two columns from 1,000 px, packed by `packAll()` (`.cw` = a card that goes right across); `.wf` is one full-width column; `.wl` a list two across; the worm, Manhattan and wagon wheel sit side by side (`.lvg`). Phones and upright tablets keep one column. New pages: use `.fc` or `.wf`, never a fixed `max-width`.
- New `test_wide_screens.py`: every page at five sizes fills at least 85% of the space beside the menu (from 768 px up), with no overlapping cards and no sideways scroll.
- Tests: `test_dashboard.py` checks the panel, badge and even buttons at three widths; `test_home_tiles.py` looks for the full colour on the panel. Rules: same as ah28, only the version in the first line is new.

**v1.32.1-ah30 – 26 Dec (Ahsan, fixes from the review of ah18 to ah27)**
- Built on ah28 (PR #61). Why: a review of PRs #51 to #60 found faults to put right before they go into Dev.
- **Favourites** (`prefs/<uid>`): signing out, or someone else signing in, now clears the last person's choices (`acctReset()`); nothing can be changed or saved until the account's choices have been read (`FAVST`, `favWait()`), and if they can't be read changes stay on that phone; moving, renaming or removing a favourite, or changing a menu tab, keeps the ones this role can't open (`favEdit()` works on the full list).
- **Opposition names** in the club history (`scw` rows of `hist/pub`): batters are kept as first name and last initial, like the bowlers, because their ages aren't known. Two people who shorten to the same name are kept apart with `#2`, which is never shown. `FIX_V` is 30, so admins are asked to load the files again; until then the old names stay in the saved history.
- **Less data on Home**: At a Glance reads only `hist/pub/meta`. The whole history (about 2.6 MB for MKCC) is read only for pages and tiles that show it, then kept on the phone (IndexedDB `pcs_hist`) until its check code or save time changes. The copy is removed at sign-out. Privacy notice updated.
- **Player career**: a match scored in the app was left out if any club team had a Play-Cricket match that day. `HIST.sameMatch()` now uses the Play-Cricket match id if known, else whether the player is on a card that day or a club match that day has the same scores (within 10 runs). The files don't name the opposition, so it can't be used. On MKCC's files: all 1,212 matches recognise themselves, and 394 of 408 comparisons between different matches on the same day are told apart.
- **Club history is for Dev only** (Ahsan, 26 Dec: GDPR and privacy). `HIST_ON` is true only when `config.js` says Dev. Elsewhere Club History, Club Analytics, player pages, My Analytics, the history permission, their Home tiles and Help are gone, and nothing is read from or saved to `hist`; At a Glance shows the app's own figures and Compare Players uses matches scored in the app. The loading steps are out of Waiting for Live. New `tests/test_history_off.py`; tests switch it off with `mocknohist`.
- Roles: the overview has labels for Membership and Club History. `CLAUDE.md` covers `hist`, `members[].pc`, `match.meta`, the `history` permission and the new menus. Real players' names taken out of the changelog, a test and a comment.
- New `tests/test_account_data.py`; more checks in `tests/hist_unit.js`. Rules: same as ah28, only the version in the first line is new.

**v1.32.1-ah28 – 26 Dec (Ahsan, separate sign-up page)**
- Built on ah27 (PR #60). Why: Ahsan wants sign-up apart from sign-in, every email confirmed and every join approved by the club's admin, after comparing Play-Cricket, Pitchero, CricHeroes and Stumps.
- Sign-in (`#signin`, `rLogin()`) only signs in: Show password, Forgot password? and **Create an account**. Sign-up is its own page (`#signup`, `rSignup()`) with three routes: `#signup-join`, `#signup-club`, `#signup-junior`. Messages show by each box; new passwords need 8 characters and very common ones are refused (existing passwords still work); typed details, never the password, are kept while reading the privacy notice. A tournament link (`#tjoin-…`) is kept through sign-up.
- **Email confirmation**: `rVerify()` stands between a new account and `rNoClub()`. Firebase sends the link; coming back to the app checks it. Members from before keep the app and see a reminder on Home (`evCard()`).
- Second build, 26 Dec: the confirmation email never went out. The first send asked Firebase to link back to this site, which isn't on the project's allowed addresses; the instant second try then hit Firebase's limit of one email per account every 60 seconds. It is now sent once, without a return address. The page (`evBody()`) is redesigned, says "sent" only when it was, counts down the 60 seconds, and carries on by itself once the link is opened, on any device. Checked against mkcc-dev with throwaway accounts, deleted afterwards. The mock database now behaves like Firebase here.
- **No club sign-up codes**: `rNoClub()` has a club search, "I am a" player / parent / helper (`users/<uid>.want`, an existing field) and Send request. `settings/join` and `codes/` stay in the database but let nobody in; an old `?join=<CODE>` link only picks the club. New links are `?join=<clubId>`, from **Share join link** on Users and Club Profile.
- Waiting screen: Nudge the admin on WhatsApp, and Cancel this request. A declined person goes back to choosing a club instead of being asked for again automatically.
- Registering a club also asks for your position (saved with the private contacts) and the club's permission, warns about similar names and refuses the same name twice.
- Admins: Home shows how many people (and, for the Master, clubs) are waiting; Users lists them first, by name, with what they do.
- **Rules change**: asking to join and registering a club need `auth.token.email_verified` and the record must carry that same email; self-joining with a code is gone; people can delete their own unanswered request. Rules header ah28. `tests/gen_rules.py` had fallen behind the published rules (`prefs`, `settings/ytsb`); it now makes the same file again.
- One look for the sign-in, sign-up, confirm, join, register and waiting pages, matching the new Home: a full-colour panel with the round badge, rounded cards (`.supg`) and one button column (`.evbt`) where every button is the same size. The waiting page's WhatsApp button is green with the WhatsApp icon (Phosphor). The pages fit the screen they are opened on: the panel always fills the width; iPad upright gets a bigger badge and wider cards; iPad sideways, computers and a phone on its side get the badge beside the title; from 1000 px the sign-in cards sit side by side and the three choices in a row. `test_signup_page.py` checks the buttons are even on each page and the panel fills every width.
- Club search (`clubHit()`): "Milton Keynes Cricket Club", "c.c.", part of a name, initials, the club ID and a one-letter slip all find Milton Keynes CC. It used to need the exact letters of the registered name.
- Previews: the join page lists and searches the real clubs, but the request always goes to that preview's own test area, so testing sign-up never writes to the Dev club; an account that belongs to another club is told so. Before this, such an account reloaded a preview for ever.
- New `tests/test_signup_page.py`; `mockfb.js` can start signed out (`mockout`) and with an unconfirmed email (`mockunver`). Club code checks removed from `test_clubs.py`, `test_profile.py`, `test_club_profile.py` and `test_scorer_lock_signup_icons.py`; 11 rule checks added, 3 changed.

**v1.32.1-ah27 – 25 Dec (Ahsan, whole-app tests)**
- New tests, sharing `tests/applib.py` (one seeded club, the list of every page, the checks run inside each page): `test_app_layout.py` opens every page at 12 size/colour combinations, including the iPadOS 15 colour fallback, and checks for sideways scrolling, cut-off words, overlaps, tap size, contrast and broken figures; `test_app_figures.py` counts the Play-Cricket files separately in Python and compares with what Club Analytics, player pages and Home show (`HIST_DIR=<folder>` checks the real files, every player); `test_app_scoring.py` plays random matches, keeps its own book, and compares scorecards and App Match Insights (`MATCHES`, `SEED`). Test plan: `docs/TEST-PLAN.md`.
- Fixes they found: past-match buttons were white on white in light mode; Users scrolled sideways with a long email; team names, partnerships and the 320 px menu label were cut off; red, green and amber writing was too dark in dark mode (`--redt`, `--grnt`, `--ambt`, `--g2t` for writing; the old colours stay for backgrounds); selected menu label contrast; WhatsApp and Back up and clear button writing; small links and "Show the numbers" are taller.
- App Match Insights: a bowler whose spell had no legal ball (say, a wide that won the match) now has those runs counted.
- From Ahsan's checks on the preview: the live score page had an empty header after Exit scoring mode (`rScore` now names the teams); the By Team table squeezed team names to one letter a line in a narrow tile (each team now has a line of its own above its figures, `.bytm`). The same squeeze is fixed in the match scorecards on player pages (now as wide as the tile, `.mcl`), on section tiles at 320 px and in the live score team names. "Show the numbers" tables scroll inside their tile and write seasons as 2026, not 2,026.
- Scoring header (Ahsan, 25 Dec): `scHead()` shows the match title with Team v Team under it, in scoring mode, after leaving it, and when another phone is scoring. A match with no title, or titled with only its two teams, shows the teams once. New test `test_match_header.py`.
- Scoring pad (Ahsan, 25 Dec): raised 3D keys that sink when pressed (`.pad`, `.k3d`), 0 to 6 in one size, Inter instead of Barlow Condensed, Undo orange, Swap Ends blue, End Innings grey, each with an icon (`KI`); same places as before. The shot direction row is now a round field with eight wedges (`dirWheel()`, 220 px across). The field and the wagon wheel chart now have the batter at the top and the bowler at the bottom (`DIRUP`), so a right-hander's off side is on the left; the saved directions are unchanged, so older shots show correctly. For a left-hander the field is mirrored (`batHand()`), for the batter who hit the last ball, not whoever is on strike after a single: the hand comes from the squad's career card (`hand`), or from the Right / Left buttons under the field, kept in the match as `hands` {`<team>_<player>`: L/R} (new field alongside, no rules change). The wagon wheel chart mirrors when every shot shown is a left-hander's, for example with one picked. A tap turns the wedge gold, sends a ball out as far as the runs scored (`shotLen()`, shared with the chart: 1, 2 and 3 stop short, 4 rolls to the rope, 6 flies over it) and shows the position, such as "Cover", (and vibrates on Android). A page-wide `touchstart` listener makes `:active` work on iPhone and iPad, where pressed buttons showed nothing. Same `dir` action and data. Each area of the field is its own raised key with a rim and shadow, the centre circle is bigger, the ball carries the runs, and a 6 leaves a dotted curve and lands outside the rope (it looked like a 4 once it stopped, or with Reduce Motion on); the chart draws 6s as dashed curves past the rope. This Innings, Match and Stream buttons are 3D and share one size (`.k3g`), with End Match red with a power symbol. The scoring header is now the same rounded tile as the other pages (`.top.sch`). WICKET has a broken wicket icon. Chosen buttons, the score page tabs and the bar above the scorecard follow the theme colours instead of the first green (`html.tilec :where(button.on)`); green stays for 4s, 6s and the shot label. Also progress bars, initials circles, the profile switch and the greenish grey of small writing in dark mode. New test `test_theme_green.py` opens every page and lists any button in the old greens. On an upright iPad the keys and the field sit side by side (`.padw`); on an iPad on its side and on computers the batter's hand is beside the field, on phones above it, so it no longer falls below the screen. New test `test_score_pad.py`.
- Scoring page, second round (Ahsan, 25 Dec evening): the shot direction field has two rings, 8 positions inside the circle and 8 in the deep (`DIRZ`, `dirName()`); the ring is saved next to the direction as `dr` ('i' or 'o') on the same `fix` event (new field alongside, no rules change; shots without it show the area name as before). The eight areas are now equal, on the field and on the wagon wheel chart. How far the ball travels also follows the ring (`shotLen(r, ring)`). The ball and a 6 on the chart are cricket ball red instead of pink. Field up to 290 px (264 px on an iPad on its side, where the keys and header are slightly lower so it all still fits).
- Right / Left fit their own column on an iPad on its side (they ran over the score).
- Scoring pop-ups (Wicket, Wide, No-ball, Byes, End Innings, End Match, new batter or bowler, retire, DLS, Reduce Overs, Edit Dismissal) and the batting hand use `.k3d` keys; labels in Title Case, LBW in capitals (`wkLabel()`); number choices sit in rows like the pad. New WICKET icon. Every `.k3d` and pad key is drawn the same way: a glassy shine on the top half of the face, in light and dark mode, a thin rim, and a lower edge in a softer shade of the key's own colour (`--ke`); colours unchanged. Nothing is drawn round the chosen button any more (it was an `outline`, which Safari before 16.4 draws as a square box): it is a darker shade of the theme's tile colour. Back to Scoring, the innings choice, Play-Cricket Entry and the end-of-innings buttons use the same keys.
- Stream: Bowling Card (5 s) and Batting Card (5 s) in the Stream tile and on the Scorecard tab. `live/<channel>.bowl5` (new, next to `card5`) holds the time it was pressed; the overlay shows `bBowling()` for 5 seconds. No rules change. New test `test_bowl_card.py`.
- `test_app_layout.py` now also checks for split words (LAY-08) and an empty header (LAY-09), with the live score out of scoring mode, every By Team table and all tap-to-open parts.
- Rules: same as ah26, only the version in the first line is new.

**v1.32.1-ah26 – 24 Dec (Ahsan, Home tiles)**
- Home layout: slim greeting line (`.dhero`, no longer a tile; badge at full strength), then one full-colour tile `#dlive`: `dLive()` in a live match (score ring, batters, bowler, this over), else `dCount()` (days to the next fixture with availability, or the latest result). Recent Results and At a Glance go back to the light card shade.
- Home tiles: `HT` (catalogue), `HTILES`, `htList`, `htTile`, `htEditor`. Each person adds, removes, swaps, reorders and sizes (half/wide) their tiles; saved as `prefs/<uid>.htiles`, a JSON string like `["next:h","favs:f"]`. New tiles: Coming Up, Who's Available, Club Leaders, My Career, My Form, My Next Milestones. Tiles with nothing to show are hidden.
- Usual order (Ahsan, 24 Dec evening): big tile, Favourites, Recent Results beside Coming Up (with your answers), then At a Glance full width with four figures, then More. The big tile always asks "Are you available?": the Master can pick their squad name there if their login isn't linked yet, others are told who links it.
- Section pages (Match Centre, Analytics, Media, Admin): every tile on a page is the same size (`.hubg{grid-auto-rows:1fr}`), icons line up at the top, and long descriptions are shorter.
- Club Analytics filters: every filter now works with every other, on every card. Game type, or a team or category with a season or era, is added up from scorecards (`cardRows`, `byCards`), with Pairs matches left out. Scorecards don't name the team, so `teamOf` works it out: partnerships, then league divisions, then the team that best fits Play-Cricket's all-seasons team tables; club-v-club games are placed per innings (`ownGames`). A filter is cleared only when two contradict each other (a season outside the era, a team outside the category). Checked by a separate count from the MKCC files: 8,190 combinations, 262,080 figures, no differences.
- Fixes found by that check: "did not bat" no longer counts as out in By Batting Position, "absent" no longer counts as a dismissal, the season worm runs in date order, and partnerships with one name missing show it as Unknown.
- Club history import reads more scorecards right: balls faced read as runs are put back (checked against the strike rate), and our batters and bowlers shown only by initial and surname are linked when one player that season fits and the link stays within Play-Cricket's season total for them. Under-15 and other junior innings marked as the opposition's are found by full name; club-v-club games keep both sides' bowling. The Club History page says when the saved figures were read by an older version, and shows "Not saved yet" with the Save button at the top of the report. `meta.fix` marks the import version; Club Analytics asks for the files to be loaded again when it is older. Checked on the MKCC files: the 2026 game types add up to the season table for 69 of 74 players' runs.
- The live tile follows the scorer lock: if another phone is scoring it names the scorer and says Follow scoring (opens the existing locked page with Take over). Home repaints when the lock changes.
- Fixes: saving any preference no longer empties favourites the person never changed (`favs` is saved as `null`, meaning "use the suggestions"); a match that has just finished now shows in Recent Results; Favourites and tablet menu labels wrap instead of being cut off.
- Theme: `--hac`/`--hact`, the main button and ring colour on the full-colour tile (icon colour when its contrast on the tile is 2:1 or more, else white).
- **Rules change**: `prefs/<uid>` may also hold `htiles` (string, 400 characters at most). New test `tests/test_home_tiles.py`; `test_dashboard.py`, `test_themes.py` and `rulecheck.js` updated.

**v1.32.1-ah25 – 22 Dec (Ahsan, Live ball-by-ball: Analytics upgrade Phase 4)**
- Scoring feed items now carry the over (`ov`), the batter's runs (`r`) and an optional shot direction (`d`: fl, sq, mw, lo, lf, cv, pt, tm). The direction is saved as a `{k:'fix', i, d}` event, so the ball itself is never rewritten; Undo removes a ball and its direction together.
- Score screen: optional "Where did the shot go?" row (8 zones) under the pad after a scoring shot.
- Scorecard (live and past): Match charts card with worm, Manhattan (wicket dots), wagon wheel (always grass green with mowing stripes in every theme; 1–3 white, four yellow, six pink; innings and batter filter, 4s and 6s reach the rope) and a "Show the numbers" table. A labelled Demo shows until the first ball.
- Match fields for analytics (`match.meta`: season, team_id, team_category, game_type, competition, rule_type, pc_match_id), saved on new matches from the fixture and club profile teams; older matches get the same fields worked out when read (`matchMeta(m)`), so no stored match is rewritten.
- Player page and Compare: last 10 innings coloured by score band (duck rose, 1–24 sky, 25–49 green, 50–99 amber, 100+ violet) with a key (Ahsan, 22 Dec).
- Home: "at a Glance" capitalised; with club history loaded it shows matches played since the first season (Play-Cricket results plus app matches), players all time, runs and wickets, alongside squad, fixtures to come and teams (Ahsan, 22 Dec).
- Club history: Play-Cricket's partnerships file (`players_involved`, top 20 per season) is now imported as `hist/pub` part `part` (batters matched by exact name, else "First L"), and the bowler who dismissed each MKCC batter on the scorecards as `bog` (opposition names shortened to "First L", 2+ dismissals, top 5). Club Analytics: Record partnerships (best per wicket) and Highest partnerships; player page: Best partnerships and Most often out to. Needs the history loaded again (Ahsan, 22 Dec).
- Test area: Set up / Reset now does each part on its own, so one part refused by the database no longer stops the rest, and the message names the refused part (for example "copy settings/memb (PERMISSION_DENIED)") (Ahsan, 23 Dec). Cause found: the area's index entry had a club ID (`cid`) and Reset wrote it again without one, which the rules refuse; Reset now keeps an existing `cid`.
- Club history: Play-Cricket's scorecard bowling file (`batting_side, bowler, overs, maidens, runs, wickets`) is imported as `sbw` (our bowlers only: opposition side, or an unclear side when the name is one of ours; matched by exact name; junior-competition names not matched become "First L"). Club Analytics: Best bowling in a match (junior matches only when Category is Junior); player page: Best bowling figures with maidens, economy, wides and no-balls. Top 9 match Play-Cricket's own top-20 file exactly; the scorecards add two it leaves out (6/7 in 2006 and 6/13 in 2026) (Ahsan, 23 Dec). The two top-bowling-performances files stay unread: the same figures come from this file and follow the filters.
- Club Analytics: Wickets by batting position (our wickets by the dismissed batter's position 1–11, with Top order 1–3 / Middle 4–7 / Tail 8–11), from the stored scorecard wickets, no reload needed; player page: share of their wickets that were top-order batters (5+ wickets) (Ahsan, 23 Dec).
- Club Club Analytics, player page and Compare cards (`.dsh.angrid`, `.dsh.dpack`) are packed in two CSS columns from 768 px, so each card is only as tall as its content (Ahsan, 23 Dec: "Where the runs came from" was stretched to its row).
- Player page: Next milestones bar = total ÷ milestone (it showed only the part since the last step, e.g. 4,657 → 31% instead of 93%); Career arc bars and career average line get labelled axes (Season / Runs, Wickets or Average, 0–half–top gridlines) and the value on each bar (`chBars`/`chLines` option `ax`, `vals`) (Ahsan, 23 Dec).
- Player shape (player page and Compare): `HIST.radar` also returns (non-enumerable `det`) each measure's figure, rank and group size (a player outside the tab's group gets the rank they would have, marked *), the group middle and leader; web shows percentile labels and a dashed middle-of-group ring; table replaces the numbers toggle (Ahsan, 23 Dec).
- Club history: 45 scorecard innings that Play-Cricket labelled "opposition" on both sides (mostly PDF-read cards) are recognised as ours when at least 3 names, and half the card, match that season's players by initial and surname (one player only); 463 batters linked, figures split out of the name cell. Their 242 dismissals are no longer counted as our bowlers' wickets, and their opposition bowlers no longer reach Best bowling (unmatched bowler names 389 → 165). Fixes missing innings in Form: last 10 innings, e.g. Muhammad Ali 26 on 5 Sep 2026 (Ahsan, 23 Dec). Load the history again.
- Player page: shows the player's photo (the one-photo picture shared by their profile and career card, `cards/<member>/photo`, already public) when their squad member is linked to the Play-Cricket player; a junior's only with the guardian's photo consent. No rules change: profiles stay private (Ahsan, 23 Dec). The same photo already shows on the career card and stream scoreboard (1.32.1-ai7 one photo); Ahsan agreed all three places keep the one photo. A line by the profile photo and a privacy-notice line say where it shows.
- Card packing: Club Analytics, player pages and Compare use a two-column grid where each card takes 2px rows to its own height (a ResizeObserver keeps it right when a card opens or a chart changes), and later cards that fit fill any hole, so every gap is 14px. All card titles in title case (Ahsan, 23 Dec). Player shape labels sit beside the web; Career figures in rows of 5.
- Player page: Where the Runs Came From (fours, sixes, running, from season tables) for everyone; How the Wickets Came only for players who bowl: squad role decides (Batter / Wicket-keeper = no), else any wicket (Ahsan, 23 Dec).
- Form colours (Ahsan, 23 Dec): 1–10 grey, 11–24 blue, 25–49 amber, 50–99 green (25–49 and 50–99 swapped), duck rose, 100+ violet.
- Player page (Ahsan, 23 Dec): career average points labelled (chLines `vals`); Best Partnerships open the match scorecard (`HIST.partMatch` finds the match by date and either batter, 507 of 576; `HIST.matchCard`); By Team has Batting / Bowling (players who bowl) / Fielding tabs and a season choice (`HIST.playerTeams`; Play-Cricket team files are career only, so one season shows all teams together).
- Rankings (Ahsan, 23 Dec, after Aamir Iqbal's top 10% runs looked flattering): Player shape, Compare and badges rank only regulars (`RK_MIN`: 10 innings for runs/average/strike rate/boundaries, boundaries also need fours or sixes recorded; 20 overs for wickets; 10 games for fielding). Below the minimum the figure shows with "Not ranked: needs …". Web labels show rank/of (60th/142).
- Club Analytics (Ahsan, 23 Dec): Most Ducks card (season tables `ducks`, follows filters; the most in each era when no era or season is chosen). All cards in one grid (the chart cards were in separate grids, which left gaps); full-width cards go first (`order:-1`), so no gap forms above them.
- Badges fairer (Ahsan, 23 Dec): top 5% of the ranked group or its leader (`HIST.BADGE.top`); strike rate and boundaries also need the top half for runs; badge text gives the position (60th of 142).
- Player page on iPad (Ahsan, 25 Dec): Consistency tiles 2 across with the words wrapping inside; Career and Consistency figures centred; Last 10 Innings colours written per band (`.plform .pf0` …) and Batting Positions shading drawn with an overlay instead of a per-tile `color-mix()`, so older Safari shows them too. The older-Safari colour fallback now also reads `var(--x, default)`. `test_player_page.py` checks these with the fallback forced on.
- Older iPads and iPhones, colours (Ahsan, 24 Dec): Safari before 17.5 can't read `light-dark()` and before 16.2 `color-mix()`, so cards, tiles, buttons, the page background and the selected menu icon lost their colours. A small script after the styles runs only on those browsers (it checks `CSS.supports` and stops at once on newer ones): it rewrites the style sheets, inline styles and colour settings into plain colours for the current light or dark mode, and again when the mode or theme changes. Tests can force it with `window.__FORCE_CSSFIX__`.
- Older iPads and iPhones (Ahsan, 24 Dec, iPadOS 15.8): the app's script was one bare `{ … }` block, and Safari 15 could not see the block's variables from its functions ("Can't find variable: view" in sponTick, "db" in clubInfoSub), so the app failed there. The same fault is on Dev main and Live 1.27.4. The script is now wrapped in a function `(function(){ … })();`, and its functions are put on `window` at the end (`Object.assign(window,{…})`) so tests and anything calling them by name still work.
- Title Case on tiles and headings across the app (Ahsan, 24 Dec), for example Next Fixture, Recent Results, Latest Result, Coming Up, Live Now, Tile Colour, Icon Colour, Menu Tabs, Most in Each Era, Figures and Ranks, What's New, App Map. Questions, messages, FAQs and the privacy notice keep normal sentences.
- Phones (Ahsan, 23 Dec): the Club Analytics filter card (All / Current / Ex and Filters) no longer sticks at the top while scrolling, so it doesn't cover the figures; it still sticks on tablet and computer. Player pages and Compare have nothing sticky.
- Combined rates fixed (Ahsan, 23 Dec: Senior teams showed one strike rate): when rows are added up (a team category, an era, several teams or seasons, players listed twice) `addRows` used to blank strike rate, average and economy. It now works them out again: batting strike rate from runs and balls (balls worked out from each row's runs and strike rate), batting average from runs and outs, bowling average, economy and strike rate from runs, wickets and balls; overs are added as balls (12.3 + 4.4 = 17.1).
- Best Strike Rate (Ahsan, 23 Dec): Club Analytics tile with the top 5 career strike rates (Play-Cricket season tables), following the All / Current / Ex choice and the other filters; at least 10 innings (5 for one season), the same minimum as the rankings. `HIST.leaders(D,f,'sr',n)`.
- Simpler Player shape figures (Ahsan, 23 Dec): the table (Theirs / Top / Middle / Best) is now one line per measure: figure, rank such as 60th of 142, Top % and a bar for how high up they rank (`plShLine`). Middle and Best dropped, explanation cut to two sentences, section renamed Figures and ranks, legend reads "202 other players". Compare shows both players' lines per measure. Compare's last-10 key now uses the shared Form colours.
- My Profile tiles (Ahsan, 23 Dec): My Analytics on the player's own profile shows tiles from their player page (rPlOne collect mode), chosen and ordered with Choose tiles; default Career, Form, Player Shape, Next Milestones. Saved as `prefs/<uid>.ptiles` (JSON string ≤400). **Rules change:** prefs allows the optional `ptiles` string; complete `database.rules.json`, 4 new `tests/rulecheck.js` checks. Live: publish the rules before the new index.html.
- New test `tests/test_live_visuals.py`. No rules change (rules header carries ah25 because the branch includes ah20/ah22 rules).

**v1.32.1-ah24 – 22 Dec (Ahsan, Player pages: Analytics upgrade Phase 3)**
- New **Analytics → Players** (`#pl`, `rPl`, section `/* ---------- player page ---------- */`): every player in the club's history, All / Current / Ex with counts and a search box.
- Player pages use the same switch (`.hseg`) and figure tiles (`.ankpi`) as Club analytics, so buttons, tiles and text look the same on every page.
- A–Z bar on the Players list (All, Current and Ex): tap a letter to jump to the first player whose first name starts with it (highlighted); letters with nobody are greyed out.
- New player page `#pl-<Play-Cricket id>`: header (Current / Ex / Junior and rank badges as round icons, each with its meaning on hover and on tap, e.g. "Top 1% for runs among all players"; seasons; teams), career figures, player shape (six-axis radar of percentiles against All / Current / Ex), last 10 innings, career arc (runs or wickets by season, career average line), batting positions (innings or average), how out, how the wickets came, next milestones, consistency, match-ups (most dismissed batters, who caught off their bowling, whose bowling they caught off), best performances, by team. Registered juniors with no Standard figures get an empty state. Partnerships and bogey bowler aren't in the Play-Cricket export, and the page says so.
- The same status and rank icons show on the personal profile (My profile and Users → profile) for a linked squad member, with a Whole career link.
- Compare: `#pl-<a>~<b>` (Compare with… on any player page): side-by-side figures and both radars on one chart.
- Linking: **Admin → Club history** has **Link the squad to Play-Cricket** (needs History and Squad). New optional field `pc` on `club/main` `members[]` (added alongside, nothing else changes). Suggestions only where exactly one history player has the same name; one member per Play-Cricket id.
- Merged career: a linked member's page adds leather-ball matches scored in the app (from Player insights); a match on the same day as a Play-Cricket club innings counts once.
- Kept: Player insights (`#players`, `#player-<id>`, `#compare`) for ball-by-ball detail from app-scored matches, now **App match insights** in the Analytics menu, with a link to the whole career for linked members.
- New data-layer functions: `pcDate`, `matchInfo`, `playerList`, `radar`, `player`, `badges` (and `cv` exported). Chart helpers: `chRadar`; `chBars` takes a width. New icons (Phosphor, MIT): medal, link, magnifying-glass, lightning, chart-line-up, x-circle, flag-checkered, gauge, device-mobile, chart-pie-slice, user.
- No new rules. The rules header says 1.32.1-ah24 only because the branch carries ah22's rules change (stacked on #56).
- Checked against one MKCC player: 4,024 runs, 246 wickets, HS 144, BB 6/36, 16 seasons 2004–2019, top 1% runs and wickets; 654 player pages.
- Tests: `tests/test_player_page.py` (links, finder, page, app match counted, junior, compare, 360/768/1280 px), player checks in `tests/hist_unit.js`. Help: What's new line, a player FAQ and an admin FAQ.
- Title case for menu, sub-menu and page names (Match Centre, Club Analytics, App Match Insights, League and Opposition, Match Report…); Start a new match renamed New Match. A–Z bar on an even grid (Y and Z no longer stretch); the tapped letter shows in the button colour (`PLS.az`). Chart palette `--k1..--k6` now club green, sky, amber, violet, (grey), rose, checked for colour-blind separation and 3:1 contrast on light #fff and dark #14201b; results Won/Drawn/Lost = green/amber/rose; donuts take colours in fixed order and fold a 6th+ part into grey Other; soft area under line charts. Tile shades (`--tsc`, `--tsi`, page and card backgrounds, dark main button) use the tile's own saturation instead of a 25-30% minimum, so a grey/black tile no longer tints cards with colour. Light mode: `--tsc` is white (cards), `--tsi` a 92% shade of the tile (record book, inner tiles). Themes (`TH_PRESETS`, ten, `thpre` on App Colours); with nothing picked, MKCC and test areas start in Badge Navy and Gold (light) or Pavilion Night (dark) (`TH_DEF`, `thDefault`), following the phone's light/dark; other clubs keep their club colour. Home badge watermark 0.55 in light, 0.5 in dark (was 0.2). Fix: Reset my test area's "tap again" state is kept in `TA.sure`, not on the button, so the dashboard Home redrawing (live score, weather) no longer loses the first tap. Compare Players (`#compare`) with club history loaded opens `rPlCmpPick` (any two players, datalist) and the history compare (`#pl-a~b`); app-scored-only compare moved to `#compareapp`. History compare gets a season filter (`PLS.cs`, Play-Cricket season tables) and charts (`plCmpCharts`): runs and wickets by season, how out, how wickets came, batting positions, last 10 innings.

**v1.32.1-ah23 – 22 Dec (Ahsan, Club analytics: Analytics upgrade Phase 2)**
- New page **Analytics → Club analytics** (`#analytics`, `rAnalytics`), section `/* ---------- club analytics page ---------- */`, reading `hist/pub` (from ah22). All / Current / Ex switch with counts; filters for era, season, team (grouped by name), category and game type, kept for the visit (`sessionStorage pcs_anf`). Headline figures with season lines, record book, leaders (runs, wickets, victims, sixes, games, batting average with a minimum innings).
- Charts (new section `/* ---------- charts (inline SVG, no library) ---------- */`: `chBars`, `chLines`, `chDonut`, `chResults`, Okabe–Ito colours as `--k1..--k6`, light and dark): results by season, innings worm, runs by batting position, where the runs came from, how batters were out, how bowlers took wickets, season worm. Each has an `aria-label` and **Show the numbers**.
- Cards: eras, longest serving, juniors (Pairs) to seniors (left out when their first dated Pairs season is after their first Standard season, e.g. an adult filling in), grounds (Play-Cricket placeholders and grounds with under 3 innings left out), fielder–bowler catches.
- New data-layer functions in `window.HIST` (`scopeRows`, `kpis`, `seasonSeries`, `leaders`, `records`, `choices`, `worm`, `byPosition`, `dismissals`, `wicketTypes`, `runsComp`, `results`, `seasonWorm`, `eraCards`, `servants`, `pathway`, `grounds`, `combos`). Play-Cricket has no team-by-season table, so team + season shows all seasons with a note.
- Fixes: after saving club history the Analytics page shows it straight away (before, it needed a reload); Help → What's new showed `<b>` tags as text, now shows bold words (`tests/test_help.py` checks it).
- No new rules and no new data paths. The rules header says 1.32.1-ah23 only because this branch carries ah22's rules change (stacked on #55).
- Checked against MKCC: all 103,450 / 5,455 / 2,544 / 654; current 32,413 / 1,675 / 839 / 102; 1st XI 42,206 / 2,247 / 1,141 / 302; current 1st XI 7,212 / 427 / 204 / 38; 1st XI results P456 W184 D44 L202 T4 NR22.
- Tests: `tests/test_club_analytics.py` (360, 768 and 1280 px, filters, totals), analytics checks added to `tests/hist_unit.js`. Help: What's new line and two FAQs.
- Stacked on ah22 (PR #55); merge after #51–#55.

**v1.32.1-ah22 – 22 Dec (Ahsan, Club history import: Analytics upgrade Phase 1)**
- New section `/* ---------- club history data layer ---------- */` in `index.html`: pure functions with JSDoc types, exposed as `window.HIST` (`csv`, `kind`, `build`, `load`, `career`, `bySeason`, `byTeam`, `byCat`, `scRunsByGt`, `scWktsByGt`, `totals`, `checks`). Reads Play-Cricket statistics CSVs by their headers (season, all-seasons and team files for Standard batting, bowling and fielding; Pairs batting; registered squad; player index; team categories; game types; scorecard batting, resolved bowler wickets and innings; team summaries). Rows in two files count once; a player listed twice in one file is added up; rows with no player id still count in totals.
- New page **Admin → Club history** (`#histimport`, `rHistImport`): choose files or a folder, see runs, wickets, fielding victims, players (current, ex, juniors), seasons and scorecard totals, and 13 checks (seasons, teams, and current + ex-players each add up to the career total for runs, wickets and victims; every team has a category; scorecard runs by game type). Save only when every check passes; saving replaces `clubs/<c>/hist`, so loading again changes nothing (same check code).
- New data: `hist/pub` = `{meta:{v, hash, at, by, src, seasons, n, tot, files}, d:{players, pairsNames, bat, bowl, field, pbat, teams, sc, scw, inn, tsum}}` (each `d` part a JSON string); under-18s (registered with no Standard figures, Pairs-only, or junior teams only) are first name + initial, and club batters with a player id carry no name in scorecard rows. `hist/club` = `{full (junior full names), review (unmatched bowler names and counts), reg (registered teams), meta}`. Unsure and unmatched bowlers are kept apart and never guessed.
- New permission **`history`** (Club history): Admin by default, not Captain or Player. **Rules change** (header 1.32.1-ah22): `clubs/$club/hist/pub` read by approved club users, `hist/club` by History or Users permission, both written only with History; roles can't hand out History without having it. `tests/gen_rules.py` and `tests/rulecheck.js` updated (430 checks).
- Checked against the real MKCC files (kept off GitHub: the repo is public and they hold junior names): 103,450 runs, 5,455 wickets, 2,544 victims, 8,552 player-games; 654 players (102 current, 552 ex); current 32,413 / 1,675 / 839; ex 71,037 / 3,780 / 1,705; senior 81,474, social 18,740, junior 3,236; 1st XI 42,206 runs, 2,247 wickets; scorecard runs at positions 1–11 by game type League 77,736, Friendly 19,794, Cup 904, Other 190; scorecard wickets 6,197 (4,723 / 1,385 / 81 / 8); 1,212 matches; 616 Unsure and 389 unmatched (201 names). Public part about 2.3 MB.
- Tests: `tests/hist_unit.js` (run by `tests/test_hist_unit.py`, so the PR check runs it; `HIST_DIR=<folder>` adds the real MKCC checks), `tests/test_hist_import.py`, made-up files in `tests/fixtures_hist/` (`make.py` rebuilds them).
- New icons: clock-counter-clockwise, upload-simple, check-circle, warning (Phosphor, MIT). Help: What's new line and an admin FAQ.
- Stacked on ah21 (PR #54); merge after #51–#54.

**v1.32.1-ah21 – 21 Dec (Ahsan, Home dashboard)**
- The greeting card and dashboard cards use ah18's shared tile look (`--hdrbg`, `--tile`, `--tline`, `--tsh`), so Home matches every other page header and tile; the cards keep the normal card colour so their buttons stay readable; the greeting follows the Tile colour (ah19); with a Tile colour the greeting card takes it in full, writing black or white to suit.
- Home cards follow the Tile colour like the rest of the app (Ahsan's mock-up, 22 Dec 00:22): the live score card in the full tile colour with the Text colour; other cards a light shade with normal writing; favourites and More tiles a slightly stronger shade; the chosen availability button (Yes) in the full tile colour.
- The greeting card takes a light shade of the tile colour (the greeting itself in the tile colour). Full tile colour on Home: the live score, Recent results and MKCC at a glance; the other cards a light shade (Ahsan, 22 Dec 00:56 and 01:00).
- Greeting card matches the other light cards (same shade and border) (Ahsan, 22 Dec 01:08).
- **Weather on the greeting** (Ahsan, 22 Dec 01:09): current temperature, conditions and wind from Open-Meteo (free, no key; `api.open-meteo.com`). Uses the phone's location if allowed (asked once; coordinates rounded to 2 decimals, about 1 km), else the club's first ground postcode via `api.postcodes.io`. Cached 30 minutes in `sessionStorage` (`pcs_wx`); nothing stored in Firebase. A "Show the weather here" button appears when location hasn't been asked yet. New Phosphor icons: sun, moon, cloud, cloud-sun, cloud-moon, cloud-fog, cloud-rain, cloud-snow, cloud-lightning, map-pin. Privacy notice has a "Weather on Home" section.
- Tablet (768–1099 px): the dashboard grid packs cards (`grid-auto-flow: row dense`) so no half-empty rows; the floating side menu from ah18 is carried up.
- Stacked on ah20 (`feature/ah-dashboard`). No data, routing, auth or rules change.
- `rHome()` is now a dashboard, because the menu already lists the sections. The cards are:
  - a greeting card with the full round Pitch Comedians badge as a faint watermark (Ahsan's choice, option C, whole badge inside the card);
  - the live match (score, chase, Resume scoring for scorers, Scorecard, Supporters' page) or the latest result, with Start a new match and Start nets session for scorers;
  - the next fixture with one-tap availability for a linked player (`data-a="dav"` → `avSet`, tap again to clear) and Start this match on match day;
  - Favourites (`favChips()`);
  - recent results (`dResults()`);
  - the club at a glance (app figures until the history import in Phase 1);
  - More (Help, Our club, Juniors, My profile).
- The club profile progress card and footer are kept. Availability now re-renders Home when it changes (`afSub`).
- Grid: 1 column on phones, 2 on tablets, 12 on desktop (8/4 and 6/6).
- Help: a What's new line and the player FAQ "Where have the big tiles on Home gone?".
- New test: `tests/test_dashboard.py`.
- `database.rules.json` header reads 1.32.1-ah21 only because this PR is stacked on ah20 (the PR check needs the PR's own number on every changed file); the rules themselves are ah20's, unchanged.

**v1.32.1-ah20 – 21 Dec (Ahsan, Favourites and swappable menu tabs) · rules change**
- Tile stars sit in the tile's corner with no background (smaller on the compact phone tiles), so they never cover the icon.
- Favourites card: no Edit tile among the shortcuts (an Add tile shows only when the list is empty); editing is the pencil icon at the card's top right (Ahsan, 22 Dec 01:05).
- The header's favourites star is a round 40 px button at the end of the heading row (ah18's header grid), in the menu colours.
- Phase 0, part 3 of 3 of the Club Analytics / Player Profile upgrade. Stacked on ah19 (`feature/ah-favourites`).
- **Favourites:**
  - A star on every page header (`.tnav`, saves the current `location.hash`, so filtered views kept in the address come back as saved) and on every section page tile (`.hubw` + `favStar()`).
  - They show on Home (`#homefavs`), and on desktop in the side menu (`.sidefav`, up to 10).
  - New page **Me → Favourites** (`#favs`, `rFavs()`): rename (30 characters), move up or down, remove; up to 24 favourites.
  - Role starting set (`favDefault()`): anyone with `score` gets Start a new match, Score and Fixtures; everyone else gets Availability, Fixtures and My profile.
  - Pages the role can't open are hidden (`favOk()`: `VIEW_PERM`, fines, section item lists), not deleted.
- **Menu tabs:** the three tabs between Home and Me can each be any section or favourite (`favTabs()`, default Match centre, Analytics, Media). A tab the role can't open falls back to the default. When a favourite tab matches the page, it is marked instead of its section.
- **Storage (new path, shared like `members`):** `prefs/<uid>` = `{favs: JSON string ≤ 4,000 chars, tabs: JSON string ≤ 200, at: number}`. Only that login can read or write it; the Master can read everything as before. There's a copy on the phone (`pcs_favs_<uid>`) so the menu draws at once. `GLOBAL_PATH` now includes `prefs`.
- **Rules:** `database.rules.json` gains `prefs/$uid` (header 1.32.1-ah20). `tests/rulecheck.js` adds 15 checks (own read/write/delete, others and admins refused, size and type limits) and `hasChildren()` in its evaluator.
- **Desktop side menu:** it now scrolls when it is taller than the window.
- **Help:** a What's new line, the player FAQ "How do I add a favourite?", and Favourites in the You branch of the app map and in the Me menu.
- **New test:** `tests/test_favourites.py`.

**v1.32.1-ah19 – 21 Dec (Ahsan, Light / Dark / Follow phone, Pavilion night, Icon colour)**
- **Tile colour** (Ahsan, 21 Dec 22:36; full colour after his 23:09 test): App colours card `#thtilecard` (the `TH_ICON` quick picks plus any colour or hex code, a live two-tile preview, "Tiles: plain"). Saved as `tile` in `pcs_theme`; `applyTheme` adds `html.tiled` and sets `--tile` to the colour, `--tink`/`--tmute` to black or white writing by brightness. Section tiles and page headers take the full colour (their `--ink`/`--mute` switch to the tile writing, icons and Back follow); cards and inputs keep the normal colours so forms stay readable.
- **Tile effect** (Ahsan, 21 Dec 22:49 and 23:09): Rings (default) = three stacked circles in the bottom-right corner, the smallest the tile's own colour and two shades around it (`--fr1`, `--fr2`: shades of the club green, or with a tile colour of its writing colour, at low strength; never the icon colour, so icons and effect are set separately); Glow; Plain. Saved as `fx` in `pcs_theme` (`html[data-fx]`; Rings not stored). `--fx` over `--tile` on section tiles, `--fxh` over `--hdrbg` on page headers. Buttons `data-a=thfx`.
- **Text colour** (Ahsan, 21 Dec 23:56): in the Tile colour card, quick picks (`TH_TXT`: white, black, cream, gold, yellow, mint, club green, navy) or any colour, saved as `txt` in `pcs_theme`; "Text: automatic" clears it. Sets `--tink` / `--tmute` (78 %) for the writing and icons on section tiles and page headers (also turns on `html.tiled` without a tile colour, over the normal card colour). A warning (`#thtxtwarn`) shows when the text is below 4.5:1 contrast with the tile colour, or with the card colour in each look this phone can show.
- **Main buttons follow Icon colour** (Ahsan, 22 Dec 00:15): `button.pri` / `.btn.pri` use `--pri` (the Icon colour) with `--prit` black or white writing to suit; with no Icon colour they stay club green (`--g2`).
- **Across the board** (Ahsan, 22 Dec 00:18 and 00:22, from his mock-up): section tiles and page headers take the full Tile colour (with the Text colour); every other `.card` takes a light shade of it (7 %, 12 % in dark) with normal writing; tiles inside cards (favourites, More) a slightly stronger shade (15 % / 22 %) with the icon in the tile colour; main buttons (`.pri`) and the chosen segment take the full tile colour, else the Icon colour, else club green.
- With a tile colour and no Icon colour, the selected menu tab and page icons follow the tile colour (a lighter version in dark mode) (Ahsan, 22 Dec 00:31).
- Fix (Ahsan, 22 Dec 00:38): a colour chosen with the phone's colour picker is also saved on the `change` event, as iPhones may not send `input`; before, the choice could be lost and the box went back to the default (#1F7A4D) when another button re-drew the page.
- Fix (Ahsan, 22 Dec 00:42): a hex code pasted into a colour box is kept even with spaces or a line break around it, or when pasted next to the old code (the last full code wins); the box now takes up to 24 characters before tidying. Before, the paste was cut off at 7 characters, so the box went back to the old colour.
- With a tile colour, the fixed pale greens and greys (segmented buttons such as Light / Dark and Tile effect, lines, menu hovers) become shades of the tile colour, and the chosen segment takes the full tile colour (Ahsan, 22 Dec 00:47).
- Light shades keep the tile colour's hue (`thHsl`; `--tsc` cards hsl(h, 30–60 %, 95 %), `--tsi` inner tiles and segments 89 %; dark mode 12 % / 18 %), so a navy tile gives pale navy cards, not grey (Ahsan, 22 Dec 00:56).
- With a tile colour and no Main background: the page background and plain cards take the tile colour's hue too (light hsl(h 22 % 96 %), dark 6 % / 10 %), so a navy theme has no green-grey left; in dark mode main buttons use a lighter version of the tile colour with dark writing.
- Phase 0, part 2 of 3 of the Club Analytics / Player Profile upgrade. Built on ah18 (`feature/ah-theme` stacked on `feature/ah-new-layout`). No data, routing, auth or rules change.
- App colours (`rColours`) gets a **Light or dark** switch (Follow phone / Light / Dark) saved as `mode` in `pcs_theme` on this phone. `applyTheme()` sets `html[data-theme]` (the existing `:root[data-theme=light|dark]` rules set `color-scheme`, so every `light-dark()` colour follows). A picked background colour still decides light or dark by itself, and the page says so.
- **Pavilion night** preset (`TH_NIGHT`): dark mode, navy top bar `#0e1630`, navy background `#111a2e`, gold icons `#e0b65a`.
- **Icon colour** (`icon` in `pcs_theme`, quick picks `TH_ICON` + any colour): sets `--navon` and `--navpill` (16% tint on the card colour), which colour the selected menu tab, the Me menu icons and the page icon tiles. "Icons: follow app colours" clears it. A warning shows when its contrast ratio is under 3:1 on light (`#fff`) or dark (`#14201b`) cards (`thCR`, WCAG formula).
- Not changed: the overlay (`applyTheme` still returns early), supporters' page and scorecard; the stream theme still only takes top bar and background.
- Help: What's new line and the player FAQ "Can I use the app in dark mode?"; Account settings card wording.
- New test: `tests/test_theme_mode.py`.

**v1.32.1-ah18 – 21 Dec (Ahsan, new menus: phone bottom bar, tablet rail, desktop side menu, Phosphor icons)**
- Phase 0, part 1 of 3 of the Club Analytics / Player Profile upgrade (plan agreed with Ahsan 20–21 Dec). Layout only: no data, routing, auth, rules or scoring change.
- Edit buttons (fixtures, juniors, club members, the profile Edit tab) show a pencil icon (`edIco()`, with `aria-label` and `title` "Edit") instead of the word; Score uses the Phosphor `clipboard-text` (scoresheet) icon so it no longer matches Edit (Ahsan, 22 Dec 01:05).
- Main menu is one list (`appNav()`, rendered by `head()` and `rHome()` after the green top bar), laid out by width in CSS: phone (<768 px) a fixed bottom bar; tablet (768–1099 px) an 88 px icon rail on the left; desktop (≥1100 px) a 244 px side menu that also lists the current section's pages (`.sidesub`; the chip sub-menu in the top bar is hidden there). Items: Home (the new one-colour Pitch Comedians mark with the label "Home", under it on phones and the tablet rail, beside it on desktop; a CSS mask so it takes the menu colour; Ahsan, 21 Dec), Match centre, Analytics, Media (each only if the role has a page in it) and **Me**.
- Tablet and desktop style (Ahsan chose option B, 21 Dec): the rail / side menu is a floating frosted panel (12 px from the edges, 24 px corners, `backdrop-filter` blur, soft shadow); the selected item is a gradient pill in the menu colour (`--navon`) with white icon and text; the green top bar (`#app>.top`) floats as a rounded panel to match the tiles; a faint tint of the menu colour in the page background. Phones unchanged.
- Page headers and tiles (Ahsan, 21 Dec 22:36, "visual consistency is paramount"): with the new menu, every page header (`#app>.top`) is a rounded tile on all widths, the same look as Home's greeting card (`--hdrbg`: the tile colour with an 11 % tint of the top bar colour; dark text; Back as a pill in the menu colour). The section chips (`.subnav`) are no longer shown in the header at any width: sibling pages are on the section page's tiles, the desktop side menu, and the menu tab. Tiles (`.hubt`) and cards (`.card`, with the new menu) share one look: `--tile` background, `--tline` border, 18 px corners, soft two-layer shadow (`--tsh`), small lift on hover; dark-mode cards are a step lighter (`#16241e`) so they stand off the background. Overlay, scorecard boards, supporters' page and sign-in screens unchanged.
- Back on phones (Ahsan, 21 Dec 22:42): below 768 px the header's ← Back (`data-a=navback`) is hidden, as phones go back with their own back gesture/button (hash routing) and the bottom bar. A Home Screen app (`html.standalone`, set from `navigator.standalone` or `display-mode: standalone`) has no browser back, so it keeps ← Back.
- Compact tiles on phones (Ahsan, 21 Dec 23:12): below 768 px the section page grid (`.hubg`) is three across; each tile shows its icon and name only (the description is hidden), so a whole section fits on one screen.
- Header tile layout (Ahsan, 21 Dec 23:15): the header `.band` is a three-column grid; ← Back (a round 40 px icon button, label kept for screen readers via `aria-label`), the page heading and (ah20) the favourites star sit on one vertically centred row, and the description and anything else go full width below. Shorter headers on every size.
- **Me** is the profile menu (`avMenu()`), now opening from the menu (a sheet above the bar on phones, beside the rail on tablet/desktop). For anyone with Admin pages it also lists them under **Admin**, plus "All admin pages" (`#admin`). Admin is no longer a separate tab.
- Top bar keeps **← Back** (`.tnav`) and the section chips; it is left out on Home when empty. Not shown in scoring mode, on the overlay (`?ov=1`), supporters' page (`?watch=1`), tournament public pages, sign-in or waiting screens.
- Icons: Phosphor Icons (MIT licence), Regular weight, Fill for the selected tab, as inline SVG paths in `PH` (`ph(name, fill, cls)`); `SEC_ICO` per section, `PG_ICO` per menu page. `ico()` (profile menu) now draws Phosphor icons. Section pages and the Home tiles show an icon tile per page instead of emoji.
- Headings in the normal app (`body.ui h1–h3`) use Archivo (added to the Google Fonts link); body text stays Inter, figures Barlow Condensed. The scorecard, overlay boards, live screen and supporters' page keep their fonts.
- Help: What's new line; FAQs "Where has the menu gone?" (players) and "Where are the Admin pages now?" (admins); wording that said "your picture, top right" now says **Me**.
- New test: `tests/test_nav_layout.py` (bar/rail/side menu at 360, 390, 768, 1024, 1280 and 1440 px, no sideways scroll on 12 pages, page end clear of the bar, Home is the mark with its label, Me menu with Admin for Master and without for a player, nav hidden on overlay and supporters' page, headings in Archivo). `tests/test_menus.py` and `tests/test_help.py` read the new menu.
- Fix (22 Dec, Ahsan): on a tablet or computer the Me menu (My profile, Account settings…) opened beside the side menu but was trapped inside it and couldn't be seen or tapped. The frosted blur now sits on a layer behind the side menu (`.appnav::before`). Test: `tests/test_me_menu.py`.
**v1.32.1-ai37 – 26 Dec (Aamir, iPhone Safari error bar)**
- The `unhandledrejection` handler no longer shows the red error bar for iOS Safari's IndexedDB bug ("Attempt to get records from database without an in-progress transaction", "Connection to Indexed Database server lost"). The app doesn't use IndexedDB itself: only Firebase sign-in keeps its session there, and it recovers by itself. The message goes to the console instead. Every other error still shows the red bar. New test `tests/test_err_bar.py`. No rules change.

**v1.32.1-ai36 – 26 Dec (Aamir, schedule nets streams from the app)**
- New **Nets on YouTube** card (`ytNetsCard`) on the Nets page and on Media → Scheduled streams, for anyone with the `stream` permission: date, start time, channel (Channel 2 to start with), Public/Unlisted (Public to start with), optional name. Saves `ytnets/<id> {date, time, ch, priv, title, at, by}`; refuses a time over 30 minutes past, more than 60 days ahead, or a second plan on the same channel within 3 hours. Each plan shows its state from the scheduler's `ytsched/nt-<id>` record (waiting, on YouTube with the link, live, finished, problem) and has **Cancel** (tap twice). In a test area it says plans are never sent to YouTube.
- Scheduler (`tools/yt_schedule.py`): `sources()` also reads `ytnets`; a plan becomes an `nt-<id>` stream of kind `nets` (title "🏏 <name or MKCC Nets> · <date>", thumbnail, playlist MKCC Cricket), made and updated like a fixture's, and put on its channel's key 4 hours before (`ready_plan` treats `nets` like `cricket`). If the first check comes after the start time it is still made, up to 3 hours late (`LATE`), with a start time 5 minutes ahead because YouTube refuses one in the past. An unused nets stream is taken down 4 hours after its start (`NETS_KEEP`); one that went live is kept. Same settings as every stream: auto start on, auto stop off.
- **Rules change:** new `clubs/<club>/ytnets/<id>`: approved users read; `stream` permission writes; fields checked (date `YYYY-MM-DD`, time `HH:MM`, ch 1 or 2, Public/Unlisted, name up to 60, at, by), anything else refused. `settings/ytsb` (ai31) is now in `tests/gen_rules.py` too, so the file is rebuilt from the generator (no change to it). `tests/rulecheck.js`: 17 new checks (412 in all).
- New tests: `tests/test_yt_nets.py` (scheduler, fake YouTube) and `tests/test_yt_nets_ui.py` (the card). Help: new FAQ "How do I schedule a nets stream?" and a What's new line.

**v1.32.1-ai35 – 21 Dec (Aamir, a test area for each developer's preview)**
- Previews (`/p/<initials>/`) now work in their own club space, `test-<initials>`, inside the Dev database. `tools/build_site.py` sets `window.PREVIEW_CLUB` / `PREVIEW_WHO` before the app starts; the main Dev site is built exactly as before. A branch from before this version (no `PREVIEW_CLUB` in its code) gets a red strip warning it would use the Dev club.
- App: `TEST_AREA` (only `test-xx`; anything else, such as "mkcc", is ignored) becomes `CLUB_ID`. A Home card (`taCard`) offers **Set up my test area** / **Reset my test area** (Master; reset needs a second tap). `taSetup` creates `clubIndex/test-xx` `{name 'Test area · <name>', short, status active, by, email, at, test:true, from:'mkcc'}`, clears `TA_CLEAR`, and copies `TA_COPY` from `clubs/mkcc` (fixtures without `matchId`; roles last). The Dev club is only read.
- Test areas are hidden from club lists and the opponents picker (`clubsReal`), marked "test area" in the Master's club list, get no club ID (`cidEnsure` skipped), and count as MKCC for league presets and import (`mkccLike()`). Default roles aren't seeded mid-copy. `clubParam` and `clubsReal` are plain functions (same behaviour).
- No rules change: a Master already writes anywhere; `tests/rulecheck.js` gains test-area cases (395 checks).
- New: `docs/DEV-TESTING-GUIDE.md` (developer guide: places, day-to-day steps, test areas, can and can't, YouTube/PRISM, limits, decisions and why, quick fixes), `tests/test_test_areas.py` (main Dev untouched, set up/reset, what is and isn't copied, nets/overlay/live kept apart, other developer's area, club lists, non-Master), `tests/test_build_site_test_areas.py` (builder on a scratch repo). CLAUDE.md updated.

**v1.32.1-ai34 – 21 Dec (Aamir, docs: main is protected)**
- `main` now has a branch protection rule (set by Aamir in GitHub settings): pull request needed, required status check `check` (PR check), branch up to date with `main`, applies to everyone, no force pushes or deletion, no approvals (shared login). Tested: a direct push is refused; a PR is refused while its check is queued and when it fails.
- GitHub Pages now deploys from GitHub Actions, so the per-developer previews are live at `/cricket-dev/p/<initials>/`.
- CLAUDE.md: step 8 says how merging works now (Update branch); Automatic checks table and preview note updated. Docs only.

**v1.32.1-ai33 – 21 Dec (Aamir, league import for other clubs: own settings only, clear failure, CSV offered)**
- `lgFixCfg()`: Import from league reads the club's own `league/cfg` (one-off `db.get`). MKCC still falls back to its known settings; **other clubs never do**, and a saved copy of MKCC's identity (ClubID 154 / "Milton Keynes" on the Cherwell site, e.g. from an old Analysis refresh under another club) counts as not set up.
- Not set up: "Set up your league first" card on Fixtures with **League website**, **ClubID** and **club name on the league site** boxes (`lgFixForm`, `fxlsave` → `league/cfg`, then imports at once); MKCC's ClubID is refused for another club; a trailing team number is dropped from the name. "Upload CSV instead" on the same card.
- **Web import failed** card when the site can't be reached (with the reason), has no fixtures grid (another league's site), or the club's name isn't in the grid; it says "Please upload via CSV import" and offers Upload CSV, CSV template and the league settings.
- The check list shows what it read: "Read from cherwellcricketleague.com · ClubID 154 · as “Milton Keynes”" with Change.
- `lgGet(path, base)` takes an optional site; Analysis → League settings gains a **League website** box.
- No rules change. `tests/test_fixture_import.py`: 48 checks (other club unset, MKCC identity refused, own settings saved and used, another league's site, name not found, site down, CSV from the failure card).

**v1.32.1-ai32 – 21 Dec (Aamir, fixtures from the league site and from a CSV file)**
- Fixtures page: **Import from league**, **Upload CSV** and **CSV template** buttons (fixtures permission).
- Import from league (`lgFixImport`): finds MKCC's divisions on the league club page (`clubdetails.php`, as Analysis does; falls back to `LGCFG.divs`), reads each division's fixtures grid (`fixtures.php?DivisionID=…`) through the relay, takes MKCC's row (home) and column (away). Cell dates in any of 10/05, 10/05/27, 2027-05-10, 10 May, Sat 10th May 2027, May 10; a time in the cell if any, else 13:00; Win-Lose-Draw when the cell is marked wld, else Win-Lose; opponent "Chinnor 2" → "Chinnor 2nd XI"; competition "Cherwell League · Div 7C"; tier from the division number. Year from the page heading. On 21 Dec 2026 the 2027 grids are not yet filled, so it reports "no 2027 fixtures published yet".
- CSV: template with headings (Date, Start time, Team, Opponent, Home/Away, Competition, Overs, Format, YouTube, Play-Cricket link) and # help lines; upload reads commas or semicolons, quotes, BOM; DD/MM/YYYY (and other forms), 24-hour or 1pm times; Team as 1st XI / 1st / 1s; YouTube Public/Unlisted sets the fixture's YouTube stream. Each bad row is skipped with the reason. An .xlsx file is refused with how to save as CSV.
- One preview and merge for both (`fxPlan`, `fxImpCard`, `fxImpSave`): matched by team + date, or (league moved it) team + opponent + home/away in the same season; updated in place, never doubled; nothing deleted; YouTube setting, links, started match kept; a hand-picked format is kept on a league update. Preview shows New / Update / Moved (with each change) / Skipped. New optional field `lg` (division id) on league-imported fixtures.
- Checked: the real relay passes `fixtures.php` and `clubdetails.php` in full.
- No rules change. New files: `tests/test_fixture_import.py` (league published and not, merge, moved, re-import, CSV good and bad rows, template, .xlsx, semicolons, no relay, overlay still loads), `tests/fixtures_lg/` (test copies of the league pages; the club page is invented, with no real contact details). Help: two new FAQs and a What's new line.

**v1.32.1-ai31 – 21 Dec (Aamir, public or unlisted switch for the standby streams)**
- Why: the standby streams (nets and anything not scheduled) were always unlisted, so real nets didn't show on the channel.
- New `settings/ytsb` `{p1, p2 ('public'|'unlisted'), at, by}`: one setting per channel; written by anyone with the **stream** permission, read by approved users. **Rules change** (complete `database.rules.json`, header 1.32.1-ai31; `tests/rulecheck.js` 386 checks).
- Scheduler: `standby_priv()` reads it; new standbys are made with it; an existing standby, ready or live, is switched to it (`set_privacy`, works while live); `_standby`/`_standby1` and `_ready`/`_ready1` carry `priv`, and `_ready*.sb` marks a standby. Fixtures keep their own Public/Unlisted.
- App: the YouTube box shows "Standby stream is Unlisted/Public", with **Make public / Make unlisted** for the stream permission (`ytsbpriv`); until the scheduler has done it, it says "Switching to … at the next check (about an hour)" and how to do it straight away in Studio. Help: What's new line and a new FAQ.
- Tests: `tests/test_yt_ready.py` (privacy switch, while live, setting kept for the next standby, fixtures untouched), `tests/test_yt_ready_ui.py` (button, saved setting, states).

**v1.32.1-ai30 – 21 Dec (Aamir, two phones can stream at once: one YouTube key per channel)**
- Why: with one key (MKCC 2s), two phones streaming at once would fight over it, and on a two-match day only the earlier match's stream was on a key.
- Scheduler: `KEYS`: Channel 2 (2nd XI, nets) → **MKCC 2s** (records `_ready`, `_standby`, `_idle`, unchanged); Channel 1 (1st XI) → **MKCC 1s** (new records `_ready1`, `_standby1`, `_idle1`). MKCC 1s is made by the scheduler if missing (`make_key`, reusable; made on 21 Dec). Each key keeps its own waiting stream; fixtures go on their team's key (`fx_ch`: 2nd XI → 2, else 1; new `ch` field on records, old records worked out from the title). Channel 1 standby is titled "🏏 MKCC 1st XI Live · <day>". A problem on one key doesn't stop the other. When a stream is ended by the 90-minute rule, the next one is put on the key in the same run (`PAUSE`), not at the next run.
- App: Scheduled streams shows a YouTube box for each channel; the Stream page shows the one for this phone's channel, and the PRISM setup step names that channel's key. Wording now says GitHub checks about once an hour (it does, in practice); the "not checked" warning shows after 3 hours instead of 40 minutes. Help: What's new line, PRISM FAQ names both keys, scheduling FAQ updated.
- Tested for real on the channel: two test signals at once (one per key) both went live on separate streams; phone 1 dropping out left phone 2 untouched and phone 1 carried on in the same stream when it came back; the 90-minute rule ended Channel 1's stream and put a new standby on MKCC 1s in the same run; Channel 2 got a new standby after its stream ended. Measured: YouTube stops reporting video within 10 s of a phone stopping. Test streams deleted; a standby waits on each key.
- No rules change. `tests/test_yt_ready.py` (51 checks, with a two-match Saturday), `tests/test_yt_ready_ui.py`, `tests/test_yt_scheduler.py` updated.

**v1.32.1-ai29 – 20 Dec (Aamir, going live is safe: a stream always waiting on the key, never ended by a drop-out)**
- Why: on 20 Dec the nets stream went live at 20:16 and YouTube ended it at 20:19, because it was made with *auto stop* on: PRISM paused for a moment and YouTube closed the stream for good. With nothing else waiting on the key, going live again did nothing. PRISM's YouTube sign-in was also on a channel with no live access ("No channel information").
- Scheduler (`tools/yt_schedule.py`), **ready on the key**: every run keeps exactly one stream waiting on the **MKCC 2s** stream key (`STREAM_ID`), with auto start **on** and auto stop **off**. On a match day it is that fixture's stream, from 4 hours before the start (`BEFORE`); otherwise a standby **🏏 MKCC Live · <day>** stream (unlisted; title moves to the new day). A stream someone set up by hand on the key is used if it starts by itself; one that can't is taken off the key. Other streams waiting on the key are taken off it. A live stream with no video for 90 minutes is ended (`IDLE_END`); the next run puts a new standby in place. A finished standby is never deleted (it is the recording). Every stream the scheduler makes now has auto start on and auto stop off (was off/on); old settings are put right (`fix_start`). Pure planner `ready_plan()`; records `ytsched/_ready` (what will go live, link, kind, state), `_standby`, `_idle`. Errors show in the app.
- App: a **YouTube** box on Media → Scheduled streams and on the Stream page: ready (with the link to share), live, a YouTube problem, or GitHub not checked for 40+ minutes (with how to run it now). It updates by itself on the Stream page without redrawing it. PRISM setup now says **Custom RTMP** with the MKCC 2s key, not the YouTube sign-in; fixture wording updated.
- Help: three new admin FAQs (going live from PRISM; "live streaming is restricted" / "No channel information"; drop-outs), the YouTube scheduling FAQ updated, What's new line.
- Tested for real on the channel before merging: an unlisted test stream on MKCC 2s went live by itself within 15 s, stayed live through a 150 s drop-out and carried on in the same video; the new scheduler code was then run against the real channel and Dev database (standby made, went live, drop-out noted and cleared, ended, new standby made). Test streams deleted.
- No rules change (`ytsched` is already written only by the scheduler).
- New files: `tests/test_yt_ready.py` (fake YouTube that behaves as the live test showed: nets evening, drop-outs, tea, 90-minute end, match day take-over, hand-made streams, errors), `tests/test_yt_ready_ui.py` (the YouTube box, wording, FAQs). `tests/test_yt_scheduler.py` updated.

**v1.32.1-ah17 – 19–20 Dec (Ahsan, profile menu, Help page with FAQs and spider map)**
- **Profile menu**: the Profile tab has gone from the top bar. A round picture (the profile photo, or initials until one is added) sits at the right of the top bar and opens a menu: My profile, Account settings, My juniors, Help, Privacy notice and Sign out, each with a line icon (Sign out has a power icon). Tap elsewhere or press Escape to close it. Built as `<details>` so it needs no per-element listeners; `avMenu()`, `ICO`.
- New **Account settings** page (`#account`): name, email, role and club; Email me a password link (Firebase `sendPasswordResetEmail`); App colours; Sign out.
- New **Help** page (`#help`): from the profile menu, as a Home tile, in the footer and on the sign-in screen. Works signed in or not. Three sections: **FAQs**, **App map** and **What's new**.
- Two tabs: **For players** (everyone) and **For admins** (Master or anyone with an admin permission). Each has its own FAQs (12 for players, 14 for admins) as tap-to-open questions.
- **App map** (spider diagram), with a key explaining how to read it: the app in the middle with its branches round it; tap a branch for a spider of its pages, tap a page to open it. The list under the map says what each page does and, on the admin map, which permission it needs. Pages you can't open are dashed. The map builds itself from the menus (`SECS`) plus `HELP_MORE` (You, Watch and share, Behind the scenes), so new menu pages show up without editing Help.
- **What's new** (`HELP_NEW`) on the Help page. To keep Help current with every update, `tests/check_pr.py` now refuses a PR that changes `index.html` without a `HELP_NEW` line for its version (releases with plain numbers are exempt). CLAUDE.md explains it.
- No rules or data change.
- Tests: new `tests/test_help.py` (profile menu items and icons, initials vs photo, closing, Account settings; Help sections; both tabs; every menu page on the map; players' map hides permission pages; tapping opens pages; What's new matches the footer). `tests/test_menus.py` and `tests/test_profile.py` updated for the profile menu.
- New files: `tests/test_help.py`.

**v1.32.1-ai28 – 20 Dec (Aamir, overlay after nets: logo, not the last match)**
- Fix: when a nets session ended, the overlay went back to the channel's last match, and if that match had finished in the last 2 hours it showed its full-screen summary again. Ending nets now saves `live/<channel>.netsEnd`; the overlay shows the Pitch Comedians logo for any match whose last ball was before that. Going live with a match clears it. No rules change.
- Test: `tests/test_overlay_idle.py` (two new cases).

**v1.32.1-ai27 – 20 Dec (Aamir, a preview site for each developer)**
- New: each developer's newest pushed branch (`feature/<initials>-…`, `fix/<initials>-…`, `docs/<initials>-…`) is published at `/cricket-dev/p/<initials>/` (ai, ah, hk, ma), with a list at `/cricket-dev/p/`. Previews use `main`'s `config.js` (Dev database), have no `live/` short link, and show a purple PREVIEW strip (not on `?ov=1` overlays). The Dev site at `/cricket-dev/` is still `main`.
- New files: `tools/build_site.py`, `.github/workflows/pages.yml` (deploy from `main`), `.github/workflows/preview-trigger.yml` (re-runs the deploy when a developer branch is pushed or deleted). Needs Settings → Pages → Source set to **GitHub Actions** (done by hand once).
- `CLAUDE.md`: branch names carry your initials; test on your preview before merging. No app or rules change.
- Test fix: `tests/test_availability_fines.py` used this week's Saturday, which is already past on a Sunday; it now uses the next Saturday.

**v1.32.1-ah16 – 19 Dec (Ahsan, crest circle, Inter font, hex colour codes)**
- Player card: the club crest sits on a white circle (40 px) so it stands out on any club colour.
- Font: text, buttons, inputs and headings now use **Inter** (Google Fonts, free, open licence; also available for iOS and Android apps). Scores, big numbers and the stream overlay keep **Barlow Condensed**, which is narrow and fits phones and broadcast graphics. Two CSS variables, `--ui` and `--num`, hold the two fonts so a native app can swap them in one place. Barlow (regular) is no longer loaded.
- Hex codes: every colour picker in the app (club primary and secondary colours, app colours, team overlay colours, tournament colour, sponsor banners and any added later) gets a box for typing a hex code such as `#0B4169` or `#FFF`. Added once by a watcher (`hexify`), so pages need no changes; typing a valid code sets the picker and fires its usual events, so the existing save code runs. Bad codes are outlined red.
- No rules or data change.
- Tests: new `tests/test_hex_font.py` (hex boxes on club colours and app colours, saving through them, picker updates the box, Inter in use, crest circle).

**v1.32.1-ah15 – 19 Dec (Ahsan, profile card redesign)**
- Player profile: new card at the top in the club's colour. Photo with a camera button to change it, name, playing role and batting and bowling styles as chips, squad name if it differs, the affiliated club with its crest (tap for the club page), and Matches / Runs / Wickets from the same figures as the Overview.
- Club ID is hidden by default; **Show club ID** reveals it, **Hide ID** hides it again (not saved).
- Profile ID sits in the card's footer with Share and a **Show** switch (same `hid` setting as before).
- Tabs are a single segmented bar (Overview, Statistics, Matches, Edit). Overview sections get small headings, softer tiles (Batting, Bowling, Fielding), outlined empty form circles, and pill switches for Batting/Bowling; Statistics uses the same switch.
- Nothing removed: every figure, table and setting is still there. No rules or data change.
- Tests: `tests/test_profile_stats.py` checks the card (club shown, club ID hidden until tapped, chips, figures match Player insights); `test_profile.py` and `test_profile_career.py` updated for the new layout.

**v1.32.1-ai26 – 19 Dec (Aamir, FIFA game night removed)**
- At Aamir's request, everything FIFA is taken out of the app: the FIFA menu section and its pages (Game night, Leaderboards, Stream setup), the FIFA overlay (`?ov=fifa`, `?ov=1&fifa=1` now just open the cricket overlay), its CSS and buttons, FIFA night scheduling and FIFA chapters in `tools/yt_schedule.py`, and the FIFA thumbnail. The Scheduled streams page shows cricket only.
- Rules: the `fifa` node is removed (complete file; Dev publishes on merge). The data already under `clubs/mkcc/fifa` is left in the database, untouched; only the Master can reach it now.
- Kept from ai25: `&amp;` in overlay links is put back to `&` (PRISM), which keeps cricket Channel 2 links working.
- Tests: `tests/test_fifa.py` removed; `tests/test_yt_scheduler.py`, `tests/test_yt_ui.py`, `tests/test_overlay_links_amp.py`, `tests/rulecheck.js` (375 checks) updated. `CLAUDE.md` updated.

**v1.32.1-ai25 – 19 Dec (Aamir, overlay links in PRISM: &amp; fix, short FIFA link)**
- Fix: PRISM's web widget can pass `&` in a link as `&amp;`, so the app only saw `ov=1`: the FIFA overlay showed the cricket overlay (idle logo, "DEV · CH1") and cricket Channel 2 links fell back to Channel 1. The first script now puts `&amp;` back to `&` before anything reads the link.
- The FIFA overlay link is now `?ov=fifa#overlay` (no `&`). The old `?ov=1&fifa=1` still works. No rules change.
- Test: `tests/test_overlay_links_amp.py`; `tests/test_fifa.py` updated.

**v1.32.1-ai22 – 19 Dec (Aamir, FIFA night Public/Unlisted switch)**
- FIFA → Stream setup: each scheduled night has a **Make public / Make unlisted** button (writes `fifa/plan/<id>/priv`).
- `tools/yt_schedule.py`: a privacy change now reaches YouTube even after the start time or while the stream is live or finished (`videos.update` status only); before the start time it goes with the normal update as before. Cricket fixtures get the same through their "Schedule on YouTube" choice. No rules change.
- Tests: `tests/test_yt_scheduler.py`, `tests/test_yt_ui.py`.

**v1.32.1-ai21 – 19 Dec (Aamir, more app colours)**
- Media → App colours: quick picks are now a 6-across grid, 36 for the top bar (greens, blues, reds, purples, oranges, yellows, browns, greys, black, white) and 24 for the background (light tints and darks). Each section also has a labelled **Any colour** picker that opens the phone's full colour grid, as the team colour fields do. Saved on the device as before (`pcs_theme`). No rules change.
- Test: `tests/test_app_colours.py`.

**v1.32.1-ai20 – 19 Dec (Aamir, Play-Cricket entry sheet)**
- Scorecard: new **🏏 Play-Cricket entry** button (not on the supporters' page). Shows each innings in Play-Cricket's result-entry order: all 11 batters with **How out / Fielder / Bowler** in their own columns (Did not bat for the rest), runs, balls, 4s, 6s; extras by type (byes, leg byes, wides, no balls, penalty); total, wickets, overs; fall of wickets; bowling (overs, maidens, runs, wickets, wides, no balls); toss and result. **Copy as text** puts the same as plain text on the clipboard. Read-only, no data or rules change.
- Test: `tests/test_pc_entry_sheet.py`.

**v1.32.1-ai19 – 19 Dec (Aamir, tracker rows: no overwriting)**
- `CLAUDE.md` working step 6: new rows in the Pavilion Project Tracker are always appended, never written to a remembered row number; a row is changed only after re-reading it and checking it carries your initials, one row at a time. Docs only.

**v1.32.1-ai18 – 19 Dec (Aamir, YouTube: late Go Live and FIFA chapters)**
- Fix (`tools/yt_schedule.py`): a scheduled stream whose start time had passed was treated as removed and deleted before anyone went live. It now stays for 12 hours after its start time, waiting for Go Live (not changed once its time has passed), and is removed only if it never went live.
- New: once a FIFA stream has finished, the scheduler adds **Chapters** to its YouTube description: one per match started during the stream (`0:00 Intro`, `4:12 Match 1: Aamir & Ahsan v Ali & Hassan (3–1)` …), timed from YouTube's own start time, so it doesn't depend on tapping "Stream is live now". Only when there are 3 or more (YouTube's minimum), 10 s apart; done once per stream (`ytsched/<key>/chd`).
- FIFA → Stream setup text updated. Tests: `tests/test_yt_scheduler.py` (late start, chapters). No rules change.

**v1.32.1-ai17 – 19 Dec (Aamir, YouTube scheduling for cricket and FIFA)**
- New `tools/yt_schedule.py` + `.github/workflows/yt-schedule.yml` (every 10 minutes, or Run workflow): makes, updates and deletes scheduled live streams on the Pitch Comedians channel (checked by channel ID) for fixtures set to **Schedule on YouTube** (Unlisted/Public, real opponent, future start) and for FIFA nights in `fifa/plan`. Titles 🏏 / 🎮, description with the live scores link, a drawn thumbnail, and the **MKCC Cricket** / **FIFA Nights** playlists. Streams aren't bound to a stream key: PRISM picks the scheduled stream at Go Live. Started or finished streams are never deleted; one deleted by hand on YouTube is only made again if its fixture changes. Writes `ytsched/<key>` (`fx-<fixtureId>` / `ff-<planId>`: `vid, url, title, start, priv, kind, src, st upcoming/live/done/error/deleted, err, h, th, at`; `_run {at, n, errors}`) and the link into the fixture's existing `yt` field when that is empty. Uses the secrets `YT_CLIENT_ID`, `YT_CLIENT_SECRET`, `YT_REFRESH_TOKEN` and `FIREBASE_SERVICE_ACCOUNT_DEV`.
- Fixture form: **Schedule on YouTube** (Don't schedule / Unlisted / Public), new field `ytAuto` alongside the others; the row shows 📺 Scheduled / Waiting for the opponent / Not scheduled.
- FIFA → Stream setup: **Schedule a game night on YouTube** (name, date, time, Unlisted/Public), with each night's status and a two-tap remove. Writes `fifa/plan/<id> {name, start, priv, at}`.
- New page **Media → Scheduled streams** (`#ytstreams`, `stream` permission; FIFA streams only for Masters), with the last check time.
- Rules: `fifa/plan` validate (Master only, as the rest of `fifa`); `ytsched` read by approved users, written only by the scheduler. Rulecheck: 400 checks.
- Tests: `tests/test_yt_scheduler.py` (fake YouTube and Firebase), `tests/test_yt_ui.py`.

**v1.32.1-ai16 – 19 Dec (Aamir, privacy page for YouTube sign-in)**
- New file `privacy.html`: a short privacy page (who runs the app, what it stores, how the YouTube scheduler is used). Google needs a public privacy link before the YouTube scheduler's sign-in app can be published.
- No app or rules change.

**v1.32.1-ah14 – 19 Dec (Ahsan, league-based match types)**
- Match rules now list **standard formats for every club**: T10, T20, T25, T35, 40 overs and 50 overs (plus Friendly / custom). Picking one fills the overs and the bowler limit (one fifth of the overs, free hit on); the scorer can still change them for that game. The match stores `fmt` (`t10`…`o50`), a new field; nothing existing changes.
- **League presets only for clubs in that league.** Cherwell Win-Lose and Win-Lose-Draw show only for clubs that play in the Cherwell League. Club profile → Leagues and links has a new "League match types" tick box per league the app knows (`LGS`, Cherwell for now), saved as `profile/pub.lg` (array) and `lgSet:true`. Before a club saves that, MKCC keeps Cherwell, and so does any club whose typed leagues mention Cherwell. An old fixture or tournament already set to a Cherwell preset still starts with it.
- Same list in New match, Fixtures (single and paste) and the Tournament wizard (`rulesOpts()`); the wizard fills overs and bowler limit from a format, and the tournament's rules line names it.
- No Firebase rules change. New test `tests/test_match_types.py`.
- Tournaments (Ahsan's changes): the age group "Veterans" now reads **Adults** (stored key stays `vets`, so saved tournaments are unaffected). **League tier** is removed from the wizard (Ahsan: to review later whether it's needed). A tournament on a Cherwell preset uses the Tier 5–7 values (MKCC's tiers); other tournaments save no tier. New optional **Affiliation** on wizard step 1 (`aff`, up to 80 characters, with suggestions from known leagues and the club profile's leagues and county), shown as "Affiliated to …" under the tournament name.
- Balls per over 4–8 and Last Man Stands scoring stay planned for 1.32.1-ah13.

**v1.32.1-ai15 – 19 Dec (Aamir, Waiting for Live list)**
- `docs/RELEASE-NOTES.md`: new **Waiting for Live** list at the top with every manual step the next Live release needs: rules by hand first, Release to Live, Master sign-in, the one-time "Copy MKCC data into its club space", club code, profile IDs, optional set-up, PRISM links, checks. "Where things stand" now says Live 1.27.4.
- `CLAUDE.md`: every PR that needs a manual Live step adds a line to that list; Release to Live step 1 says to read it.
- Docs only: no app or rules change.

**v1.32.1-ai14 – 19 Dec (Aamir, FIFA game night)**
- New **FIFA** section in the menu, **Masters only**: Game night, Leaderboards, Stream setup.
- **Game night** (`#fifanight`): start a session, then for each 2v2 match:
  - name the teams (Team A blue, Team B red) and pick or type two players each; names are remembered for next time
  - **Swap partners** and **Swap sides** for quick re-matches
  - enter the score; if level, pick who won on penalties
  - **Stream is live now** marks the start of the stream for chapters
  - tonight's results (show again, delete), tonight's leaderboard, **Copy results for WhatsApp**, **Copy YouTube chapters** (match timestamps for the highlights video)
- **Leaderboards** (`#fifaboard`): tonight and all time; **team rankings** by partnership and **individual rankings** (win 3 points, loss 0; ties go to wins, then goal difference, then goals scored).
- **FIFA overlay** (`?ov=1&fifa=1`, its own link on Stream setup, separate from cricket): see-through, nothing between matches. A **3D match intro** (Team A and Team B slabs swing in, VS coin, "MATCH 3 · Game night") for 9 s when a match starts; a **VICTORY** card in the winner's colour with the score and confetti for 11 s when it ends; the **leaderboard** (team rankings left, individual right; tonight or all time) stays until the next match starts.
- **Rules change:** new `fifa` node: anyone can read (the overlay isn't signed in), only the Master writes; scores, names and game shape checked. `tests/rulecheck.js`: 19 new checks (390 in all).
- New test `tests/test_fifa.py`. `CLAUDE.md` data model and patterns updated.

**v1.32.1-ah12 – 18 Dec (Ahsan, tournaments in the Match centre)**
- New **Tournaments** page (`#tournaments`, Match centre), a hub per tournament (`#tour-<id>`, tabs Table, Fixtures, Teams, Leaders, Set-up), a public page with no sign-in (`?club=<id>&tour=<id>`) and a join page (`#tjoin-<id>.<code>`).
- **3-step set-up** (fixtures permission): 1 Basics and branding: club tournament or standalone (own logo, banner, colour and title sponsor; the host club's name and look are hidden), full and short name (2–6), season, start/end dates (end not before start), format (limited overs, multi-innings, The Hundred, custom), ball type (leather, tennis, tape, soft) and age/gender category. 2 Default rules and points: Cherwell preset or custom overs, balls per over (4–8), wickets, Last Man Stands, wide/no-ball runs, free hit, max overs per bowler, powerplay overs; points Standard 2/1/1/0, Cherwell (bonus points) or custom decimals. 3 Teams and quick access: host-club teams, saved squads, clubs in the app, new names, placeholders (Team 1…), join link; 2 teams needed to publish.
- **Host club**: every tournament stores `host` (club id). The fixtures permission and the club owner can always manage it. **Co-admins** (`admins/<uid>`, any signed-in login, including a visiting team's contact) run that tournament only, without club access.
- **Stages and groups**: any mix of league/group stages and knockouts (e.g. Groups → Super 6 → Semi-finals → Final). Teams split into groups (snake order) or moved one by one; round-robin draw per group, once or home and away, odd numbers get a rest each round (shown). "Fill from previous stage": top N of each group (seeded across groups; two groups give A1 v B2, A2 v B1) or knockout winners. Fixtures can be moved between groups and stages, given teams, date, ground and officials (scorer, umpires, commentator).
- **Matches**: Start match fills in New match with the tournament's rules, teams, ball type and wickets; the scorer can change them for that game only. A match already scored outside the tournament can be added to it (`match.tour`). New match has Ball type and Wickets per innings; `match.ball` and `match.maxWk` are new optional fields (`maxWk` caps wickets in `compute`; matches without it are unchanged).
- **Standings**: P, W, L, T, NR, NRR (legal balls; all out counts as the full quota) and points per group, recalculated from results; results by hand for games not scored in the app (and knockout winners after a tie). **Points adjustments** (`adj/<id>`: decimals, penalties, reason) are stored apart, so recalculation never loses them. **Leaderboards**: batting, bowling, fielding and MVP from ball-by-ball scoring. **Share**: points table and match summary as a PNG picture (phone share sheet, else download) with the link to the public page.
- **Join link**: other clubs' users pick one of their club's teams (or type one), give a contact and note; requests are `pending` until a tournament admin approves (team added to the roster and first group) or declines (optional reason); the requester can withdraw a pending request and sees the status on the join page. Same team twice is blocked. Admins can pause applications, make a new link (old one stops), set a team cap and an entry deadline. Approved teams that drop out are marked **withdrawn**, not deleted: their played matches and stats stay, and they aren't drawn again.
- **Ball types never mix**: Player insights has a ball-type filter (leather by default; older matches count as leather).
- Balls per over other than 6 and Last Man Stands are saved per tournament; scoring uses them from 1.32.1-ah13 (Ahsan chose a separate PR for the scoring engine).
- Data: `clubs/<club>/tournaments/<tid>` (see the comment at the top of the tournaments section in `index.html`) and `clubs/<club>/treq/<tid>/<uid>/<team-slug>` = `{team, club, cname, email, phone, note, code, status, why, at, dec, tid}`. No existing paths or data shapes change.
- **Rules change**: `tournaments` (public read; fixtures permission or club owner; co-admins write everything but the co-admin list, creator and host; images must be `data:image/` under 300 KB; a scorer may only write a fixture's `matchId`) and `treq` (the person creates their own request with the current code while applications are open, reads and withdraws their own; tournament admins read and decide all). `tests/rulecheck.js` now 371 checks.
- New test `tests/test_tournaments.py`.
- `tests/test_clubs.py`: the new-match check now accepts Channel 2 (`live/ch2`), since phones start on Channel 2 from 1.32.1-ai11.

**v1.32.1-ai13 – 19 Dec (Aamir, 3D pre-match preview)**
- The pre-match card on the overlay (from setting up the match until the first ball) now shows both club badges as **spinning 3D coins** with a gold rim and a gleam, the **home side on the left** with **HOME / AWAY** labels when the match was started from a fixture, the **match type** (the fixture's competition, e.g. Cherwell League Division 2, plus the match title), the **date and time**, and a **countdown** ("STARTS IN 1:23:45") that turns into "LIVE SHORTLY" at the start time. Without a fixture it shows the teams in match order and "LIVE SHORTLY".
- The card shrinks to fit short, wide screens. New `ovFixture()` (reads the public fixture), `pmStart()`, `pmCountdown()`, `pmFit()`.
- New test `tests/test_prematch_3d.py`.
- No rules change.

**v1.32.1-ai12 – 18 Dec (Aamir, small pop-ups and milestone banners)**
- On the stream overlay, **FOUR / SIX / WICKET** is now a small badge just above the middle of the score strip, with the batter's score beside it, instead of a big block in the middle of the picture that covered the batter. The scoring app's own pop-up is unchanged.
- New **milestone banner** that slides across above the score strip for 8 seconds, in the team's colour with its badge:
  - **FIFTY / HUNDRED / 150 / DOUBLE HUNDRED:** name, runs, balls, 4s, 6s, strike rate for this match
  - **FIVE WICKETS / TEN WICKETS:** name, figures, overs, maidens, economy (wickets credited to the bowler only)
  - waits for the pop-up, player card or out card to finish, so they never overlap; nets milestones (50, 100) get it too
- The pop-up no longer says "FIFTY!"; the banner does that. New `msFromFeed()`, `msShow()`, `msPump()`.
- New test `tests/test_popups_milestones.py`.
- No rules change.

**v1.32.1-ai11 – 18 Dec (Aamir, Channel 2 by default)**
- Phones now start on **Channel 2** (`DEFCH=2`). A phone where someone already picked a channel keeps it; switch on the New match form, the nets screen or Stream and overlay.
- The nets warning now shows when the phone is not on the default channel, with a button to switch to Channel 2.
- Tests: `test_channels.py` checks the new default; `test_channel_safety.py` updated.
- No rules change.

**v1.32.1-ai10 – 18 Dec (Aamir, overlay: logo when idle, full-screen summary)**
- The stream overlay shows the **Pitch Comedians logo** in the middle when there's nothing live: no match on the channel, a match that finished more than 2 hours ago, a set-up match that never started and is more than 18 hours old, or nets with no batter in yet. Before, it kept showing the last match. New `ovIdleWhy()`, `ovIdle()`, `OV_OLD`, `OV_OLDPRE`.
- When a match **finishes**, the bottom score bar goes and the **match summary** shows full screen in the middle.
- Boards (match summary, innings break, scorecard) now **shrink to fit the screen**, so they're never cut off at the top or bottom on a wide phone screen, and refit when the screen turns. New `ovFit()`.
- While a match is live, only the bottom bar shows, plus the boards you ask for (scorecard, drinks) and the innings break.
- New test `tests/test_overlay_idle.py`.
- No rules change.

**v1.32.1-ai9 – 18 Dec (Aamir, membership)**
- New **Admin → Membership** page (`#membership`, `rMemb()`): pick a season, set membership types and fees (Full playing, Junior, Student, Social by default; add, rename, remove), and record for each squad member their type, what they owe (filled in from the type's fee), what they've paid, how (bank, cash, card, other), the date and a note, or mark them exempt. Status is worked out: **Paid**, **Part paid**, **Not paid**, **Exempt**. Totals for members, paid, part paid, not paid, collected and still owed; filter chips and name search; **✓ Paid in full today**; Clear (tap twice); Copy for WhatsApp (who still has to pay) and CSV download.
- Players see their own membership for this season at the top of their profile Overview.
- New permission **Membership** (`members`) for a treasurer's role. Admins (Users permission) manage membership too, so admin roles saved before this version work without changes. Captains and players don't see it.
- **Rules change:** new `memb/<season>/<memberId>` (Membership or Users permission; the linked player reads their own record; fields checked) and `settings/memb` (fees; approved users read, Membership or Users permission write). `members` added to `PK` in `tests/gen_rules.py`, so only people who have it can hand it out. `tests/rulecheck.js`: 35 new checks (334 in all).
- New test `tests/test_membership.py`. `CLAUDE.md` data model updated.
**v1.32.1-ai8 – 18 Dec (Aamir, fines buttons at the end of a match)**
- Once a match has a result, a **💷 Add fines** button (for people with fines access) shows on the scoring screen's result box, on the scorecard and on the past match's page (All matches → match). It opens that match's fines with the playing XI, and shows how many fines and the total once some are added. Not shown on the supporters' page. New `finesBtn()`.
- New test `tests/test_fines_buttons.py`.
- No rules change.

**v1.32.1-ah11 – 18 Dec (Ahsan, junior sign-ups via parents and guardians)**
- Players under 18 have **no login of their own**. A parent or legal guardian signs up (with the club code as usual) and adds each child on the new **My juniors** page (`#myjuniors`, Home → Juniors, and a link on My profile): first and last name, date of birth, optional gender, the guardian's name, relationship (parent, legal guardian, other carer with parental responsibility) and phone, plus a declaration tick. No photo, postcode, email or medical details are kept for juniors.
- Three consents per junior, **all off until the guardian ticks them** and changeable at any time, saved with the date and who changed them: full name in public, appearing in the live stream, photo on their player card. The guardian can delete the junior (two taps), which also frees their profile ID.
- Each junior gets a profile ID by the same rule as adults (`pc-` + 3 letters + 3 digits), reserved to the guardian.
- New page **Juniors and safeguarding** (`#juniors`, Admin menu) for the new permission `juniors` (or `users`): every junior with age, "turns 18 on", guardian contact and consents, a squad-name link so they can be picked and get stats, and delete. Built-in Admin gets the permission; Captain doesn't. Roles saved before this build don't have it, so the Master or club owner ticks it (e.g. for a Safeguarding Officer role).
- Without full name consent, a linked junior picked in a club XI is saved in the public match as first name and last initial (`Sam K`), so the supporters' page, overlay, commentary voice and match reports never show the full name. Stats still link through `t.pids`.
- The Score and Stream pages warn when a junior without stream consent is in the current match ("tell the captain: keep them out of shot, or don't stream"). A career-card photo can't be uploaded for a junior without photo consent.
- Sign-up asks "I'm 18 or over"; under-18s are told a parent or guardian must sign up. A login can't save an under-18 date of birth on their own profile, and the Users page flags any login whose profile date of birth is under 18.
- Based on ECB guidance (contact through parents; consent before filming or photos; don't pair a child's name with their image; Club Safeguarding Officer) and the ICO Children's Code (high privacy by default, data minimisation). Plan: https://claude.ai/artifact/Duqh8JHR8gEgGtf59hS6ZD
- **Rules change**: new `clubs/<club>/juniors/<guardian uid>/<jid>` (that guardian, `juniors` or `users` permission; only the listed fields, anything else refused) and `clubs/<club>/jflags/<jid>` (`{g, mid, name, stream, photo}`, read by approved users; the guardian can change consents but not the squad link). `juniors` added to the permissions in `tests/gen_rules.py`. `tests/rulecheck.js` now 247 checks.
- New **Privacy notice** page (`#privacy`), open without signing in and linked from the sign-in screen, sign-up, Home and My juniors: what is kept and why, juniors and consents, live stream, lawful basis, Google Firebase storage, how long, your rights and the ICO, and a short section for young players (ICO Children's Code transparency). Clubs are named as responsible for their members' data; people are pointed to their club's admins, plus the public contact email from the club profile when the club has set one.
- New test `tests/test_juniors.py` (also checks the privacy notice and its links).

**v1.32.1-ah10 – 18 Dec (Ahsan, club profile and registration)**
- New **Club profile** page (`#clubprofile`): Admin → Club profile, the **Our club** tile on Home, and the club name on every player profile. Everyone in the club sees the public page; the club owner and people with the Settings or Users permission edit it.
  - **Identity:** full name, short name (3 or 4 letters), crest (fitted to a 256 px square, transparent background kept; PNG, SVG, WebP or JPG), primary and secondary colours, bio / tagline. The primary colour becomes the app's top bar on phones that haven't picked their own colours, and can be sent to the stream graphics. A saved crest also goes into Club logos (Media permission), so scoreboards show it.
  - **Grounds** (as many as needed): name, address, postcode (checked), map link (https only), what3words, facilities (parking, changing rooms, toilets, showers, bar, teas, nets, scoreboard, step-free access, floodlights), pitch surface, boundary.
  - **Contacts:** Club Secretary / primary admin (name, email, phone) and key officials (Chair, Fixture Secretary, Treasurer, Safeguarding / Welfare Officer, Captain, Other). Each has a **Show on the public club page** tick; unticked contacts are admin-only (club owner and Users permission). Plus a public contact / joining email.
  - **Teams:** name, short name, category (Senior men's, Women's and girls', Junior U11 to U19, Midweek / social) and default home ground. New team names are added to the squad's team list.
  - **Leagues and links:** county board, leagues, website, Play-Cricket page, Instagram, X, YouTube, Facebook (`@name` is turned into the link). Sponsors stay on the Sponsors page.
  - **Profile completeness** for admins: a progress bar and a checklist of 14 items, each with an Add button; Home shows "Club profile N% complete · Finish setting up" until it reaches 100%.
  - **Sign-up code** card for admins with **Share sign-up link** (`?join=<code>`): the link opens Create account with the club code filled in, so the player joins the club straight away and gets their profile ID.
- **Club ID:** every club gets one, by the same rule as profile IDs: `cl-` + first 3 letters of the short name + 3 digits (e.g. `cl-mkc042`), unique across clubs and never changed. New clubs get it at registration; existing clubs (MKCC) get it the first time an Admin or the owner opens the app. Shown on the club page (with Share), Users, the Master's club list and each player's profile.
- **Club registration in 2 steps:** step 1 (club name, short name, crest optional, home ground name and postcode, admin email, phone optional), step 2 (`#clubsetup`) adds teams with quick-add buttons (1st XI, 2nd XI, Women's XI, U11 to U17 and so on), then the club profile page with its checklist. Junior and guardian sign-ups are not part of this build and nothing here blocks them.
- New data: `clubs/<club>/profile/pub` (public), `clubs/<club>/profile/priv` (secretary and officials, admin-only), `clubIndex/<club>.cid` and `.short`, shared `cids/<cid>` `{c, at}`. Existing paths unchanged. Complete rules in `database.rules.json` (club owner may now also update their club's index entry, not its status); `tests/rulecheck.js` now has 251 checks (with 1.32.1-ai7's). The Settings permission description now mentions the club profile.
- Tests: new `tests/test_club_profile.py`; `tests/test_clubs.py` fills in the new step 1 fields.

**v1.32.1-ai7 – 18 Dec (Aamir, one photo for card and profile)**
- The career card photo (Admin → Club squad and career cards) and the linked player's profile photo are now one picture. Uploading or removing it in either place does both. The profile shows the card photo first, so a change made on the card shows on the profile straight away. An older profile photo is copied onto the player's card the next time they open their profile, if the card has none. Notes on both screens say the photo can show on the live stream.
- New `photoOf()`, `cardPhotoSet()`, `profPhotoSync()`, `CARDS_OK`.
- **Rules change:** new `cards/$member/photo` rule: a player may set or remove the card photo of their own linked squad name only; card photos must be images (`data:image/…`, up to 300 KB). Generated with `tests/gen_rules.py`; `tests/rulecheck.js` has 6 new checks (206 in all).
- New test `tests/test_one_photo.py`.

**v1.32.1-ai6 – 18 Dec (Aamir, menus and Back button)**
- New top bar on every page: **← Back**, Home, **Match centre**, **Media**, **Analytics**, **Admin** and Profile, instead of 15 tabs. Each section has its own page of big tiles (`#mc`, `#media`, `#stats`, `#admin`, `rHub()`) and a scrollable sub-menu under the top bar on its pages. Sections and items come from `SECS`; items a role can't use are hidden (Admin disappears for players).
  - Match centre: Start a new match, Score, Scorecard, Match report, All matches, Fixtures, Availability, Fines, Nets, DLS calculator.
  - Media: Highlights, Stream and overlay, Sponsors, Club logos, Sounds and commentary, App colours.
  - Analytics: Player insights, Compare players, League and opposition.
  - Admin: Users, Roles and permissions, Club squad and career cards, Clear test data.
- **Back** goes to the page you came from in the app; opened from a link, it goes to the section page, then Home.
- Home is tidier: the start match / nets buttons and the live match card stay, the row of text links is replaced by section tiles and My profile.
- Overlay **Preview** (Stream page) now opens in the app with a Back / Home bar (link has `pv=1`). The PRISM / OBS links are unchanged and never show the bar.
- New test `tests/test_menus.py`. `CLAUDE.md`: how to add a page to the menus.
- No rules change.

**v1.32.1-ai5 – 18 Dec (Aamir, profile career totals)**
- Player profile (Overview and Statistics) now shows **career totals**: the imported starting figures (Play-Cricket, set on the career card under Club) plus app matches after their "Figures up to" date. Same sums as the overlay career card (`careerOf`), so the two always agree. New `pfCareer()` and `pfCareerNote()`.
- Statistics gets a bold **Career** column next to **App** and the formats; rows the imported figures don't carry (ducks, 30s, 4s, 6s, dots, maidens and so on) show –. Fielding, recent form, yearly overview, best against teams and the match list stay app-only. Players with no starting figures see the app figures as before.
- New test `tests/test_profile_career.py`.
- No rules change.

**v1.32.1-ai4 – 18 Dec (Aamir, PR check and Release to Live button)**
- New `.github/workflows/pr-check.yml`: every PR into `main` is checked for files that must not change (`config.js`, `live/index.html`), its version number (title, footer, rules header, changelog, not used before), the rules checks and every test. New `tests/check_pr.py` and `tests/ci_check.py` (runs each test, fails on page errors, retries a timing-flaky test once).
- New `.github/workflows/release-to-live.yml`: Actions → **Release to Live** → pick a version from the drop-down to put it on Live, or an older one to roll back. Copies `index.html` (plus listed extra files) to the `cricket` repo, tags it, makes a GitHub Release and waits for the Live site. Never touches `config.js`, `live/index.html` or the Live Firebase project. Needs the `LIVE_REPO_TOKEN` secret.
- New `.github/workflows/tag-release.yml`: tags `v<version>` when a release reaches `main`.
- Branch `claude/releases-1.27` holds the Live 1.27.3 and 1.27.4 `index.html` (nothing else); **Tag release** tags them `v1.27.3` and `v1.27.4` when this is merged, so the drop-down starts with them.
- `CLAUDE.md` Release to Live now uses the button; new **Automatic checks** table. `docs/DEVELOPER-GUIDE.md` updated for the four-person Team.
- No app or rules change.

**v1.32.1-ai3 – 18 Dec (Aamir, team set-up)**
- `CLAUDE.md`: the app is run by four Masters (Aamir Iqbal `ai`, Ahsan Rana `ah`, Hassan Kyanai `hk`, Muhammad Ali `ma`) who share logins and use their own Claude. New sections **Team**, **Working on a change** and **Release to Live** (any Team member can release, one at a time, with a claim in the tracker).
- Initials go in every version, PR title, commit message and tracker row.
- No app or rules change.

**v1.32.1-ah9 – 18 Dec (Ahsan, player profile)**
- New **Profile** page (`#profile`, in the menu and the home footer) for every approved user. Shows their club, role in the app, linked squad name, email and join date.
- Personal details: first name, last name, date of birth (age shown), gender (Male, Female, Other, Prefer not to say) and UK postcode (checked and tidied, e.g. `MK9 3EP`). First and last name start from the linked squad name. Only the player and the club's admins (people with the Users permission) can see them.
- Cricket: playing role (Batter, Bowler, All Rounder, Wicketkeeping Batter), batting style (Right / Left Hand Bat) and bowling style (Pace: Right/Left Arm Fast/Medium; Spin: Right Arm Off Break, Right Arm Leg Break, Left Arm Orthodox Spin, Left Arm Wrist Spin; or Doesn't bowl).
- Profile photo: upload, cropped square to 320 px, kept with the profile. Career-card photos are separate and unchanged.
- Profile ID: every approved login gets a distinct id, `pc-` + the first 3 letters of their first name + 3 digits (e.g. `pc-ahs026`), unique across every club. It never changes, even if the name does.
  - **Sign-up** now asks for first and last name (first name required). They are saved on the club `users/<uid>` record as `name`, and a player who joins with a club code gets their ID straight away. Someone waiting for approval gets it when they first open the app after approval.
  - **Existing players** get theirs automatically the next time they open the app signed in (name from their profile, else their user record, else their linked squad name, else their email).
  - **Users page**: a "Give profile IDs to N users" button gives IDs to every approved user still without one, including people who never sign in. Pending and removed users are skipped.
- Profile page has tabs. **Overview**: bio (photo, name, playing role | batting style, bowling style, club), profile ID with Share, Batting/Bowling/Fielding tiles, recent form (last 5 bat and bowl), yearly overview (this year v last year) and best against teams. **Statistics**: Bat, Bowl and Field tables split by format (T10, T20, 40 ov, 50 ov by overs a side; only formats played). **Matches**: each scored match with bat, bowl and fielding figures and a View link. **Edit**: photo, club info, personal and cricket details. Stats come from the Player insights figures for the linked squad name (nets and matches with Stats unticked don't count).
- **Show my profile ID** toggle (`hid: true` when hidden). Hidden IDs show no Share button; admins still see them, marked "hidden by player".
- Player insights no longer stays empty for 2 minutes when opened straight from a link before the squad has loaded.
- Users page: each user shows their profile id and a Profile button; admins can view and correct a player's profile (`#profile-<uid>`).
- New data: `clubs/<club>/profiles/<uid>` and shared `pids/<pid>` `{u, c, at}` (the club's user managers can reserve an ID for a login in their club). New Firebase rules for both (complete file in `database.rules.json`); `tests/rulecheck.js` now has 199 checks. Existing paths unchanged.
- Tests: new `tests/test_profile.py` and `tests/test_profile_stats.py`.

**v1.32.1-ai2 – 18 Dec (Aamir, rules auto-publish)**
- New GitHub Action `.github/workflows/publish-dev-rules.yml`. When a change to `database.rules.json` is merged into `main`, it checks the rules (`tests/rulecheck.js`), removes the version line, puts in the Master email and publishes to **mkcc-dev**. It can also be run by hand from the Actions tab. It never touches Live.
- Needs two repository secrets: `FIREBASE_SERVICE_ACCOUNT_DEV` (mkcc-dev key) and `MASTER_EMAIL`.
- No app or rules change.

**v1.32.1-ai1 – 18 Dec (Aamir, channel safety)**
- Start nets session has a **Stream these nets to** channel choice. If the phone is on Channel 2 it warns, with a Switch to Channel 1 button.
- If the chosen channel is already showing an unfinished match or nets, Start nets needs a second tap.
- A **📡 THIS PHONE STREAMS TO: LIVE/DEV · CHANNEL n** banner on the nets start and running screens and on the Stream page. The scoring header shows the environment as well as the channel.
- A **"Right now the overlay links are showing…"** box (both channels) on the nets start screen, the New match form and the Stream page. It updates in place without redrawing the form.
- The overlay shows a tag for 12 seconds when it loads, e.g. **DEV · CH1 · NETS**, so PRISM's preview can be checked before going live.
- Why: on 17 Dec the nets went to Channel 2 while PRISM showed Channel 1, so the stream showed an old match.
- No rules change. New test: `tests/test_channel_safety.py`.

**v1.32.1-ah7 – 18 Dec (Ahsan, clubs)**
- Pavilion can host many clubs. Each club's data lives under `clubs/<clubId>/` (MKCC is `mkcc`); shared `clubIndex/`, `codes/` and `members/` link logins and codes to clubs. App code is unchanged apart from `mkDb` adding the club prefix.
- Sign-up: enter your club's code to join it as a Player straight away. No code: a new "Which club are you with?" screen lets you enter a code, ask to join a club (its admin approves), or register a new club.
- New clubs start as "Waiting for approval". The person who registers becomes the club owner and Admin and can manage Admins in their club. Players can join only after the Master approves the club.
- Users page: club card (name, status). The club code is now per club: New code and Save reset it, and the old code stops working at once. Codes are 12 characters (club short name plus 8 random). A code used by another club can't be saved.
- Master: list of all clubs with Open, Approve and Suspend, and a one-time "Copy MKCC data into its club space" button. The old top-level copy is kept until deleted in the Firebase console.
- Overlay and supporters' links for clubs other than MKCC carry `?club=<id>`. Old links still open MKCC.
- New Firebase rules: everything moves under `clubs/$club`, every check reads that club's own users and roles, suspended clubs are read-only, plus rules for `clubIndex`, `codes` and `members`. `tests/rulecheck.js` now has 152 checks, including cross-club ones.
- Tests: new `tests/test_clubs.py`; `tests/mockfb.js` stores `clubs/mkcc/...` at the top so older tests keep working (set `localStorage.mockclubs` to turn that off).

**v1.32.1-ah5 – 18 Dec (Ahsan, PR 5)**
- Cherwell League match rules, part 1. New match and fixtures get *Match rules* (Friendly / CCL Win-Lose / CCL Win-Lose-Draw) and *League tier*; a CCL preset locks overs, bowler limit and free hit and saves `match.rules` (matches without it score as before). Pasted fixture lines naming the format are picked up.
- Win-Lose-Draw: 1st-innings cap from the league's Appendix 4 table (`CCL.SPLIT`), unused overs carry over to the side batting second, declarations in the 1st innings only (`{k:'decl'}`), *Reduce overs* sheet (`{k:'cut',tot}`) instead of DLS.
- Bowler limits per league rules (WL a fifth plus the rule 3.2 extra over, WLD a third). Results: win, tie, Winning/Losing Draw on run rate, abandoned (rules 4.7, 4.8, 5.1), with league match and bonus points (abandoned = 7 or the bonus points if higher). Test: `tests/test_ccl_rules.py`.

**v1.32.1-ah4 – 18 Dec (Ahsan, PR 4)**
- Sign-in screen: **Forgot password?** link sends a Firebase password reset email to the address typed in the Email box.

**v1.32.1-ah3 – 18 Dec (Ahsan, PR 3)**
- Max overs per bowler on New match (auto-fills as one fifth of the overs, blank = no limit), saved as `match.maxBo`. The bowler picker hides bowlers who have used their quota and shows overs used (e.g. 2/4); a DLS cut reduces the limit in proportion, rounded up. Test: `tests/test_max_overs.py`.

**v1.32.1-ah2 – 18 Dec (Ahsan, PR 2)**
- Stumped: the wicketkeeper ticked WK in the Playing XI is filled in automatically (tap Change if someone else kept). A changed keeper is remembered for the rest of the innings; with no WK set the picker shows as before. Edit dismissal → Stumped also pre-selects the keeper. Test: `tests/test_stumped_keeper.py`.

**v1.32.1-ah1 – 18 Dec (Ahsan, PR 1)**
- Developers' pack: `tests/`, `docs/`, `CLAUDE.md`, `README-PACK.md` added to the repo.
- `database.rules.json` replaced with the current v1.32 rules (was the v1.27 starter). The file now starts with a `/* ... Version ... */` line; `tests/rulecheck.js` skips it and `tests/gen_rules.py` writes it (third argument is the version).
- Version numbering for contributors added to CLAUDE.md and the developer guide.

## Released

**v1.32.1 – 16 Dec (Dev)**
- Home-screen icon and name are written into the page head as it loads (not changed later), so iPhone "Add to Home Screen" picks the right colour. Dev is also detected from the `/cricket-dev/` address.

**v1.32 – 16 Dec**
- One scorer per match:
  - The phone that starts a match holds a lock at `locks/<matchId>`. Other phones see the match live and read-only, with a **Take over scoring** button.
  - The database refuses match writes from anyone else while the lock is fresh (45 minutes since the last ball). The lock is released when the match ends.
- Channel in use warning: Start match checks the chosen channel. If an unfinished match is live there, it shows who is scoring it and needs a second tap to take over the stream.
- Sign-up: "I am a club player" plus a **club code**. The right code gives the Player role straight away; a wrong code or "something else" waits for an admin. Pending users can also enter the code later. Master and Admins set the code on the Users page (`settings/join`, at least 6 characters).
- Home-screen icon, name and colour follow the URL: Live scorer blue "PC Pavilion", Live audience green "PC Live Score", Dev scorer red "PC DEV Pavilion", Dev audience yellow "PC DEV Live Score". New files: `icon-{32,180,192,512}-{blue,green,red,yellow}.png`. The manifest is generated in the page, so the audience start URL keeps `?watch=1`.
- Error bar ignores "Script error." noise from other sites' scripts (e.g. the browser Share menu); real app errors still show.
- New Firebase rules: locks, the per-match lock check, `settings/join`, and self sign-up with the code.

**v1.31 – 10 Dec**
- Roles and permissions page (Users → Roles and permissions). The Master and anyone whose role has "Approve users and assign roles" can create, rename and delete roles and tick 11 features per role: score, stream, squad, fixtures, sponsors/logos/sounds, DLS and settings, see fines, edit fines, anyone's availability, users and roles, clear test data.
- Roles are stored in `roles/<id>` ({name, o, p:{feature:true}}). The database rules read the same ticks, so the ticks are enforced, not just hidden.
- Admin, Captain and Player start ticked exactly like v1.30. The Master's first sign-in creates them if missing.
- Safety:
  - The Master is detected by reading `settings/master` (Master-only) and always has everything.
  - The Admin role always keeps Users and can't be changed except by the Master.
  - Non-Masters can only tick features they have, and can't create, change or assign roles that manage users.
  - A role in use can't be deleted.
- Users page: approve with a role dropdown; one section per role.
- `tests/rulecheck.js`: a small rules evaluator with 61 allow/deny checks (`node tests/rulecheck.js database.rules.json`).

**v1.30 – 10 Dec**
- Four roles, stored as `users/<uid>.r`:
  - **Master** (the one email in the rules): everything, and the only one who makes or removes Admins.
  - **Admin**: everything in the app plus the Users page (approve logins, set Captain/Player, remove them). Can't touch Admins or the Master.
  - **Captain**: everything in the app (squad, fixtures, sponsors, logos, sounds, DLS, fines, anyone's availability), but no Users page or Clear test data.
  - **Player**: scores, nets and stream; reads everything else; sets only their own availability; sees all fines.
- Users page: grouped by Waiting / Admins / Captains / Players / Removed, with a Role dropdown per user.
- Fixtures edit buttons and the Club page show only for Captains and above.
- Older logins (`ok:true` scorers, `pl:true` players) count as Player until re-assigned.
- New Firebase rules (role-based).

**v1.29 – 10 Dec**
- Player logins: the master approves a login as **Player** (availability, fines, matches and insights only) or **Scorer**, and links it to a squad name on the Users page. The master can link their own login too.
- Availability tab: each player sets Yes / No / Yes (H) / Back-up for every upcoming fixture. Scorers and captains can set anyone's.
- This week: a read-only view per fixture showing who is available, with counts and who hasn't replied.
- Playing XI picker: when a match is started from a fixture, available players are listed first, with their reply shown.
- Fines: a Fines button on every match report adds £ fines (with a reason) for the playing XI or any club member. The club Fines tab shows totals fined, paid and owed per player, Mark paid / Paid all, a WhatsApp report and a CSV download.
- Clear test data also removes availability and fines.
- New Firebase rules: `avail`, `fines`, and `pl`/`mid` on users.

**v1.28.1 – 8 Dec**
- Player insights: a "Find a player" dropdown on the insights and player pages. It lists every club member, grouped by team (1st & 2nd XI, 1st XI, 2nd XI, other members), and marks anyone with no matches yet.
- Compare: both dropdowns now list the whole club, grouped the same way.

**v1.28 – 8 Dec**
- Analysis → Player insights: a player list with filters (season, 1st/2nd XI, last 5/10 matches).
- Player page: form chart, batting and bowling tiles, runs by batting position, dismissals, runs by phase, scoring pattern, wickets by phase, position and type, fielding.
- Compare two players.
- New matches save `team.pids` (club member ids), so stats follow the player, not the name.

**v1.27.3 – 16 Dec (Live)**
- v1.27.2 added the coloured home-screen icons (blue scorer, green audience); v1.27.3 sets them as the page loads so iPhone picks them up.

**v1.27.2 – 16 Dec (Live)**
- Coloured home-screen icons on Live (blue scorer, green audience), plus the 16 icon files.

**v1.27.1 – 16 Dec (Live hotfix)**
- Error bar ignores "Script error." noise from other sites' scripts (seen when tapping Share in the browser). Nothing else changed.

**v1.27 – 8 Dec**
- Clear test data (master only, `#cleardata`). It downloads a JSON backup first and needs CLEAR typed. It then removes matches, nets, opposition saved squads and club members outside the 1st/2nd XI, and resets both live channels (keeping the theme).
- A DEV strip and "[DEV]" tab title appear when `config.js` sets `APP_ENV='dev'`.

**v1.26.1 – 8 Dec**
- A YouTube link per match on the New match form and the Score screen, used by the supporters' page and highlights.
- Short supporters' link `/live`.

**v1.26 – 8 Dec**
- Commentary on/off and Crowd on/off buttons on the match and nets scoring screens. They switch the stream instantly and reset to on for each new match.

**v1.25.1 – 8 Dec**
- Supporters' page: Pitch Comedians logo and club logos.

**v1.25 – 8 Dec**
- Supporters' live score page (`?watch=1`): no sign-in.
  - Live now cards for both channels.
  - Live, Scorecard, Summary (ball by ball plus match story) and Highlights tabs.
  - Recent results.
  - Watch on YouTube, plus Watch here (embedded, never autoplays).

**v1.24.3 – 7 Dec**
- Fix: `clubKeyOf` infinite recursion for some club names (e.g. short "X11", team "X11 1ST X1"), which stopped Start scoring.

**v1.24.2 – 7 Dec**
- A red error bar shows uncaught errors on screen.

**v1.24.1 – 7 Dec**
- Fix: a sign-in loop after setPersistence that made Start match do nothing.

**v1.24 – 7 Dec**
- Two live channels: 1st XI and 2nd XI can stream at once. Channel 2 overlay adds `ch=2`. The channel is picked on New match, and each device has a switch on the Stream page.
- User accounts: Create account, then master approves on the Users page. Scorers can't edit squad, logos, sponsors, sounds or settings. Scorers are signed out when the app closes unless they tick "Keep me signed in"; master stays signed in.
- New Firebase rules (users).

**v1.23 – 7 Dec** (base version for end-to-end testing)
- Written match story from the ball-by-ball record, with a Reword button and an optional scorecard in the report.

**v1.21–v1.22 – 7 Dec**
- App renamed to Pitch Comedians Pavilion.
- Match report for WhatsApp: player of the match, captain's notes, batting and bowling, key performances, YouTube link. Share, Copy, also on past matches.
- Selecting batters or bowlers updates the overlay straight away.

**v1.20 – 7 Dec**
- Pre-match intro on stream: the logo animation (`intro-logo.webp`) plus an animated home v away card with club logos.

**v1.19 – 7 Dec**
- Free hit choice on every no-ball, carried through wides and repeat no-balls. On a free hit only run out or stumped are allowed. FREE HIT banner on the scoring screen and the stream.
- Stream boards (scorecard, summaries) can follow the app colours.
- Fix: the innings-break summary shows when an innings is ended by hand.

**v1.18 – 7 Dec**
- App colours: top bar and background picker with presets. Text turns black or white automatically. Saved per device.

**v1.17 – 7 Dec**
- UI overhaul:
  - batter menu (On strike, Retire, Change name)
  - Cricinfo-style Live Score with Live, Scorecard and Highlights tabs
  - Scoring mode, club logos page, duck icons
  - dismissal card on stream, unknown fielder with edit dismissal later
  - Scorecard on stream (5 s), Drinks scorecard loop, innings-break and match summary boards

**v1.15–v1.16 – Dec**
- Analysis: auto-detect divisions and season, auto refresh Mon–Thu, last-season division and finish, Last/This season toggle, guidance across both seasons.

**v1.14 (approx.) – Dec**
- Analysis tab (Cherwell League): league table with threat level, and an Analyst report per opponent, linked from Fixtures. Data comes via the relay and is cached in Firebase.

**v1.13–v1.13.3 – 4 Dec**
- Player career cards on stream: photo, style, career stats from our own matches (nets never count), plus optional starting figures. v1.13.1 adds a default photo and import by first name. v1.13.3 updates the rules.

**v1.12 – 4 Dec**
- Sponsors: corner logos plus timed offer banners.

**v1.11 – 4 Dec**
- Highlights: choose any recent match, or pick a batter or bowler across one, several or all matches. A YouTube link makes times clickable.

**v1.10–v1.10.4 – 4 Dec**
- Nets mode with its own overlay, timer, end-of-session summary, past sessions and WhatsApp copy.
- v1.10.2 fixes the missing "nets" rule. v1.10.4 adds recorded clips for singles, twos and threes.

**v1.9–v1.9.4 – 3 Dec**
- Fixtures tab (add or paste), Club squad and Playing XI picker, Play-Cricket link per match.
- v1.9.1 adds captain and vice-captain. v1.9.3 tightens the Firebase security rules. v1.9.4 fixes the overlay link.

**v1.8 – 3 Dec**
- Follow Play-Cricket via the Cloudflare relay (team, score, wickets, overs, result).

**v1.0–v1.7 – Nov–Dec**
- First builds:
  - ball-by-ball scoring with undo, match setup, scorecard, end innings/match, DLS
  - Matches tab, home screen
  - Firebase sign-in and GitHub Pages hosting
  - score overlay with pop-ups
  - highlights markers and YouTube chapters
  - automated commentary, Sound studio, crowd noise

(Early version-by-version details weren't recorded. The list above is rebuilt from the project tracker.)

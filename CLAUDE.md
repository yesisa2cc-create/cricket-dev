# CLAUDE.md – Pitch Comedians Pavilion (Dev repo)

Read this first. It tells Claude (and you) how this app is built, and how to add to it without breaking anything.

## What the app is

Pitch Comedians Pavilion is the free cricket app for Milton Keynes CC. It runs in a phone browser. It does:

- ball-by-ball scoring
- a live YouTube stream overlay (PRISM web widget), with commentary and crowd noise
- highlights, nets sessions, sponsors, player career cards and club logos
- Cherwell League analysis and player insights
- a supporters' live score page

It is cricket only: the FIFA game night section was removed in 1.32.1-ai26 at Aamir's request. Don't add it back unless the Team asks.

The app is run by four friends, all Master users (see **Team**). Any of them can release to Live, one at a time, by following **Release to Live** below.

## Team

| Name | Initials |
|---|---|
| Aamir Iqbal | `ai` |
| Ahsan Rana | `ah` |
| Hassan Kyanai | `hk` |
| Muhammad Ali | `ma` |

The four share the same GitHub (`yesisa2cc-create`), Firebase and Google Drive (Pitch Comedians) logins. Each uses their own Claude. Because the logins are shared, **initials are the only record of who did what**: put them in every version number, PR title, commit message and tracker row. Ask the person you are working for which initials are theirs if they haven't said.

Never type a password, key or token into a Claude chat. Claude connects to GitHub, Google Drive and Google Sheets through the connector sign-in screens.

## Two environments

| | Live (Production) | Dev (this repo) |
|---|---|---|
| Repo | `yesisa2cc-create/cricket` | `yesisa2cc-create/cricket-dev` |
| Scorer app | https://yesisa2cc-create.github.io/cricket/ | https://yesisa2cc-create.github.io/cricket-dev/ |
| Supporters' page | `/cricket/?watch=1` (short: `/cricket/live`) | `/cricket-dev/?watch=1` (short: `/cricket-dev/live`) |
| Firebase project | Live project | `mkcc-dev` |
| Who can change it | the Team, only by **Release to Live** | the Team, via pull requests |

The Dev site shows a red "DEV – test environment" strip and "[DEV]" in the tab title. That comes from `window.APP_ENV='dev'` in Dev's `config.js`.

**How a change goes live:** build it on a branch → pull request into `main` on cricket-dev → tests pass, it is merged → checked on the Dev site from a phone → a Team member follows **Release to Live**.

## Hard rules

1. **Never edit `config.js`.** Each repo has its own. Dev's must never reach the Live repo, and the Live one must never come here.
2. **Never touch `live/index.html`.** It is the short-link redirect for the supporters' page. Uploading another file over it, or over the root `index.html` by mistake, breaks both pages.
3. **Don't scrape NV Play or Play-Cricket player pages.** Their terms forbid it. The relay only reads the public match page and the Cherwell League site.
4. **Don't fetch real company logos or photos** from the web. Sponsors and clubs upload their own.
5. **Never put the YouTube stream key, the master login or any password** in code, docs, commits or chat.
6. **Firebase rules:** if a change needs a rules change, always produce the **complete** rules file (`database.rules.json`), not just the new line. Rules go in BEFORE the new `index.html`.
   On Dev the rules publish themselves: merging a change to `database.rules.json` into `main` runs `.github/workflows/publish-dev-rules.yml`, which checks and publishes them to mkcc-dev. When pasting rules into the Firebase console by hand, delete the `/* … Version … */` first line, because the console won't publish with it. Live rules are published by hand by whoever releases, as part of **Release to Live**.
7. **Version numbers (every PR gets one).** Live releases use plain numbers (`1.33`, `1.33.1`); builds never do. Every PR uses the plain version it is built on, plus their initials and a running count: `1.32.1-ah1`, `1.32.1-ah2` (Ahsan). Initials: `ai`, `ah`, `hk`, `ma` (see Team). Before picking one, check the footer on `main`, the changelog and the open PRs, and take the next unused count. Every existing file the PR overwrites carries that number: the `index.html` footer (`Version 1.32.1-ah2`), the first line of `database.rules.json` (`/* ... Firebase rules · Version 1.32.1-ah1 */`) and a changelog entry under that number. New files are listed in the changelog entry. When releasing, the releaser gives the release the next plain number (footer and rules header), moves the contributor entries under it, writes the plain-language entry in `docs/RELEASE-NOTES.md` and tags the release in GitHub.
8. **Keep it one file.** All HTML, CSS and JS live in `index.html`. No build step, no frameworks, no npm packages in the app. Firebase compat SDK 10.12.2 comes from gstatic. The one exception is the service worker, `sw.js` and the `sw-push.js` it loads, which browsers only accept as files of their own.
9. **Test with the mock database** (`tests/`) before opening a pull request. Never test against Live.
10. **No emails where they don't belong** (Ahsan, 27 Dec 2026). A user's email is private: only they, their club's user managers and the Masters may see it. The only emails the public may see are the contacts a club puts on its own profile (`profile/pub`). When a record says who did something, save `myId()` (their `pc-` ID), never an email, a login id or a name. Two exceptions, both hidden from the public: `locks/<matchId>` also holds the scorer's login id (the rules check it) and name ("Being scored by …") until the match ends, and records kept under a login's own `<uid>` may repeat it. The rules refuse an `@` in matches, tournaments and `clubIndex`.
11. **Old statistics from another platform (Play-Cricket and others) are shut unless a club has met the six checks** (Ahsan, 26 Dec 2026: GDPR and privacy). Only two places may hold any: Ahsan's preview (`test-ah`, Masters only, for testing), and a club that a Master has opened on Admin → **Old Statistics** (`#oldstats`, since 1.32.1-ah34) after it showed: written permission from whoever holds the records, players told, under-18s protected, a signed agreement with Pitch Comedians, local law checked, and a Master's approval. The rules refuse `hist` everywhere else, even to the Master. **Never open it for MKCC, on Dev or Live, until the ECB and the Cherwell Cricket League have agreed in writing and Ahsan has said so.** Never tick a check without seeing the evidence, and never open a club from a script or the Firebase console. Keep every page, tile, link, Help text and read that uses old statistics behind `histOk()` (`{{…}}` marks such text in Help). Everything else must work without it. **Club Analytics** (`#analytics`) is the exception everyone sees: since 1.32.1-ah33 it is built on the phone from matches scored in the app (`aaBuild()`, leather ball, season `AN_FROM` = 2027 on), and shows the old statistics only when `histOk()`.
12. **Don't change existing Firebase paths or data shapes** without a migration plan. Real match data depends on them. Add new fields alongside instead.

## Files

```
index.html              the whole app (~3,000 lines, ~390 KB)
config.js               Firebase web config + APP_ENV  (DON'T EDIT)
live/index.html         short link → ?watch=1          (DON'T EDIT)
icon-*-{blue,green,red,yellow}.png  home-screen icons (chosen in code by Live/Dev and scorer/?watch=1)
signin-{pitch,grass,ball,badge}.webp  pictures on the sign-in and sign-up pages (1.32.1-ah37)
intro-logo.webp         pre-match intro animation (app also accepts intro-logo.webp.mp4)
database.rules.json     current complete Firebase rules (template: master email shown as your.email@example.com; replace every one)
CLAUDE.md               this file
docs/DEVELOPER-GUIDE.md setup, architecture, data model, release steps
docs/CHANGELOG.md       every version, v1.0 to now (technical)
docs/RELEASE-NOTES.md   every version in plain words + what to install (rules? files?)
docs/DEV-TESTING-GUIDE.md  how we build, test (previews, test areas) and release; can / can't; decisions and why
sw.js, sw-push.js       the one service worker (opens the app with no signal, 1.32.1-ah43), and its notifications part (1.32.1-ah45). Always upload both
tools/push/worker.mjs   notification sender, a Cloudflare Worker (set-up: docs/NOTIFICATIONS.md)
tests/                  Playwright tests against a fake in-browser database
```

## How index.html is organised

Search for the section markers `/* ---------- name ---------- */`. In v1.28 they were, in order (later versions added sections for availability, fines, roles and locks; search for the markers):

| Approx. line | Section |
|---|---|
| 1–230 | `<head>`, CSS, then 3 Firebase scripts + `config.js` (lines ~231–234) |
| 98 | overlay CSS |
| 251 | **scoring engine**: `compute(m)` replays the event log |
| 343 | **data**: `save()`, `push(ev)`, Firebase reads/writes |
| 420 | clear test data (master only) |
| 468 | player insights (Analysis → Players) |
| 627 | **views**: `render()` dispatcher |
| 702 | Club squad, Playing XI picker, Fixtures |
| 1014 | Follow Play-Cricket (via relay) |
| 1190 | highlights |
| 1280 | overlay (`LP()` live path) |
| 1301 | player career cards |
| 1413 | League data (Cherwell) + Analysis |
| 1623 | logos, ducks, live screen, scorecard, boards |
| 1691 | match report and match story |
| 1887 | supporters' viewer (`?watch=1`) |
| 1989 | app colours |
| 2036 | overlay boards |
| 2092 | sponsors |
| 2280 | commentary, voices, crowd/audio, sound studio |
| 2587 | nets mode |
| 2743 | **events**: one click/change/input handler for everything |
| ~2960 | `showErr`, DEV strip, `route()`, Firebase start-up |

Line numbers drift as code is added. Search for the marker text, not the number.

### Patterns to follow

- **Routing:** the hash is the view: `#home`, `#new`, `#score`, `#card`, `#hl`, `#stream`, `#matches`, `#club`, `#nets`, `#players`, `#player-<id>`, `#compare`, `#users`, `#cleardata`, `#past-<matchId>`, `#profile`, `#profile-<uid>` and so on. `route()` sets `view` and calls `render()`. `render()` picks an `rXxx()` function, which writes HTML into `app.innerHTML`.
- **Adding a page:** write `rMyPage()`, add `mypage:rMyPage` to the lookup object at the end of `render()`, and link to `#mypage`. If only master may see it, add it to `MASTER_VIEWS`.
- **Menus (since 1.32.1-ai6):** the main menu slides in from the left on every screen (`drwBody()`, since 1.32.1-ah56, Ahsan's choice): Home, Match Centre, Analytics, Media, Settings, More, with **Me** at the bottom; More and Me open inside it. Never bring back a fixed menu down the left. Every row is `.drr` (15 px, 600, 24 px icon, one tile for the current page): use it for anything new there. Phones also have a bottom bar (`appNav()`, under 768 px): Home, three tabs each person can change (`TABS`) and Me. It stays in the page, hidden, on bigger screens, because layouts use `body:has(.appnav)` for signed-in pages. The page header keeps ← Back and the favourite star. **Me** is only about the person (`avMenu()`, since 1.32.1-ah53: My Profile, Following, My Clubs, My Juniors, Favourites, Account Settings, Sign out), with one **Admin** entry for admins that opens `#admin`: never list admin pages, app settings or information pages in it. The bar at the top (`appBar()`, full width, always in view, white or dark-card coloured so it stands apart from the tiles; a Top bar colour picked by hand or the club's own colour is used instead, `html.topo`) is the same signed in or not: hamburger, badge and name, then the gear (**App Settings**, `rSettings()`: anything about how the app looks or works on this device, and notifications) or Sign in. Information pages (`HB`: Help, FAQs, What's New, Privacy Notice, Terms of Use, About) are under More. The sections and their sub-menus are the `SECS` list (`mc` Match centre, `media` Media, `stats` Analytics, `admin` Admin): add a new page there as `[view, label, permission, short description]` so it shows on the section page. Deep pages (`past-…`, `player-…` and so on) are mapped to a section in `secOf()`. Back follows the pages visited in the app (`NAVST`), else goes to the section, then Home. The overlay Preview link carries `pv=1`, which adds a Back / Home bar; the PRISM link never has it.
- **Help page (since 1.32.1-ah17):** `#help` (hamburger → Help or FAQs, Home tile, sign-in screen; open signed in or not; `#help-faq`, `#help-map`, `#help-new` open one part). Tabs **For players** and **For admins** (admins = Master or anyone with an admin permission), each with three sections: **FAQs** (`HELP_FAQ.pl` / `HELP_FAQ.ad`), **App map** (a tap-through spider diagram with a key to reading it) and **What's new** (`HELP_NEW`). The maps build themselves from `SECS` plus `HELP_MORE` (Me, App Settings and Information, Watch and Share, Behind the Scenes), so a new menu page appears on its own; the players' map shows only items with no permission. **Every PR that changes `index.html` adds a line at the top of `HELP_NEW` with its version** (the PR check refuses otherwise) and adds or changes FAQs when what people see or do changes. A new branch that isn't a menu goes in `HELP_MORE`.
- **Signing in and up (since 1.32.1-ah28):** signed out, `#signin` is `rLogin()` and `#signup`, `#signup-join`, `#signup-club`, `#signup-junior` are `rSignup()`. New accounts then see `rVerify()` until their email is confirmed, then `rNoClub()` (ask to join, or register a club), then `rPending()` until an admin approves. Never let anyone in without an admin. Since 1.32.1-ah37 ("One Over") all of these are drawn by `suPage()`: a picture tile (`SUV`: pitch, badge, one ball for each step) and a page tile. `SUV.lay()` fits both to the screen without scrolling, whatever its size: never give them fixed heights, and run `tests/test_signup_fit.py` after changing them. Sign-up is one form, `#sf`, showing one part at a time (`#signup-join`, `-email`, `-password`). `signin-ball.webp` is Ahsan's own ball, photographed by Ahsan, with the maker's lettering painted out (1.32.1-ah55): keep makers' names off it.
- **IDs (since 1.32.1-ah52):** people `pc-abc123`, clubs `cl-abc123`, matches `ma-<match key>`, tournaments `to-<tournament key>` (`maId()`, `toId()`: the key in the database, so nothing extra is saved and old ones have one too). `#idlook` (Admin → Look Up an ID, `users` permission) finds any of them; a user manager in their own club, a Master in every club. `idPerson(id)` shows whose ID it is, to user managers only. A new kind of record that should be traceable needs `by: myId()` and a case in `idFind()` and `idResult()`.
- **Events (since 1.32.1-ah72):** `csAll()` makes the one list of matches and events. Never read `AVAIL` for an answer: use `avRec(event, memberId)` / `avV()`, which also count "I'm away" dates and moved events. `csAll`, `csIn`, `csRec`, `csMine` and `csIcs` sit between `/*cs-start` and `cs-end*/` and must be word for word the same in `tools/push/worker.mjs`. A junior without name consent is shortened in anything shared outside the club (`cePub()`).
- **Following (since 1.32.1-ah40):** `rFan()` draws the pages for a login without a club (`fan()`), and `rFoView()` the ones members share: `#following`, `#find`, `#myclubs`, `#fc-<clubId>`, `#fp-<pc-id>`. Keep the three rules Ahsan set: a club shows only when `clubIndex.fol` is true, a player only when they switched it on themselves and are 18 or over, and under-18s never. Never name another player there, and never read `hist` or starting figures.
- **My Profile (since 1.32.1-ah61, Ahsan's pick):** `pfHero()` is one panel in the theme's colour, never the club's; Edit is its pencil. The tiles (`.pfgr`, `pfOverview()`) are all one size from 768 px up: add them in pairs so no gap is left. Sharing is only the Share button (`pfShare()`), gold when on; the date of birth is asked only when missing. Sharing is about the public: club members always see a player's name, photo and figures under Analytics (Ahsan, 29 Dec), so never write that only admins can. `FO.me` undefined = could not be read, never "off". `pfOverview()` also draws the page people follow (`#fp-…`), so anything private (membership, juniors) goes in its `more` argument, on the person's own profile only. `tests/test_profile_panel.py` checks all of this.
- **Google and Apple (since 1.32.1-ah42):** `OA`, `oaBox()`, `oaGo()`. A button shows only when its provider is switched on in the site's Firebase project (`oaCheck()`), so Apple stays hidden until there is a paid Apple Developer account. New logins from the sign-in page answer name and 18 or over in `rOaNew()` first. Nothing may be awaited before the pop-up opens (Safari). Tests set `window.OA_TEST=['google','apple']`.
- **Report and block (since 1.32.1-ah47):** put `rbBar(kind, id, name, clubId)` at the bottom of any new page showing what people add, hide blocked people with `blIs(mid, club)` (`foBl(pid)` on pages people follow), check text others will see with `rude()`, and add a save action that shows to others to `TM_ACT` (asks for the terms once). `complaints()` is the only place for the complaints address: the Gmail must never show on Live. Raise `TERMS_V` when the terms change in a way that matters.
- **Delete my account (since 1.32.1-ah41):** `#delete`. **Anything new you save about a person must also be deleted there**: add it to `delPerson()` (kept under their squad name) or `delPaths()` (kept under their login), to the `leaving` rules in `tests/gen_rules.py`, and to `tests/test_delete_account.py`. The App Store and Google Play require it.
- **Buttons:** use `data-a="action"` (plus `data-v` for a value), then add a `case 'action':` in the click handler in the events section. Don't attach listeners to individual elements; everything is re-rendered.
- **Home tiles (since 1.32.1-ah26):** `rHome()` draws one full-colour panel (`.hst`, since 1.32.1-ah31) with the greeting, badge and the big tile (`dLive()` in a live match, else `dCount()`), then each person's own tiles. To add a tile: a line in `HT` (id, name, icon, usual size, description) and its HTML in `htTile()`, returning `''` when it has nothing to show. Only the top tile gets the full tile colour.
- **Scoring:** never edit scores directly. Push an event with `push(ev)`; `compute(match)` replays `match.ev` into state `S` (innings, batters, bowlers, `S.feed`). Corrections are `fix` events (`matchFix()` for a match other than the one being scored). Byes off a no-ball are `{x:'nb', nx:'b'|'lb', xr}` (1.32.1-ah64). Where a shot went is a `fix` event with `d` (area, `DIRZ`), `dr` (`i`/`o` ring) and, since 1.32.1-ah68, `a` (angle from the batter's side) and `l` (share of the way to the rope); older shots have no `a`/`l`. Ask `lockOk()` before anything that changes the score without `push()`. Opening Score holds the lock through `lockHold()`; only `lockTx()` may take a free one, and the keys show only when `lockMine()` (1.32.1-ah70). **Take over scoring** (`locktake`, two taps) is on Score and on Home's live match tile; each device follows only its own channel, so a match on the other one shows through `othSlot()` on both pages (1.32.1-ah65). This keeps undo and history safe. After the last ball of an over, `overEnd()` waits for End Over before `picker()` asks for anyone (1.32.1-ah67); it is worked out from the log, not saved.
- **No signal (since 1.32.1-ah43):** change a match only through `push()` or `save()`, never `db.doc('matches/…').set()`: they keep the change on the phone (`outPut()`) before `outRun()` sends it. `OFF` is true with no connection. A new listener whose data should show with no signal goes in `KEEPP` (never contact details, payments, availability or juniors' records; `jflags` is the one exception, kept without the parent's login by `keepJf()`, because names can't be shortened without it). In tests, `__net(false)` cuts the signal and `__net(true)` brings it back.
- **Special URL modes:** `?ov=1` is the stream overlay (`OVQ`; `ch=2` = Channel 2). `?watch=1` is the supporters' page (`WQ`, no sign-in). Both skip the normal app. Check them if you touch shared code.
- **Signed-out pages (since 1.32.1-ah46):** `#home`, `#fc-<club>` and `#pm-<club>.<matchId>` work without signing in (`pubView()`). They read only through `pubGet()` (plain web requests), never `db`, because the live connection is off then and would use up Firebase's 100 connections. Show only clubs in `foClubs()`, leave junior matches out with `foJr(m, club)` / `foJrFx(f, club)` (after `pubJt(club)`, which reads the teams marked Junior), and add nothing private. The first page (since 1.32.1-ah54) is rows of swipe cards: give a new part its own `data-p` in `rPub()` so it is redrawn only when it changes, and never name a player there.
- **Ready for a phone app (since 1.32.1-ah44):** a store app would run this same page inside Capacitor (`inApp()`). For any link that leaves the phone use `siteUrl()`, never `location.origin`. For any file use `saveFile()` / `saveFileMsg()`, never an `<a download>`. To share text use `shareIt()`; for a YouTube frame use `ytFrame()`. Stop the computer voice with `hush()`. `?ytplay=<id>` is a player-only page.
- **Errors:** uncaught errors show in a red bar (`showErr`). Leave it on; it is how testers report bugs.
- **Service worker:** `sw.js` is the only one the app may have. Add to it, never register a second. `swReg()` is the one place that registers it. Notifications (`pn…` functions) are raised in `pnEvent()` from `push()`, never with no signal; a tapped one opens `#pn-<club>__<page>` (`pnOpen()`); see `docs/NOTIFICATIONS.md`.
- **Text:** plain, short UK English. The users are club cricketers on phones.
- **Phone first:** design for a 400 px wide screen, big tap targets. Then make it fill an iPad and a computer (since 1.32.1-ah31): give the page `class="band fc"` (cards in two columns from 1,000 px) or `"band wf"` (one full-width column), never a fixed `max-width`. `tests/test_wide_screens.py` checks every page.

## Data model (Firebase Realtime Database)

**Clubs (since 1.32.1-ah7).** Every path in the table below lives under `clubs/<clubId>/` (MKCC is `mkcc`). Code keeps writing `db.doc('matches/'+id)`: `mkDb` adds the club prefix through `CP()`. `'@path'` means an exact path from the top (Master tools only). Shared paths outside the clubs:

| Path | What | Read | Write |
|---|---|---|---|
| `clubIndex/<clubId>` | `{name, short, by (owner uid), at, status:'pending'|'active'|'suspended', fol (true = open to the public and to followers, off by default, 1.32.1-ah40/ah46)}` | public | create own pending club (one per account); club users-perm holders edit name; only the Master changes `status` |
| `codes/<CODE>` | `{c: clubId}`: old sign-up codes. Since 1.32.1-ah28 they let nobody in; they only tell an old join link which club it was | one code at a time (no listing) | users-perm holders of that club only |
| `follows/<uid>` | what this person follows (since 1.32.1-ah40): `{c:{<clubId>: time}, p:{<pc-id>: time}}` | own | own |
| `people/<uid>` | the profile of someone not in a club yet (since 1.32.1-ah40), same fields as `profiles/<uid>`; copied into each club that lets them in | own | own |
| `players/<pid>`, `playerpics/<pid>` | an adult who switched on **Let people follow me** (since 1.32.1-ah40; the Share button on My Profile since ah61): `{n, adult:true, prole, bat, bowl, bio, clubs:{<clubId>: squad id}, at}` and the photo. Never a date of birth, email or postcode | signed-in | the owner of the `pids/` record; that club's users-perm holders may only take their club off |
| `members/<uid>` | `{c: clubId, l:{<clubId>: time}}`: `c` = the club that opens, `l` = every club joined or asked (since 1.32.1-ah40, only when more than one) | own | self, only to a club where they already have a `users/<uid>` record |
| `pids/<pid>` | `{u: uid, c: clubId, at}`: reserves a person's ID `pc-abc123` across all clubs (since 1.32.1-ah9); given as soon as there is an account, `idEnsure()` (1.32.1-ah52). `{gone:true, at}` = the account was deleted: the ID stays taken, so matches it scored never point at someone else | signed-in, one id at a time (no listing) | create if free for yourself, or (users perm) for a login in your club; your own may only be marked `{gone:true}`, so it is never given out again, and only a junior's (`j:true`, 1.32.1-ah58) may be deleted |
| `cids/<cid>` | `{c: clubId, at}`: reserves a club ID `cl-abc123` (also on `clubIndex/<id>.cid`, never changes) (since 1.32.1-ah10) | signed-in, one at a time | create if free, by the club owner or that club's users-perm holders |
| `oldstats/<clubId>` | the six checks before old statistics (since 1.32.1-ah34): `ask{country, src, perm, told, u18, agree, law, at, by}` = the club's answers; `ok{ask (the ask.at it is about), perm…law (ticks), open, who (Master's initials), note, at, by}`; `gone{<player id>: true}` = names taken out, ids only (1.32.1-ah35) | `ask`, `ok`, `gone`: club owner, users perm; `ok/open`: approved users; all: Master | `ask`: club owner, users perm, club active and not open, never deleted; `ok`: Master, `open` only with all five ticks; `gone`: club owner, users perm, add only (it outlives deleting `hist`) |
| `reports/<clubId or _team>/<id>` | a report (since 1.32.1-ah47): `{k player/club/tour, t (squad id, club id, tournament id, or profile id when `c` is `_`), n, c, why, note, at, st open/done, act, doneAt, doneBy (login id, never a name)}`. `_team` = Masters only | that club's `users` perm; Master | anyone signed in, once, after their `reporters` record; `users` perm marks it dealt with, not one about themselves |
| `reporters/<same>/<id>` | `{u, e, at}`: who sent it | Master | the sender, once |
| `blocks/<uid>` | `{<clubId>~<squad id>: {n, at}}`: people this person blocked | own | own |
| `terms/<uid>` | `{v, at}`: the version of the terms they accepted | own | own |
| `banned/<uid>` | `{n, why, at, by}`: shut out of the app; the rules refuse them in every club | own; Master | Master |
| `leaving/<uid>` | `{c, at, mid, i, n, j}`: someone deleting their account (since 1.32.1-ah41): the club, and the squad name being taken out now (`i`, `n` = place and name in the squad list, `j` = junior id). Gone when it finishes | own | own; `mid` must be theirs or their junior's |
| `settings/master` | Master check | Master | Master |
| `pushq/<id>` | notices waiting for the notification sender (1.32.1-ah45): `{c (club), k start/wkt/res/avail/test, m (match) or fx (fixture), t, b, by, at}`; gone within minutes | nobody | `score` in that club (`avail`: `availAll` or `fixtures`; `test`: own); take back your own |
| `pushinfo` | `{at, cal (address for calendar links, 1.32.1-ah72)}`: the sender is running | signed-in | only the sender |
| `prefs/<uid>` | that person's own choices, JSON strings: `{favs, tabs, ptiles (My Profile tiles), htiles (Home tiles), at}`; `favs` `null` = the suggestions for their role | own | own |

The club owner (`clubIndex.by`) can manage Admins in their club like the Master can. A suspended club is read-only. People ask to join (confirmed email needed, the club's admin approves) only while the club is `active` (since 1.32.1-ah28; join links are `?join=<clubId>`). Links for other clubs carry `?club=<id>` (no parameter = `mkcc`).

| Path | What | Read | Write |
|---|---|---|---|
| `live/current`, `live/ch2` | what Channel 1 / 2 overlay shows: `matchId`, `streamStart`, `show`, `mode:'nets'`, `netsId`, `card5`, `bowl5` (bowling card for 5 s, 1.32.1-ah27), `drinks`, `theme{top,bg}`, `muteC`, `muteX`, `pcMode`, `pcUrl`, `netsEnd` (1.32.1-ai28: when the last nets session ended; an older match isn't shown again) | public | approved users |
| `matches/<id>` | a match: `teams[]` (`name`, `players[]`, `pids[]`), settings, `ev[]` event log, `yt` YouTube link, `created`, `hands` (`{'<team>_<player>': 'L'|'R'}`, batting hands picked while scoring, 1.32.1-ah27), `meta` (1.32.1-ah25: `{season, team_id, team_category, game_type, competition, rule_type, pc_match_id}`; older matches: worked out by `matchMeta(m)`) | public | approved users |
| `scorers/<matchId>/<pc-id>` | who scored a match, by ID: when they first scored it (1.32.1-ah58; inside the match in ah52 to ah57). `scorerAdd()` notes it on the phone, `scorerSend()` sends it once the change is saved. Kept beside the match so saving a match can't take anyone off the list. `idMatch(m)` shows it under a scorecard (also while scoring, 1.32.1-ah71) and `scorersOf()` listens to the one on screen | club users | `score` perm: your own ID, once, never changed or removed; Masters; all of it cleared with the matches |
| `nets/<id>` | nets sessions | public | approved users |
| `cards/<memberId>` | career card: photo, style, starting figures | public | approved users |
| `league` | cached Cherwell League data; `league/news` `{at, items:[{t headline, u link, d first seen or 0}]}` is Home's League News (1.32.1-ah39) | public | approved users |
| `teams/<id>` | saved squads | signed-in + approved | approved users |
| `club/main` | MKCC name, short, teams, `members[]` (`id`, `name`, `role`, `team`, `pc` = their Play-Cricket player id, 1.32.1-ah24) | signed-in + approved | master |
| `sounds`, `fixtures`, `sponsors`, `logos`, `settings/dls` | content (fixtures: `{date, time, team, venue, opp, overs, comp, rules, tier, pc, yt, ytAuto, matchId, lg}`; `lg` = league division id when imported from the league site, 1.32.1-ai32) | public | master |
| `settings/pc` | relay address | signed-in + approved | master |
| `settings/ytsb` | `{p1, p2: 'public'|'unlisted', at, by}`: standby YouTube stream privacy per channel (1.32.1-ai31), applied by the scheduler at its next check | approved users | `stream` perm |
| `avail/<fixtureId>/<memberId>` | `{v:'yes'|'no'|'yesh'|'backup', at, by, n (note ≤80)}`; `<fixtureId>` may be an event's id (1.32.1-ah72) | club users | scorers; players only their own linked `mid` |
| `roles/<id>` | `{name, o (order), p:{perm:true}}` | approved users | Master; users-perm holders (not `admin`, not roles with `users`, only perms they have) |
| `locks/<matchId>` | `{uid, name, id (their pc- ID), dev (the device's random number, 1.32.1-ah59), at}` (`lockRec()`): the one device allowed to score, even for the same login; held from the moment Score opens (1.32.1-ah70), stale after 45 min away from it | club users | anyone with `score` (Take over) |
| `settings/join` | `{code}` old club code, not used since 1.32.1-ah28 | users perm | users perm |
| `profiles/<uid>` | player profile (1.32.1-ah9): `{first, last, dob 'YYYY-MM-DD', gender m/f/o/x, post, prole bat/bowl/ar/wkbat, bat rhb/lhb, bowl none/raf/ram/laf/lam/rob/rlb/lao/law, photo (data URL), pid, hid (true = ID hidden), at, by}` | the player; users perm | the player (approved); users perm. `pid` must be theirs in `pids/` and never changes |
| `juniors/<guardianUid>/<jid>` | under-18 player added by a parent/guardian (1.32.1-ah11): `{first, last, dob, gender, rel parent/guardian/carer, gname, phone, c:{name,stream,photo}, cat, cby, pid, at, upd, by}`. Juniors never have a login; no photo, email, postcode or medical details | that guardian; `juniors` or `users` perm | that guardian (approved); `juniors` or `users` perm |
| `jflags/<jid>` | `{g, mid, name, stream, photo}`: squad link + consents only, for public-name shortening and the stream warning | approved users | guardian (consents only, not `mid`); `juniors` or `users` perm |
| `profile/pub` | public club page (1.32.1-ah10): `{bio, c1, c2, crest, grounds[{n, addr, post, map, w3w, fac[], surf, bnd}], teams[{n, s, cat, g}], county, leagues[], email, contacts[] (public copies), links{web, pc, ig, x, yt, fb}, at, by}` | public | club owner; settings or users perm |
| `profile/priv` | club contacts: `{sec{n, e, p, pub}, offs[{t, n, e, p, pub}], at, by}` | club owner; users perm | club owner; users perm |
| `memb/<season>/<memberId>` | membership (1.32.1-ai9): `{type, due, paid (£, 0–10000), ex (exempt), method bank/cash/card/other, date 'YYYY-MM-DD', note ≤200, at, by}`; season is the year `20xx`; status (paid / part paid / not paid / exempt) is worked out, not stored | `members` or `users` perm; the player linked to that `memberId` reads their own | `members` or `users` perm |
| `settings/memb` | `{fees:[{id, n (name), a (£)}], at, by}`: membership types and fees | approved users | `members` or `users` perm |
| `ytsched/<key>` | streams made by the YouTube scheduler (1.32.1-ai17): key `fx-<fixtureId>` or `ff-<planId>`: `{vid, url, title, start, priv, kind, src, st, err, h, th, at}`, plus `_run {at, n, errors}`, and per stream key (1.32.1-ai29/ai30) `_ready`/`_standby`/`_idle` (MKCC 2s, Channel 2) and `_ready1`/`_standby1`/`_idle1` (MKCC 1s, Channel 1); fixture records carry `ch`. Fixtures set to schedule carry `ytAuto: 'public'/'unlisted'` | approved users | only the scheduler (service account) |
| `ytnets/<id>` | nets streams planned in the app (1.32.1-ai36): `{date 'YYYY-MM-DD', time 'HH:MM', ch 1/2, priv public/unlisted, title ≤60, at, by}`; the scheduler makes each one as `ytsched/nt-<id>` | approved users | `stream` perm |
| `hist/pub` | **Only in `test-ah`, or while `oldstats/<club>/ok/open` is true (hard rule 11).** Club history from the Play-Cricket files (1.32.1-ah22): `{meta{hash, at, by, fix, tot, n, seasons}, d{<table>: JSON string}}`. Under-18s and all opposition players are first name and last initial only. About 2.6 MB: read `hist/pub/meta` for totals, use `anLoad()` for the rest (it keeps a copy on the phone) | approved users while open; Master | club owner, users perm while open (deleting all of `hist`: always); Master |
| `hist/club` | full junior names and the unmatched bowlers list | club owner, users perm while open; Master | as `hist/pub` |
| `push/<uid>` | notifications (1.32.1-ah45): `{start, wkt, res, avail (booleans), d:{<device>:{t (address), k web/ios/android, n, at}}, m (Master)}` | own | own (approved); delete own always |
| `exlinks/<uid>` | `{m, at}` (1.32.1-ah50): the squad id a login had when its access was removed, so Delete my account can still take them out. Gives no access | own; `users` perm | `users` perm; delete own when leaving |
| `asked/<fixtureId>` | `{at, n (people notified), auto}`: when players were last asked if they can play | approved users | only the sender |
| `events/<id>` | club events (1.32.1-ah72): `{k nets/training/social/meeting, title, date, time, end, meet, place, notes, who 'all'/'jun'/team number, sid + rep (7 or 14 days) for a repeat, one record a week, off (cancelled), mv (when it moved: older answers don't count), at, by}`; `events/<fixtureId>` `{k:'match', meet, place, notes, at, by}` adds to a fixture | approved users | `fixtures` perm |
| `xid/<fixtureId>`, `xi/<fixtureId>` | the draft and the published team (1.32.1-ah72): `{p:{<memberId>:{o order, c captain, w keeper}}, at, by}` | draft: `availAll` or `fixtures` perm; published: approved users | `availAll` or `fixtures` perm |
| `attend/<id>/<memberId>` | attendance (1.32.1-ah72): `{v: y came / l late / n missed, at, by}` | `availAll` or `fixtures` perm | same |
| `away/<memberId>/<id>` | "I'm away" (1.32.1-ah72): `{f, t (first and last day), at, by}`; a No for everything between, unless answered later | approved users | own `mid`; `availAll` |
| `cals/<uid>` | the secret of someone's own calendar link (1.32.1-ah72): `{k, at, m (Master)}`; the sender answers it | own | own |
| `fines/<fineId>` | `{mid, name, amt, why, matchId, mtitle, date, paid, paidAt, at, by}` | club users | scorers |
| `users/<uid>` | account: `r` = `admin`/`captain`/`player`/`removed`, `mid` = linked club member (legacy `ok:true`/`pl:true` = player), `want` = `player`/`parent`/`helper` as they asked | own record / master / admins | self-create once with a confirmed email (can't set role or link self), delete own unanswered request; master; admins (not Admin records, not the Master) |

Roles: `role` in code is `master`, `pending`, `removed` or a role id from `roles/<id>` (`admin`, `captain`, `player` built in, plus custom ones). Permissions: `can('score'|'stream'|'squad'|'fixtures'|'media'|'settings'|'finesSee'|'finesEdit'|'availAll'|'users'|'clear'|'juniors'|'members')`; the list is `PERMS`. Page gates are in `VIEW_PERM`. **Any new feature that writes data needs a permission: either reuse one, or add it to `PERMS`, to `DEF_ROLES`, and to `work/gen_rules.py`-style rules, then extend `tests/rulecheck.js`.** The Master is detected by a successful read of `settings/master`. All approved roles can view scores, results, stats, analysis and fixtures.

The Cloudflare Worker relay (`pc-relay.yesisa2-cc.workers.dev`) is shared by Live and Dev. Don't change it without agreeing it with the Team.

## Testing

```bash
pip install playwright && playwright install chromium   # once
python3 tests/build_test_page.py    # makes tests/_build/index.html using the fake DB
bash tests/run_all.sh               # builds, then runs every test_*.py
```

Each test prints what it checked and ends with a list of page errors, which must be `[]`. Screenshots land in `tests/_build/`; look at them. Set `CHROME=/path/to/chrome` if Chrome isn't at `/usr/bin/google-chrome` (or remove `executable_path` to use Playwright's Chromium).

For a new feature, add a `tests/test_<feature>.py` (copy the closest one). The fake DB (`tests/mockfb.js`) stores data in `localStorage['mockdb']`. Set `localStorage['mockrole']='scorer'` to test as a scorer instead of master.

Then check by hand on the Dev site from a phone, after the PR is merged.

## Versions and releases

- **GitHub `main` on cricket-dev is the master copy.** Always start from the latest `main` (`git pull`), never from an old download.
- **Numbering:** plain numbers (`1.33`) belong to Live releases only. All PRs are numbered `<plain base>-<initials><count>`, for example `1.32.1-ah3`, so no two builds ever share a number. The count restarts at 1 when the plain base changes. The rules file header shows the version in which the rules last changed.
- **Each Live release gets a tag** (`v1.27.3`, `v1.33` and so on) on cricket-dev and on the Live repo. To roll back, re-upload that tag's `index.html`, plus the rules if they changed.
- **Current:** Live 1.27.4, Dev 1.32.1 builds. See the table and **Waiting for Live** at the top of `docs/RELEASE-NOTES.md`.

## Working on a change

1. Start from the latest `main` of cricket-dev. Make a branch named with **your initials**: `feature/<initials>-<short-name>` or `fix/<initials>-<short-name>` (for example `feature/ah-help-page`, `fix/hk-nets-timer`). Never push to `main` directly, even as a Master.
   **Your own preview:** a few minutes after each push, your newest `feature/`, `fix/` or `docs/` branch with your initials is on your own test site, **https://yesisa2cc-create.github.io/cricket-dev/p/<initials>/** (`/p/ai/`, `/p/ah/`, `/p/hk/`, `/p/ma/`; list of all: `/cricket-dev/p/`). It uses the Dev database, shows a purple **PREVIEW** strip at the bottom and never touches anyone else's preview or the Dev site. Test there from your phone before you merge.
   **Your own test area (since 1.32.1-ai35):** each preview works in its own club space, `test-<initials>` (`window.PREVIEW_CLUB`, set by `tools/build_site.py`), a copy of the Dev club. On the preview's Home, **Set up my test area** / **Reset my test area** copies the Dev club's squad, fixtures, logos, sponsors, sounds, cards, roles, saved squads, league data, public page and settings (`TA_COPY`), and clears the area's matches, nets, live channels, fines, availability, payments and tournaments (`TA_CLEAR`). It never copies accounts, profiles, juniors, payments or private contacts, and it never writes the Dev club. Master only. **Add Made-up Matches** (since 1.32.1-ah36, `tdAdd()`) fills the area with 24 invented matches to check Club Analytics and scorecards; their ids start with `demo-` and one tap removes them. Test areas are hidden from club lists (`clubsReal`), get no official club ID, and are treated like MKCC (`mkccLike()`). The scheduler never touches them. A branch from before 1.32.1-ai35 has no test-area code: its preview shows a **red** strip, because it would use the Dev club. **Read `docs/DEV-TESTING-GUIDE.md`**: the full how-to, what you can and can't do, and what we decided and why. The Dev site itself (`/cricket-dev/`) only changes when something is merged into `main`.
2. Keep each PR to one feature or fix.
3. Give it the next unused number for your initials (rule 7). Set it in the `index.html` footer and, if the rules change, the `database.rules.json` header. Add an entry under that number in **Contributor builds** in `docs/CHANGELOG.md`, with your name. If `index.html` changes, add a plain-words line for that number at the top of `HELP_NEW` (the Help page's What's new) and update the Help FAQs your change affects.
4. Run `bash tests/run_all.sh` (every test ends with `[]`), plus `node tests/rulecheck.js` if rules change. Add a test for anything new.
5. Commit messages start with your initials (`[ah] Add player profile page`). The PR title ends with the version (`… (1.32.1-ah10)`). The description says what changed, how it was tested, and whether rules change.
6. Google Drive, folder **App - Pitch Comedians Pavilion**: add a dated release note and the built `index.html` for your version to **RELEASE-HISTORY** (`notes-1.32.1-ah10.md`, `index-v1.32.1-ah10.html`), and add or update only your own rows in **Pavilion Project Tracker**. Never delete, rename or replace existing Drive files.
   **Tracker rows, so no one overwrites anyone else's (four people's Claudes write to the same sheet):**
   - **New rows: always append** (Sheets "append values" to `Tracker!A4:F4`), which adds after the last row at that moment. Never write a new row to a row number you worked out earlier: someone else may have filled it since.
   - **SR #:** read the last SR # just before appending and use the next one.
   - **Changing a row:** read that row again just before writing, and change it only if its text carries **your** initials (`(ai)`, `1.32.1-ai…`, "(Aamir)"). If it doesn't, find your row again by its version number. Write only that one row, never a block of rows.
   - Every row you add names your initials and version in **App Features** (`… (ai): …`) and **Notes** (`1.32.1-ai17 (Aamir), PR #29 …`), so the next person can tell whose it is.
7. **Live steps:** if your change needs anything done by hand on Live (rules, a data copy, a button to press, a setting, extra files), add a line to **Waiting for Live** at the top of `docs/RELEASE-NOTES.md` in the same PR.
8. Merge only when the tests pass, it has been checked on your preview, and the person you are working for says so. **`main` is protected (since 21 Dec 2026):** nobody can push to it directly, and GitHub refuses to merge a PR until the **PR check** (`check`) is green and the branch is **up to date with `main`**. If someone else merged first, press **Update branch** on the PR (or `PUT /repos/yesisa2cc-create/cricket-dev/pulls/<n>/update-branch`), wait for the check to pass again, then merge. No approval is needed (one shared login). Merging a rules change publishes the Dev rules automatically; check for the green tick under **Actions**. Then check the change on the Dev site from a phone.

If two people work at once, merge the latest `main` into your branch and re-run the tests before merging. `index.html` is one big file, so small, focused changes avoid conflicts.

## Release to Live

Any Team member can release. The **Release to Live** button does one release at a time.

1. **Check Dev.** `main` has been tested on the Dev site from a phone, and there are no open PRs that should go in first. Read **Waiting for Live** at the top of `docs/RELEASE-NOTES.md`: it lists every manual step this release needs. Say in the tracker that you are releasing (`Releasing <version> – <initials>`).
2. **Pick the number.** The next plain number after the latest release tag and the top of `docs/RELEASE-NOTES.md`, for example `1.33`.
3. **Release PR on cricket-dev** titled `Release 1.33 (1.33)`: footer `Version 1.33`; rules header `Version 1.33` if the rules changed since the last release; move the Contributor builds entries under `## 1.33` in the changelog; write the plain-language entry in `docs/RELEASE-NOTES.md` (a heading containing `1.33`, then what changed, rules yes/no, which files to upload); add `"1.33"` at the top of the version options in `.github/workflows/release-to-live.yml`. Merge it once the PR check is green. **Tag release** then tags it `v1.33` by itself.
4. **Rules first.** If the rules changed, publish the complete `database.rules.json` to the Live Firebase project by hand: delete the first `/* … */` line and put the Master email in place of `your.email@example.com`. Do this BEFORE step 5.
5. **Press the button.** cricket-dev → Actions → **Release to Live** → Run workflow. Pick the version, your initials and the rules answer, list any extra files the release notes name, tick "checked on Dev", and run. It copies `index.html` (never `config.js` or `live/index.html`) to the `cricket` repo, tags `v1.33` there, makes the GitHub Release and waits until the Live site shows the new version. It refuses if the rules differ from Live's and you said there was no rules change.
6. **Drive and tracker.** Put the release `index.html` and rules in **Prod** and **RELEASE-HISTORY**, update **Source code → Live**, and mark the tracker rows Done.
7. **Check Live** from a phone: the scorer app and the supporters' page (`/cricket/live`).

**Roll back:** run **Release to Live** again and pick the previous version. Republish its rules by hand first if they changed. Then tell the Team.

## Automatic checks (GitHub Actions)

| Workflow | When | What |
|---|---|---|
| **PR check** | every PR into `main` | `config.js` and `live/index.html` untouched; title ends with an unused version; footer, rules header and changelog carry it; `HELP_NEW` has a line for it when `index.html` changes; `tests/rulecheck.js`; every test via `tests/ci_check.py`. A required check: `main`'s protection rule refuses the merge until it is green and the branch is up to date. |
| **Publish Dev rules** | `database.rules.json` changes on `main` | checks and publishes the rules to mkcc-dev |
| **Tag release** | `main`'s footer becomes a plain number | tags `v<version>` for the drop-down |
| **Schedule YouTube streams** | every 10 minutes, or Run workflow | `tools/yt_schedule.py`: keeps the Pitch Comedians channel's scheduled streams in step with fixtures set to **Schedule on YouTube** (Dev database), and keeps one stream waiting on each stream key: **MKCC 2s** for Channel 2 (2nd XI, nets) and **MKCC 1s** for Channel 1 (1st XI), so two phones can stream at once (auto start on, auto stop off: never turn auto stop on, a drop-out would end the stream). One phone per key. In PRISM always stream with the stream key (RTMP), not the YouTube sign-in. Secrets `YT_CLIENT_ID`, `YT_CLIENT_SECRET`, `YT_REFRESH_TOKEN` (made signed in as yesisa2.cc, choosing the brand account **PitchComedians Backup**, which is the PITCH channel) and `FIREBASE_SERVICE_ACCOUNT_DEV` |
| **Deploy Dev site and previews** | push to `main`, or Run workflow | `tools/build_site.py`: the Dev site from `main`, plus each developer's newest branch at `/cricket-dev/p/<initials>/` (Dev database, purple PREVIEW strip). Needs Settings → Pages → Source: **GitHub Actions** |
| **Update previews** | push or delete of a `feature/` `fix/` `docs/` branch | re-runs the deploy so that person's preview updates |
| **Release to Live** | pressed by hand | copies the chosen version to Live (needs the `LIVE_REPO_TOKEN` secret) |

Every PR title ends with its version in brackets, including docs-only PRs, which still get a changelog entry.

# Release notes – Pitch Comedians Pavilion

Plain-language notes for every release: what changed for users, and what has to be done to install it. For the technical detail of each change, see `CHANGELOG.md`.

## Where things stand (19 Dec 2026)

| | Version | Address |
|---|---|---|
| **Live** (Production) | **1.27.4** | yesisa2cc-create.github.io/cricket (supporters: `/cricket/live`) |
| **Dev** (testing) | **1.32.1-ai14** and later builds | yesisa2cc-create.github.io/cricket-dev (supporters: `/cricket-dev/live`) |

Everything from v1.28 to the latest build on Dev is waiting for the next Live release.

## Waiting for Live: manual steps for the next release

Keep this list up to date. **Every PR that needs something done by hand on Live adds a line here** (rules, data copies, buttons to press, settings, files). When a release is done, tick its lines and move them under that release's notes.

Do them in this order:

1. **Publish the Live Firebase rules by hand, BEFORE pressing Release to Live.**
   - Use the complete `database.rules.json` from `main` (rules version 1.32.1-ai14 or newer). Delete the first `/* … */` line, and replace **every** `your.email@example.com` with the Master email.
   - This one publish covers every rules change since Live 1.27.x:
     - v1.29 availability and fines; v1.30 roles; v1.31 roles and permissions; v1.32 scorer lock and club code
     - ah7 multi-club (`clubs/<id>/…`, `clubIndex`, `codes`, `members`); ah9 profiles and profile IDs (`profiles`, `pids`); ah10 club profile and club IDs (`profile`, `cids`); ah11 juniors (`juniors`, `jflags`); ah12 tournaments
     - ai7 players set their own card photo; ai9 membership (`memb`, `settings/memb`); ai17 YouTube scheduling (`ytsched`)
     - plus anything later on this list
   - (ah72) **Rules change**: adds `events`, `xid`, `xi`, `attend`, `away` and `cals`, notes on availability, and team and event notices. Publish the complete `database.rules.json` to Live before `index.html`. Upload `privacy.html` too.
   - (ah58) **Rules change**: who scored a match is kept in `scorers`, and an ID can't be freed for someone else. Publish the complete `database.rules.json` to Live before `index.html`.
   - (ah52) **Rules change**: emails are refused in matches, clubs and tournaments. Publish the complete `database.rules.json` to Live before `index.html`. Upload `privacy.html` too.
   - (ah50) **Rules change**: adds `exlinks`, lets people take their email off matches they started, and checks date of birth on public player pages. Publish the complete `database.rules.json` to Live before `index.html`.
   - (ah45) **Rules change**: adds `push`, `asked`, `pushq` and `pushinfo` for phone notifications. Publish the complete `database.rules.json` to Live before `index.html`.
   - (ah20) **Rules change**: adds `prefs/<uid>` (each person's favourites and menu tabs; only they can read or write it). Publish the complete `database.rules.json` to Live before `index.html`.
   - (ah22) **Rules change**: adds `clubs/<c>/hist`. It comes with the complete rules file, but stays empty on Live (see the next line).
   - (ah30) **Never load MKCC's Play-Cricket history on Live** until the ECB and the Cherwell Cricket League have agreed in writing and Ahsan has said so (GDPR and privacy, 26 Dec). The app keeps Club History, the player pages and their tiles shut in every club that a Master hasn't opened on Admin → Old Statistics (ah34), so there is nothing to do. After the release, check that Analytics on Live doesn't list Players, and that Club Analytics (built from matches scored in the app since ah33) has no **Old statistics** button.
   - (ah34, ah35) **Rules change**: new `oldstats` and changed `hist`. Publish the complete `database.rules.json` to Live before `index.html` (it includes ah32's change). Don't open Old Statistics for any club as part of the release.
   - (ah32) **Rules change**: old statistics (`clubs/<c>/hist`) are refused for every club except Ahsan's test area. Since ah34 also allowed in a club a Master has opened. Publish the complete `database.rules.json` to Live before `index.html`.
   - (ah25) **Rules change**: `prefs/<uid>` may also hold `ptiles` (the tiles a player picks for My Profile). Publish the complete `database.rules.json` to Live before `index.html`.
   - (ah26) **Rules change**: `prefs/<uid>` may also hold `htiles` (the tiles a person picks for Home). Publish the complete `database.rules.json` to Live before `index.html`.
   - (ah28) **Rules change**: people must confirm their email before they ask to join or register a club, and club sign-up codes stop working. Publish the complete `database.rules.json` to Live before `index.html`. In the Live Firebase console check Authentication → Templates → Email address verification is on, with a sender name people will recognise. Firebase's own sender went to spam on Dev (26 Dec), so set up **SMTP settings** there (or a club domain) so it comes from a real mailbox.
   - (ah40) **Rules change**: following clubs and players (`follows`, `people`, `players`, `playerpics`), more than one club per login (`members`), and clubs open to followers (`clubIndex`). Publish the complete `database.rules.json` to Live before `index.html`. Every club starts closed: a club admin opens it on Club Profile (**Open to the public** since ah46).
   - (ah47) **Rules change**: reports, blocks, terms and shutting people out (`reports`, `reporters`, `blocks`, `terms`, `banned`). Publish the complete `database.rules.json` to Live before `index.html`.
   - (ah47) **Set the complaints address for Live BEFORE the release PR.** The Pitch Comedians Gmail is for Dev only (Ahsan, 27 Dec): Live needs its own address. Put it between the last quotes in `complaints()` in `index.html`, and between the last quotes in the script at the bottom of `privacy.html`, which goes up as an extra file. Neither shows the Gmail on Live (ah48). Until it is set, the app on Live shows no address and sends people to their club's admins, and Apple and Google both want one.
   - (ah41) **Rules change**: adds `leaving` and lets people delete their own details. Publish the complete `database.rules.json` to Live before `index.html`, or Delete my account stops with an error and deletes nothing. Upload `privacy.html` too (list it in the extra files box).
   - (ai36) **Rules change**: adds `ytnets` (nets streams scheduled in the app). Covered by the same complete `database.rules.json` publish.
   - (ai31) **Rules change**: adds `settings/ytsb` (standby stream Public/Unlisted). Publish the complete `database.rules.json` to Live before `index.html`.
   - (ai29) Nothing to do on Live for the YouTube "ready on the key" change: the scheduler only runs against the Dev database for now. Before Live uses the scheduler, add a Live run of `yt-schedule.yml` (Live database service account secret).
   - (ah50, ah52) **After the release**, once MKCC's data has been moved into its club: sign in as Master. On Admin → Users press **Give profile IDs**, so old matches can show who scored them. Then open Admin → Clear Test Data → **Emails in Public Records**, tap **Look for Emails**, then **Replace Emails with IDs**. It can't be undone. Do the same once on Dev after the merge. Don't press the red Back up and clear button for this.
2. **Press Release to Live** for the new plain version. The 16 icon files are already on Live.
   - (ah43, ah45, ah48) **Extra files needed**: list `sw.js sw-push.js`, always both. With only one of them, neither opening with no signal nor notifications works (scoring through a lost signal still does).
   - (ah37) **Extra files needed**: list `signin-pitch.webp signin-grass.webp signin-ball.webp signin-badge.webp` in the extra files box. Without them signing in still works, but the picture beside it is missing.
3. **Straight away, sign in to the Live app as the Master:**
   - this first sign-in creates the starting roles (v1.31)
   - **Users → "Copy MKCC data into its club space" (one time, ah7). Do this at once.** Until it's done, Live matches, squad, fixtures and cards stay at the old top-level paths and won't show in the new app. The old copy stays in Firebase until deleted by hand later.
4. **Users page:**
   - tap **Share join link** and post it in the club WhatsApp (ah28; there are no club codes any more)
   - press **"Give profile IDs to N users"** (ah9)
   - (ah46) **Club Profile → Open to the public** for Milton Keynes CC, once the club agrees. Until a club is open, people who aren't signed in see "No scores to show yet" on the first page. Do this before sending the app to Apple.
5. **Optional set-up, when convenient:**
   - (ah72) calendar links and team or event notices need the sender from ah72 or later, with the extra setting `PUBLIC_URL` (`docs/NOTIFICATIONS.md`). Without it, Events offers the calendar file only
   - (ah45) the Live notification sender: a second Cloudflare Worker with Live's key, steps in `docs/NOTIFICATIONS.md`. Until then the app simply doesn't offer notifications
   - (ah42) **Sign in with Google**: in the Live Firebase console, Authentication → Sign-in method → add **Google**, choose a support email, save. Then Authentication → Settings → Authorised domains → add `yesisa2cc-create.github.io`. The button appears by itself. Until then only email shows.
   - (ah42) **Sign in with Apple, later**: built but hidden. It needs a paid Apple Developer account, then Apple's details in Firebase (Authentication → Sign-in method → Apple) and the same authorised domain. The button then appears by itself. Do it on Dev first.
   - Admin → **Membership** fees (ai9)
   - **Club profile** to 100% (ah10)
   - give a treasurer role the **Membership** permission (ai9)
   - give a safeguarding officer the **Juniors** permission (ah11)
6. **PRISM:** switch the overlay web widgets to the Live **Channel 2** links (phones default to Channel 2 from ai11).
7. **Check Live from a phone:** scorer, supporters' page (`/cricket/live`), an overlay preview, and that old matches show under All matches.

**YouTube scheduler (ai17): decide before Live uses it.** The scheduler (`.github/workflows/yt-schedule.yml`) runs on cricket-dev and reads the **Dev** database, posting to the real Pitch Comedians channel. Release to Live copies only `index.html`, so Live fixtures set to "Schedule on YouTube" won't get streams until we point the scheduler at the Live database too: add a `FIREBASE_SERVICE_ACCOUNT_LIVE` secret and a Live step in that workflow (with Live's database address and `SITE_URL=https://yesisa2cc-create.github.io/cricket`). Until then, schedule real matches from Dev or by hand. Don't schedule the same match from both, or it appears twice on YouTube.

**How to read the "Install" lines**
- **Rules: yes** – publish the complete `database.rules.json` for that version in Firebase **before** uploading `index.html`. If the rules go second, pages get stuck loading, and from v1.31 the Master can be locked out.
- **Files** – what to upload to the top level of the repo. `config.js` and the `live/` folder are never replaced.

---

## v1.32.1 – 16 Dec 2026 (Dev)
**What's new**
- iPhone "Add to Home Screen" now always picks the right icon colour and name for the address it was added from.

**Install:** Rules: no (same as v1.32). Files: `index.html`.

## v1.32 – 16 Dec 2026 (Dev)
**What's new**
- **One scorer per match.** The phone that starts a match is the scorer. Other phones watch it live and read-only, with a **Take over scoring** button for when a scorer swaps phones or their phone dies. Two phones can no longer overwrite each other's balls.
- **Channel in use warning.** Starting a match on a channel that is already streaming an unfinished match shows who is on it, and needs a second tap to take over.
- **Sign up with a club code.** New users choose "A club player" and type the club code to get in straight away as a Player. Anyone else waits for an admin. The Master and Admins set the code on the Users page.
- **Coloured home-screen icons:** Live scorer blue, Live audience green, Dev scorer red, Dev audience yellow, each with its own name.
- The red error bar no longer shows harmless "Script error." messages, for example when tapping the browser's Share button.

**Install:** Rules: **yes**. Files: `index.html` + 16 icon files (`icon-32/180/192/512-blue/green/red/yellow.png`). Afterwards, set a club code on the Users page.

## v1.31 – 10 Dec 2026 (Dev)
**What's new**
- **Roles and permissions page** (Users → Roles and permissions). Create your own roles, for example Scorer or Treasurer, and tick what each one can do. There are 11 features: score, stream, squad, fixtures, sponsors/logos/sounds, settings, see fines, edit fines, anyone's availability, users and roles, and clear test data.
- The database enforces the same ticks.
- The Master always has everything. Only the Master can change roles that manage users.

**Install:** Rules: **yes**. Files: `index.html`. Then sign in once as the Master, which creates the starting roles.

## v1.30 – 10 Dec 2026 (Dev)
**What's new**
- Four roles:
  - **Master**: one login, full control, manages Admins.
  - **Admin**: everything, plus approving users and setting their roles.
  - **Captain**: everything except users.
  - **Player**: scores and streams, sees everything, sets only their own availability.
- The Users page is grouped by role.

**Install:** Rules: **yes**. Files: `index.html`.

## v1.29 – 10 Dec 2026 (Dev)
**What's new**
- **Availability tab.** Each player answers Yes, No, Yes (H) or Back-up for every fixture. **This week** shows who is available, with counts and who hasn't replied.
- **Playing XI picker** puts available players first.
- **Fines.** A **Fines** button on every match report adds £ fines with a reason. The club **Fines** tab shows fined, paid and owed per player, with Mark paid, a WhatsApp report and a spreadsheet download.
- **Player logins** can be linked to their squad name.

**Install:** Rules: **yes**. Files: `index.html`.

## v1.28.1 – 8 Dec 2026 (Dev)
**What's new**
- Player insights: a **Find a player** dropdown listing the whole club, grouped by team. Compare uses the same list.

**Install:** Rules: no. Files: `index.html`.

## v1.28 – 8 Dec 2026 (Dev)
**What's new**
- **Player insights** (Analysis → Players): form chart, batting and bowling figures, runs by position and phase, how they get out, scoring pattern, wickets by phase and type, fielding.
- **Compare two players.**
- New matches remember which squad member each player is, so stats follow the person even if the name is typed differently.

**Install:** Rules: no. Files: `index.html`.

## v1.27.3 – 16 Dec 2026 (Live)
**What's new**
- The home-screen icon colour (blue scorer, green audience) is set as the page loads, so iPhones pick it up.

**Install:** Rules: no. Files: `index.html` (the icon files come from v1.27.2).

## v1.27.2 – 16 Dec 2026 (Live)
**What's new**
- Coloured home-screen icons on Live: blue for the scorer app, green for the supporters' page.

**Install:** Rules: no. Files: `index.html` + 16 icon files.

## v1.27.1 – 16 Dec 2026 (Live)
**What's new**
- The red error bar ignores harmless "Script error." messages from the browser's Share menu.

**Install:** Rules: no. Files: `index.html`.

## v1.27 – 8 Dec 2026 (Live)
**What's new**
- **Clear test data** (Master only). It downloads a backup, then removes test matches, nets, opposition squads and members outside the 1st and 2nd XI, ready for the season.
- A red **DEV** strip appears on the Dev site.

**Install:** Rules: no. Files: `index.html`.

## v1.26.1 – 8 Dec 2026
**What's new**
- A YouTube link per match, on the New match form or the Score screen, for the supporters' page and highlights.
- A short supporters' link: `/live`.

**Install:** Rules: no. Files: `index.html` + `live/index.html` (first time only).

## v1.26 – 8 Dec 2026
**What's new**
- Commentary on/off and Crowd on/off buttons while scoring matches and nets.

**Install:** Rules: no. Files: `index.html`.

## v1.25.1 – 8 Dec 2026
**What's new**
- The supporters' page shows the Pitch Comedians logo and club logos.

**Install:** Rules: no. Files: `index.html`.

## v1.25 – 8 Dec 2026
**What's new**
- **Supporters' live score page** (`?watch=1`). No sign-in needed. It shows both channels live, scorecard, ball-by-ball summary and match story, highlights and recent results.
- Supporters get a **Watch on YouTube** button, plus **Watch here**.

**Install:** Rules: no. Files: `index.html`.

## v1.24.3 – 7 Dec 2026
**What's new**
- Fixed Start scoring doing nothing for some club names.

**Install:** Rules: no. Files: `index.html`.

## v1.24.2 – 7 Dec 2026
**What's new**
- A red error bar shows on screen if something breaks, so testers can screenshot it.

**Install:** Rules: no. Files: `index.html`.

## v1.24.1 – 7 Dec 2026
**What's new**
- Fixed Start match doing nothing after signing in.

**Install:** Rules: no. Files: `index.html`.

## v1.24 – 7 Dec 2026
**What's new**
- **Two live channels.** The 1st XI and 2nd XI can stream at the same time, each with its own overlay link.
- **User accounts.** People create an account and the Master approves it. Scorers are signed out when the app closes unless they tick "Keep me signed in".

**Install:** Rules: **yes**. Files: `index.html`.

## v1.23 – 7 Dec 2026 (base version for end-to-end testing)
**What's new**
- A written **match story** in the match report, built from the ball-by-ball record, with a Reword button.

**Install:** Rules: no. Files: `index.html`.

## v1.21–v1.22 – 7 Dec 2026
**What's new**
- The app is renamed **Pitch Comedians Pavilion**.
- **Match report for WhatsApp**: player of the match, captain's notes, scorecard and YouTube link.
- Picking batters or bowlers updates the stream straight away.

**Install:** Rules: no. Files: `index.html`.

## v1.20 – 7 Dec 2026
**What's new**
- **Pre-match intro** on the stream: the logo animation, then home v away with club logos.

**Install:** Rules: no. Files: `index.html` + `intro-logo.webp`.

## v1.19 – 7 Dec 2026
**What's new**
- **Free hit** choice on every no-ball, with a FREE HIT banner on the scoring screen and the stream.
- Stream scorecards can follow the app colours.

**Install:** Rules: no. Files: `index.html`.

## v1.18 – 7 Dec 2026
**What's new**
- **App colours.** Pick the top bar and background colours; text switches between black and white automatically.

**Install:** Rules: no. Files: `index.html`.

## v1.17 – 7 Dec 2026
**What's new**
- Big UI update:
  - batter menu (On strike, Retire, Change name)
  - Cricinfo-style Live Score with Scorecard and Highlights tabs, and Scoring mode
  - club logos, duck icons
  - dismissal card on the stream, unknown fielder with editing later
  - scorecard, drinks and summary boards on the stream

**Install:** Rules: **yes** (logos read rule). Files: `index.html`.

## v1.14–v1.16 – Dec 2026
**What's new**
- **Analysis tab** for the Cherwell League: league table with threat levels, an analyst report per opponent, last and this season.
- Divisions are detected automatically, with auto refresh.

**Install:** Rules: **yes** (league). Files: `index.html`.

## v1.13–v1.13.3 – 4 Dec 2026
**What's new**
- **Player career cards** on the stream: photo, style, career stats and optional starting figures.

**Install:** Rules: **yes** (cards). Files: `index.html`.

## v1.12 – 4 Dec 2026
**What's new**
- **Sponsors:** corner logos and timed offer banners on the stream.

**Install:** Rules: **yes** (sponsors). Files: `index.html`.

## v1.11 – 4 Dec 2026
**What's new**
- **Highlights** for any match, or for one player across matches. Times link to YouTube.

**Install:** Rules: no. Files: `index.html`.

## v1.10–v1.10.4 – 4 Dec 2026
**What's new**
- **Nets mode** with its own overlay, timer and end-of-session summary.
- Recorded clips for singles, twos and threes.

**Install:** Rules: **yes** (nets). Files: `index.html`.

## v1.9–v1.9.4 – 3 Dec 2026
**What's new**
- **Fixtures tab**, **Club squad** with captain and vice-captain, **Playing XI picker**, and a Play-Cricket link per match.
- Tighter database security.

**Install:** Rules: **yes**. Files: `index.html`.

## v1.8 – 3 Dec 2026
**What's new**
- **Follow Play-Cricket**: reads the score from Play-Cricket through the club's relay.

**Install:** Rules: no. Files: `index.html`, plus the Cloudflare relay (one-off).

## v1.0–v1.7 – Nov–Dec 2026
**What's new**
- First builds:
  - ball-by-ball scoring with undo, match setup, scorecard, results and DLS
  - Firebase sign-in, GitHub Pages hosting
  - stream overlay with 4/6/wicket pop-ups
  - highlights markers, automated commentary, the Sound studio and crowd noise

Early version-by-version detail wasn't recorded; this list is rebuilt from the project tracker.

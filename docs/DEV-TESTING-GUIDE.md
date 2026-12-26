# Pitch Comedians Pavilion: developer guide (how we build, test and release)

For Aamir, Ahsan, Hassan and Muhammad, and for each of your Claudes. Written 21 Dec 2026 (1.32.1-ai35). Read this before you start a change. It also records what we already decided and why, so we don't go round the same questions again.

## 1. The four places the app lives

| Place | Address | Database | Who changes it, and how |
|---|---|---|---|
| **Your preview** | `https://yesisa2cc-create.github.io/cricket-dev/p/<initials>/` (`ai`, `ah`, `hk`, `ma`; list of all: `/cricket-dev/p/`) | Dev database, **your own test area** (`test-<initials>`) | You, by pushing your branch. Updates a few minutes after each push. |
| **Dev site** | `https://yesisa2cc-create.github.io/cricket-dev/` | Dev database, the **Dev club** (`mkcc`) | Anyone, but **only by a merged pull request** with green checks. |
| **Live** | `https://yesisa2cc-create.github.io/cricket/` | Live database | Only via the **Release to Live** button (any of us, as Masters). |
| **YouTube** | Pitch Comedians channel | – | The scheduler (from the Dev club only) and PRISM. Real channel, even when testing. |

The purple **PREVIEW** strip at the bottom means you're on a preview. The red **DEV** strip means you're on the Dev site. No strip means Live.

## 2. Your normal day, step by step

1. **Start from the latest `main`.** Your Claude does this: `git pull` on `main`, then a branch named with your initials: `feature/ah-new-thing`, `fix/hk-nets-timer` or `docs/ma-guide`.
2. **Build the change** (one feature or fix per branch) and **push** the branch.
3. **Test on your preview**, `/p/<initials>/`, from your phone. The first time, open the preview's **Home** and tap **Set up my test area** (see section 3).
4. **Open a pull request** into `main`. Its title ends with your version, e.g. `Nets timer fix (1.32.1-hk1)`. Version rules are in `CLAUDE.md`, rule 7.
5. **Wait for the PR check** (about 20 minutes). It runs every test and the version and help checks.
   - **Red cross:** GitHub won't let you merge. Fix it on your branch and push again.
   - **"This branch is out of date":** someone merged before you. Press **Update branch**; the checks run again against the new `main`; then merge.
6. **Merge** once it's green. The Dev site updates in a few minutes. Check it from a phone.
7. **Tracker and Drive.** Add your tracker row (append, never overwrite) and your release note and `index.html` in RELEASE-HISTORY, as `CLAUDE.md` step 6 says.
8. **Release to Live**, when the Team agrees, using the **Release to Live** button only (`CLAUDE.md`, *Release to Live*).

## 3. Your test area (only on your preview)

Each preview works in its own **test area**: a separate copy of the Dev club inside the Dev database.

- **Set up my test area** (on the preview's Home): copies the Dev club's squad, fixtures, logos, sponsors, sounds, career cards, roles, saved squads, league data, public club page, relay, DLS and membership fee settings into your area.
- **Reset my test area**: tap twice. It copies the Dev data again and **clears** your area's matches, nets, live channels, fines, availability, membership payments and tournaments.
- **Add Made-up Matches** (since 1.32.1-ah36, once the area is set up): puts in 24 finished matches over the last three seasons, 1st XI, 2nd XI, Under 15s and Under 13s, with 28 invented squad members. Use it to check Club Analytics, App Match Insights and scorecards. **See Club Analytics** opens the page on the app's own matches. **Remove Made-up Matches** takes out only what it added; a Reset clears it too. Ids start with `demo-`.
- **Never copied:** matches, nets, live channels, user accounts, player profiles, juniors, membership payments, fines, availability, private club contacts, the club join code and YouTube records. Personal data stays where it is, and your test area starts clean.
- **Never written:** the Dev club itself. Setting up and resetting only **read** it.
- Matches you score, nets you run, overlays and live channels in your test area **never show on the Dev site or anyone else's preview**.
- **Overlay links you copy from your preview's Stream page point to your test area** (they carry `?club=test-<initials>`). Use those in PRISM when you test overlays from a preview.
- Only a **Master** can set up or reset. All four of us are Masters, because we share the login.

## 4. What you can and can't do

**You can:**
- push as many branches as you like with your initials, and test them on your preview;
- set up or reset your own test area whenever you want;
- score, run nets, try overlays and break things in your test area;
- merge your PR into `main` once its check is green and the branch is up to date;
- import fixtures (league or CSV) in your test area to try it out;
- release to Live with the Release to Live button, once the Team agrees.

**You can't, or mustn't:**
- **push straight to `main`.** GitHub refuses it, even for us.
- **merge on a red or unfinished check.** GitHub refuses that too.
- **edit `config.js` or `live/index.html`** (`CLAUDE.md` rules 1 and 2). The PR check refuses it.
- **test against Live**, or copy Live data anywhere.
- **put the YouTube stream key, a password or a token** in code, docs, commits or a Claude chat.
- **change the relay** (Cloudflare Worker) without agreeing it with the Team.
- **scrape Play-Cricket or NV Play player pages.**
- **add the FIFA section back**: it was removed at Aamir's request.
- **use PRISM's YouTube sign-in.** Always use the stream key (RTMP) destination.

## 5. Things to know about YouTube and PRISM (even when testing)

- **Two stream keys, one phone each:** **MKCC 2s** for Channel 2 (2nd XI and nets) and **MKCC 1s** for Channel 1 (1st XI). Two phones on the same key break both streams.
- **A YouTube stream is always waiting on each key.** It starts by itself when PRISM goes live and survives drop-outs. It ends after 90 minutes with no video, and a new one is put in its place.
- **Testing from a preview still goes out on the real Pitch Comedians channel**, using the same keys. Your test area keeps the *overlay* separate, not the YouTube stream. So before testing PRISM, say so in the group, use the right key, and keep the standby **Unlisted**.
- **PRISM checklist:** destination = **Custom RTMP** (`rtmp://a.rtmp.youtube.com/live2` + the key); web widget = the overlay link for your channel; when the widget loads, the tag at the top must say the channel you expect (`DEV · CH2` …). A logo in the middle and no score means the widget has the wrong channel's link.
- **"Live streaming is restricted" / "No channel information"** in PRISM means it's using a YouTube sign-in. Switch to the stream key destination.

## 6. Limits we know about

- **Rules changes:** Firebase rules belong to the whole Dev database, so a branch that changes `database.rules.json` can only be fully tested **after** it's merged (Dev rules publish automatically on merge). Test the app side on your preview; the PR check tests the rules with `tests/rulecheck.js`.
- **The YouTube scheduler only works on the Dev club.** Fixtures in your test area never create YouTube streams. To test scheduling, use the Dev site after merging.
- **GitHub runs the scheduler about once an hour**, not every 10 minutes, whatever the schedule says.
- **Previews show your newest branch only.** Push to the branch you want to see last.
- **A branch made before 21 Dec (before 1.32.1-ai35) has no test area code.** Its preview still uses the Dev club, so start a new branch from the latest `main`.
- **League import only reads the Cherwell League site.** For other leagues it says "Web import failed" and you use the CSV.

## 7. What we decided, and why (so we don't ask again)

| Question | Options we looked at | What we chose, and why |
|---|---|---|
| How can each of us test without disturbing the others? | (a) everyone tests on the Dev site; (b) a branch each; (c) a branch each plus a preview site each | **(c)**: your own branch builds your own preview automatically. Nothing reaches the Dev site until it's merged. |
| How do we stop a broken change reaching Dev? | (a) trust each other to check; (b) GitHub branch protection | **(b)**: `main` is protected. No direct pushes; merge only when the PR check is green and the branch is up to date. No approvals, because we share one GitHub login and couldn't approve our own PRs. |
| Can test data be kept apart? | (a) one shared Dev database (tests clash); (b) a test area per developer inside the Dev database; (c) a separate Firebase project each | **(b)**: no new projects or logins, and nothing changes on Dev or Live. Each preview gets its own copy of the Dev club. (c) would be four times the admin (projects, sign-ins, rules, settings) for little extra. The one thing (b) can't separate is Firebase rules, which belong to the whole database. |
| Who can release to Live? | (a) anyone with a button; (b) Masters only | **(b)** in practice: Live only changes via the Release to Live button, and all four of us are Masters on the shared login. |
| Why did the 20 Dec nets stream stop after 3 minutes? | – | It was made with "end when the video stops". A short PRISM drop-out ended it for good. Now every stream we make has **auto-start on and auto-stop off**, and a fresh stream always waits on each key. Never switch auto-stop on. |
| Why two stream keys? | (a) one key; (b) one key per channel | **(b)**: a key takes one phone at a time, and two matches on the same Saturday need two phones. |
| PRISM sign-in or stream key? | (a) PRISM's YouTube sign-in; (b) stream key (RTMP) | **(b)**: the sign-in landed on the wrong YouTube account (no live access). The stream key always goes to the right channel. |
| Nets / standby streams: public or unlisted? | (a) always public; (b) always unlisted; (c) a switch | **(c)**: Make public / Make unlisted in the YouTube box, per channel. It takes effect at the next check (about an hour), or straight away in YouTube Studio. |
| How do we load fixtures? | (a) read the league site; (b) upload a spreadsheet | **Both**: *Import from league* (Cherwell League site) and *Upload CSV* (template provided; save from Excel as CSV, since the app can't read `.xlsx` without extra libraries). Both show a check list first, update rather than duplicate, and never delete. |
| What if another club's league site can't be read? | (a) fall back to MKCC's details; (b) say so | **(b)**: other clubs never get MKCC's details. Unreadable sites say "Web import failed. Please upload via CSV import". |
| FIFA game nights? | – | Removed at Aamir's request (1.32.1-ai26). Don't add it back unless the Team asks. |

## 8. Quick fixes

| You see | Do this |
|---|---|
| My preview didn't change | Wait 3 to 5 minutes after pushing, then reload. Check `/cricket-dev/p/` shows your newest branch. |
| Preview shows "No preview for … yet" | Your branch name needs your initials: `feature/<initials>-…`, `fix/<initials>-…` or `docs/<initials>-…`. |
| PR says "out of date" | Press **Update branch**, wait for green, merge. |
| PR check red | Open the check's log. Usually it's the title version, the footer, the changelog, the `HELP_NEW` line, or a test. Fix and push. |
| Test area card says "Only a Master…" | Sign in with the shared Master login. |
| Test area feels messy | **Reset my test area** (tap twice). |
| Overlay shows only the logo | The PRISM widget has the other channel's link, or nothing has started on that channel. Check the tag and start nets or a match on that channel. |
| YouTube didn't go live | Check PRISM uses the **stream key** and the **right key** for your channel. Look at the YouTube box on the Stream page. |

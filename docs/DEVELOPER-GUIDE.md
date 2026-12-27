# Developer guide – Pitch Comedians Pavilion

For anyone adding to the app, with or without Claude. `CLAUDE.md` in the top folder has the rules and the code map. This guide covers setup, the workflow and releases.

## 1. What you need

The app is run by four Masters who share the same GitHub (`yesisa2cc-create`), Firebase and Google Drive (Pitch Comedians) logins: Aamir Iqbal (`ai`), Ahsan Rana (`ah`), Hassan Kyanai (`hk`) and Muhammad Ali (`ma`). See **Team** in `CLAUDE.md`.

- The shared GitHub login, and the Dev app: https://yesisa2cc-create.github.io/cricket-dev/
- To run the tests: Python 3.10+, `pip install playwright`, then `playwright install chromium`.
- Optional: Claude, connected to GitHub, Google Drive and Google Sheets with the shared accounts. Start each chat with the starter prompt from the Team guide.

You don't need Firebase keys. The tests use a fake database, Dev rules publish themselves through GitHub, and the Dev site uses `mkcc-dev`.

## 2. Getting the code

```bash
git clone https://github.com/yesisa2cc-create/cricket-dev.git
cd cricket-dev
git checkout -b feature/my-change
```

To try the app locally, open `tests/_build/index.html` after running `python3 tests/build_test_page.py`. It runs fully offline on the fake database, signed in as master. Opening `index.html` directly won't work, because it needs a real `config.js` and sign-in.

## 3. Working with Claude

Claude reads `CLAUDE.md` automatically in Claude Code. In other tools, attach or paste it first.

A good request looks like this:

> Read CLAUDE.md. On branch feature/wagon-wheel, add a wagon wheel to the player insights page using the shot direction we already store (if we don't, tell me first). Keep to the existing patterns, give it the next contributor version number and add a changelog entry under it, write tests/test_wagon_wheel.py, run tests/run_all.sh and show me the screenshots.

Ask Claude to:

- explain its plan before big changes
- tell you if a Firebase rules change is needed, and write the **complete** rules file
- run the tests and look at the screenshots before saying it's done

Check its work. Read the diff, run the tests yourself, and try it on your phone after merge.

## 4. Making a change

1. **Small and focused.** One feature or fix per branch.
2. **Follow the patterns** in `CLAUDE.md`: hash routes, `rXxx()` render functions, `data-a` buttons with a `case` in the click handler, events through `push()`.
3. **Don't break old data.** Matches already saved must still open, score and show in highlights and insights. New fields must be optional.
4. **Check the three modes** if you touch shared code: the normal app, `?ov=1` (overlay) and `?watch=1` (supporters).
5. **Version numbers (every PR gets one).** Live releases use plain numbers (`1.33`, `1.33.1`); builds never do. Every PR uses the plain version it is built on, plus the author's initials (`ai`, `ah`, `hk`, `ma`) and a running count: `1.32.1-ah1`, `1.32.1-ah2`. The PR title ends with it in brackets, and commit messages start with the initials (`[ah] …`). Before picking one, check the footer on `main`, the changelog and the open PRs, and take the next unused count. Every existing file the PR overwrites carries that number: the `index.html` footer (`Version 1.32.1-ah2`), the first line of `database.rules.json` (`/* ... Firebase rules · Version 1.32.1-ah1 */`) and a changelog entry under that number. New files are listed in the changelog entry.
6. **Test:** `python3 tests/ci_check.py` (or `bash tests/run_all.sh`). Every test must end with page errors `[]`. Add a test for your feature.
7. **Commit and push**, then open a pull request into `main`. The **PR check** runs by itself; don't merge on a red cross.

### Pull request checklist

- [ ] What changed, in plain words
- [ ] Version number set (`<base>-<initials><count>`, next unused) in the footer, the rules header if the rules changed, and the changelog
- [ ] Tests pass; new test added
- [ ] Screenshots attached (phone width)
- [ ] Firebase rules change? If yes, the complete new `database.rules.json` is in the PR
- [ ] No change to `config.js` or `live/index.html`

## 5. Merge and release (any Master)

1. Merge the PR into `main` once the PR check is green. If the rules changed, **Publish Dev rules** sends them to mkcc-dev by itself (green tick under Actions).
2. Wait about a minute, then test on the Dev site from a phone (hard refresh; GitHub can cache for up to 10 minutes).
3. Release with the **Release to Live** button: see **Release to Live** in `CLAUDE.md`. In short: a release PR sets the plain number and adds it to the drop-down; publish Live rules by hand if they changed; then Actions → Release to Live → pick the version → Run.
4. Roll back by running **Release to Live** again with the previous version.

## 6. Firebase rules

`database.rules.json` in this repo is the current complete set, with the master email shown as `your.email@example.com` in five places. The first line, `/* ... Version ... */`, says which version last changed the rules. The Firebase console won't publish with that line, so when publishing by hand (Live), delete it and swap in the real email. Dev rules are published automatically. Rules go in **before** the `index.html` that needs them, otherwise pages get stuck loading ("permission denied"). A missing read rule is the most common cause of a blank or stuck page.

## 7. Branch protection (one-off)

On cricket-dev: Settings → Branches → Add rule for `main`:

- Require a pull request before merging, with 0 approvals (everyone uses the same GitHub login, so nobody can approve their own PR)
- Require status checks to pass: **check** (from PR check)

On the Live `cricket` repo, changes go through the **Release to Live** button only.

## 8. Troubleshooting

| Symptom | Likely cause |
|---|---|
| Red error bar at the bottom | A JavaScript error. It shows the message and line; fix that line |
| Page stuck on "Checking your access…" or "Loading…" | A Firebase read rule is missing for a path the page reads |
| "Waiting for approval" for master | The master email is missing from one of the five places in the rules |
| Change not showing on the site | GitHub Pages cache. Wait, then hard refresh |
| Overlay works in a browser but not in PRISM | PRISM caches the widget. Remove and re-add the web widget |
| Test can't find Chrome | Set `CHROME=/path/to/chrome`, or delete `executable_path=CHROME` in the test |

## If a phone app is built (parked)

`index.html` is ready to run inside Capacitor 9 (1.32.1-ah44). The app needs the plugins `@capacitor/share` and `@capacitor/filesystem`, and the right `config.js` packed in (`APP_ENV='dev'` for test versions). The site it points to must already have 1.32.1-ah44 or newer, for `?ytplay=`. Check on real phones: a shared link opens for someone else, a clip plays after a ball, **Watch here** plays, and a CSV can be saved and sent.

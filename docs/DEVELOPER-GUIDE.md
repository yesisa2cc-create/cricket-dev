# Developer guide – Pitch Comedians Pavilion

For anyone adding to the app, with or without Claude. `CLAUDE.md` in the top folder has the rules and the code map. This guide covers setup, the workflow and releases.

## 1. What you need

- A GitHub account. Send your username to Aamir. He adds you to **cricket-dev** only.
- An account on the Dev app. Open https://yesisa2cc-create.github.io/cricket-dev/, tap **Create account**, and wait for Aamir to approve you.
- To run the tests: Python 3.10+, `pip install playwright`, then `playwright install chromium`.
- Optional: Claude (Claude Code, or the Claude app with this repo attached).

You don't need Firebase access. The tests use a fake database, and the Dev site uses `mkcc-dev`.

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
5. **Version numbers (every PR gets one).** Aamir's releases use plain numbers (`1.33`, `1.33.1`); nobody else uses plain numbers. A contributor's PR uses the plain version it is built on, plus their initials and a running count: `1.32.1-ah1`, `1.32.1-ah2` (Ahsan); another contributor uses their own initials. Before picking one, check the footer on `main`, the changelog and the open PRs, and take the next unused count. Every existing file the PR overwrites carries that number: the `index.html` footer (`Version 1.32.1-ah2`), the first line of `database.rules.json` (`/* ... Firebase rules · Version 1.32.1-ah1 */`) and a changelog entry under that number. New files are listed in the changelog entry.
6. **Test:** `bash tests/run_all.sh`. Every test's last line must be `[]`. Add a test for your feature.
7. **Commit and push**, then open a pull request into `main`.

### Pull request checklist

- [ ] What changed, in plain words
- [ ] Version number set (`<base>-<initials><count>`, next unused) in the footer, the rules header if the rules changed, and the changelog
- [ ] Tests pass; new test added
- [ ] Screenshots attached (phone width)
- [ ] Firebase rules change? If yes, the complete new `database.rules.json` is in the PR
- [ ] No change to `config.js` or `live/index.html`

## 5. Review and release (Aamir)

1. Review the PR and merge it into `main` on cricket-dev.
2. If the rules changed, publish the complete rules on **mkcc-dev** first.
3. Wait about a minute, then test on the Dev site (hard refresh; GitHub can cache for up to 10 minutes).
4. When happy, release to Live:
   - publish the same rules on the Live Firebase project (if they changed), with the master email in all five places
   - upload **only** `index.html` (plus any new asset files) to the top level of the `cricket` repo
   - never copy `config.js`, and never upload into the `live/` folder by mistake
5. Set the version: the next plain number, in the footer `Version 1.xx` and (if the rules changed) the first line of `database.rules.json`. Move the Contributor builds entries under the new version in `CHANGELOG.md`, and add a plain entry, including the Install line, to `RELEASE-NOTES.md`.
6. Tag it: GitHub → Releases → Draft a new release → tag `v1.xx`, paste the release notes. Rolling back means re-uploading the `index.html` from the previous tag.

## 6. Firebase rules

`database.rules.json` in this repo is the current complete set, with the master email shown as `your.email@example.com` in five places. Aamir swaps in the real email when publishing. The first line, `/* ... Version ... */`, says which version last changed the rules; Firebase accepts it as a comment, so paste the whole file. Rules go in **before** the `index.html` that needs them, otherwise pages get stuck loading ("permission denied"). A missing read rule is the most common cause of a blank or stuck page.

## 7. Branch protection (one-off, Aamir)

On cricket-dev: Settings → Branches → Add rule for `main`:

- Require a pull request before merging (1 approval)
- Do not allow bypassing (optional; leave it off if Aamir wants to push hot-fixes himself)

Contributors are added under Settings → Collaborators with **Write** access, on cricket-dev only. The Live `cricket` repo stays Aamir-only.

## 8. Troubleshooting

| Symptom | Likely cause |
|---|---|
| Red error bar at the bottom | A JavaScript error. It shows the message and line; fix that line |
| Page stuck on "Checking your access…" or "Loading…" | A Firebase read rule is missing for a path the page reads |
| "Waiting for approval" for master | The master email is missing from one of the five places in the rules |
| Change not showing on the site | GitHub Pages cache. Wait, then hard refresh |
| Overlay works in a browser but not in PRISM | PRISM caches the widget. Remove and re-add the web widget |
| Test can't find Chrome | Set `CHROME=/path/to/chrome`, or delete `executable_path=CHROME` in the test |

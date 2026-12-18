# Developers' pack – Pitch Comedians Pavilion

This pack goes in the **cricket-dev** repo, at the top level next to `index.html`. It holds no app code, so uploading it can't break anything.

| File | For |
|---|---|
| `CLAUDE.md` | Read first. The rules, the code map, the data model, and how to work. Claude Code reads it automatically. |
| `docs/DEVELOPER-GUIDE.md` | Setup, using Claude, pull request checklist, release and rollback steps |
| `docs/RELEASE-NOTES.md` | Every version in plain words, and what each one needs installing |
| `docs/CHANGELOG.md` | Every version, technical detail. New work goes under **Contributor builds**, with its own version number |
| `database.rules.json` | The current complete Firebase rules (master email shown as `your.email@example.com`) |
| `tests/` | Browser tests on a fake database (`bash tests/run_all.sh`), plus a rules checker (`node tests/rulecheck.js database.rules.json`) |

Current versions: **Live 1.27.3**, **Dev 1.32.1**.

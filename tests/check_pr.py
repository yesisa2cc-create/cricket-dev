#!/usr/bin/env python3
"""Checks a pull request follows the CLAUDE.md rules on files and version numbers.

Usage:  python3 tests/check_pr.py "<PR title>" <base ref> [file with other open PR titles]
Run from the repo root. Exits 1 with ::error lines if anything is wrong.
"""
import re, subprocess, sys

INITIALS = ('ai', 'ah', 'hk', 'ma')
title, base = sys.argv[1], sys.argv[2]
others = open(sys.argv[3]).read().splitlines() if len(sys.argv) > 3 else []
errors = []

def git(*a):
    return subprocess.run(['git', *a], capture_output=True, text=True).stdout

def show(ref, path):
    return git('show', '%s:%s' % (ref, path))

changed = [f for f in git('diff', '--name-only', base + '...HEAD').splitlines() if f]
print('Files changed:', ', '.join(changed) or 'none')

# 1. Files nobody may change
for f in ('config.js', 'live/index.html'):
    if f in changed:
        errors.append('%s must never be changed (CLAUDE.md hard rules 1 and 2).' % f)

# 2. The version in the title
m = re.search(r'\(([0-9][^()]*)\)\s*$', title)
if not m:
    errors.append('The PR title must end with the version in brackets, e.g. "... (1.32.1-ah10)".')
    ver = None
else:
    ver = m.group(1).strip()
    print('Version:', ver)
    build = re.fullmatch(r'\d+\.\d+(\.\d+)?-(%s)\d+' % '|'.join(INITIALS), ver)
    plain = re.fullmatch(r'\d+\.\d+(\.\d+)?', ver)
    if not (build or plain):
        errors.append('Version "%s" must be <plain>-<initials><count> with initials %s, '
                      'or a plain number for a release.' % (ver, '/'.join(INITIALS)))
    if plain and not title.lower().startswith('release'):
        errors.append('Plain numbers (%s) are for Live releases only; the title must start with "Release".' % ver)

if ver:
    esc = re.escape(ver)
    # 3. Not already used on main or by another open PR
    if re.search(r'\*\*v%s\b' % esc, show(base, 'docs/CHANGELOG.md')) or \
       re.search(r'^## %s\s*$' % esc, show(base, 'docs/CHANGELOG.md'), re.M):
        errors.append('Version %s is already in docs/CHANGELOG.md on main. Take the next unused count.' % ver)
    for o in others:
        if re.search(r'\(%s\)\s*$' % esc, o):
            errors.append('Another open PR already uses %s: "%s".' % (ver, o))
    # 4. Changelog entry
    cl = open('docs/CHANGELOG.md').read() if 'docs/CHANGELOG.md' in changed else ''
    if not re.search(r'(\*\*v%s\b|^## %s\s*$)' % (esc, esc), cl, re.M):
        errors.append('docs/CHANGELOG.md needs an entry for %s.' % ver)
    # 5. Footer and rules header
    if 'index.html' in changed and ('Version %s ' % ver) not in open('index.html').read():
        errors.append('index.html changed, so its footer must say "Version %s".' % ver)
    if 'database.rules.json' in changed:
        first = open('database.rules.json').readline()
        if not re.search(r'Version %s\b' % esc, first):
            errors.append('database.rules.json changed, so its first line must say "Version %s".' % ver)
    # 6. Help page: every build that changes index.html adds a "What's new" line with its version (CLAUDE.md "Help page")
    if 'index.html' in changed and not plain and ("{v:'%s'" % ver) not in open('index.html').read():
        errors.append("index.html changed, so add a line for %s at the top of HELP_NEW (the Help page's What's new) "
                      "and update any Help FAQs your change affects." % ver)
    # 7. A release must be in the "Release to Live" drop-down
    if plain:
        wf = open('.github/workflows/release-to-live.yml').read()
        if not re.search(r'^\s*-\s*"%s"\s*$' % esc, wf, re.M):
            errors.append('Add "%s" to the version options in .github/workflows/release-to-live.yml.' % ver)

for e in errors:
    print('::error::' + e)
print('PR check: %s' % ('FAILED' if errors else 'OK'))
sys.exit(1 if errors else 0)

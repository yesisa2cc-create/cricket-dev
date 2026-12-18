#!/usr/bin/env python3
"""Runs every tests/test_*.py and decides pass/fail, for the pull request check.

A test fails if it exits with an error, prints "FAILED:" with anything other than
"none", or prints a page-errors list that isn't empty (the last line that is just
[...] or "page errors [...]"). A failed test is tried once more, because a couple of the
browser tests are sensitive to timing.
Usage:  python3 tests/ci_check.py
"""
import glob, os, re, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
os.chdir(HERE)

def run(t):
    p = subprocess.run([sys.executable, t], capture_output=True, text=True, timeout=600)
    out = (p.stdout or '') + (p.stderr or '')
    bad = []
    if p.returncode != 0:
        bad.append('exit code %d' % p.returncode)
    last_list = None
    for line in (p.stdout or '').splitlines():
        s = line.strip()
        m = re.match(r'^(?:page errors\s*)?(\[.*\])$', s)
        if m:
            last_list = m.group(1)   # the page-errors list is the last one printed
        f = re.match(r'^FAILED:\s*(.*)$', s)
        if f and f.group(1).strip() != 'none':
            bad.append('FAILED: ' + f.group(1)[:200])
    if last_list not in (None, '[]'):
        bad.append('page errors: ' + last_list[:200])
    return bad, out

subprocess.run([sys.executable, 'build_test_page.py'], check=True)
failed = []
for t in sorted(glob.glob('test_*.py')):
    bad, out = run(t)
    if bad:
        print('-- %s: retrying (%s)' % (t, '; '.join(bad)))
        bad, out = run(t)
    print('%s %s' % ('FAIL' if bad else 'ok  ', t))
    if bad:
        failed.append(t)
        print('\n'.join('    ' + l for l in out.splitlines()[-25:]))
        for b in bad:
            print('::error title=%s::%s' % (t, b))

print('\n%d tests, %d failed%s' % (len(glob.glob('test_*.py')), len(failed),
      (': ' + ', '.join(failed)) if failed else ''))
sys.exit(1 if failed else 0)

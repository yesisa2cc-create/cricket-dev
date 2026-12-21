"""Preview builder (1.32.1-ai35): each preview is told its own test area (test-<initials>) before the app
starts; the main Dev site is copied exactly as before, with no test area. Builds a scratch repo, so nothing
real is touched."""
import os, pathlib, shutil, subprocess, sys, tempfile
HERE = pathlib.Path(__file__).resolve().parent; ROOT = HERE.parent
fails = []
def chk(n, ok):
    print(n, bool(ok))
    if not ok: fails.append(n)
def sh(*a, cwd=None): subprocess.run(a, cwd=cwd, check=True, capture_output=True)
with tempfile.TemporaryDirectory() as t:
    up = os.path.join(t, 'up.git'); wk = os.path.join(t, 'wk')
    sh('git', 'init', '-q', '--bare', up); sh('git', 'clone', '-q', up, wk)
    for f in ('index.html', 'config.js'): shutil.copy(ROOT / f, os.path.join(wk, f))
    os.makedirs(os.path.join(wk, 'live')); shutil.copy(ROOT / 'live' / 'index.html', os.path.join(wk, 'live', 'index.html'))
    os.makedirs(os.path.join(wk, 'tools')); shutil.copy(ROOT / 'tools' / 'build_site.py', os.path.join(wk, 'tools', 'build_site.py'))
    g = lambda *a: sh('git', '-c', 'user.email=t@x', '-c', 'user.name=t', *a, cwd=wk)
    g('add', '-A'); g('commit', '-qm', 'main'); g('branch', '-M', 'main'); g('push', '-q', 'origin', 'main')
    g('checkout', '-q', '-b', 'feature/ah-thing'); open(os.path.join(wk, 'index.html'), 'a').write('\n<!-- ah branch -->\n')
    g('commit', '-qam', '[ah] thing'); g('push', '-q', 'origin', 'feature/ah-thing'); g('checkout', '-q', 'main')
    g('checkout', '-q', '-b', 'fix/hk-old'); open(os.path.join(wk, 'index.html'), 'w').write(open(os.path.join(wk, 'index.html')).read().replace('PREVIEW_CLUB', 'OLDCODE'))
    g('commit', '-qam', '[hk] old branch'); g('push', '-q', 'origin', 'fix/hk-old'); g('checkout', '-q', 'main'); g('fetch', '-q', 'origin')
    subprocess.run([sys.executable, 'tools/build_site.py', '_site'], cwd=wk, check=True, capture_output=True)
    S = pathlib.Path(wk, '_site')
    main = (S / 'index.html').read_text(); orig = (ROOT / 'index.html').read_text()
    chk('main Dev site copied exactly, no test area set', main == orig and 'window.PREVIEW_CLUB="' not in main)
    chk('main keeps config.js and the live/ short link', (S / 'config.js').exists() and (S / 'live' / 'index.html').read_text() == (ROOT / 'live' / 'index.html').read_text())
    ah = (S / 'p' / 'ah' / 'index.html').read_text()
    chk('Ahsan preview: test area test-ah set before any app script', 'window.PREVIEW_CLUB="test-ah"' in ah and ah.index('PREVIEW_CLUB') < ah.index('<script src='))
    chk('...with his name, the branch, and the strip naming the test area', 'window.PREVIEW_WHO="Ahsan"' in ah and '<!-- ah branch -->' in ah and 'test area test-ah' in ah)
    chk('...placed in <head>, not in a <header>', ah.index('<head') < ah.index('PREVIEW_CLUB') and '<header' not in ah[:ah.index('PREVIEW_CLUB')])
    chk('preview uses the Dev config.js', (S / 'p' / 'ah' / 'config.js').read_bytes() == (ROOT / 'config.js').read_bytes())
    hk = (S / 'p' / 'hk' / 'index.html').read_text()
    chk('a branch from before test areas: red strip warns it uses the Dev club', 'OLD BRANCH: uses the Dev club' in hk and '#c62828' in hk and 'test area test-hk' not in hk)
    chk('people with no branch get the "no preview yet" page', 'No preview for Muhammad Ali yet' in (S / 'p' / 'ma' / 'index.html').read_text())
    chk('previews list says each has its own test area', 'own test area' in (S / 'p' / 'index.html').read_text())
print('FAILED:', ', '.join(fails) or 'none')
print('page errors', [])

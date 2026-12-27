"""Builds tests/_build/index.html: a copy of the app that uses the fake
database in mockfb.js instead of real Firebase. Nothing touches Dev or Live.

Run from anywhere:  python3 tests/build_test_page.py
"""
import pathlib, shutil, sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
OUT = HERE / '_build'

src = (ROOT / 'index.html').read_text(encoding='utf-8')
lines = src.split('\n')
keep, swapped = [], 0
for ln in lines:
    s = ln.strip()
    if s.startswith('<script src="https://www.gstatic.com/firebasejs') or s == '<script src="config.js"></script>':
        if swapped == 0:
            keep.append('<script src="mockfb.js"></script><script>FIREBASE_CONFIG={apiKey:"test",databaseURL:"https://mock.invalid"};window.HIST_ON=localStorage.getItem("mocknohist")?false:true</script>')
        swapped += 1
        continue
    keep.append(ln)

if swapped != 4:
    sys.exit(f'Expected 4 script lines to swap (3 Firebase + config.js), found {swapped}. '
             'Has the <head> changed? Update this script.')

OUT.mkdir(exist_ok=True)
(OUT / 'index.html').write_text('\n'.join(keep), encoding='utf-8')
shutil.copy(HERE / 'mockfb.js', OUT / 'mockfb.js')
for extra in ['intro-logo.webp', 'sw.js', 'sw-push.js']+[p.name for g in ('icon-*-*.png', 'signin-*.webp') for p in ROOT.glob(g)]:
    if (ROOT / extra).exists():
        shutil.copy(ROOT / extra, OUT / extra)
print('Built', OUT / 'index.html')

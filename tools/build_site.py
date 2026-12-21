#!/usr/bin/env python3
"""Builds the Dev site for GitHub Pages (1.32.1-ai27): main at the top, plus a preview of each developer's
latest pushed branch at /p/<initials>/ (ai, ah, hk, ma). Run by .github/workflows/pages.yml.

A branch counts for someone when it is named feature/<initials>-…, fix/<initials>-… or docs/<initials>-…
The newest one (by its last commit) is the preview. Previews use main's config.js (the Dev database), never
their own, and have no live/ short link.

Test areas (1.32.1-ai35): each preview is told its own club space, test-<initials> (window.PREVIEW_CLUB, set
before the app starts), so testing on a preview never touches the Dev club (mkcc) or anyone else's preview.
The main Dev site is built exactly as before and never gets PREVIEW_CLUB."""
import datetime as dt, html, io, json, os, re, shutil, subprocess, sys, tarfile

TEAM = {'ai': 'Aamir', 'ah': 'Ahsan', 'hk': 'Hassan', 'ma': 'Muhammad Ali'}
OUT = sys.argv[1] if len(sys.argv) > 1 else '_site'
SKIP = {'.git', '.github', OUT}


def git(*a):
    return subprocess.run(['git', *a], capture_output=True, text=True, check=True).stdout


def copy_tree(src, dst):
    os.makedirs(dst, exist_ok=True)
    for n in os.listdir(src):
        if n in SKIP:
            continue
        s, d = os.path.join(src, n), os.path.join(dst, n)
        shutil.copytree(s, d) if os.path.isdir(s) else shutil.copy2(s, d)


def extract(ref, dst):
    data = subprocess.run(['git', 'archive', '--format=tar', ref], capture_output=True, check=True).stdout
    with tarfile.open(fileobj=io.BytesIO(data)) as t:
        t.extractall(dst, filter='data')
    for n in ('.github', 'live'):
        p = os.path.join(dst, n)
        if os.path.isdir(p):
            shutil.rmtree(p)


def main():
    shutil.rmtree(OUT, ignore_errors=True)
    copy_tree('.', OUT)  # main, exactly as before
    cfg = open('config.js', 'rb').read()
    refs = git('for-each-ref', '--sort=-committerdate', '--format=%(refname:short)|%(committerdate:iso-strict)|%(objectname:short)|%(subject)', 'refs/remotes/origin').splitlines()
    rows = []
    for ini, name in TEAM.items():
        pat = re.compile(r'^origin/(feature|fix|docs)/%s-' % ini)
        hit = next((r for r in refs if pat.match(r.split('|')[0])), None)
        dst = os.path.join(OUT, 'p', ini)
        if not hit:
            os.makedirs(dst, exist_ok=True)
            open(os.path.join(dst, 'index.html'), 'w').write(
                '<!DOCTYPE html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Preview %s</title>'
                '<body style="font-family:system-ui;padding:24px"><h2>No preview for %s yet</h2><p>Push a branch named <b>feature/%s-…</b> or <b>fix/%s-…</b> and it shows here a few minutes later.</p><p><a href="../">All previews</a> · <a href="../../">Dev site</a></p>'
                % (ini, html.escape(name), ini, ini))
            rows.append((ini, name, None, None, None, None))
            continue
        ref, when, sha, subj = hit.split('|', 3)
        branch = ref[len('origin/'):]
        extract(ref, dst)
        open(os.path.join(dst, 'config.js'), 'wb').write(cfg)  # always the Dev database
        p = os.path.join(dst, 'index.html')
        s = open(p, encoding='utf-8').read()
        old = 'PREVIEW_CLUB' not in s  # a branch from before 1.32.1-ai35 has no test-area code: it would use the Dev club
        tag = ('%s · %s · %s · ⚠ OLD BRANCH: uses the Dev club, not a test area. Start a new branch from main' % (ini, branch, sha)) if old else ('%s · %s · %s · test area test-%s' % (ini, branch, sha, ini))
        s = s.replace('<title>', '<title>[PREVIEW %s] ' % ini, 1)
        pv = '<script>window.PREVIEW_CLUB="test-%s";window.PREVIEW_WHO=%s</script>' % (ini, json.dumps(name))
        s = re.sub(r'(<head(?:\s[^>]*)?>)', lambda m: m.group(1) + pv, s, count=1) if re.search(r'<head(?:\s[^>]*)?>', s) else pv + s
        strip = ('<div id="pvstrip" style="position:fixed;left:0;right:0;bottom:0;z-index:99999;background:' + ('#c62828' if old else '#5e35b1') + ';color:#fff;'
                 'font:600 12px system-ui;text-align:center;padding:4px 6px;pointer-events:none;opacity:.92">PREVIEW · %s</div>'
                 '<script>if(/[?&]ov=1/.test(location.search)){var e=document.getElementById("pvstrip");e&&e.remove()}</script>') % html.escape(tag)
        s = s.replace('</body>', strip + '</body>', 1) if '</body>' in s else s + strip
        open(p, 'w', encoding='utf-8').write(s)
        rows.append((ini, name, branch, sha, when, subj))
        print('preview', ini, branch, sha)
    li = []
    for ini, name, branch, sha, when, subj in rows:
        if branch:
            li.append('<li><a href="%s/"><b>%s</b> (%s)</a><br><small>%s · %s · %s<br>%s</small></li>' % (
                ini, html.escape(name), ini, html.escape(branch), sha, html.escape(when[:16].replace('T', ' ')), html.escape(subj[:90])))
        else:
            li.append('<li><b>%s</b> (%s): no branch yet</li>' % (html.escape(name), ini))
    open(os.path.join(OUT, 'p', 'index.html'), 'w').write(
        '<!DOCTYPE html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>[DEV] Previews</title>'
        '<body style="font-family:system-ui;padding:20px;max-width:640px;margin:auto"><h2>Pavilion previews</h2>'
        '<p>Each developer\'s newest pushed branch, on the Dev database, each in its own test area (test-&lt;initials&gt;), never the Dev club. Built %s UTC.</p><ul style="line-height:1.5">%s</ul>'
        '<p><a href="../">Dev site (main)</a></p>' % (dt.datetime.now(dt.timezone.utc).strftime('%d %b %H:%M'), ''.join(li)))


if __name__ == '__main__':
    main()

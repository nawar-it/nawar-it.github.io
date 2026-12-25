#!/usr/bin/env python3
"""Point every page at the current site.css by content hash, not by a number we bump by hand.

The link becomes /assets/site.css?v=<first 8 hex of the file's sha256>. Change one line of
the stylesheet and every page's URL changes with it, so no browser can serve a stale copy
after a deploy. Run it after any change to assets/site.css and after building pages.
"""
import glob, hashlib, os, re, sys

CSS = 'assets/site.css'
LINK = re.compile(r'/assets/site\.css\?v=[^"\']*')


def version():
    with open(CSS, 'rb') as fh:
        return hashlib.sha256(fh.read()).hexdigest()[:8]


def main(root='.'):
    os.chdir(root)
    v = version()
    changed = 0
    for p in glob.glob('**/*.html', recursive=True):
        s = open(p, encoding='utf-8').read()
        if '/assets/site.css?v=' not in s:
            continue
        new = LINK.sub('/assets/site.css?v=' + v, s)
        if new != s:
            open(p, 'w', encoding='utf-8').write(new)
            changed += 1
    print('css version %s written into %d pages' % (v, changed))
    return v


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else '.')

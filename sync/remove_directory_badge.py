#!/usr/bin/env python3
"""The Another Directory listing was taken down, so its badge comes off every page.

The directory is for software products, not services, and the listing was removed at 18:09
on 29 December, so the badge now points at a dead page. This removes the anchor and its
image together from every page, and drops the host from the page's image policy. The rest of
the footer is not touched.

Not every page that carries the image policy carries the badge (404.html and the redirect
stubs do not), so the check at the end is on the result, not on the counts: after this runs,
no page may mention the domain at all.

  python3 sync/remove_directory_badge.py --dry-run
  python3 sync/remove_directory_badge.py
"""
import glob
import os
import re
import sys

ROOT = os.environ.get('SITE_ROOT') or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

ANCHOR = re.compile(
    r'<a [^>]*href="https://another\.directory[^"]*"[^>]*>'
    r'(?:(?!</a>).)*</a>', re.S)
HOST = re.compile(r' ?https://another\.directory(?=[;\s"])')


def main():
    dry = '--dry-run' in sys.argv
    pages = anchors = hosts = 0
    for path in glob.glob(os.path.join(ROOT, '**', '*.html'), recursive=True):
        text = open(path, encoding='utf-8').read()
        if 'another.directory' not in text:
            continue
        new, n_anchor = ANCHOR.subn('', text)
        new, n_host = HOST.subn('', new)
        if new == text:
            continue
        pages += 1
        anchors += n_anchor
        hosts += n_host
        if not dry:
            open(path, 'w', encoding='utf-8').write(new)

    print('%d pages, %d badge anchors, %d policy hosts %s'
          % (pages, anchors, hosts, 'would change' if dry else 'changed'))

    left = []
    for path in glob.glob(os.path.join(ROOT, '**', '*.html'), recursive=True):
        text = open(path, encoding='utf-8').read()
        if 'another.directory' in text:
            left.append(os.path.relpath(path, ROOT))
    if left and not dry:
        print('FAIL: still mentioned in %d file(s): %s' % (len(left), ', '.join(left[:5])))
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())

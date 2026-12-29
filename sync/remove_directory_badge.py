#!/usr/bin/env python3
"""The Another Directory listing was taken down, so its badge comes off every page.

The directory is for software products, not services, and the listing was removed at 18:09
on 29 December. The badge now points at a dead page. This removes the anchor and its image
together from every page, and drops the host from the page's image policy, so nothing on the
site points at that domain. The rest of the footer is not touched.

  python3 sync/remove_directory_badge.py --dry-run
  python3 sync/remove_directory_badge.py
"""
import glob
import os
import re
import sys

ROOT = os.environ.get('SITE_ROOT') or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

ANCHOR = re.compile(
    r'<a class="nx-f-dir" href="https://another\.directory[^"]*"[^>]*>'
    r'<img src="https://another\.directory[^"]*"[^>]*></a>')
HOST = re.compile(r' https://another\.directory(?=[;\s])')


def main():
    dry = '--dry-run' in sys.argv
    pages = 0
    anchors = 0
    hosts = 0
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
    if anchors != pages:
        print('FAIL: a page mentioned the domain but did not match the badge anchor')
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())

#!/usr/bin/env python3
"""Fail when a page links to something that is not in the repository.

Renaming or removing a page leaves every link to it pointing at a 404, and nothing on this site
checked that. This resolves every internal href/src in every page against the files on disk, and
parses every JSON-LD block so a broken structured-data edit cannot ship either.

External links are not fetched here: that would need the network on every run and would fail for
reasons that are not ours. What this proves is that nothing internal is broken.

Usage:
  python3 sync/check_links.py            exit 1 on a broken link or unparsable JSON-LD
  python3 sync/check_links.py --report   print the picture, exit 0
"""
import glob
import json
import os
import re
import sys
from urllib.parse import unquote, urlparse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKIP_PREFIXES = ('go/', 'preview/')
LINK = re.compile(r'(?:href|src)="([^"]+)"')
LD = re.compile(r'<script type="application/ld\+json">(.*?)</script>', re.S)
IGNORE_SCHEMES = ('http://', 'https://', 'mailto:', 'tel:', 'javascript:', 'data:', 'sms:', 'whatsapp:')


def page_paths():
    for path in sorted(glob.glob(os.path.join(ROOT, '**', 'index.html'), recursive=True)):
        rel = os.path.relpath(path, ROOT).replace(os.sep, '/')
        if rel.startswith(SKIP_PREFIXES) or '/preview/' in rel:
            continue
        yield rel, path


def resolves(rel_page, target):
    """True when an internal target maps to a file that exists."""
    clean = unquote(target.split('#')[0].split('?')[0])
    if not clean:
        return True
    if clean.startswith('/'):
        candidate = clean.lstrip('/')
    else:
        candidate = os.path.normpath(os.path.join(os.path.dirname(rel_page), clean)).replace(os.sep, '/')
        if candidate.startswith('../'):
            return False
    full = os.path.join(ROOT, candidate)
    if candidate.endswith('/') or candidate == '':
        return os.path.isfile(os.path.join(full, 'index.html'))
    if os.path.isfile(full):
        return True
    # a directory URL written without the trailing slash
    return os.path.isfile(os.path.join(full, 'index.html'))


def main():
    report_only = '--report' in sys.argv
    broken = []
    bad_ld = []
    checked_links = 0
    checked_pages = 0

    for rel, path in page_paths():
        checked_pages += 1
        html = open(path, encoding='utf-8').read()
        for match in LINK.finditer(html):
            target = match.group(1).strip()
            if not target or target.startswith('#') or target.startswith(IGNORE_SCHEMES):
                continue
            checked_links += 1
            if not resolves(rel, target):
                broken.append('%s -> %s' % (rel, target))
        for block in LD.finditer(html):
            try:
                json.loads(block.group(1))
            except ValueError as err:
                bad_ld.append('%s: %s' % (rel, err))

    problems = []
    if broken:
        unique = sorted(set(broken))
        problems.append('%d broken internal link(s): %s' % (len(unique), '; '.join(unique[:8])))
    if bad_ld:
        unique = sorted(set(bad_ld))
        problems.append('%d JSON-LD block(s) do not parse: %s' % (len(unique), '; '.join(unique[:6])))

    if problems:
        print('links (%d problem(s)):' % len(problems))
        for problem in problems:
            print('  ' + problem)
        return 0 if report_only else 1

    print('%d pages, %d internal links, all resolve; every JSON-LD block parses'
          % (checked_pages, checked_links))
    return 0


if __name__ == '__main__':
    sys.exit(main())

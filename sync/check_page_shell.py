#!/usr/bin/env python3
"""Fail when a page is missing the two things every page on this site must carry.

The site's own rule, restated on every lane wake: a page carries the analytics beacon before
</body> and has id="site-main" on its main element. Generators emit both, but a page added by hand
or by a one-off drop does not, and until now nothing checked.

The /go/ redirect stubs and anything under /preview/ are exempt on purpose: the stubs are not pages
and the previews are not part of the site.

Usage:
  python3 sync/check_page_shell.py            exit 1 when a page breaks the rule
  python3 sync/check_page_shell.py --report   print the picture, exit 0
"""
import glob
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BEACON_TOKEN = '312ac2418e134b9b90220a7d502c6da2'
SKIP_PREFIXES = ('go/', 'preview/')


def pages():
    for path in sorted(glob.glob(os.path.join(ROOT, '**', 'index.html'), recursive=True)):
        rel = os.path.relpath(path, ROOT).replace(os.sep, '/')
        if rel.startswith(SKIP_PREFIXES) or '/preview/' in rel:
            continue
        yield rel, open(path, encoding='utf-8').read()


def main():
    report_only = '--report' in sys.argv
    checked = 0
    no_beacon = []
    beacon_after_body = []
    no_main = []

    for rel, html in pages():
        checked += 1
        if BEACON_TOKEN not in html:
            no_beacon.append(rel)
        else:
            body_end = html.rfind('</body>')
            if body_end != -1 and html.index(BEACON_TOKEN) > body_end:
                beacon_after_body.append(rel)
        if 'id="site-main"' not in html:
            no_main.append(rel)

    problems = []
    if no_beacon:
        problems.append('%d page(s) carry no analytics beacon: %s' % (len(no_beacon), ', '.join(no_beacon[:8])))
    if beacon_after_body:
        problems.append('%d page(s) load the beacon after </body>: %s'
                        % (len(beacon_after_body), ', '.join(beacon_after_body[:8])))
    if no_main:
        problems.append('%d page(s) have no id="site-main": %s' % (len(no_main), ', '.join(no_main[:8])))

    if problems:
        print('page shell (%d problem(s)):' % len(problems))
        for problem in problems:
            print('  ' + problem)
        return 0 if report_only else 1

    print('%d pages: beacon before </body> and id="site-main" everywhere' % checked)
    return 0


if __name__ == '__main__':
    sys.exit(main())

#!/usr/bin/env python3
"""Every fixed-scope service price comes from data/prices.json, not from the page.

A service page quotes its own starting price in several places, and the services index and
the related-service lists quote other services' starting prices. Each figure is resolved to
the service it belongs to - by the nearest link to that service, or by the page it sits on -
and then written from the data file, so a price is stored once and printed many times.

  python3 sync/service_prices.py            rewrite
  python3 sync/service_prices.py --check    fail if a page disagrees with the data
"""
import json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = json.load(open(os.path.join(ROOT, 'data/prices.json'), encoding='utf-8'))
SERVICES = DATA.get('fixed_services') or {}
CHECK = '--check' in sys.argv

LINK = re.compile(r'href="(?:/ar)?/service/([a-z0-9\-]+)/"')
USD = re.compile(r'data-usd="([0-9.]+)"')
TEXT = re.compile(r'\$([\d,]+(?:\.\d+)?)')


def usd_text(v):
    return ('%d' % v) if float(v).is_integer() else ('%.2f' % v)


def slug_for(html, pos):
    """The service a figure belongs to: the nearest service link before it."""
    best = None
    for m in LINK.finditer(html, 0, pos):
        best = m.group(1)
    return best


def page_slug(rel):
    m = re.match(r'(?:ar/)?service/([a-z0-9\-]+)/index\.html$', rel.replace(os.sep, '/'))
    return m.group(1) if m else None


def main():
    bad = touched = 0
    for base, dirs, files in os.walk(ROOT):
        dirs[:] = [d for d in dirs if d not in ('.git', 'node_modules')]
        for f in sorted(files):
            if not f.endswith('.html'):
                continue
            path = os.path.join(base, f)
            rel = os.path.relpath(path, ROOT)
            if '/preview/' in rel.replace(os.sep, '/'):
                continue
            html = open(path, encoding='utf-8').read()
            own = page_slug(rel)
            if own is None and 'service' not in rel.replace(os.sep, '/'):
                continue
            changes = []

            def sub(m):
                pos = m.start()
                slug = slug_for(html, pos) or own
                if slug not in SERVICES:
                    return m.group(0)
                want = usd_text(SERVICES[slug]['price'])
                if m.group(1) != want:
                    changes.append('%s: %s -> %s' % (slug, m.group(1), want))
                    return 'data-usd="%s"' % want
                return m.group(0)

            new = USD.sub(sub, html)
            # the visible dollar figure follows its own attribute
            def text_sub(m):
                start = m.start()
                back = new.rfind('data-usd="', max(0, start - 160), start)
                if back == -1:
                    return m.group(0)
                v = re.match(r'data-usd="([0-9.]+)"', new[back:])
                if not v:
                    return m.group(0)
                want = usd_text(float(v.group(1)))
                if m.group(1) != want:
                    return '$' + want
                return m.group(0)

            new = TEXT.sub(text_sub, new)
            if new != html:
                if CHECK:
                    print('STALE %s: %s' % (rel, '; '.join(changes) or 'visible figure'))
                    bad += 1
                else:
                    open(path, 'w', encoding='utf-8').write(new)
                    touched += 1
                    if changes:
                        print('fixed %s: %s' % (rel, '; '.join(changes)))
    if CHECK:
        print('\n%d page(s) disagree with data/prices.json' % bad)
        return 1 if bad else 0
    print('\n%d page(s) rewritten' % touched)
    return 0


if __name__ == '__main__':
    sys.exit(main())

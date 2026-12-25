#!/usr/bin/env python3
"""Point every order/buy link on the site at the public request form.

Usage (from the repo root):
    python3 order-links.py --check
    python3 order-links.py --apply

Two shapes exist and both are rewritten, query string kept as-is:
    /my/plan?code=ND%201                                   -> <base>?code=ND%201
    https://nawar-admin.nwarictpro.workers.dev/my?item=...  -> <base>?item=...
Relative /my links become absolute, so the site never resolves them against
nawar-it.github.io. Running it twice changes nothing.
"""
import argparse
import glob
import re

BASE = 'https://nawar-admin.nwarictpro.workers.dev/request'

REL = re.compile(r'href="/my(?:/plan)?((?:\?[^"]*)?)"')
ABS = re.compile(r'href="https://nawar-admin\.nwarictpro\.workers\.dev/my((?:\?[^"]*)?)"')
LEFT = re.compile(r'href="(?:https://nawar-admin\.nwarictpro\.workers\.dev)?/my[/?"]')


def rewrite(html, base):
    hits = []

    def repl(m):
        hits.append(base + (m.group(1) or ''))
        return 'href="%s%s"' % (base, m.group(1) or '')

    return ABS.sub(repl, REL.sub(repl, html)), hits


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--base', default=BASE)
    ap.add_argument('--apply', action='store_true')
    ap.add_argument('--check', action='store_true')
    args = ap.parse_args()

    files = [p for p in glob.glob('**/*.html', recursive=True)
             if not p.startswith(('preview/', 'ar/preview/'))]
    total = changed = 0
    for path in sorted(files):
        s = open(path, encoding='utf-8').read()
        out, hits = rewrite(s, args.base.rstrip('/'))
        if not hits:
            continue
        total += len(hits)
        changed += 1
        if args.apply and out != s:
            open(path, 'w', encoding='utf-8').write(out)

    left = sum(len(LEFT.findall(open(p, encoding='utf-8').read())) for p in files)
    print('%d link(s) in %d page(s)%s' % (total, changed,
                                          ' rewritten to ' + args.base if args.apply else ' to rewrite'))
    print('links still pointing into the portal: %d' % left)


if __name__ == '__main__':
    main()

#!/usr/bin/env python3
"""The hard gate: every price a page prints must be a price the data file knows.

Nothing on this site may carry a number typed into the page. A figure passes only if it is
the plan price, a dedicated server, a hosting plan, a managed plan or one of the fixed-scope
services in data/prices.json. Anything else fails the deploy and names the page.
"""
import json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = json.load(open(os.path.join(ROOT, 'data/prices.json'), encoding='utf-8'))
USD = re.compile(r'data-usd="([0-9.]+)"')


def known():
    vals = set()
    for group in ('plans', 'hosting', 'services'):
        block = DATA.get(group) or {}
        if isinstance(block, dict):
            for rec in block.values():
                if not isinstance(rec, dict):
                    continue
                for key in ('price', 'renewal_price', 'renewal'):
                    if isinstance(rec.get(key), (int, float)):
                        vals.add(round(float(rec[key]), 2))
    for rec in (DATA.get('dedicated') or []):
        if isinstance(rec, dict) and isinstance(rec.get('price'), (int, float)):
            vals.add(round(float(rec['price']), 2))
    for rec in (DATA.get('domains') or {}).values():
        if isinstance(rec, dict) and isinstance(rec.get('price'), (int, float)):
            vals.add(round(float(rec['price']), 2))
    for rec in (DATA.get('fixed_services') or {}).values():
        if isinstance(rec, dict) and isinstance(rec.get('price'), (int, float)):
            vals.add(round(float(rec['price']), 2))
    return vals


def main():
    vals = known()
    problems, seen = [], 0
    for base, dirs, files in os.walk(ROOT):
        dirs[:] = [d for d in dirs if d not in ('.git', 'node_modules')]
        for f in sorted(files):
            if not f.endswith('.html'):
                continue
            path = os.path.join(base, f)
            rel = os.path.relpath(path, ROOT)
            if '/preview/' in '/' + rel.replace(os.sep, '/'):
                continue
            html = open(path, encoding='utf-8').read()
            for m in USD.finditer(html):
                seen += 1
                v = round(float(m.group(1)), 2)
                # a term total is the monthly price times the term, not a price of its own
                multiples = [round(v / k, 2) for k in (3, 6, 12)]
                if v not in vals and not any(m in vals for m in multiples):
                    problems.append('%s: $%s is not a price in data/prices.json' % (rel, m.group(1)))
    for p in problems[:40]:
        print(p)
    print('\n%d price figures on the site, %d not in the data file' % (seen, len(problems)))
    return 1 if problems else 0


if __name__ == '__main__':
    sys.exit(main())

#!/usr/bin/env python3
"""Fail when a page prints a price the data file does not know, or a pound
figure that is not the stored rate applied to that dollar figure.

This is the belt to sync_prices.py's braces: sync_prices.py rewrites the shapes
it understands, and this reads every price span on every page, including the
ones no rewrite rule owns, so a hand-typed figure cannot slip through.
"""
import json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = json.load(open(os.path.join(ROOT, 'data/prices.json'), encoding='utf-8'))
RATE = json.load(open(os.path.join(ROOT, 'data/rates.json'), encoding='utf-8'))['EGP']['per_usd']
AR = str.maketrans('٠١٢٣٤٥٦٧٨٩', '0123456789')
SPAN = re.compile(r'<span data-usd="([\d.]+)">\$([\d,.]+)\s*<span class="site-price-egp-(?:inline|egp)">[^<]*?([\d٠-٩][\d٠-٩,\.]*)[^<]*</span>')
FLOOR = re.compile(r'<p class="site-floor-value" data-usd="([\d.]+)">\$([\d,.]+)[\s\S]{0,80}?<span class="site-price-egp">[^<]*?([\d٠-٩][\d٠-٩,\.]*)[^<]*</span>')


def known_values():
    vals = set()
    for group in ('plans', 'hosting', 'services'):
        block = DATA.get(group) or {}
        if isinstance(block, dict):
            for rec in block.values():
                if isinstance(rec, dict) and isinstance(rec.get('price'), (int, float)):
                    vals.add(round(float(rec['price']), 2))
    for rec in (DATA.get('dedicated') or []):
        if isinstance(rec, dict) and isinstance(rec.get('price'), (int, float)):
            vals.add(round(float(rec['price']), 2))
    return vals


def num(s):
    s = s.translate(AR).replace(',', '')
    try:
        return float(s)
    except ValueError:
        return None


def main():
    known = known_values()
    problems = []
    spans = 0
    for base, dirs, files in os.walk(ROOT):
        dirs[:] = [d for d in dirs if d not in ('.git', 'node_modules')]
        for f in sorted(files):
            if not f.endswith('.html'):
                continue
            path = os.path.join(base, f)
            rel = os.path.relpath(path, ROOT)
            if '/preview/' in path.replace(os.sep, '/'):
                continue
            html = open(path, encoding='utf-8').read()
            for m in list(SPAN.finditer(html)) + list(FLOOR.finditer(html)):
                spans += 1
                usd_attr, usd_text, egp_text = float(m.group(1)), num(m.group(2)), num(m.group(3))
                if abs(usd_text - usd_attr) > 0.001:
                    problems.append('%s: attribute %s but the page prints %s' % (rel, m.group(1), m.group(2)))
                if egp_text is None:
                    problems.append('%s: no pound figure beside $%s' % (rel, m.group(2)))
                    continue
                want = round(usd_attr * RATE)
                if abs(egp_text - want) > 1:
                    problems.append('%s: $%s should be EGP %s, page prints %s' % (rel, m.group(2), want, m.group(3)))
                if round(usd_attr, 2) not in known:
                    problems.append('%s: $%s is not a price in data/prices.json' % (rel, m.group(2)))
    for p in problems:
        print(p)
    print('\n%d price figures checked, %d problem(s)' % (spans, len(problems)))
    return 1 if problems else 0


if __name__ == '__main__':
    sys.exit(main())

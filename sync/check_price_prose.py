#!/usr/bin/env python3
"""Fail when a page prints a plan price as prose that disagrees with data/prices.json.

check_all_prices reads data-usd attributes and JSON-LD numbers; prices written as
words (Arabic meta descriptions, FAQ answers, titles) were invisible to it and drifted
(two Arabic pages advertised "from $200" months after the plan moved to $278).
This scans the selling pages for dollar figures written as prose and requires each one
to be a price that exists in the data file.
"""
import json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = json.load(open(os.path.join(ROOT, 'data', 'prices.json'), encoding='utf-8'))

# Pages that sell or summarise a plan price. Articles are excluded: they quote
# examples, not catalogue prices.
PAGES = ['index.html', 'ar/index.html', 'plans/index.html', 'ar/plans/index.html',
         'managed/index.html', 'ar/managed/index.html',
         'managed-infrastructure/index.html', 'ar/managed-infrastructure/index.html',
         'managed-it-support/index.html', 'ar/managed-it-support/index.html',
         'hosting/index.html', 'ar/hosting/index.html',
         'vps/index.html', 'ar/vps/index.html']

ARABIC = str.maketrans('٠١٢٣٤٥٦٧٨٩', '0123456789')
PROSE = [
    re.compile(r'\$\s*([0-9][0-9,]*(?:\.[0-9]+)?)'),
    re.compile(r'([0-9٠-٩][0-9٠-٩,.]*)\s*\$'),
    re.compile(r'([0-9٠-٩][0-9٠-٩,.]*)\s*دولار'),
]
STRIP = [
    re.compile(r'<script type="application/ld\+json">.*?</script>', re.S),
    re.compile(r'data-usd="[0-9.]+"'),
    re.compile(r'<span class="site-price-local"[^>]*>[^<]*</span>'),
    # domain/hosting products are priced in EGP and show a derived dollar figure
    re.compile(r'<span class="site-price-usd"[^>]*>[^<]*</span>'),
]


def prices():
    vals = set()
    for group in ('plans', 'hosting', 'services', 'fixed_services'):
        block = DATA.get(group) or {}
        if isinstance(block, dict):
            for rec in block.values():
                if isinstance(rec, dict) and isinstance(rec.get('price'), (int, float)):
                    vals.add(round(float(rec['price']), 2))
    for rec in (DATA.get('dedicated') or []):
        if isinstance(rec, dict) and isinstance(rec.get('price'), (int, float)):
            vals.add(round(float(rec['price']), 2))
    return vals


def main():
    vals = prices()
    problems = []
    for rel in PAGES:
        path = os.path.join(ROOT, rel)
        if not os.path.exists(path):
            continue
        html = open(path, encoding='utf-8').read()
        scan = html
        for rx in STRIP:
            scan = rx.sub(' ', scan)
        seen = set()
        for rx in PROSE:
            for m in rx.finditer(scan):
                raw = m.group(1).translate(ARABIC).replace(',', '')
                try:
                    val = round(float(raw), 2)
                except ValueError:
                    continue
                if val in vals or val in seen:
                    continue
                # term totals: monthly price x 3/6/12 is a legitimate printed figure
                if any(round(val / k, 2) in vals for k in (3, 6, 12)):
                    continue
                seen.add(val)
                ctx = re.sub(r'\s+', ' ', scan[max(0, m.start() - 70):m.start() + 40])
                problems.append('%s: prints "%s" which is not a price in data/prices.json -- ...%s...'
                                % (rel, raw, ctx))
    if problems:
        print('price prose out of date (%d):' % len(problems))
        for p in problems:
            print('  ' + p)
        return 1
    print('price prose agrees with data/prices.json across %d pages' % len(PAGES))
    return 0


if __name__ == '__main__':
    sys.exit(main())

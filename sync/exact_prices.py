#!/usr/bin/env python3
"""Show the exact price from data/prices.json, never a rounded one.

A card carries the true figure in data-usd and a rounded one in its text: $44 on the page,
43.50 in the file. The portal reads the file, so the site must say the file's number or the
customer sees two prices for one server and the invoice disagrees with the page.

This pass rewrites the visible text of every element that carries data-usd to the exact
value: no decimals where the value is whole, two where it has cents, three if it ever has
a third decimal (the hosting prices do).

Run: python3 sync/exact_prices.py [--dry-run]
"""
import os
import re
import sys
from decimal import Decimal

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DRY = '--dry-run' in sys.argv
SKIP_DIRS = {'.git', 'node_modules'}


def text(v):
    """The exact price as a person should read it: 80 -> 80, 43.5 -> 43.50, 7.485 -> 7.485."""
    d = Decimal(str(v))
    if d == d.to_integral_value():
        return '{:,}'.format(int(d))
    places = max(2, -d.normalize().as_tuple().exponent)
    return '{:,.{p}f}'.format(d, p=places)


def pages():
    for base, dirs, files in os.walk(ROOT):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for f in files:
            if f.endswith('.html'):
                yield os.path.join(base, f)


def repair_links(html):
    """Every order link must carry the plan's own price, not another figure in the card.

    The first data-usd in a card is its price; a renewal figure comes later. Reading the
    last one put the renewal into the order link, which quotes the customer the wrong
    amount on the plan they picked.
    """
    def fix_card(m):
        block = m.group(0)
        first = re.search(r'data-usd="([0-9.]+)"', block)
        if not first:
            return block
        n = int(round(float(first.group(1))))
        return re.sub(r'usd=[0-9,.]+', 'usd=%d' % n, block)

    for card in (r'<article class="site-plan-card">.*?</article>',
                 r'<article class="nx-hcard">.*?</article>',
                 r'<div class="nx-hcard">.*?</div>'):
        html = re.sub(card, fix_card, html, flags=re.S)
    return html


def main():
    pattern = re.compile(r'(data-usd="([0-9.]+)"[^>]*>)\$([0-9,]+(?:\.[0-9]+)?)')
    changed = 0
    fixed = 0
    for p in pages():
        html = open(p, encoding='utf-8').read()
        out, n = pattern.subn(lambda m: '%s$%s' % (m.group(1), text(m.group(2))), html)
        out = repair_links(out)
        if out != html:
            changed += 1
            fixed += sum(1 for a, b in zip(pattern.finditer(html), pattern.finditer(out))
                         if a.group(3) != b.group(3))
            if not DRY:
                open(p, 'w', encoding='utf-8').write(out)
    print('%s: %d pages rewritten, %d figures made exact'
          % ('dry run' if DRY else 'written', changed, fixed))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

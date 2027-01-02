#!/usr/bin/env python3
"""Three fixes from the 30 December audit, all of them the site contradicting itself.

1. The homepage offer card quotes the old VPS entry price and the old plan count;
   /vps/ is the source of truth, so the card is brought in line with it. No price changes.
2. The compare table clipped its money columns: the table was wider than its card, and in
   the Arabic layout the six-month column is the one that fell off the edge. Cells now wrap,
   the money figures stay whole, and the visitor's own currency sits on its own line.
3. On a phone the table was twice the width of its card with no sign it could scroll. Under
   700px it now shows the plan and the two money columns only, so every price is on screen;
   the spec columns are still there on wider screens and each plan's card above lists them.
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

CSS = """.site-compare{scrollbar-width:thin;scrollbar-color:#5b2d8e #ece8f4;overscroll-behavior-x:contain}
.site-compare::-webkit-scrollbar{height:10px}
.site-compare::-webkit-scrollbar-track{background:#ece8f4;border-radius:8px}
.site-compare::-webkit-scrollbar-thumb{background:#5b2d8e;border-radius:8px}
.site-compare-table{width:100%;min-width:0}
.site-compare-table th,.site-compare-table td{white-space:normal;padding:9px 8px}
.site-compare-table tbody th{white-space:nowrap}
.site-compare-table td.site-compare-price>span{white-space:nowrap}
.site-compare-table td.site-compare-price .site-price-local{display:block;font-size:.92em;opacity:.85;margin-top:2px;white-space:nowrap}
@media (max-width:700px){
.site-compare-table{min-width:0}
.site-compare-table th,.site-compare-table td{padding:7px 6px;font-size:12px}
.site-compare-table th:nth-child(2),.site-compare-table td:nth-child(2),
.site-compare-table th:nth-child(3),.site-compare-table td:nth-child(3),
.site-compare-table th:nth-child(4),.site-compare-table td:nth-child(4),
.site-compare-table th:nth-child(5),.site-compare-table td:nth-child(5),
.site-compare-table th:nth-child(6),.site-compare-table td:nth-child(6),
.site-compare-table th:nth-child(7),.site-compare-table td:nth-child(7){display:none}
.site-compare-table td.site-compare-price .site-price-local{font-size:.85em}
}
"""

LINK = '<link rel="stylesheet" href="/assets/compare.css">'
ANCHOR = '<link rel="stylesheet" href="/assets/site.css?v=0b37c73e">'

PAGES = ['vps/index.html', 'ar/vps/index.html']

HOME = {
    'index.html': (
        '<p class="nx-offer-price" data-usd="12">EGP 650 <span class="site-price-usd">\u2248 $12</span>'
        '<span>per month</span></p><h3 class="nx-offer-name">Cloud VPS</h3>',
        '<p class="nx-offer-price" data-usd="24.00">EGP 1,300 <span class="site-price-usd">\u2248 $24</span>'
        '<span>per month</span></p><h3 class="nx-offer-name">Cloud VPS</h3>',
        'Six plans, set up by us',
        'Eleven plans, set up by us',
    ),
    'ar/index.html': (
        '<p class="nx-offer-price" data-usd="12">\u0666\u0665\u0660 \u062c.\u0645 <span class="site-price-usd">\u2248 $12</span>'
        '<span>\u0634\u0647\u0631\u064a\u0627\u064b</span></p><h3 class="nx-offer-name">\u0633\u064a\u0631\u0641\u0631 VPS \u0633\u062d\u0627\u0628\u064a</h3>',
        '<p class="nx-offer-price" data-usd="24.00">\u0661,\u0663\u0660\u0660 \u062c.\u0645 <span class="site-price-usd">\u2248 $24</span>'
        '<span>\u0634\u0647\u0631\u064a\u0627\u064b</span></p><h3 class="nx-offer-name">\u0633\u064a\u0631\u0641\u0631 VPS \u0633\u062d\u0627\u0628\u064a</h3>',
        '\u0633\u062a \u062e\u0637\u0637 \u0646\u062c\u0647\u0651\u0632\u0647\u0627 \u0628\u0623\u0646\u0641\u0633\u0646\u0627',
        '\u0625\u062d\u062f\u0649 \u0639\u0634\u0631\u0629 \u062e\u0637\u0629 \u0646\u062c\u0647\u0651\u0632\u0647\u0627 \u0628\u0623\u0646\u0641\u0633\u0646\u0627',
    ),
}


def main():
    problems = []

    css_path = os.path.join(ROOT, 'assets', 'compare.css')
    os.makedirs(os.path.dirname(css_path), exist_ok=True)
    open(css_path, 'w', encoding='utf-8').write(CSS)
    print('wrote assets/compare.css (%d bytes)' % len(CSS))

    for rel in PAGES:
        path = os.path.join(ROOT, rel)
        html = open(path, encoding='utf-8').read()
        if '/assets/compare.css' in html:
            print('already linked:', rel)
            continue
        if ANCHOR not in html:
            problems.append('%s: stylesheet anchor not found' % rel)
            continue
        html = html.replace(ANCHOR, ANCHOR + LINK, 1)
        open(path, 'w', encoding='utf-8').write(html)
        print('linked compare.css in', rel)

    for rel, (old_price, new_price, old_count, new_count) in HOME.items():
        path = os.path.join(ROOT, rel)
        html = open(path, encoding='utf-8').read()
        if old_price not in html:
            problems.append('%s: offer price block not found exactly once' % rel)
            continue
        html = html.replace(old_price, new_price, 1)
        if old_count not in html:
            problems.append('%s: plan count wording not found' % rel)
            continue
        html = html.replace(old_count, new_count, 1)
        open(path, 'w', encoding='utf-8').write(html)
        print('homepage card updated:', rel)

    if problems:
        for p in problems:
            print('FAIL:', p)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())

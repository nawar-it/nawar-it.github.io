#!/usr/bin/env python3
"""Show every price in Egyptian pounds as well as dollars.

The plan is sold in dollars. The pound figure is the same price at one stated rate, and the
rate is stored in data/rates.json with the day it was taken and where it came from - never
typed into a page and never a live lookup, so a page always shows a figure that can be
explained at the till.

Run: python3 sync/apply_egp.py [--dry-run]
"""
import json
import os
import re
import sys
from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DRY = '--dry-run' in sys.argv
RATES = os.path.join(ROOT, 'data', 'rates.json')
AR_DIGITS = str.maketrans('0123456789', '٠١٢٣٤٥٦٧٨٩')
AR_MONTHS = {1: 'يناير', 2: 'فبراير', 3: 'مارس', 4: 'أبريل', 5: 'مايو', 6: 'يونيو',
             7: 'يوليو', 8: 'أغسطس', 9: 'سبتمبر', 10: 'أكتوبر', 11: 'نوفمبر', 12: 'ديسمبر'}
CARD = re.compile(r'(<p class="(?:site-plan-card-price|site-floor-value)"[^>]*data-usd="([0-9.]+)"[^>]*>.*?)</p>', re.S)
INLINE = re.compile(r'(<span data-usd="([0-9.]+)"[^>]*>)([^<]*)</span>')


def rate():
    try:
        return json.load(open(RATES, encoding='utf-8'))['EGP']
    except Exception:
        return None


def pounds(usd, per_usd):
    return int((Decimal(str(usd)) * Decimal(str(per_usd))).quantize(Decimal('1'), rounding=ROUND_HALF_UP))


def egp_label(usd, per_usd, arabic):
    n = '{:,}'.format(pounds(usd, per_usd))
    return ('≈ %s ج.م' % n.translate(AR_DIGITS)) if arabic else ('≈ EGP %s' % n)


def when_text(iso, arabic=False):
    try:
        d = datetime.fromisoformat(str(iso).replace('Z', '+00:00'))
    except Exception:
        return ''
    if arabic:
        return ('%d %s %d' % (d.day, AR_MONTHS[d.month], d.year)).translate(AR_DIGITS)
    return '%d %s %d' % (d.day, d.strftime('%B'), d.year)


def strip_previous(html):
    """A re-run replaces the figures instead of stacking a second set on top of them."""
    html = re.sub(r'<span class="site-price-egp">.*?</span>', '', html, flags=re.S)
    html = re.sub(r'<span class="site-price-egp-inline">.*?</span>', '', html, flags=re.S)
    html = re.sub(r'<p class="site-rate-note">.*?</p>', '', html, flags=re.S)
    return html


def note(arabic, r):
    per = r['per_usd']
    day = when_text(r.get('as_of') or r.get('read_at'), arabic)
    if arabic:
        return ('<p class="site-rate-note">الأسعار محددة بالدولار الأمريكي. الشكل بالجنيه المصري هو السعر نفسه '
                'بسعر %s جنيهًا للدولار، وهو %s بتاريخ %s، والتحصيل يتم بالجنيه على هذا الأساس.</p>'
                % (str(per).translate(AR_DIGITS), r.get('source_ar') or r.get('source', ''), day))
    return ('<p class="site-rate-note">Prices are set in US dollars. The Egyptian pound figure is the same '
            'price at EGP %s to the dollar, the %s rate published on %s; the charge is settled in pounds on '
            'that basis.</p>' % (per, r.get('source', ''), day))


def main():
    r = rate()
    if not r:
        print('no EGP rate in data/rates.json: nothing written')
        return 0
    per = r['per_usd']
    touched = 0
    for base, dirs, fs in os.walk(ROOT):
        dirs[:] = [d for d in dirs if d not in ('.git', 'node_modules')]
        for f in fs:
            if not f.endswith('.html'):
                continue
            p = os.path.join(base, f)
            html = open(p, encoding='utf-8').read()
            if 'data-usd=' not in html:
                continue
            arabic = os.sep + 'ar' + os.sep in p or '/ar/' in p.replace('\\', '/')
            html = strip_previous(html)
            before = html
            html = CARD.sub(lambda m: '%s<span class="site-price-egp">%s</span></p>'
                            % (m.group(1), egp_label(m.group(2), per, arabic)), html)

            # a bare price inside a span, in prose or a hosting card: the pound figure sits
            # inline next to it so the sentence keeps its shape
            html = INLINE.sub(lambda m: '%s%s <span class="site-price-egp-inline">%s</span></span>'
                              % (m.group(1), m.group(3), egp_label(m.group(2), per, arabic)), html)
            if 'site-rate-note' not in html:
                html = html.replace('</body>', note(arabic, r) + '</body>', 1)
            if html != before:
                touched += 1
                if not DRY:
                    open(p, 'w', encoding='utf-8').write(html)
    print('%s: %d pages carry EGP at %s to the dollar' % ('dry run' if DRY else 'written', touched, per))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

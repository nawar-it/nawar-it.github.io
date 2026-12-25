#!/usr/bin/env python3
"""Turn a supplier row into a plan card, in the markup the hand-built cards already use.

The engine rewrites the price inside a card it finds. This is the other half: making the
card in the first place, so a supplier row we have never sold can become a plan without
anyone typing HTML.

  python3 sync/cards.py show "Server AMD Ryzen 7700" 128GB DDR5 "2x1TB NVMe" 8 "3.80 GHz" 418.50

The markup is copied from /dedicated/ card for card: same classes, same tick icon, same
order link with item, desc, code and usd. Nothing here invents a style.
"""
import json
import os
import re
import sys
from decimal import Decimal, ROUND_HALF_UP, ROUND_CEILING
from urllib.parse import quote

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CODES = os.path.join(ROOT, 'sync', 'codes.json')
ORDER_URL = 'https://nawar-admin.nwarictpro.workers.dev/request'
ORDER_IMG = '/assets/services/08-proxmox-ve-install.webp'

TICK = ('<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" '
        'focusable="false"><path d="M4 12.5l5 5L20 6.5"></path></svg>')
ARROW = ('<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
         'stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" '
         'focusable="false"><path d="M5 12h14M13 6l6 6-6 6"></path></svg>')

AR_DIGITS = str.maketrans('0123456789', '٠١٢٣٤٥٦٧٨٩')
UNIT_AR = {'GB': 'جيجابايت', 'TB': 'تيرابايت'}


# ---- the row, said the way a card says it -----------------------------------
def model_name(name):
    """'Server AMD Ryzen 7700' -> 'AMD Ryzen 7700'. The vendor's own words, nothing invented."""
    return re.sub(r'^\s*Server\s*', '', (name or '')).strip()


def clock(cpu):
    """'8 x 3.80 GHz' -> ('3.8', False); '4 x 3.50 GHz+' -> ('3.5', True)."""
    m = re.search(r'([\d.]+)\s*GHz', cpu or '')
    if not m:
        return None, False
    ghz = m.group(1).rstrip('0').rstrip('.') or '0'
    return ghz, '+' in (cpu or '')


def _units(text):
    """'2x1TB NVMe' -> '2 × 1 TB NVMe'; '2TB SSD+2TB NVMe' -> '2 TB SSD + 2 TB NVMe'."""
    t = re.sub(r'(\d+)\s*[x×]\s*(\d+)\s*(GB|TB)', r'\1 × \2 \3', text or '')
    t = re.sub(r'(\d+)\s*(GB|TB)', r'\1 \2', t)
    t = re.sub(r'\s*\+\s*', ' + ', t)
    return re.sub(r'\s+', ' ', t).strip()


def ar_num(text):
    return str(text).translate(AR_DIGITS)


def bullets(row, lang='en'):
    cores = row.get('cores')
    ghz, plus = clock(row.get('cpu'))
    model = model_name(row.get('name'))
    ram = row.get('ram') or ''
    disk = row.get('disk') or ''
    if lang == 'ar':
        ram_ar = re.sub(r'(\d+)\s*(GB|TB)', lambda m: '%s %s' % (ar_num(m.group(1)), UNIT_AR[m.group(2)]), ram)
        disk_ar = re.sub(r'(\d+)\s*(GB|TB)', lambda m: '%s %s' % (ar_num(m.group(1)), UNIT_AR[m.group(2)]), _units(disk))
        # A Latin model name inside an Arabic line is what breaks the first bullet: the
        # name and the clock fight for the same end of the line and the comma glues itself
        # to the wrong side. Give the name its own line and the clock its own line.
        if model and re.match(r'[A-Za-z]', model):
            out = [model]
            if cores and ghz:
                out.append('%s × %s جيجاهرتز%s' % (ar_num(cores), ar_num(ghz), '+' if plus else ''))
            return out + [ram_ar, disk_ar, 'عتاد كامل بلا مشاركة']
        head = model
        if cores and ghz:
            head = '%s، %s × %s جيجاهرتز%s' % (model, ar_num(cores), ar_num(ghz), '+' if plus else '')
        return [head, ram_ar, disk_ar, 'عتاد كامل بلا مشاركة']
    head = model
    if cores and ghz:
        head = '%s, %s × %s GHz%s' % (model, cores, ghz, '+' if plus else '')
    return [head, _units(ram), _units(disk), 'Full hardware, no sharing']


def desc(row, code, lang='en'):
    parts = bullets(row, lang)[:3]
    sep = '، ' if lang == 'ar' else ', '
    return code + (' — ' if lang != 'ar' else ' — ') + sep.join(parts)


def card(code, row, price, lang='en'):
    shown = int(Decimal(str(price)).quantize(Decimal('1'), rounding=ROUND_HALF_UP))
    suffix = '/شهر' if lang == 'ar' else '/month'
    lis = ''.join('<li>%s <span>%s</span></li>' % (TICK, b) for b in bullets(row, lang))
    href = ('%s?item=%s%s&img=%s&desc=%s&code=%s&usd=%d'
            % (ORDER_URL, quote(code), '&lang=ar' if lang == 'ar' else '', quote(ORDER_IMG),
               quote(desc(row, code, lang)), quote(code),
               int(Decimal(str(price)).quantize(Decimal('1'), rounding=ROUND_CEILING))))
    cta = 'اطلب الآن' if lang == 'ar' else 'Request now'
    return ('<article class="site-plan-card"><h2 class="site-plan-card-name">%s</h2>'
            '<p class="site-plan-card-price" dir="ltr" data-usd="%.2f">$%d<span>%s</span></p>'
            '<ul class="site-plan-card-list">%s</ul>'
            '<a class="site-btn site-btn-accent site-order-btn" href="%s" rel="noreferrer" '
            'target="_blank">%s %s</a></article>'
            % (code, float(price), shown, suffix, lis, href, cta, ARROW))


# ---- putting a card on a page -----------------------------------------------
def insert_cards(html, new_cards):
    """Append cards to the page's card grid, before the grid's closing tag."""
    if not new_cards:
        return html
    marker = 'class="site-plan-cards"'
    i = html.find(marker)
    if i < 0:
        raise SystemExit('no card grid on the page')
    start = html.rfind('<', 0, i)
    depth = 0
    j = start
    while j < len(html):
        m = re.compile(r'</?div\b', re.I).search(html, j)
        if not m:
            raise SystemExit('card grid is not closed')
        depth += -1 if m.group(0).startswith('</') else 1
        if depth == 0:
            return html[:m.start()] + ''.join(new_cards) + html[m.start():]
        j = m.end()
    raise SystemExit('card grid is not closed')


# ---- codes -------------------------------------------------------------------
def load_codes():
    try:
        return json.load(open(CODES, encoding='utf-8'))
    except Exception:
        return {}


def save_codes(codes):
    json.dump(codes, open(CODES, 'w', encoding='utf-8'), indent=1, ensure_ascii=False, sort_keys=True)


def row_key(row):
    """A row's identity for code assignment: the box itself, not its price."""
    flat = lambda s: re.sub(r'\s+', ' ', str(s or '')).strip().lower()
    return '|'.join([flat(model_name(row.get('name'))), flat(row.get('ram')), flat(row.get('disk'))])


def next_code(taken, prefix='ND '):
    n = 0
    for c in taken:
        m = re.match(r'^%s(\d+)$' % re.escape(prefix), str(c))
        if m:
            n = max(n, int(m.group(1)))
    return '%s%d' % (prefix, n + 1)


def code_for(row, codes, taken, prefix='ND '):
    """The code this row already has, or the next free one. Stable across runs."""
    key = row_key(row)
    if key in codes:
        return codes[key]
    code = next_code(taken, prefix)
    codes[key] = code
    return code


def main():
    a = sys.argv[1:]
    if not a or a[0] != 'show':
        print(__doc__)
        return 0
    row = {'name': a[1], 'ram': a[2], 'disk': a[3], 'cores': int(a[4]), 'cpu': a[5]}
    print(card('ND 9', row, float(a[6]), 'en'))
    print()
    print(card('ND 9', row, float(a[6]), 'ar'))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

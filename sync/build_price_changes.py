#!/usr/bin/env python3
"""Build /price-changes/ from data/price-changes.json.

The log is written by sync/price_sync.py every time a supplier price moves, a plan is
marked unavailable, or a new supplier row is added. This script turns it into two pages,
English and Arabic, using the site's own shell so the header, trust bar, footer, beacon
and tracker stay identical to every other page.

Run: python3 sync/build_price_changes.py
"""
import json
import os
import re
from datetime import datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOG = os.path.join(ROOT, 'data', 'price-changes.json')
SHELL_EN = os.path.join(ROOT, 'terms', 'index.html')
SHELL_AR = os.path.join(ROOT, 'ar', 'terms', 'index.html')
OUT_EN = os.path.join(ROOT, 'price-changes', 'index.html')
OUT_AR = os.path.join(ROOT, 'ar', 'price-changes', 'index.html')

MAX_ROWS = 200
EN_MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']
AR_MONTHS = ['يناير', 'فبراير', 'مارس', 'أبريل', 'مايو', 'يونيو',
             'يوليو', 'أغسطس', 'سبتمبر', 'أكتوبر', 'نوفمبر', 'ديسمبر']
AR_DIGITS = str.maketrans('0123456789', '٠١٢٣٤٥٦٧٨٩')


def load():
    try:
        rows = json.load(open(LOG, encoding='utf-8'))
        return rows if isinstance(rows, list) else []
    except Exception:
        return []


def money(v):
    if v is None:
        return None
    return '%.2f' % float(v)


def when(iso, arabic=False):
    try:
        d = datetime.fromisoformat(str(iso).replace('Z', '+00:00'))
    except Exception:
        return ''
    if arabic:
        return ('%d %s %d' % (d.day, AR_MONTHS[d.month - 1], d.year)).translate(AR_DIGITS)
    return '%d %s %d' % (d.day, EN_MONTHS[d.month - 1], d.year)


def row_cells(r, arabic=False):
    before = money(r.get('before'))
    after = money(r.get('after'))
    action = r.get('action')
    dash = '—'
    if arabic:
        if action == 'added':
            change = 'أُضيف بسعر %s دولار' % (after.translate(AR_DIGITS) if after else dash)
        elif action == 'unavailable':
            change = 'أصبح غير متاح (كان %s دولار)' % (before.translate(AR_DIGITS) if before else dash)
        else:
            change = 'من %s إلى %s دولار' % ((before or dash).translate(AR_DIGITS),
                                            (after or dash).translate(AR_DIGITS))
        return [when(r.get('at'), True), r.get('plan') or dash, change]
    if action == 'added':
        change = 'Added at $%s' % (after or dash)
    elif action == 'unavailable':
        change = 'No longer available (was $%s)' % (before or dash)
    else:
        change = '$%s to $%s' % (before or dash, after or dash)
    return [when(r.get('at')), r.get('plan') or dash, change]


def content(rows, arabic=False):
    rows = sorted(rows, key=lambda r: str(r.get('at') or ''), reverse=True)[:MAX_ROWS]
    if arabic:
        eyebrow, h1 = 'الأسعار', 'تغيّرات الأسعار'
        lead = ('كل تغيير طبّقناه على سعر خطة من مزوّد، بتاريخه وما كان عليه وما صار إليه. '
                'الأسعار بالدولار الأمريكي، وتشمل هامشنا.')
        col_when, col_plan, col_change = 'التاريخ', 'الخطة', 'التغيير'
        empty = 'لا توجد تغييرات مسجّلة بعد. تعود هذه الصفحة إلى الظهور هنا في أول تغيير.'
    else:
        eyebrow, h1 = 'Prices', 'Price changes'
        lead = ('Every change we have applied to a supplier plan, with the date, what it was '
                'and what it became. Prices are in US dollars and include our margin.')
        col_when, col_plan, col_change = 'Date', 'Plan', 'Change'
        empty = 'No changes recorded yet. The first supplier price move will appear here.'

    if rows:
        head = '<tr><th scope="col">%s</th><th scope="col">%s</th><th scope="col">%s</th></tr>' % (
            col_when, col_plan, col_change)
        body = ''.join(
            '<tr><td>%s</td><td>%s</td><td>%s</td></tr>' % tuple(row_cells(r, arabic))
            for r in rows)
        table = ('<div class="site-price-changes-wrap"><table class="site-price-changes">'
                 '<caption class="site-visually-hidden">%s</caption>'
                 '<thead>%s</thead><tbody>%s</tbody></table></div>' % (h1, head, body))
    else:
        table = '<p class="site-lead">%s</p>' % empty

    dirattr = ' dir="rtl"' if arabic else ''
    return ('<div id="site-main" class="site-main">'
            '<section class="site-section site-section--banner"><section class="site-banner">'
            '<div class="site-banner-inner"><div class="site-banner-copy">'
            '<p class="site-banner-eyebrow">%s</p><h1 class="site-banner-title">%s</h1>'
            '<p class="site-banner-lead">%s</p></div></div></section></section>'
            '<section class="site-section"><div class="site-section-inner">%s</div></section>'
            '</div>' % (eyebrow, h1, lead, table))


def page(shell_path, out_path, arabic=False, rows=None):
    s = open(shell_path, encoding='utf-8').read()
    i = s.find('<div id="site-main"')
    j = s.find('<footer class="site-footer">')
    assert i > 0 and j > i, 'shell markers not found in %s' % shell_path
    new = s[:i] + content(rows or [], arabic) + s[j:]

    # head: title, description, canonical, social tags and structured data
    if arabic:
        title = 'تغيّرات الأسعار | Nawar IT Solutions'
        desc = 'كل تغيير طبّقناه على سعر خطة من مزوّد، بتاريخه وما كان عليه وما صار إليه.'
        path = '/ar/price-changes/'
    else:
        title = 'Price changes | Nawar IT Solutions'
        desc = 'Every change applied to a supplier plan, with the date, the old price and the new one.'
        path = '/price-changes/'
    new = re.sub(r'<title>.*?</title>', '<title>%s</title>' % title, new, count=1, flags=re.S)
    new = re.sub(r'(<meta name="description" content=")[^"]*(")',
                 lambda m: m.group(1) + desc + m.group(2), new, count=1)
    new = re.sub(r'(<link rel="canonical" href=")[^"]*(")',
                 lambda m: m.group(1) + 'https://nawar-it.github.io' + path + m.group(2), new, count=1)
    new = re.sub(r'(<meta property="og:title" content=")[^"]*(")',
                 lambda m: m.group(1) + title + m.group(2), new)
    new = re.sub(r'(<meta property="og:description" content=")[^"]*(")',
                 lambda m: m.group(1) + desc + m.group(2), new)
    new = re.sub(r'(<meta property="og:url" content=")[^"]*(")',
                 lambda m: m.group(1) + 'https://nawar-it.github.io' + path + m.group(2), new)
    new = new.replace('https://nawar-it.github.io/terms/#webpage',
                      'https://nawar-it.github.io%s#webpage' % path)
    new = new.replace('https://nawar-it.github.io/terms/',
                      'https://nawar-it.github.io%s' % path)
    new = new.replace('"name":"Terms of Service"', '"name":"%s"' % title.split(' | ')[0])

    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    open(out_path, 'w', encoding='utf-8').write(new)
    return len(new)


SAMPLE = [
    {'at': '2026-12-24T06:00:00+00:00', 'plan': 'NV 8', 'action': 'price', 'before': 27.90, 'after': 29.10},
    {'at': '2026-12-23T18:00:00+00:00', 'plan': 'ND 5', 'action': 'added', 'before': None, 'after': 433.50},
    {'at': '2026-12-23T12:00:00+00:00', 'plan': 'NS 3', 'action': 'unavailable', 'before': 24.30, 'after': None},
]


def main():
    rows = load()
    a = page(SHELL_EN, OUT_EN, False, rows)
    b = page(SHELL_AR, OUT_AR, True, rows)
    print('price-changes: %d entries, en %d bytes, ar %d bytes' % (len(rows), a, b))
    if '--preview' in os.sys.argv:
        # A copy with sample rows, under /preview/ where the analytics and the tracker are
        # already excluded, so the table itself can be looked at before a real move happens.
        pe = os.path.join(ROOT, 'preview', 'price-changes', 'index.html')
        n = page(SHELL_EN, pe, False, SAMPLE)
        t = open(pe, encoding='utf-8').read()
        t = t.replace("<div id=\"site-main\" class=\"site-main\">",
                      "<div id=\"site-main\" class=\"site-main\"><p class=\"site-fineprint\">"
                      "Preview only: these three rows are samples, not real changes.</p>", 1)
        open(pe, 'w', encoding='utf-8').write(t)
        print('preview written: %d bytes' % n)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

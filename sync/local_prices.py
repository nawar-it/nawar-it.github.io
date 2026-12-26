#!/usr/bin/env python3
"""Show each price in the visitor's own currency, as a display-only approximation.

The dollar price is the price: it is what is stored, what is printed first and what is
charged. Beside it every price carries one figure per currency in data/rates.json, each
worked out here from that stored rate and its date. Nothing is converted in the browser:
the page already holds every figure, and the script only decides which one to show, from
the visitor's timezone and language. No country match, no rate, no figure.

Run: python3 sync/local_prices.py [--dry-run]
"""
import json, os, re, sys
from decimal import Decimal, ROUND_CEILING

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DRY = '--dry-run' in sys.argv
RATES = json.load(open(os.path.join(ROOT, 'data/rates.json'), encoding='utf-8'))
AR_DIGITS = str.maketrans('0123456789', '٠١٢٣٤٥٦٧٨٩')
AR_MONTHS = {1: 'يناير', 2: 'فبراير', 3: 'مارس', 4: 'أبريل', 5: 'مايو', 6: 'يونيو',
             7: 'يوليو', 8: 'أغسطس', 9: 'سبتمبر', 10: 'أكتوبر', 11: 'نوفمبر', 12: 'ديسمبر'}
# the currencies a visitor is shown, in the order they are written into the page
SHOW = ['EGP', 'SAR', 'AED', 'QAR', 'KWD', 'EUR', 'GBP']
# EGP is printed as the base price by sync/egp_base.py, so it is not repeated in the container
SHOW_CONTAINER = ['SAR', 'AED', 'QAR', 'KWD', 'EUR', 'GBP']
WHOLE = {'EGP', 'SAR', 'AED', 'QAR'}
THREE = {'KWD'}
AR_NAME = {'EGP': 'ج.م', 'SAR': 'ر.س', 'AED': 'د.إ', 'QAR': 'ر.ق', 'KWD': 'د.ك',
           'EUR': 'يورو', 'GBP': 'إسترليني'}
SYMBOL = {'EUR': '€', 'GBP': '£'}


def figure(usd, code):
    """The shortest honest form: no decimals, and always rounded up, never down.

    Under 100 it is a whole unit, under 1,000 a multiple of ten, under 10,000 a multiple of
    a hundred, above that a multiple of a thousand. A customer reading 10,800 instead of
    10,786 is reading a shorter number that never understates what the price costs."""
    per = Decimal(str(RATES[code]['per_usd']))
    v = Decimal(str(usd)) * per
    if v < 100:
        step = Decimal('1')
    elif v < 1000:
        step = Decimal('10')
    elif v < 10000:
        step = Decimal('100')
    else:
        step = Decimal('1000')
    n = (v / step).to_integral_value(rounding=ROUND_CEILING) * step
    return '{:,}'.format(int(n))


def label(usd, code, arabic):
    s = figure(usd, code)
    if arabic:
        s = s.translate(AR_DIGITS)
        if code == 'EGP':
            return '≈ %s ج.م' % s
        if code in SYMBOL:
            return '≈ %s %s' % (s, AR_NAME[code])
        return '≈ %s %s' % (s, AR_NAME[code])
    if code in SYMBOL:
        return '≈ %s%s' % (SYMBOL[code], s)
    return '≈ %s %s' % (code, s)


def note(code, arabic):
    r = RATES[code]
    y, m, d = r['as_of'].split('-')
    if arabic:
        return ('الأسعار بالدولار الأمريكي. الرقم %s هو السعر نفسه بسعر صرف %s لكل دولار، '
                'مأخوذ من %s بتاريخ %s %s %s؛ وتُحصَّل القيمة بالعملة المحلية على هذا الأساس.'
                % (AR_NAME[code], ('%s' % r['per_usd']).translate(AR_DIGITS), r['source'],
                   str(int(d)).translate(AR_DIGITS), AR_MONTHS[int(m)], str(int(y)).translate(AR_DIGITS)))
    return ('Prices are set in US dollars. The %s figure is the same price at %s %s to the dollar, '
            'the %s rate taken on %s %s %s; the charge is settled on that basis.'
            % (r['name'].lower(), code, r['per_usd'], r['source'], int(d),
               ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August',
                'September', 'October', 'November', 'December'][int(m) - 1], y))


PRICE = re.compile(r'<span class="site-price-egp(?:-inline)?">[^<]*</span>')
USD_ATTR = re.compile(r'data-usd="([0-9.]+)"')
RATENOTE = re.compile(r'<p class="site-rate-note">.*?</p>', re.S)


def build_span(usd, arabic):
    parts = []
    for code in SHOW_CONTAINER:
        parts.append('<span class="site-price-local-f" data-cur="%s" hidden>%s</span>'
                     % (code, label(usd, code, arabic)))
    return ' <span class="site-price-local">%s</span>' % ''.join(parts)


def build_notes(arabic):
    out = ['<p class="site-rate-note" data-rate-note>Prices are set in US dollars; no local figure is shown here.</p>']
    for code in SHOW:
        out.append('<p class="site-rate-note" data-cur="%s" hidden>%s</p>' % (code, note(code, arabic)))
    return ''.join(out)


CONTAINER = '<span class="site-price-local">'


CARD_PRICE = re.compile(r'<(p|span|div) class="[^"]*(?:site-plan-card-price|site-side-price|site-floor-value)[^"]*"([^>]*)>', re.S)




USD_ATTR = re.compile(r'data-usd="([0-9.]+)"')
RATENOTE = re.compile(r'<p class="site-rate-note">.*?</p>', re.S)


def element_end(html, start, tag):
    """Where the element that opens before `start` closes, counting nested same-tag elements.

    A price element can hold a span of its own (the dollar figure beside the pound price), so
    stopping at the first closing tag would put a new container inside that span."""
    open_re = re.compile(r'<%s\b' % tag, re.I)
    close_tag = '</%s>' % tag
    depth, j = 1, start
    while depth and j < len(html):
        nxt_open = open_re.search(html, j)
        nxt_close = html.find(close_tag, j)
        if nxt_close == -1:
            return None
        if nxt_open is not None and nxt_open.start() < nxt_close:
            depth += 1
            j = nxt_open.end()
        else:
            depth -= 1
            j = nxt_close + len(close_tag)
    return j if depth == 0 else None


def add_missing(html, arabic):
    """Give a local figure to any price element that has none yet.

    The element is walked to its own closing tag, never to the next one of a similar kind:
    a price paragraph holds a nested span, and stopping at that span's close is how a
    half-written container once landed in the page."""
    out, i = [], 0
    while True:
        m = CARD_PRICE.search(html, i)
        if not m:
            out.append(html[i:])
            break
        tag, attrs = m.group(1), m.group(2)
        close_tag = '</%s>' % tag
        close = element_end(html, m.end(), tag)
        if close is not None:
            close -= len(close_tag)
        if 'data-usd="' not in attrs or close is None or close == -1:
            out.append(html[i:m.end()])
            i = m.end()
            continue
        usd = re.search(r'data-usd="([0-9.]+)"', attrs).group(1)
        body = html[m.end():close]
        out.append(html[i:m.end()])
        out.append(body if 'site-price-local' in body else body + build_span(usd, arabic))
        out.append(close_tag)
        i = close + len(close_tag)
    return ''.join(out)


def span_end(html, start):
    """Where the container that opens at `start` closes, or None when it never does."""
    depth, j = 1, start + len(CONTAINER)
    while depth and j < len(html):
        nxt_open = html.find('<span', j)
        nxt_close = html.find('</span>', j)
        if nxt_close == -1:
            return None
        if nxt_open != -1 and nxt_open < nxt_close:
            depth += 1
            j = nxt_open + 5
        else:
            depth -= 1
            j = nxt_close + 7
    return j if depth == 0 else None


def price_for(html, start):
    """The dollar price a container belongs to: the nearest one in the same card."""
    floor = html.rfind('<article', 0, start)
    if floor == -1:
        floor = html.rfind('</article>', 0, start)
    floor = max(floor, 0)
    found = None
    for m in USD_ATTR.finditer(html, floor, start):
        found = m
    return found


def rerender(html, arabic):
    """Rewrite every existing local-price container from the dollar price beside it."""
    out, i = [], 0
    while True:
        start = html.find(CONTAINER, i)
        if start == -1:
            out.append(html[i:])
            break
        end = span_end(html, start)
        m = price_for(html, start)
        if end is None or m is None:
            out.append(html[i:start + len(CONTAINER)])
            i = start + len(CONTAINER)
            continue
        out.append(html[i:start])
        out.append(build_span(m.group(1), arabic).lstrip())
        i = end
    return ''.join(out)


def main():
    touched = 0
    for base, dirs, fs in os.walk(ROOT):
        dirs[:] = [d for d in dirs if d not in ('.git', 'node_modules')]
        for f in sorted(fs):
            if not f.endswith('.html'):
                continue
            path = os.path.join(base, f)
            if '/preview/' in path.replace(os.sep, '/'):
                continue
            html = open(path, encoding='utf-8').read()
            arabic = '/ar/' in path.replace(os.sep, '/') or 'dir="rtl"' in html
            new = html
            # every price that carries a pound figure today gets one figure per currency
            def price_sub(m, _html=new):
                start = _html.rfind('data-usd="', 0, m.start())
                if start == -1:
                    return m.group(0)
                v = re.match(r'data-usd="([0-9.]+)"', _html[start:])
                if not v:
                    return m.group(0)
                return build_span(v.group(1), arabic)
            new = PRICE.sub(price_sub, new)
            # a price that arrived without a local figure (a card added by the price engine)
            new = add_missing(new, arabic)
            # a page already carrying the per-currency figures: rewrite them from the data
            new = rerender(new, arabic)
            new = RATENOTE.sub(build_notes(arabic), new)
            if 'site-price-local' in new and 'class="site-rate-note" data-cur=' not in new and '</body>' in new:
                new = new.replace('</body>', build_notes(arabic) + '\n</body>', 1)
            if new != html:
                if not DRY:
                    open(path, 'w', encoding='utf-8').write(new)
                touched += 1
    print('%d page(s) %s' % (touched, 'would change' if DRY else 'rewritten'))
    return 0


if __name__ == '__main__':
    sys.exit(main())

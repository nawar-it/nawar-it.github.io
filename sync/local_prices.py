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
from decimal import Decimal, ROUND_HALF_UP

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DRY = '--dry-run' in sys.argv
RATES = json.load(open(os.path.join(ROOT, 'data/rates.json'), encoding='utf-8'))
AR_DIGITS = str.maketrans('0123456789', '٠١٢٣٤٥٦٧٨٩')
AR_MONTHS = {1: 'يناير', 2: 'فبراير', 3: 'مارس', 4: 'أبريل', 5: 'مايو', 6: 'يونيو',
             7: 'يوليو', 8: 'أغسطس', 9: 'سبتمبر', 10: 'أكتوبر', 11: 'نوفمبر', 12: 'ديسمبر'}
# the currencies a visitor is shown, in the order they are written into the page
SHOW = ['EGP', 'SAR', 'AED', 'QAR', 'KWD', 'EUR', 'GBP']
WHOLE = {'EGP', 'SAR', 'AED', 'QAR'}
THREE = {'KWD'}
AR_NAME = {'EGP': 'ج.م', 'SAR': 'ريال', 'AED': 'درهم', 'QAR': 'ريال قطري', 'KWD': 'دينار كويتي',
           'EUR': 'يورو', 'GBP': 'جنيه إسترليني'}
SYMBOL = {'EUR': '€', 'GBP': '£'}


def figure(usd, code):
    per = Decimal(str(RATES[code]['per_usd']))
    v = Decimal(str(usd)) * per
    if code in WHOLE:
        q = Decimal('1')
    elif code in THREE:
        q = Decimal('0.001')
    else:
        q = Decimal('0.01')
    n = v.quantize(q, rounding=ROUND_HALF_UP)
    s = '{:,}'.format(n)
    if q == Decimal('0.01') and n == n.to_integral_value():
        s = '{:,}'.format(n) + '.00'
    return s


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
RATENOTE = re.compile(r'<p class="site-rate-note">.*?</p>', re.S)


def build_span(usd, arabic):
    parts = []
    for code in SHOW:
        parts.append('<span class="site-price-local-f" data-cur="%s" hidden>%s</span>'
                     % (code, label(usd, code, arabic)))
    return ' <span class="site-price-local">%s</span>' % ''.join(parts)


def build_notes(arabic):
    out = ['<p class="site-rate-note" data-rate-note>Prices are set in US dollars; no local figure is shown here.</p>']
    for code in SHOW:
        out.append('<p class="site-rate-note" data-cur="%s" hidden>%s</p>' % (code, note(code, arabic)))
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

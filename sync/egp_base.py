#!/usr/bin/env python3
"""Egyptian pounds are the price a visitor reads; the dollar stays beside it.

The stored price is still the dollar figure in data-usd and data/prices.json. This script
only changes what is printed: every price element that shows "$N" now shows the pound
figure worked out from the stored rate first, then "≈ $N" beside it, so a visitor, a
reviewer or a crawler reads a pound price without running any script. The other currencies
keep their existing hidden figures.

Run: python3 sync/egp_base.py [--dry-run]
"""
import glob, json, os, re, sys
from decimal import Decimal, ROUND_CEILING

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DRY = '--dry-run' in sys.argv
RATES = json.load(open(os.path.join(ROOT, 'data/rates.json'), encoding='utf-8'))
AR_DIGITS = str.maketrans('0123456789', '٠١٢٣٤٥٦٧٨٩')
AR_MONTHS = {1: 'يناير', 2: 'فبراير', 3: 'مارس', 4: 'أبريل', 5: 'مايو', 6: 'يونيو',
             7: 'يوليو', 8: 'أغسطس', 9: 'سبتمبر', 10: 'أكتوبر', 11: 'نوفمبر', 12: 'ديسمبر'}
EN_MONTHS = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August',
             'September', 'October', 'November', 'December']


def figure(usd):
    """The pound figure, rounded up on the same steps the site already uses."""
    v = Decimal(str(usd)) * Decimal(str(RATES['EGP']['per_usd']))
    step = Decimal('1') if v < 100 else Decimal('10') if v < 1000 else Decimal('100') if v < 10000 else Decimal('1000')
    n = (v / step).to_integral_value(rounding=ROUND_CEILING) * step
    return '{:,}'.format(int(n))


def base(usd, arabic):
    f = figure(usd)
    if arabic:
        return '%s ج.م' % f.translate(AR_DIGITS)
    return 'EGP %s' % f


def usd_label(usd, arabic):
    v = float(usd)
    s = ('%d' % v) if v.is_integer() else ('%.2f' % v)
    return '≈ %s%s' % ('$', s)


# "$24" or "$1,299" directly after a data-usd attribute, with nothing else in between
PRICE_TEXT = re.compile(r'(data-usd="([0-9.]+)"[^>]*>)(\s*)\$\s*([0-9][0-9,]*(?:\.[0-9]{2})?)')
HIDDEN_EGP = re.compile(r'<span class="site-price-local-f" data-cur="EGP" hidden>[^<]*</span>')


def convert_prices(html, arabic):
    def sub(m):
        tag, usd, space, shown = m.group(1), m.group(2), m.group(3), m.group(4)
        if 'site-price-usd' in html[m.start():m.start() + 400]:
            return m.group(0)
        return '%s%s <span class="site-price-usd">%s</span>' % (tag, base(usd, arabic), usd_label(shown.replace(',', ''), arabic))
    return PRICE_TEXT.sub(sub, html)


# a pound figure already printed after a data-usd attribute, so a price change rewrites it in place
BASE_TEXT = re.compile(r'(data-usd="([0-9.]+)"[^>]*>\s*)(EGP\s[\d,]+|[\d\u0660-\u0669][\d\u0660-\u0669,]*\s*ج\.م)')


def rebuild_base(html, arabic):
    """Rewrite a pound figure that is already on the page from the dollar price beside it."""
    def sub(m):
        return m.group(1) + base(m.group(2), arabic)
    return BASE_TEXT.sub(sub, html)


AR_CUR_NAME = {'EGP': 'الجنيه المصري', 'SAR': 'الريال السعودي', 'AED': 'الدرهم الإماراتي',
               'QAR': 'الريال القطري', 'KWD': 'الدينار الكويتي', 'EUR': 'اليورو', 'GBP': 'الجنيه الإسترليني'}


def note(code, arabic):
    r = RATES[code]
    y, m, d = r['as_of'].split('-')
    egp = RATES['EGP']['per_usd']
    if arabic:
        return ('الأسعار بالجنيه المصري، والرقم بالدولار بجانبها هو السعر نفسه. '
                'الرقم %s محسوب بسعر صرف %s لكل دولار، مأخوذ من %s بتاريخ %s %s %s؛ '
                'وتُحصَّل القيمة على هذا الأساس.'
                % (AR_CUR_NAME.get(code, code), str(r['per_usd']).translate(AR_DIGITS), r['source'],
                   str(int(d)).translate(AR_DIGITS), AR_MONTHS[int(m)], str(int(y)).translate(AR_DIGITS)))
    return ('Prices are shown in Egyptian pounds, and the dollar figure beside each one is the same price. '
            'The %s figure is worked out at %s %s to the dollar, the %s rate taken on %s %s %s; '
            'the charge is settled on that basis.'
            % (r.get('name', code).lower(), r['per_usd'], code, r['source'], int(d), EN_MONTHS[int(m) - 1], y))


def main():
    touched = 0
    for base_dir, dirs, files in os.walk(ROOT):
        dirs[:] = [d for d in dirs if d not in ('.git', 'node_modules')]
        for f in sorted(files):
            if not f.endswith('.html'):
                continue
            path = os.path.join(base_dir, f)
            if '/preview/' in path.replace(os.sep, '/'):
                continue
            html = open(path, encoding='utf-8').read()
            arabic = '/ar/' in path.replace(os.sep, '/') or 'dir="rtl"' in html
            new = convert_prices(html, arabic)
            new = rebuild_base(new, arabic)
            new = HIDDEN_EGP.sub('', new)
            new = re.sub(r'<p class="site-rate-note" data-cur="([A-Z]{3})" hidden>.*?</p>',
                         lambda m: '<p class="site-rate-note" data-cur="%s" hidden>%s</p>' % (m.group(1), note(m.group(1), arabic)),
                         new, flags=re.S)
            new = new.replace('Prices are set in US dollars; no local figure is shown here.',
                              'Prices are shown in Egyptian pounds, with the US dollar alongside.')
            new = new.replace('Prices are set in US dollars.', 'Prices are shown in Egyptian pounds.')
            new = new.replace('الأسعار بالدولار الأمريكي; لا يوجد رقم محلي هنا.', 'الأسعار بالجنيه المصري، وبجانبها الدولار الأمريكي.')
            new = new.replace('الأسعار بالدولار الأمريكي.', 'الأسعار بالجنيه المصري.')
            new = new.replace('Prices are per month in US dollars.', 'Prices are per month in Egyptian pounds, with the dollar alongside.')
            new = new.replace('Prices in US dollars per month', 'Prices in Egyptian pounds per month, with the dollar alongside')
            new = new.replace('Prices in US dollars', 'Prices in Egyptian pounds, with the dollar alongside')
            new = new.replace('Prices are in US dollars', 'Prices are in Egyptian pounds, with the dollar alongside')
            new = new.replace('starting prices in US dollars', 'starting prices in Egyptian pounds')
            new = new.replace('بالدولار الأمريكي', 'بالجنيه المصري')
            new = new.replace('monthly, in US dollars.', 'monthly, in Egyptian pounds, with the dollar alongside.')
            new = new.replace('Billed monthly by us, in US dollars.', 'Billed monthly by us, in Egyptian pounds, with the dollar alongside.')
            new = new.replace('a starting price in US dollars', 'a starting price in Egyptian pounds')
            new = new.replace('الأسعار شهريًا بالدولار الأمريكي.', 'الأسعار شهريًا بالجنيه المصري، وبجانبها الدولار.')
            new = new.replace('Prices in USD', 'Prices in EGP')
            new = new.replace('الأسعار بالدولار', 'الأسعار بالجنيه المصري')
            new = new.replace('بالجنيه المصري الأمريكي', 'بالجنيه المصري')
            new = new.replace('الجنيه المصري الأمريكي', 'الجنيه المصري')
            if new != html:
                if not DRY:
                    open(path, 'w', encoding='utf-8').write(new)
                touched += 1
    print('%d page(s) %s' % (touched, 'would change' if DRY else 'rewritten'))


if __name__ == '__main__':
    main()

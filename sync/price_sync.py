#!/usr/bin/env python3
"""Keep our plan prices in step with the vendors' own price pages.

The margin lives here, once: OUR_MARGIN multiplies the vendor's cost.
Nothing in the pages is typed by hand afterwards.

Run: python3 sync/price_sync.py            (writes data/prices.json + the pages)
     python3 sync/price_sync.py --dry-run  (reports the diff, writes nothing)
"""
import json
import os
import re
import sys
import urllib.request
from decimal import Decimal, ROUND_HALF_UP
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DRY = '--dry-run' in sys.argv
UA = {'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) '
                    'Chrome/126.0 Safari/537.36',
      'Accept': 'text/html,application/xhtml+xml', 'Accept-Language': 'en-GB,en;q=0.9'}

# ---- the equation -----------------------------------------------------------
OUR_MARGIN = 1.5          # 50 percent on cost, in one place
EUR_USD = 1.20            # what we convert the vendor's euro at
ROUND_TO = 0.05           # prices land on five cents


def fetch(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=45) as r:
        return r.read().decode('utf-8', 'replace')


def to_html_text(page):
    """Strip tags but keep block boundaries so plan blocks stay separable."""
    page = re.sub(r'(?is)<(script|style)[^>]*>.*?</\1>', ' ', page)
    page = re.sub(r'(?i)</(div|p|li|tr|h1|h2|h3|h4|section|article)>', '\n', page)
    page = re.sub(r'(?s)<[^>]+>', ' ', page)
    page = page.replace('&nbsp;', ' ').replace('&euro;', '€').replace('&amp;', '&')
    return re.sub(r'[ \t]+', ' ', page)


def money(n):
    """Round to the nearest five cents, half up, in decimal so nothing drifts."""
    d = Decimal(str(n))
    step = Decimal(str(ROUND_TO))
    return float((d / step).quantize(Decimal('1'), rounding=ROUND_HALF_UP) * step)


def cents(n):
    return float(Decimal(str(n)).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP))


def our_price(cost_usd):
    """The equation: cost in dollars, then the margin, then a clean cent."""
    return float((Decimal(str(cost_usd)) * Decimal(str(OUR_MARGIN))).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP))


# ---- vendors ----------------------------------------------------------------
def contabo(kind):
    """kind: 'vps' or 'storage'. Returns {code: {vendor_price_eur, specs, ...}}."""
    url = 'https://contabo.com/en/%s/' % ('vps' if kind == 'vps' else 'storage-vps')
    text = to_html_text(fetch(url))
    out = {}
    if kind == 'vps':
        pattern = r'Cloud VPS (\d+)\s*€([\d.]+)'
        code = 'NV %s'
    else:
        pattern = r'Storage VPS (\d+)\s*€([\d.]+)'
        code = 'NS %s'
    for n, eur in re.findall(pattern, text):
        if kind == 'storage':
            n = str(int(n) // 10)      # vendor Storage VPS 10..50 is our NS 1..5
        out[code % n] = {'eur_incl_vat': float(eur), 'url': url}
    return out


def reliablesite():
    """Dedicated rows: name, cores, ram, disk, price, and stock per location.

    Their page sits behind a browser challenge, so sync/fetch_vendors.mjs writes the
    settled DOM to sync/cache/reliablesite.html and we read that when it is there.
    """
    url = 'https://www.reliablesite.net/dedicated-servers/'
    cache = os.path.join(ROOT, 'sync', 'cache', 'reliablesite.html')
    if os.path.exists(cache) and os.path.getsize(cache) > 20000:
        text = to_html_text(open(cache, encoding='utf-8', errors='replace').read())
    else:
        text = to_html_text(fetch(url))
    rows = []
    for m in re.finditer(r'Server ([A-Za-z0-9 .+\-]{2,40}?)\s+(\d+) x (?:[\d.]+ ?GHz\+?|Varies)\s+(\d+ ?GB[^ ]*)\s+([^\n]{2,30}?)\s+10m\s+\$(\d+)/mo', text):
        name, cores, ram, disk, usd = m.groups()
        stock = re.findall(r'([A-Z][A-Za-z .]+?)\s*-\s*QTY (\d+)', text[m.end():m.end() + 400])
        pre = 'Pre-Order' in text[m.end():m.end() + 400]
        rows.append({
            'name': 'Server ' + name.strip(),
            'cores': int(cores), 'ram': ram.strip(), 'disk': disk.strip(),
            'usd': float(usd), 'stock': stock, 'pre_order': pre, 'url': url,
        })
    return rows


def main():
    report = []
    prices = {'generated_at': datetime.now(timezone.utc).isoformat(timespec='seconds'),
              'margin': OUR_MARGIN, 'eur_usd': EUR_USD, 'plans': {}, 'dedicated': []}

    for kind in ('vps', 'storage'):
        try:
            got = contabo(kind)
        except Exception as e:                     # a vendor page that moves must not stop the rest
            report.append('contabo %s: could not read (%s)' % (kind, e))
            continue
        for code, row in got.items():
            cost = money(row['eur_incl_vat'] * EUR_USD)
            prices['plans'][code] = {
                'vendor': 'contabo', 'cost_usd': cost, 'price': our_price(cost),
                'eur_incl_vat': row['eur_incl_vat'], 'source': row['url'],
                'stock_signal': False,          # contabo publishes none: waitlist presentation
            }
        report.append('contabo %s: %d plans read' % (kind, len(got)))

    try:
        rows = reliablesite()
        for r in rows:
            prices['dedicated'].append({
                'vendor': 'reliablesite', 'name': r['name'], 'cores': r['cores'],
                'ram': r['ram'], 'disk': r['disk'], 'cost_usd': r['usd'],
                'price': our_price(r['usd']), 'stock': r['stock'],
                'pre_order': r['pre_order'], 'source': r['url'],
                'stock_signal': True,
            })
        report.append('reliablesite: %d dedicated rows read' % len(rows))
    except Exception as e:
        msg = str(e)
        if '403' in msg:
            report.append('reliablesite: blocked by their bot protection (403) - the browser step did not get through; dedicated prices left as they are')
        else:
            report.append('reliablesite: could not read (%s)' % msg)

    # ---- compare with what the site holds now ----
    old = {}
    path = os.path.join(ROOT, 'data', 'prices.json')
    if os.path.exists(path):
        old = json.load(open(path)).get('plans', {})
    changes = []
    first = not old
    for code, row in sorted(prices['plans'].items()):
        was = old.get(code, {}).get('price')
        if was is None:
            if not first:
                changes.append('%s: new at $%.2f' % (code, row['price']))
        elif abs(was - row['price']) >= 0.01:
            changes.append('%s: $%.2f -> $%.2f' % (code, was, row['price']))
    if first:
        report.append('first run: baseline written for %d plans' % len(prices['plans']))
    elif not changes:
        report.append('no price change on any plan')

    print('\n'.join(report))
    print('changes:', changes or 'none')

    if DRY:
        print('dry run: nothing written')
        return 0

    os.makedirs(os.path.dirname(path), exist_ok=True)
    json.dump(prices, open(path, 'w'), indent=1, ensure_ascii=False)

    # ---- write the prices into the pages ----
    written = 0
    for rel in ('vps/index.html', 'ar/vps/index.html', 'dedicated/index.html', 'ar/dedicated/index.html'):
        p = os.path.join(ROOT, rel)
        if not os.path.exists(p):
            continue
        html = open(p).read()
        before = html
        for code, row in prices['plans'].items():
            new = '$%.2f' % row['price']
            # only inside this plan's own card
            i = html.find('>%s</h2>' % code)
            if i < 0:
                continue
            j = html.find('</article>', i)
            card = html[i:j]
            card2 = re.sub(r'(<p class="site-plan-card-price" dir="ltr">)\$[\d.]+', r'\g<1>' + new, card, count=1)
            html = html[:i] + card2 + html[j:]
        if html != before:
            open(p, 'w').write(html)
            written += 1
    print('pages updated:', written)

    os.makedirs(os.path.join(ROOT, 'sync'), exist_ok=True)
    with open(os.path.join(ROOT, 'sync', 'last-report.md'), 'w') as f:
        f.write('# Price sync %s\n\n' % prices['generated_at'])
        f.write('\n'.join('- ' + r for r in report) + '\n\n')
        f.write('## Changes\n\n' + ('\n'.join('- ' + c for c in changes) if changes else '- none') + '\n')
    return 0


if __name__ == '__main__':
    sys.exit(main())

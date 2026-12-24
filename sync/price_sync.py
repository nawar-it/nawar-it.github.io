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


# ---- the browser read ------------------------------------------------------
# The runner is refused by both vendors' Cloudflare, so the daily read happens in our
# own browser and lands here as evidence. Nothing is inferred from a page we cannot see:
# a plan that does not classify cleanly is held, never guessed.
# The browser read lives in the repository, not in a cache directory: it is the evidence
# the prices are written from, and a run in CI has to be able to see it. The old cache
# path is still read so a local run keeps working.
CACHE_PATHS = [os.path.join(ROOT, 'sync', 'vendor-read.json'),
               os.path.join(ROOT, 'sync', 'cache', 'vendor-read.json')]
CACHE_MAX_HOURS = 36


def load_browser_read():
    """The evidence file the browser wrote, if it is there and still fresh."""
    CACHE = next((c for c in CACHE_PATHS if os.path.exists(c)), None)
    if CACHE is None:
        return None
    try:
        data = json.load(open(CACHE))
        when = datetime.fromisoformat(data['read_at'].replace('Z', '+00:00'))
    except Exception:
        return None
    age = (datetime.now(timezone.utc) - when).total_seconds() / 3600.0
    if age > CACHE_MAX_HOURS:
        return None
    return data


def classify(ev):
    """One plan's evidence -> (ex-VAT euros, the reasoning) or (None, why it is unreadable).

    The vendor's page shows up to three figures: a struck regular price, the price in
    force today, and that same price excluding VAT, sometimes with a promotional
    qualifier ("for the first 24 months"). We always want the regular monthly price on
    the same ex-VAT basis the file already uses, so a promo or a VAT display switch
    cannot reprice the shop.
    """
    def num(v):
        if v is None:
            return None
        try:
            return float(str(v).replace('€', '').replace(',', '').strip())
        except Exception:
            return None
    prev, cur, net = num(ev.get('previous')), num(ev.get('current')), num(ev.get('net'))
    legal = (ev.get('legal') or '').strip()
    if prev is None and cur is None:
        return None, 'no price figure on the page'
    if legal:
        incl, basis = prev, 'took the struck regular price, page carries a promo (%s)' % legal
    else:
        incl, basis = (cur if cur is not None else prev), 'took the current price'
    if incl is None:
        return None, 'no regular price to take (%s)' % basis
    factor = None
    if cur and net:
        factor = cur / net
        if not (1.0 <= factor <= 1.3):
            return None, 'VAT factor %.3f from %.2f/%.2f is outside 1.0-1.3' % (factor, cur, net)
    if factor:
        ex = money(incl / factor)
        return ex, '%s; VAT factor %.4f; %.2f incl -> %.2f ex' % (basis, factor, incl, ex)
    if not legal and net:
        return net, '%s; page shows %.2f excluding VAT' % (basis, net)
    return None, 'no ex-VAT figure to derive from (%s)' % basis


def from_browser_read(data):
    """Turn the evidence into plans + dedicated rows, with one log line per plan."""
    plans, dedicated, log = {}, [], []
    for kind in ('vps', 'storage'):
        for ev in (data.get('contabo', {}).get(kind) or []):
            name = (ev.get('name') or '').strip()
            m = re.match(r'^(Cloud|Storage) VPS (\d+)$', name)
            if not m:
                log.append('contabo %s: unreadable, name "%s" is not a plan name' % (kind, name))
                continue
            code = (CONTABO_PREFIX[kind].strip() + ' ' + (m.group(2) if kind == 'vps' else str(int(m.group(2)) // 10)))
            ex, why = classify(ev)
            if ex is None:
                log.append('%s: held - %s' % (code, why))
                continue
            plans[code] = {'vendor': 'contabo', 'eur_ex_vat': ex}
            log.append('%s: %.2f ex-VAT - %s' % (code, ex, why))
    for row in (data.get('reliablesite') or []):
        name = (row.get('name') or '').strip()
        usd = row.get('usd')
        if not name or usd in (None, ''):
            log.append('reliablesite: held - row "%s" has no name or price' % name)
            continue
        try:
            usd = float(str(usd).replace('$', '').replace(',', '').strip())
        except Exception:
            log.append('reliablesite: held - row "%s" price "%s" is not a number' % (name, row.get('usd')))
            continue
        dedicated.append({'name': name, 'cores': row.get('cores'), 'ram': row.get('ram'),
                          'disk': row.get('disk'), 'usd': usd, 'stock': row.get('stock') or [],
                          'pre_order': bool(row.get('pre_order')), 'url': row.get('url', '')})
        log.append('reliablesite %s: $%.2f - read from the row' % (name, usd))
    return plans, dedicated, log


def unavailable_plan(code, why='mapped vendor plan is not in today\'s catalogue'):
    """A plan we cannot price from the vendor's own page. It keeps its identity, loses its
    price: an unavailable plan is honest, a stale price is not."""
    return {'vendor': 'reliablesite', 'available': False, 'cost_usd': None, 'price': None,
            'source': 'https://www.reliablesite.net/dedicated-servers/',
            'stock_signal': True, 'note': why}


def dedicated_code(name):
    """Map a vendor row name to our plan code, tolerant of the 'Server ' prefix the
    page used to print and no longer does."""
    flat = ' '.join(str(name).split()).lower()
    for vendor_name, code in DEDICATED_MAP.items():
        if ' '.join(vendor_name.split()).lower() == flat:
            return code
        if ' '.join(vendor_name.split()).lower().replace('server ', '') == flat.replace('server ', ''):
            return code
    return None


# Which codes each Contabo page owns, so a failed read can hand back exactly its own rows.
CONTABO_PREFIX = {'vps': 'NV ', 'storage': 'NS '}
CONTABO_URL = {'vps': 'https://contabo.com/en/vps/', 'storage': 'https://contabo.com/en/storage-vps/'}


def too_few(read_n, previous_n):
    """A read that loses more than half of a vendor's rows is a block or a layout change,
    not a vendor culling its own page. Below half, the read counts as failed."""
    return previous_n >= 2 and read_n * 2 < previous_n


def previous_count(previous, vendor, prefix=''):
    return sum(1 for code, row in (previous.get('plans') or {}).items()
               if row.get('vendor') == vendor and code.startswith(prefix))


def hold_previous(prices, previous, vendor, prefix):
    """A read that failed keeps the last known rows: good data is never replaced by nothing."""
    held = 0
    for code, row in (previous.get('plans') or {}).items():
        if row.get('vendor') == vendor and code.startswith(prefix):
            prices['plans'][code] = row
            held += 1
    return held


# Which vendor row backs each of our dedicated plans. Vendor rows change name rarely;
# if one disappears the plan keeps its last price and the report says so.
DEDICATED_MAP = {
    'Server Intel Special': 'ND 1',
    'Server Intel Special 64GB': 'ND 2',
    'Server Intel Core i7 9700K': 'ND 3',
    'Server AMD Ryzen 3700X': 'ND 4',
}

# ---- our own price lists -----------------------------------------------------
# Two lists are ours, not a vendor's: shared hosting and the monthly managed plans.
# They live here once and are written into data/prices.json and into every page that
# quotes them, so no page holds a hand-typed price.
OWN = {
    'hosting': {
        'hosting-starter': {'name': 'Starter', 'price': 7.485, 'display': 7, 'renewal': 20.685,
                            'source': '/hosting/', 'vendor': 'own', 'stock_signal': False},
        'hosting-business': {'name': 'Business', 'price': 11.985, 'display': 12, 'renewal': 27.435,
                             'source': '/hosting/', 'vendor': 'own', 'stock_signal': False},
        'hosting-ecommerce': {'name': 'eCommerce Essentials', 'price': 23.985, 'display': 24,
                              'renewal': 41.235, 'source': '/hosting/', 'vendor': 'own',
                              'stock_signal': False},
    },
    'services': {
        'managed-infrastructure-starter': {'name': 'Starter', 'price': 200, 'source': '/managed-infrastructure/',
                                           'vendor': 'own', 'stock_signal': False},
        'managed-infrastructure-business': {'name': 'Business', 'price': 350, 'source': '/managed-infrastructure/',
                                            'vendor': 'own', 'stock_signal': False},
        'managed-infrastructure-professional': {'name': 'Professional', 'price': 600,
                                                'source': '/managed-infrastructure/', 'vendor': 'own',
                                                'stock_signal': False},
        'managed-it-support-essential': {'name': 'Essential', 'price': 200, 'source': '/managed-it-support/',
                                         'vendor': 'own', 'stock_signal': False},
        'managed-it-support-business': {'name': 'Business', 'price': 500, 'source': '/managed-it-support/',
                                        'vendor': 'own', 'stock_signal': False},
        # the catalogue line a customer buys directly; the two *-custom codes are quoted
        # per job and deliberately carry no price, so they stay out of this file
        'infrastructure-management': {'name': 'Infrastructure Management', 'price': 200,
                                      'source': '/managed-infrastructure/', 'vendor': 'own',
                                      'stock_signal': False},
    },
}

# Which heading on which page carries which code, so the writer can find the number
# inside the right card instead of guessing by value.
OWN_CARDS = {
    'hosting/index.html': {'Starter': 'hosting-starter', 'Business': 'hosting-business',
                           'eCommerce Essentials': 'hosting-ecommerce'},
    'ar/hosting/index.html': {'Starter': 'hosting-starter', 'Business': 'hosting-business',
                              'eCommerce Essentials': 'hosting-ecommerce'},
    'managed/index.html': {'Infrastructure Management': 'managed-infrastructure-starter',
                           'Managed IT Support': 'managed-it-support-essential'},
    'ar/managed/index.html': {'إدارة البنية التحتية': 'managed-infrastructure-starter',
                              'الدعم التقني المُدار': 'managed-it-support-essential'},
    'managed-infrastructure/index.html': {'Starter': 'managed-infrastructure-starter',
                                          'Business': 'managed-infrastructure-business',
                                          'Professional': 'managed-infrastructure-professional'},
    'managed-it-support/index.html': {'Essential': 'managed-it-support-essential',
                                      'Business': 'managed-it-support-business'},
}


def write_own_prices(prices):
    """Write our own price lists into their cards. Matching is by the card's own heading,
    never by value, so a shared number cannot land in the wrong card."""
    written = 0
    for rel, by_name in OWN_CARDS.items():
        path = os.path.join(ROOT, rel)
        if not os.path.exists(path):
            continue
        html = open(path).read()
        before = html
        for name, code in by_name.items():
            row = (prices['hosting'].get(code) or prices['services'].get(code))
            if not row:
                continue
            def fmt(v):
                return ('%.2f' % v).rstrip('0').rstrip('.')
            price = row['price']
            shown = int(Decimal(str(price)).quantize(Decimal('1'), rounding=ROUND_HALF_UP))
            i = html.find('>%s</h3>' % name)
            if i < 0:
                continue
            j = html.find('</article>', i)
            card = html[i:j]
            # the first figure in the card is the price; a renewal figure sits after its own
            # marker, so the two can never swap places
            marker = 'Renews at' if not rel.startswith('ar/') else 'يتجدد'
            k = card.find(marker)
            head, tail = (card, '') if k < 0 else (card[:k], card[k:])
            cur = re.search(r'data-usd="([\d.]+)"(>\$)\d+', head)
            head2 = head
            if cur and abs(float(cur.group(1)) - price) > 1e-6:
                head2 = re.sub(r'data-usd="[\d.]+"(>\$)\d+',
                               r'data-usd="%s"\g<1>%d' % (fmt(price), shown), head, count=1)
            tail2 = tail
            if row.get('renewal'):
                renew = row['renewal']
                rshown = int(Decimal(str(renew)).quantize(Decimal('1'), rounding=ROUND_HALF_UP))
                cur2 = re.search(r'data-usd="([\d.]+)"(>\$)\d+', tail)
                if cur2 and abs(float(cur2.group(1)) - renew) > 1e-6:
                    tail2 = re.sub(r'data-usd="[\d.]+"(>\$)\d+',
                                   r'data-usd="%s"\g<1>%d' % (fmt(renew), rshown), tail, count=1)
            card2 = head2 + tail2
            html = html[:i] + card2 + html[j:]
        if html != before:
            open(path, 'w').write(html)
            written += 1
    return written


# ---- vendors ----------------------------------------------------------------
def contabo(kind):
    """kind: 'vps' or 'storage'. Returns {code: {eur_ex_vat: the regular price, ...}}.

    Each card carries two figures: the regular monthly price (struck through, class
    previous-price) and the price in force today, which is usually a promo. We cost against
    the regular one, so a promotion cannot reprice the shop. The card's figure is already
    net of VAT (the same basis data/prices.json holds), so nothing is converted here. A card
    with no regular price is left out rather than priced off its promo.
    """
    url = 'https://contabo.com/en/%s/' % ('vps' if kind == 'vps' else 'storage-vps')
    page = fetch(url)
    page = re.sub(r'(?is)<style[^>]*>.*?</style>', ' ', page)
    page = re.sub(r'(?is)<script[^>]*>.*?</script>', ' ', page)
    label = 'Cloud' if kind == 'vps' else 'Storage'
    out = {}
    for m in re.finditer(r'>%s VPS (\d+)</h2>(.*?)(?=>%s VPS \d+</h2>|\Z)' % (label, label), page, re.S):
        n, block = m.group(1), m.group(2)
        prev = re.search(r'previous-price">€\s*([\d.,]+)\s*<', block)
        if not prev:
            continue
        code = 'NV %s' % n if kind == 'vps' else 'NS %d' % (int(n) // 10)
        out[code] = {'eur_ex_vat': float(prev.group(1).replace(',', '')), 'url': url}
    return out


def reliablesite():
    """Dedicated rows: name, cores, ram, disk, price, and stock per location.

    Their page sits behind a browser challenge, so sync/fetch_vendors.mjs writes the
    settled DOM to sync/cache/reliablesite.html and we read that when it is there.
    """
    url = 'https://www.reliablesite.net/dedicated-servers/'
    cache = os.path.join(ROOT, 'sync', 'cache', 'reliablesite.html')
    if os.path.exists(cache) and os.path.getsize(cache) > 200:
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
              'margin': OUR_MARGIN, 'eur_usd': EUR_USD, 'plans': {}, 'dedicated': [],
              'hosting': {k: dict(v) for k, v in OWN['hosting'].items()},
              'services': {k: dict(v) for k, v in OWN['services'].items()}}
    path = os.path.join(ROOT, 'data', 'prices.json')
    previous = json.load(open(path)) if os.path.exists(path) else {}
    read_ok = False

    browser = load_browser_read()
    if browser is None:
        # The browser read is this job's input. Missing or older than CACHE_MAX_HOURS is a
        # failure, not a quiet no-op: without it there is nothing to apply, and a green run
        # that applied nothing is how the daily job went quiet before.
        evidence = next((c for c in CACHE_PATHS if os.path.exists(c)), None)
        why = 'missing' if evidence is None else 'older than %d hours' % CACHE_MAX_HOURS
        now = datetime.now(timezone.utc).isoformat(timespec='seconds')
        report.append('vendor read is %s: %s' % (why, evidence or CACHE_PATHS[0]))
        report.append('refusing to run: the browser read must be committed fresh before the apply run')
        with open(os.path.join(ROOT, 'sync', 'last-run.txt'), 'w') as f:
            f.write(now + '\n')
        with open(os.path.join(ROOT, 'sync', 'last-report.md'), 'w') as f:
            f.write('# Price sync %s\n\n' % now)
            f.write('\n'.join('- ' + r for r in report) + '\n\n## Changes\n\n- none\n')
        print('\n'.join(report))
        print('changes: none')
        print('FAILED: no fresh browser read to apply')
        return 3
    read_log = []
    if browser:
        plans, dedicated, read_log = from_browser_read(browser)
        # one kind at a time, so a short read holds exactly that kind's rows
        for kind in ('vps', 'storage'):
            prefix = CONTABO_PREFIX[kind]
            got = {c: r for c, r in plans.items() if c.startswith(prefix)}
            was_n = previous_count(previous, 'contabo', prefix)
            if too_few(len(got), was_n):
                read_log.append('contabo %s: held - read only %d of the %d plans held last time'
                                % (kind, len(got), was_n))
                for code, row in (previous.get('plans') or {}).items():
                    if row.get('vendor') == 'contabo' and code.startswith(prefix):
                        prices['plans'][code] = row
                continue
            for code, row in got.items():
                cost = money(row['eur_ex_vat'] * EUR_USD)
                prices['plans'][code] = {
                    'vendor': 'contabo', 'cost_usd': cost, 'price': our_price(cost),
                    'eur_ex_vat': row['eur_ex_vat'], 'source': CONTABO_URL[kind],
                    'stock_signal': False,
                }
            read_ok = read_ok or bool(got)
            # a plan the read did not carry keeps its last price rather than disappearing
            for code, row in (previous.get('plans') or {}).items():
                if row.get('vendor') == 'contabo' and code.startswith(prefix) and code not in prices['plans']:
                    prices['plans'][code] = row
                    read_log.append('%s: held - not in the browser read' % code)
        was_rows = {dedicated_code(x.get('name')): x for x in (previous.get('dedicated') or [])}
        for r in dedicated:
            code = dedicated_code(r['name'])
            row = {
                'vendor': 'reliablesite', 'name': r['name'], 'cores': r['cores'],
                'ram': r['ram'], 'disk': r['disk'], 'cost_usd': r['usd'],
                'price': our_price(r['usd']), 'stock': r['stock'], 'pre_order': r['pre_order'],
                'source': r['url'] or 'https://www.reliablesite.net/dedicated-servers/',
                'stock_signal': True,
            }
            # the price is what this job is for: keep the wording and the stock detail we
            # already hold unless the row itself changed
            was = was_rows.get(code)
            if was and abs((was.get('price') or 0) - row['price']) < 0.01:
                for k in ('name', 'ram', 'disk', 'stock', 'pre_order'):
                    if was.get(k) not in (None, '', []):
                        row[k] = was[k]
                read_log.append('reliablesite %s: price unchanged at $%.2f, kept the wording and stock we hold'
                                % (code or r['name'], row['price']))
            prices['dedicated'].append(row)
            if code:
                p = our_price(r['usd'])
                if p < r['usd']:
                    prices['plans'][code] = unavailable_plan(code, 'margin would price below cost')
                    read_log.append('%s: marked unavailable - $%.2f would sell below its $%.2f cost'
                                    % (code, p, r['usd']))
                else:
                    prices['plans'][code] = {
                        'vendor': 'reliablesite', 'available': True, 'cost_usd': r['usd'], 'price': p,
                        'source': r['url'] or 'browser read', 'stock_signal': True,
                    }
        dedicated_held = (not dedicated) or too_few(len(dedicated), len(previous.get('dedicated') or []))
        if dedicated_held:
            read_log.append('reliablesite: held - read only %d of the %d dedicated rows held last time'
                            % (len(dedicated), len(previous.get('dedicated') or [])))
            prices['dedicated'] = previous.get('dedicated') or []
        # A mapped plan that is not in today's catalogue is never carried at its old
        # price: the page would quote a box the vendor no longer sells, and a price the
        # vendor has moved can sit below cost. Mark it unavailable instead.
        # A read we could not take is not a catalogue change: when the read is held, the
        # plan keeps the price we last read, because nothing told us the box is gone.
        for code in DEDICATED_MAP.values():
            if code not in prices['plans']:
                was = (previous.get('plans') or {}).get(code) or {}
                if dedicated_held and was.get('available') and was.get('price'):
                    prices['plans'][code] = was
                    read_log.append('%s: kept its last price - the dedicated read was held today' % code)
                else:
                    prices['plans'][code] = unavailable_plan(code)
                    read_log.append('%s: marked unavailable - its vendor row is not in the browser read' % code)
        for code, row in (previous.get('plans') or {}).items():
            if row.get('vendor') == 'reliablesite' and code not in prices['plans']:
                read_log.append('%s: dropped - reliablesite plan no longer mapped' % code)
        read_ok = read_ok or bool(dedicated)
        report.append('browser read %s: %d contabo plans, %d dedicated rows'
                      % (browser['read_at'], len(plans), len(dedicated)))
    else:
        for kind in ('vps', 'storage'):
            try:
                got = contabo(kind)
                if not got:
                    raise RuntimeError('no plans parsed')
                was_n = previous_count(previous, 'contabo', CONTABO_PREFIX[kind])
                if too_few(len(got), was_n):
                    raise RuntimeError('read only %d of the %d plans held last time' % (len(got), was_n))
            except Exception as e:                     # a vendor page that moves must not stop the rest
                report.append('contabo %s: could not read (%s)' % (kind, e))
                held = hold_previous(prices, previous, 'contabo', CONTABO_PREFIX[kind])
                if held:
                    report.append('contabo %s: kept last known rows (%d)' % (kind, held))
                continue
            read_ok = True
            for code, row in got.items():
                cost = money(row['eur_ex_vat'] * EUR_USD)
                prices['plans'][code] = {
                    'vendor': 'contabo', 'cost_usd': cost, 'price': our_price(cost),
                    'eur_ex_vat': row['eur_ex_vat'], 'source': row['url'],
                    'stock_signal': False,          # contabo publishes none: request presentation
                }
            report.append('contabo %s: %d plans read' % (kind, len(got)))

        try:
            rows = reliablesite()
            if not rows:
                raise RuntimeError('no rows parsed')
            was_d = len(previous.get('dedicated') or [])
            if too_few(len(rows), was_d):
                raise RuntimeError('read only %d of the %d dedicated rows held last time' % (len(rows), was_d))
            for r in rows:
                prices['dedicated'].append({
                    'vendor': 'reliablesite', 'name': r['name'], 'cores': r['cores'],
                    'ram': r['ram'], 'disk': r['disk'], 'cost_usd': r['usd'],
                    'price': our_price(r['usd']), 'stock': r['stock'],
                    'pre_order': r['pre_order'], 'source': r['url'],
                    'stock_signal': True,
                })
            # a dedicated row we sell becomes a plan like any other, so the writer and the
            # comparison both see it
            for r in rows:
                code = dedicated_code(r['name'])
                if not code:
                    continue
                prices['plans'][code] = {
                    'vendor': 'reliablesite', 'cost_usd': r['usd'], 'price': our_price(r['usd']),
                    'source': r['url'], 'stock_signal': True,
                }
            report.append('reliablesite: %d dedicated rows read, %d of them ours' % (
                len(rows), sum(1 for r in rows if dedicated_code(r['name']))))
            read_ok = True
        except Exception as e:
            # their page was blocked today. A blocked read is not a catalogue change: the plan
            # keeps the price we last read, and only a plan we never priced goes unavailable.
            for code in DEDICATED_MAP.values():
                was = (previous.get('plans') or {}).get(code) or {}
                if was.get('available') and was.get('price'):
                    prices['plans'][code] = was
                    report.append('%s: kept its last price - the dedicated page could not be read today' % code)
                else:
                    prices['plans'][code] = unavailable_plan(code, 'vendor page could not be read today')
            if previous.get('dedicated'):
                prices['dedicated'] = previous['dedicated']
                report.append('reliablesite: kept last known dedicated rows (%d)' % len(previous['dedicated']))
            msg = str(e)
            if 'read only' in msg:
                report.append('reliablesite: %s - treated as a blocked or changed page, kept last known rows' % msg)
            elif '403' in msg:
                report.append('reliablesite: blocked by their bot protection (403) - the browser step did not get through; dedicated prices left as they are')
            else:
                report.append('reliablesite: could not read (%s)' % msg)

    # ---- nothing read at all: say so and leave every file alone ----
    if not read_ok:
        report.append('no vendor could be read: nothing to sync, nothing written')
        # Write the report and leave a failing exit code. A run that read nothing must not
        # look like a run that found nothing: that is how the daily job went quiet before.
        now = datetime.now(timezone.utc).isoformat(timespec='seconds')
        with open(os.path.join(ROOT, 'sync', 'last-run.txt'), 'w') as f:
            f.write(now + '\n')
        with open(os.path.join(ROOT, 'sync', 'last-report.md'), 'w') as f:
            f.write('# Price sync %s\n\n' % now)
            f.write('\n'.join('- ' + r for r in report) + '\n\n## Changes\n\n- none\n')
        print('\n'.join(report))
        print('changes: none')
        print('FAILED: no vendor price could be read')
        return 2

    # ---- compare with what the site holds now ----
    old = {}
    path = os.path.join(ROOT, 'data', 'prices.json')
    if os.path.exists(path):
        old = json.load(open(path)).get('plans', {})
    # ---- a move of more than this is treated as a parse error, not a repricing ----
    # A page that changes layout, a currency switch or a misread figure must never sell a
    # server at a quarter of its cost. The old price is kept and the plan is named in the
    # report so a person can look at it.
    MAX_MOVE = 0.30
    held_for_review = []
    for code, row in sorted(prices['plans'].items()):
        was = old.get(code, {}).get('price')
        now = row.get('price')
        if was and now and abs(now - was) / was > MAX_MOVE:
            row['price'] = was
            held_for_review.append('%s: held at $%.2f - the read said $%.2f, a %.0f%% move'
                                   % (code, was, now, abs(now - was) / was * 100))
    for line in held_for_review:
        report.append(line)

    changes = []
    first = not old
    for code, row in sorted(prices['plans'].items()):
        was = old.get(code, {}).get('price')
        if row.get('price') is None:
            if was is not None:
                changes.append('%s: marked unavailable (was $%.2f)' % (code, was))
            continue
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
    # the timestamp lives outside prices.json: it must not be the thing that makes a
    # no-change night look like a change
    stamp = prices.get('generated_at', '')
    with open(os.path.join(ROOT, 'sync', 'last-run.txt'), 'w') as f:
        f.write(stamp + '\n')
    body = {k: v for k, v in prices.items() if k != 'generated_at'}
    same = False
    if os.path.exists(path):
        old_body = json.load(open(path))
        same = json.dumps(old_body, sort_keys=True) == json.dumps(body, sort_keys=True)
    # ---- the change log: every move, with its date and its before and after ----
    log_path = os.path.join(ROOT, 'data', 'price-changes.json')
    try:
        log = json.load(open(log_path))
        if not isinstance(log, list):
            log = []
    except Exception:
        log = []
    stamp_now = prices.get('generated_at') or datetime.now(timezone.utc).isoformat(timespec='seconds')
    for code, row in sorted(prices['plans'].items()):
        was = old.get(code, {}).get('price')
        now = row.get('price')
        if was == now:
            continue
        if now is None:
            action = 'unavailable'
        elif was is None:
            action = 'added'
        else:
            action = 'price'
        log.append({'at': stamp_now, 'plan': code, 'action': action,
                    'before': was, 'after': now, 'vendor': row.get('vendor')})
    if log:
        json.dump(log[-500:], open(log_path, 'w'), indent=1, ensure_ascii=False)

    if same:
        print('nothing to write: prices identical to the file on disk')
    else:
        json.dump(body, open(path, 'w'), indent=1, ensure_ascii=False)
        print('prices.json rewritten')

    # ---- write the prices into the pages ----
    written = 0
    was_price = {}          # what each card showed before this run, for the derived figures
    for rel in ('vps/index.html', 'ar/vps/index.html', 'dedicated/index.html', 'ar/dedicated/index.html'):
        p = os.path.join(ROOT, rel)
        if not os.path.exists(p):
            continue
        html = open(p).read()
        before = html
        for code, row in prices['plans'].items():
            i = html.find('>%s</h2>' % code)
            if i < 0:
                continue
            j = html.find('</article>', i)
            card = html[i:j]
            mprev = re.search(r'data-usd="([\d.]+)"', card)
            if mprev and code not in was_price:
                was_price[code] = float(mprev.group(1))
            if row.get('available') is False or row.get('price') is None:
                label = 'غير متاح حالياً' if rel.startswith('ar/') else 'Currently unavailable'
                card2 = re.sub(r'<p class="site-plan-card-price"[^>]*>.*?</p>',
                               '<p class="site-plan-card-price" dir="ltr" data-available="false">%s</p>' % label,
                               card, count=1, flags=re.S)
            else:
                price = row['price']
                shown = int(Decimal(str(price)).quantize(Decimal('1'), rounding=ROUND_HALF_UP))
                # keep the suffix the page already carries ("/month" or "شهر"), and the
                # attribute order the card was written with
                suffix = '/month'
                m0 = re.search(r'<p class="site-plan-card-price"[^>]*>(.*?)</p>', card, re.S)
                if m0:
                    m1 = re.search(r'<span[^>]*>(.*?)</span>', m0.group(1), re.S)
                    if m1:
                        suffix = m1.group(1)
                card2 = re.sub(r'<p class="site-plan-card-price"[^>]*>.*?</p>',
                               '<p class="site-plan-card-price" dir="ltr" data-usd="%.2f">$%d<span>%s</span></p>'
                               % (price, shown, suffix), card, count=1, flags=re.S)
                card2 = re.sub(r'usd=[\d.]+', 'usd=%.2f' % price, card2)
            html = html[:i] + card2 + html[j:]
        if html != before:
            open(p, 'w').write(html)
            written += 1
    # ---- derived mentions: the "from" figures and ranges other pages quote ----
    # A dedicated plan's price is quoted on the home page and the hosting page as well as
    # on its own card. They are the same number and must move together, or the site starts
    # with one price and argues with itself two clicks later.
    derived = 0
    for rel in ('dedicated/index.html', 'ar/dedicated/index.html',
                'hosting/index.html', 'ar/hosting/index.html',
                'index.html', 'ar/index.html'):
        p = os.path.join(ROOT, rel)
        if not os.path.exists(p):
            continue
        html = open(p).read()
        before = html
        for code, row in prices['plans'].items():
            if not code.startswith('ND ') or row.get('price') is None:
                continue
            was = (old.get(code) or {}).get('price')
            if was is None:
                was = was_price.get(code)
            if was is None or abs(was - row['price']) < 0.01:
                continue
            # a figure that is also some other plan's new price cannot be replaced by value
            # alone: it would rewrite the wrong card. Those cards were already written above.
            current_prices = {round(r['price'], 2) for r in prices['plans'].values() if r.get('price')}
            if round(was, 2) in current_prices:
                continue
            was_shown = int(Decimal(str(was)).quantize(Decimal('1'), rounding=ROUND_HALF_UP))
            new_shown = int(Decimal(str(row['price'])).quantize(Decimal('1'), rounding=ROUND_HALF_UP))
            html = html.replace('data-usd="%.2f"' % was, 'data-usd="%.2f"' % row['price'])
            html = html.replace('>$%d<' % was_shown, '>$%d<' % new_shown)
        if html != before:
            open(p, 'w').write(html)
            derived += 1
    if derived:
        print('pages with derived mentions updated:', derived)
    # ---- the "checked on" stamp: the date the figures were read ----
    # A page that says when its prices were checked must say today, not the day the
    # sentence was first typed.
    AR_DIGITS = str.maketrans('0123456789', '٠١٢٣٤٥٦٧٨٩')
    AR_MONTHS = {1: 'يناير', 2: 'فبراير', 3: 'مارس', 4: 'أبريل', 5: 'مايو', 6: 'يونيو',
                 7: 'يوليو', 8: 'أغسطس', 9: 'سبتمبر', 10: 'أكتوبر', 11: 'نوفمبر', 12: 'ديسمبر'}
    when = datetime.now(timezone.utc)
    if browser:
        try:
            when = datetime.fromisoformat(browser['read_at'].replace('Z', '+00:00'))
        except Exception:
            pass
    en_date = '%d %s %d' % (when.day, when.strftime('%B'), when.year)
    ar_date = ('%d %s %d' % (when.day, AR_MONTHS[when.month], when.year)).translate(AR_DIGITS)
    stamped = 0
    for rel in ('dedicated/index.html', 'hosting/index.html', 'ar/dedicated/index.html', 'ar/hosting/index.html'):
        p2 = os.path.join(ROOT, rel)
        if not os.path.exists(p2):
            continue
        html = open(p2).read()
        before = html
        if rel.startswith('ar/'):
            html = re.sub(r'(تم التحقق منها في )[\u0660-\u0669]+ [\u0600-\u06FF]+ [\u0660-\u0669]+', r'\g<1>' + ar_date, html)
        else:
            html = re.sub(r'checked \d{1,2} [A-Z][a-z]+ \d{4}', 'checked ' + en_date, html)
        if html != before:
            open(p2, 'w').write(html)
            stamped += 1
    if stamped:
        print('pages with the checked-on date refreshed:', stamped)

    print('pages updated:', written)
    own_written = write_own_prices(prices)
    if own_written:
        print('pages with our own prices written:', own_written)

    os.makedirs(os.path.join(ROOT, 'sync'), exist_ok=True)
    if read_log:
        with open(os.path.join(ROOT, 'sync', 'last-read.md'), 'w') as f:
            f.write('# Vendor read %s\n\n' % (browser['read_at'] if browser else stamp))
            f.write('Per plan: the figures the page showed, which one was taken, and the VAT factor used.\n\n')
            f.write('\n'.join('- ' + r for r in read_log) + '\n')
    with open(os.path.join(ROOT, 'sync', 'last-report.md'), 'w') as f:
        f.write('# Price sync %s\n\n' % stamp)
        f.write('\n'.join('- ' + r for r in report) + '\n\n')
        f.write('## Changes\n\n' + ('\n'.join('- ' + c for c in changes) if changes else '- none') + '\n')
    return 0


if __name__ == '__main__':
    sys.exit(main())

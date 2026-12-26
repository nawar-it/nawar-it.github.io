#!/usr/bin/env python3
"""The machine-readable plan feed at /api/plans.json.

  sync/build_plans_feed.py          write api/plans.json from the /vps/ page
  sync/build_plans_feed.py --check  fail if the feed disagrees with the page

The page is the thing a customer reads, so the feed is read back out of it: name, specs and the
order link come from the plan cards themselves, and each price is checked against
data/prices.json, which is what the price gates hold to. A plan that exists on the page and not
in the feed, or a price that disagrees with the data file, fails the run rather than shipping.
"""
import html, json, os, re, sys
from urllib.parse import unquote

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAGE = 'vps/index.html'
OUT = 'api/plans.json'
BASE = 'https://nawar-it.github.io'


def spec_map(specs):
    out = {}
    for raw in specs:
        s = html.unescape(raw).strip()
        m = re.match(r'^(\d+) vCPU$', s)
        if m:
            out['vcpu'] = int(m.group(1)); continue
        m = re.match(r'^(\d+) GB RAM$', s)
        if m:
            out['ram_gb'] = int(m.group(1)); continue
        m = re.match(r'^([\d.]+) (GB|TB) (SSD|NVMe)(?: or ([\d.]+) (GB|TB) NVMe)?$', s)
        if m:
            size = float(m.group(1)) * (1024 if m.group(2) == 'TB' else 1)
            out['disk_gb'] = int(size)
            out['disk_type'] = m.group(3)
            out['disk'] = s
            continue
        m = re.match(r'^([\d.]+) (Mbit/s|Gbit/s) port$', s)
        if m:
            out['bandwidth_mbps'] = int(float(m.group(1)) * (1000 if m.group(2) == 'Gbit/s' else 1))
            out['bandwidth'] = s
            continue
        m = re.match(r'^(\d+) snapshots?$', s)
        if m:
            out['snapshots'] = int(m.group(1)); continue
        m = re.match(r'^(Unlimited|[\d.]+ [GMT]B) traffic$', s)
        if m:
            out['traffic'] = m.group(1); continue
        out.setdefault('other', []).append(s)
    return out


def plans():
    page = open(os.path.join(ROOT, PAGE), encoding='utf-8').read()
    prices = json.load(open(os.path.join(ROOT, 'data/prices.json'), encoding='utf-8'))['plans']
    cards = re.findall(r'<article class="site-plan-card">(.*?)</article>', page, re.S)
    out = []
    for card in cards:
        name = html.unescape(re.search(r'<h2 class="site-plan-card-name">(.*?)</h2>', card).group(1)).strip()
        price = float(re.search(r'data-usd="([\d.]+)"', card).group(1))
        specs = [re.sub(r'<[^>]+>', '', x) for x in re.findall(r'<li>.*?<span>(.*?)</span></li>', card, re.S)]
        order = re.search(r'class="site-btn site-btn-accent[^"]*" href="([^"]+)"', card)
        assert order, name
        url = html.unescape(order.group(1))
        code = unquote(re.search(r'[?&]code=([^&]+)', url).group(1))
        assert code == name, (name, code)
        assert name in prices, (name, 'is on the page but not in data/prices.json')
        assert abs(prices[name]['price'] - price) < 0.005, (
            name, 'page says', price, 'data/prices.json says', prices[name]['price'])
        plan = {'id': name, 'name': name, 'price': price, 'currency': 'USD',
                'billing_period': 'month', 'order_url': url, 'page': BASE + '/vps/'}
        plan.update(spec_map(specs))
        out.append(plan)
    out.sort(key=lambda p: p['price'])
    return out


def build():
    ps = plans()
    return {
        'note': ('Prices are the monthly price in US dollars for the plan as described. '
                 'The order link opens the request form on nawar-it.github.io. '
                 'Source of truth: the plan cards on %s/vps/ and data/prices.json.' % BASE),
        'source': BASE + '/vps/',
        'currency': 'USD',
        'billing_period': 'month',
        'count': len(ps),
        'plans': ps,
    }


def main():
    check = '--check' in sys.argv
    data = build()
    text = json.dumps(data, ensure_ascii=False, indent=2) + '\n'
    path = os.path.join(ROOT, OUT)
    old = open(path, encoding='utf-8').read() if os.path.exists(path) else None
    if check:
        if old != text:
            print('STALE %s: it disagrees with the /vps/ page' % OUT)
            return 1
        print('plans feed matches the page: %d plans' % data['count'])
        return 0
    if old == text:
        print('%s already current with %d plans' % (OUT, data['count']))
    else:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        open(path, 'w', encoding='utf-8').write(text)
        print('wrote %s with %d plans' % (OUT, data['count']))
    return 0


if __name__ == '__main__':
    sys.exit(main())

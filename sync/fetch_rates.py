#!/usr/bin/env python3
"""Refresh the stored rate table, one rate per currency, each with the day it was taken.

The Egyptian pound is not touched here: it comes from the Central Bank of Egypt, read in the
browser and written with sync/rates.py, and a day the bank has not published a new rate keeps
yesterday's rate and yesterday's date. Everything else comes from a public mid-market feed
that carries its own timestamp.

Nothing on the site converts at page load. This only keeps data/rates.json current; the pages
are re-rendered from it by sync/local_prices.py.

  python3 sync/fetch_rates.py [--dry-run]
"""
import json, os, sys, urllib.request
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATH = os.path.join(ROOT, 'data', 'rates.json')
FEED = 'https://open.er-api.com/v6/latest/USD'
SKIP = {'EGP', 'USD'}


def main():
    dry = '--dry-run' in sys.argv
    with urllib.request.urlopen(FEED, timeout=30) as r:
        feed = json.load(r)
    if feed.get('result') != 'success':
        print('the rate feed did not answer with a result')
        return 1
    stamp = feed.get('time_last_update_utc', '')
    try:
        as_of = datetime.strptime(stamp, '%a, %d %b %Y %H:%M:%S %z').date().isoformat()
    except ValueError:
        as_of = datetime.now(timezone.utc).date().isoformat()
    rates = json.load(open(PATH, encoding='utf-8'))
    changed = []
    for code, rec in rates.items():
        if code in SKIP:
            continue
        value = (feed.get('rates') or {}).get(code)
        if not isinstance(value, (int, float)):
            continue
        old = rec.get('per_usd')
        rec['per_usd'] = round(float(value), 6)
        rec['as_of'] = as_of
        rec['read_at'] = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
        if old != rec['per_usd']:
            changed.append((code, old, rec['per_usd']))
    print('rates as of', as_of, '| moved:', changed or 'none')
    if not dry:
        json.dump(rates, open(PATH, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    return 0


if __name__ == '__main__':
    sys.exit(main())

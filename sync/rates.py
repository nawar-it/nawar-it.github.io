#!/usr/bin/env python3
"""The one exchange rate the site uses, and the rules around it.

A rate is stored with the date the bank published it and where it came from. A later read
never moves the date backwards: if the Central Bank has not published a new rate today, the
page keeps yesterday's rate and yesterday's date, so the date on the page is always the date
of the rate and never the date of the sync.

  python3 sync/rates.py show
  python3 sync/rates.py set --per 53.9283 --as-of 2026-12-24 --source "Central Bank of Egypt" \
      --url https://www.cbe.org.eg/en/economic-research/statistics/exchange-rates
"""
import json
import os
import sys
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATH = os.path.join(ROOT, 'data', 'rates.json')


def load():
    try:
        return json.load(open(PATH, encoding='utf-8'))
    except Exception:
        return {}


def main():
    a = sys.argv[1:]
    if not a or a[0] == 'show':
        print(json.dumps(load(), indent=1, ensure_ascii=False))
        return 0
    if a[0] != 'set':
        print(__doc__)
        return 2
    args = {}
    i = 1
    while i < len(a):
        if a[i].startswith('--'):
            args[a[i][2:]] = a[i + 1] if i + 1 < len(a) else ''
            i += 2
        else:
            i += 1
    per = float(args.get('per') or 0)
    as_of = args.get('as_of') or ''
    if per <= 1 or not as_of:
        print('a rate needs --per and --as-of')
        return 2
    d = load()
    old = (d.get('EGP') or {}).get('as_of') or ''
    if old and as_of < old:
        print('kept %s: the bank has not published a rate newer than %s' % (old, old))
        return 0
    d['EGP'] = {
        'per_usd': per,
        'basis': args.get('basis') or 'CBE average market rate, sell side (what a bank charges for a dollar)',
        'as_of': as_of,
        'read_at': datetime.now(timezone.utc).isoformat(timespec='seconds'),
        'source': args.get('source') or 'Central Bank of Egypt',
        'source_url': args.get('url') or 'https://www.cbe.org.eg/en/economic-research/statistics/exchange-rates',
    }
    json.dump(d, open(PATH, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    print('rate %s as of %s' % (per, as_of))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

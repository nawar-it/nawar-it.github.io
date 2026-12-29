#!/usr/bin/env python3
"""Refresh the stored rate table, one rate per currency, each with the day it was taken.

The Egyptian pound is not touched here: it comes from the Central Bank of Egypt, read in the
browser and written with sync/rates.py, and a day the bank has not published a new rate keeps
yesterday's rate and yesterday's date. Everything else comes from a public mid-market feed
that carries its own timestamp.

A stale rate used to be silent, which is the whole defect: the file sat five days old while
every run stayed green. So this exits non-zero, and writes nothing, when
  - the feed cannot be read or does not report success,
  - the feed carries no readable date, or a date older than today (UTC),
  - a currency the site shows has no usable rate in the feed,
  - a rate moves more than 30% in one step, the same house rule the price file uses.

Nothing on the site converts at page load. This only keeps data/rates.json current; the pages
are re-rendered from it by sync/local_prices.py.

  python3 sync/fetch_rates.py [--dry-run]
"""
import json
import math
import os
import sys
import urllib.request
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATH = os.path.join(ROOT, 'data', 'rates.json')
FEED = 'https://open.er-api.com/v6/latest/USD'
SKIP = {'EGP', 'USD'}
MAX_MOVE = 0.30


def fail(message):
    print('rate refresh failed: ' + message)
    return 1


def main():
    dry = '--dry-run' in sys.argv
    today = datetime.now(timezone.utc).date().isoformat()
    try:
        with urllib.request.urlopen(FEED, timeout=30) as r:
            feed = json.load(r)
    except Exception as err:
        return fail('the feed could not be read: %s' % err)
    if feed.get('result') != 'success':
        return fail('the feed did not answer with a result')
    stamp = feed.get('time_last_update_utc', '')
    try:
        as_of = datetime.strptime(stamp, '%a, %d %b %Y %H:%M:%S %z').date().isoformat()
    except ValueError:
        return fail('the feed carries no readable date: %r' % stamp)
    if as_of < today:
        return fail('the feed is dated %s, older than today (%s)' % (as_of, today))

    rates = json.load(open(PATH, encoding='utf-8'))
    now = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
    problems, moved = [], []
    for code, rec in rates.items():
        if code in SKIP:
            continue
        value = (feed.get('rates') or {}).get(code)
        try:
            value = float(value)
        except (TypeError, ValueError):
            problems.append('%s: no usable rate in the feed (%r)' % (code, (feed.get('rates') or {}).get(code)))
            continue
        if not math.isfinite(value) or value <= 0:
            problems.append('%s: unusable rate in the feed (%r)' % (code, value))
            continue
        old = rec.get('per_usd')
        if isinstance(old, (int, float)) and old > 0 and abs(value - old) / old > MAX_MOVE:
            problems.append('%s moves %.1f%% in one step (%s -> %s)'
                            % (code, 100 * abs(value - old) / old, old, round(value, 6)))
            continue
        rec['per_usd'] = round(value, 6)
        rec['as_of'] = as_of
        rec['read_at'] = now
        if old != rec['per_usd']:
            moved.append((code, old, rec['per_usd']))

    if problems:
        print('rate refresh failed: %d problem(s)' % len(problems))
        for p in problems:
            print('  ' + p)
        return 1

    egp = (rates.get('EGP') or {}).get('as_of')
    print('rates as of %s | moved: %s' % (as_of, moved or 'none'))
    print('the pound is not refreshed here: data/rates.json carries %s (sync/rates.py)' % egp)
    if not dry:
        json.dump(rates, open(PATH, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
        print('data/rates.json written')
    return 0


if __name__ == '__main__':
    sys.exit(main())

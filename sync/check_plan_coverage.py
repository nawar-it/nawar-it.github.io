#!/usr/bin/env python3
"""Fail when a plan we still sell has gone from the upstream listing.

check_all_prices compares the price on a page with the price in the data file. That is not the
same question as "can we still buy this": on 27 Dec the Atom D525 (ND 5) vanished from
the dedicated-server listing's listing and every gate stayed green, because ND 5's price was simply no longer
checked against anything - and on 28 Dec the AMD Epyc 4545P (ND 15) vanished while its $747
still existed in the data file as ND 20's price, so a price-based check could never see it.

This check compares plan CODES with the listing:

  data/supplier-listing.json   the last upstream read: the rows that were listed, and which row
                               each plan code was bound to (vendor + name for the VPS listing, vendor +
                               cores/ram/disk for the dedicated-server listing). Written by the daily read.

  data/prices.json             what the site sells

A plan code that is available on the site but whose bound row is not in the listing is reported.
It fails the run once the code has been missing for two reads (the owner's rule: the listings
move and come back, so one read is not enough to act on), and it fails immediately if the
snapshot is stale, because a stale snapshot cannot prove anything.

Usage:
  python3 sync/check_plan_coverage.py            gate: exit 1 on a two-read delisting or a stale snapshot
  python3 sync/check_plan_coverage.py --report   print the picture, exit 0
"""
import json
import os
import sys
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PRICES = os.path.join(ROOT, 'data', 'prices.json')
LISTING = os.path.join(ROOT, 'data', 'supplier-listing.json')
MAX_AGE_DAYS = 3
GRACE_READS = 2


def load(path):
    with open(path, encoding='utf-8') as fh:
        return json.load(fh)


def main():
    report_only = '--report' in sys.argv
    prices = load(PRICES).get('plans', {})
    snap = load(LISTING)

    listed = {row.get('key') for row in snap.get('rows', []) if row.get('key')}
    matched = snap.get('matched', {})
    missing = snap.get('missing', {})

    problems = []
    notes = []

    read_at = snap.get('read_at')
    age_days = None
    if read_at:
        try:
            when = datetime.fromisoformat(read_at.replace('Z', '+00:00'))
            age_days = (datetime.now(timezone.utc) - when).total_seconds() / 86400.0
        except ValueError:
            problems.append('data/supplier-listing.json: read_at %r is not a timestamp' % read_at)
    else:
        problems.append('data/supplier-listing.json: no read_at, so it cannot date the listing')
    if age_days is not None and age_days > MAX_AGE_DAYS:
        problems.append('the upstream listing was last read %.1f days ago (limit %d); a stale listing '
                        'cannot prove a plan is still sold' % (age_days, MAX_AGE_DAYS))

    available = {code for code, rec in prices.items() if rec.get('available') is not False}
    unbound = sorted(code for code in available if code not in matched)
    if unbound:
        problems.append('no listing row is bound to these available plans: %s' % ', '.join(unbound))

    gone = sorted(code for code, key in matched.items() if key not in listed)
    for code in gone:
        rec = missing.get(code) or {}
        reads = int(rec.get('reads') or 1)
        if reads >= GRACE_READS:
            problems.append('%s is available on the site but has been off the upstream listing for '
                            '%d reads (since %s): the page is selling something the upstream listing no longer '
                            'lists' % (code, reads, rec.get('first_missing_at', 'unknown')))
        else:
            notes.append('%s is off the listing for the first time (read %s); the next read decides'
                         % (code, rec.get('first_missing_at', snap.get('read_at'))))

    unclaimed = sorted(key for key in listed if key not in set(matched.values()))
    if unclaimed:
        notes.append('%d listing rows we do not sell: %s' % (len(unclaimed), ', '.join(unclaimed[:6])))

    for note in notes:
        print('note: ' + note)
    if problems:
        print('plan coverage (%d problem(s)):' % len(problems))
        for problem in problems:
            print('  ' + problem)
        return 0 if report_only else 1
    print('%d available plans, all bound to a row on the listing read at %s'
          % (len(available), read_at))
    return 0


if __name__ == '__main__':
    sys.exit(main())

#!/usr/bin/env python3
"""Record one upstream read into data/supplier-listing.json.

The daily upstream read produces a listing file:

  {"read_at": "2026-12-28T05:09:00Z",
   "rows": [{"vendor": "v1", "name": "Cloud VPS 4", "price": 5.76},
            {"vendor": "v2", "name": "Server AMD Ryzen 5600X",
             "cores": 6, "ram": "64GB DDR4", "disk": "512GB NVMe", "price": 149}]}

`vendor` is an opaque code for one upstream listing (v1, v2, ...). The codes are resolved outside
this repository, so nothing here names who the listing belongs to.

The VPS rows are bound to a plan code by name (NV 4 <-> "Cloud VPS 4", NS 1 <-> "Storage VPS 10").
The dedicated-server rows are bound by cores + ram + disk, because their names change between reads.

Bindings already in the file are kept as they are: a code stays bound to the row it was bound to,
so a row that disappears is noticed instead of being silently re-bound to a lookalike. A code with
no binding yet is bound by its specs in data/prices.json. Codes still unbound are listed and
sync/check_plan_coverage.py reports them.

A bound row that is not in this read increments that code's missing counter; a row that comes back
clears it. Nothing here changes a price or a page.

Usage:
  python3 sync/record_supplier_listing.py --listing /tmp/listing.json [--dry-run]
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PRICES = os.path.join(ROOT, 'data', 'prices.json')
LISTING = os.path.join(ROOT, 'data', 'supplier-listing.json')


def load(path):
    with open(path, encoding='utf-8') as fh:
        return json.load(fh)


def dsig(cores, ram, disk):
    return '%s|%s|%s' % (cores, str(ram).replace(' ', '').lower(), str(disk).replace(' ', '').lower())


def row_key(row):
    if row.get('vendor') == 'v1':
        return 'v1|%s' % row.get('name')
    return '%s|%s' % (row.get('vendor'), dsig(row.get('cores'), row.get('ram'), row.get('disk')))


def main():
    args = sys.argv[1:]
    if '--listing' not in args:
        print('usage: record_supplier_listing.py --listing FILE [--dry-run]')
        return 2
    listing = load(args[args.index('--listing') + 1])
    dry = '--dry-run' in args

    prices = load(PRICES).get('plans', {})
    snap = load(LISTING) if os.path.exists(LISTING) else {'rows': [], 'matched': {}, 'missing': {}}
    matched = dict(snap.get('matched', {}))
    missing = dict(snap.get('missing', {}))
    raw_rows = listing.get('rows') or []
    # every stored row carries its key, so the coverage check can compare codes with the listing
    rows = [dict(row, key=row_key(row)) for row in raw_rows]
    read_at = listing.get('read_at') or snap.get('read_at')

    listed = {row['key']: row for row in rows}

    # bind codes that have no binding yet, by the specs the site publishes
    for code, rec in prices.items():
        if code in matched or rec.get('available') is False:
            continue
        if 'cores' in rec:
            key = 'v2|%s' % dsig(rec['cores'], rec['ram'], rec['disk'])
            if key in listed:
                matched[code] = key

    # missing counters
    for code, key in matched.items():
        if key in listed:
            if code in missing:
                print('%s is back on the listing' % code)
                missing.pop(code, None)
        else:
            rec = missing.setdefault(code, {'reads': 0, 'first_missing_at': read_at})
            rec['reads'] = int(rec.get('reads') or 0) + 1
            rec.setdefault('first_missing_at', read_at)
            print('%s is off the listing (read %d, first missing %s)'
                  % (code, rec['reads'], rec['first_missing_at']))

    unbound = sorted(code for code, rec in prices.items() if rec.get('available') is not False and code not in matched)

    out = {'read_at': read_at, 'rows': rows, 'matched': matched, 'missing': missing}
    if dry:
        print(json.dumps({'rows': len(rows), 'matched': len(matched), 'missing': sorted(missing),
                          'unbound': unbound}, ensure_ascii=False))
        return 0
    with open(LISTING, 'w', encoding='utf-8') as fh:
        json.dump(out, fh, indent=1, ensure_ascii=False, sort_keys=True)
        fh.write('\n')
    print('recorded %d rows from %s; %d codes bound; missing: %s'
          % (len(rows), read_at, len(matched), ', '.join(sorted(missing)) or 'none'))
    if unbound:
        print('unbound available plans (the coverage check will report them): %s' % ', '.join(unbound))
    return 0


if __name__ == '__main__':
    sys.exit(main())

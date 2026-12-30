#!/usr/bin/env python3
"""Refresh the stored rate table from several public sources, by quorum.

One source is a single point of failure, and a rate that quietly stops moving is the defect
this file exists to prevent. So every currency is read from as many public feeds as answer,
and the stored value is the one at least two of them agree on within a small tolerance.

  - Quorum, not average: a value is used only when two or more sources agree on it within
    TOLERANCE. The value stored is the middle of the agreeing group, and the log records
    which sources agreed.
  - Fewer than two agreeing, or none answering, fails the run and writes nothing. A wrong
    rate is worse than a stale one, because nobody notices it.
  - A rate that moves more than 30% in one step fails the run, the same house rule the
    price file uses.
  - Every run records what each source said and which one was used, in data/rates-log.json,
    so a dead source shows up the day it dies instead of when a number looks odd.
  - The date stored is the newest date among the sources that agreed. On a weekday it must
    be today; at the weekend the last trading day is accepted, up to three days back.

Sources are plain server-side fetches with no key: exchangerate-api's open endpoint,
FloatRates, the fawazahmed0 currency-api on jsDelivr, and Yahoo Finance for the pound.

  python3 sync/fetch_rates.py [--dry-run]
"""
import json
import math
import os
import sys
import urllib.request
from datetime import date, datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATH = os.path.join(ROOT, 'data', 'rates.json')
LOG = os.path.join(ROOT, 'data', 'rates-log.json')
UA = 'NawarITSolutions-rate-sync/2.0 (+https://nawar-it.github.io)'
TOLERANCE = 0.005      # two sources agree when they are within 0.5% of each other
MAX_MOVE = 0.30        # house rule: a rate never moves more than 30% in one step
SKIP = {'USD'}         # the price itself


def get(url):
    req = urllib.request.Request(url, headers={'User-Agent': UA, 'Accept': 'application/json'})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def iso(ts):
    return datetime.fromtimestamp(ts, timezone.utc).date().isoformat()


def er_api():
    d = get('https://open.er-api.com/v6/latest/USD')
    if d.get('result') != 'success':
        raise ValueError('no result')
    stamp = d.get('time_last_update_unix')
    return {'date': iso(stamp) if stamp else None,
            'rates': {k: float(v) for k, v in (d.get('rates') or {}).items()}}


def float_rates():
    d = get('https://www.floatrates.com/daily/usd.json')
    out, dates = {}, []
    for code, rec in d.items():
        try:
            out[code.upper()] = float(rec['rate'])
        except (KeyError, TypeError, ValueError):
            continue
        if rec.get('date'):
            dates.append(datetime.strptime(rec['date'], '%a, %d %b %Y %H:%M:%S %Z').date().isoformat())
    return {'date': max(dates) if dates else None, 'rates': out}


def fawaz():
    d = get('https://cdn.jsdelivr.net/npm/@fawazahmed0/currency-api@latest/v1/currencies/usd.json')
    return {'date': d.get('date'), 'rates': {k.upper(): float(v) for k, v in (d.get('usd') or {}).items()}}


def yahoo_pound():
    d = get('https://query1.finance.yahoo.com/v8/finance/chart/EGP=X?interval=1d&range=1d')
    meta = d['chart']['result'][0]['meta']
    return {'date': iso(meta['regularMarketTime']), 'rates': {'EGP': float(meta['regularMarketPrice'])}}


SOURCES = [
    ('exchangerate-api', er_api),
    ('FloatRates', float_rates),
    ('fawazahmed0', fawaz),
    ('Yahoo Finance', yahoo_pound),
]


def agree(pairs):
    """The largest group of values that sit within TOLERANCE of each other."""
    best = []
    for name, value in pairs:
        group = [(n, v) for n, v in pairs if abs(v - value) / value <= TOLERANCE]
        if len(group) > len(best):
            best = group
    return best


def main():
    dry = '--dry-run' in sys.argv
    today = datetime.now(timezone.utc).date()
    rates = json.load(open(PATH, encoding='utf-8'))
    codes = [c for c in rates if c not in SKIP]

    answers, failures = {}, {}
    for name, fn in SOURCES:
        try:
            answers[name] = fn()
        except Exception as err:
            failures[name] = '%s: %s' % (type(err).__name__, err)

    if len(answers) < 2:
        print('rate refresh failed: %d of %d sources answered' % (len(answers), len(SOURCES)))
        for name, why in failures.items():
            print('  %s did not answer (%s)' % (name, why))
        return 1

    problems, chosen, log_rates = [], {}, {}
    for code in codes:
        pairs = [(name, a['rates'][code]) for name, a in answers.items()
                 if isinstance(a['rates'].get(code), (int, float)) and math.isfinite(a['rates'][code]) and a['rates'][code] > 0]
        group = agree(pairs)
        said = {n: round(v, 6) for n, v in pairs}
        if len(group) < 2:
            problems.append('%s: %d source(s) answered and they do not agree (%s)'
                            % (code, len(pairs), said or 'none'))
            continue
        values = sorted(v for _, v in group)
        value = round(values[len(values) // 2], 6)
        dates = [answers[n]['date'] for n, _ in group if answers[n].get('date')]
        as_of = max(dates) if dates else None
        old = rates[code].get('per_usd')
        if isinstance(old, (int, float)) and old > 0 and abs(value - old) / old > MAX_MOVE:
            problems.append('%s moves %.1f%% in one step (%s -> %s)' % (code, 100 * abs(value - old) / old, old, value))
            continue
        if not as_of:
            problems.append('%s: the agreeing sources carry no date' % code)
            continue
        allowed_back = 3 if today.weekday() >= 5 else 0
        if (today - date.fromisoformat(as_of)).days > allowed_back:
            problems.append('%s: the newest agreeing rate is dated %s, not %s' % (code, as_of, today.isoformat()))
            continue
        chosen[code] = (value, as_of, [n for n, _ in group])
        log_rates[code] = {'said': said, 'used': value, 'agreed': [n for n, _ in group], 'as_of': as_of}

    if problems:
        print('rate refresh failed: %d problem(s)' % len(problems))
        for p in problems:
            print('  ' + p)
        for name, why in failures.items():
            print('  %s did not answer (%s)' % (name, why))
        return 1

    now = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
    for code, (value, as_of, agreed) in chosen.items():
        rec = rates[code]
        moved = rec.get('per_usd') != value
        rec['per_usd'] = value
        rec['as_of'] = as_of
        rec['read_at'] = now
        # the page note reads "the <source> rate taken on <date>", so the source stays a phrase
        rec['source'] = 'cross-checked mid-market'
        rec['agreed_by'] = agreed
        rec['source_url'] = ''
        print('%-4s %-10s as of %s  agreed by %s%s'
              % (code, value, as_of, ', '.join(agreed), '' if moved else '  (unchanged)'))
    for name, why in failures.items():
        print('  note: %s did not answer (%s)' % (name, why))

    record = {'run_at': now, 'sources_answered': sorted(answers), 'sources_failed': failures, 'rates': log_rates}
    if not dry:
        json.dump(rates, open(PATH, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
        try:
            log = json.load(open(LOG, encoding='utf-8'))
        except Exception:
            log = []
        log = [r for r in log if r.get('run_at') != now][-89:] + [record]
        json.dump(log, open(LOG, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
        print('data/rates.json and data/rates-log.json written')
    else:
        print('dry run: nothing written')
    return 0


if __name__ == '__main__':
    sys.exit(main())

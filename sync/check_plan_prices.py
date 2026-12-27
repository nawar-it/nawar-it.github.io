#!/usr/bin/env python3
"""Fail when a plan price printed anywhere disagrees with data/prices.json.

The pages are already covered by sync/check_all_prices.py, which reads the data-usd attributes.
This checks the two places a price is written as text and no generator rewrites:

  * api/plans.json, the published feed: every plan's price must equal the data file's price for it
  * assets/chat.js, the assistant's catalogue and its prose: every dollar figure it can quote must be a
    price that exists in the data file

Run: python3 sync/check_plan_prices.py
"""
import json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = json.load(open(os.path.join(ROOT, 'data/prices.json'), encoding='utf-8'))


def known_prices():
    out = set()
    for group in ('plans', 'hosting', 'services', 'fixed_services'):
        for code, row in (DATA.get(group) or {}).items():
            price = row.get('price') if isinstance(row, dict) else None
            if isinstance(price, (int, float)):
                out.add(round(float(price), 2))
    for row in DATA.get('domains') or []:
        price = row.get('price') if isinstance(row, dict) else None
        if isinstance(price, (int, float)):
            out.add(round(float(price), 2))
    return out


def plan_prices():
    out = {}
    for group in ('plans', 'hosting', 'services', 'fixed_services'):
        for code, row in (DATA.get(group) or {}).items():
            if isinstance(row, dict) and isinstance(row.get('price'), (int, float)):
                out[code] = round(float(row['price']), 2)
    return out


def main():
    known = known_prices()
    by_code = plan_prices()
    problems = []

    feed_path = os.path.join(ROOT, 'api/plans.json')
    if os.path.exists(feed_path):
        feed = json.load(open(feed_path, encoding='utf-8'))
        for row in feed.get('plans', []):
            code, price = row.get('id'), row.get('price')
            if code in by_code and round(float(price), 2) != by_code[code]:
                problems.append('api/plans.json: %s says %s, data says %s' % (code, price, by_code[code]))
            elif code not in by_code:
                problems.append('api/plans.json: %s is not a plan in data/prices.json' % code)

    chat_path = os.path.join(ROOT, 'assets/chat.js')
    if os.path.exists(chat_path):
        text = open(chat_path, encoding='utf-8', errors='replace').read()
        figures = set()
        figures.update(re.findall(r'"price"\s*:\s*"\$([0-9][0-9,]*(?:\.[0-9]+)?)"', text))
        figures.update(re.findall(r'\$([0-9][0-9,]*(?:\.[0-9]+)?)\s*/\s*month', text))
        figures.update(re.findall(r'\*\*\$([0-9][0-9,]*(?:\.[0-9]+)?)\*\*', text))
        for raw in sorted(figures):
            value = round(float(raw.replace(',', '')), 2)
            if value not in known:
                problems.append('assets/chat.js quotes $%s, which is not a price in data/prices.json' % raw)

    if problems:
        for p in problems:
            print(p)
        print('%d problem(s)' % len(problems))
        return 1
    print('the published feed and the assistant quote only prices that exist in data/prices.json')
    return 0


if __name__ == '__main__':
    sys.exit(main())

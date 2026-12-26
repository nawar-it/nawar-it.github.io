#!/usr/bin/env python3
"""Fail when a local-currency figure on any page is not the stored rate applied to the
dollar price, or when a page does not state the rate and the day it was taken.

The figures are written into the page by sync/local_prices.py. This reads them back and
recomputes each one from data/rates.json, so a hand-edited figure or a rate that moved
without a re-render fails the deploy instead of reaching a customer.
"""
import json, os, re, sys
from decimal import Decimal, ROUND_CEILING

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RATES = json.load(open(os.path.join(ROOT, 'data/rates.json'), encoding='utf-8'))
SHOW = ['EGP', 'SAR', 'AED', 'QAR', 'KWD', 'EUR', 'GBP']
# EGP is the base price printed beside data-usd, not a figure inside the container
SHOW_CONTAINER = ['SAR', 'AED', 'QAR', 'KWD', 'EUR', 'GBP']
WHOLE = {'EGP', 'SAR', 'AED', 'QAR'}
THREE = {'KWD'}
AR = str.maketrans('٠١٢٣٤٥٦٧٨٩', '0123456789')

CONTAINER = '<span class="site-price-local">'
USD = re.compile(r'data-usd="([0-9.]+)"')
CUR = re.compile(r'data-cur="([A-Z]{3})"[^>]*>([^<]*)<')
NOTE = re.compile(r'<p class="site-rate-note" data-cur="([A-Z]{3})"[^>]*>(.*?)</p>', re.S)
STALE = re.compile(r'site-price-egp(?:-inline)?')
# the pound base printed straight after the price element's data-usd attribute
BASE = re.compile(r'data-usd="([0-9.]+)"[^>]*>\s*([^<]{0,40})')


def expect(usd, code):
    per = Decimal(str(RATES[code]['per_usd']))
    v = Decimal(str(usd)) * per
    if v < 100:
        step = Decimal('1')
    elif v < 1000:
        step = Decimal('10')
    elif v < 10000:
        step = Decimal('100')
    else:
        step = Decimal('1000')
    n = (v / step).to_integral_value(rounding=ROUND_CEILING) * step
    return '{:,}'.format(int(n))


def containers(html):
    """Yield (block, usd) for every local-price container, reading its dollar price from the
    nearest data-usd attribute before it."""
    i = 0
    while True:
        start = html.find(CONTAINER, i)
        if start == -1:
            return
        depth, j = 1, start + len(CONTAINER)
        while depth and j < len(html):
            nxt_open = html.find('<span', j)
            nxt_close = html.find('</span>', j)
            if nxt_close == -1:
                break
            if nxt_open != -1 and nxt_open < nxt_close:
                depth += 1
                j = nxt_open + 5
            else:
                depth -= 1
                j = nxt_close + 7
        block = html[start + len(CONTAINER):j - 7]
        m = None
        for m in USD.finditer(html, 0, start):
            pass
        yield block, (m.group(1) if m else '')
        i = j


def main():
    problems, prices = [], 0
    for base, dirs, files in os.walk(ROOT):
        dirs[:] = [d for d in dirs if d not in ('.git', 'node_modules')]
        for f in sorted(files):
            if not f.endswith('.html'):
                continue
            path = os.path.join(base, f)
            if '/preview/' in path.replace(os.sep, '/'):
                continue
            rel = os.path.relpath(path, ROOT)
            html = open(path, encoding='utf-8').read()
            if STALE.search(html):
                problems.append('%s: still carries an old single-currency span' % rel)
            notes = dict(NOTE.findall(html))
            has_prices = CONTAINER in html
            for code in (SHOW if has_prices else []):
                if code not in notes:
                    problems.append('%s: no rate note for %s' % (rel, code))
                    continue
                body = notes[code].translate(AR).replace(',', '')
                if str(RATES[code]['per_usd']).rstrip('0').rstrip('.') not in body:
                    problems.append('%s: the %s note does not state the rate' % (rel, code))
                if RATES[code]['as_of'] not in body and RATES[code]['as_of'][-2:] not in body:
                    problems.append('%s: the %s note does not state the day the rate was taken' % (rel, code))
            for m in BASE.finditer(html):
                text = m.group(2).strip()
                if not text:
                    continue
                digits = re.sub(r'[^0-9]', '', text.translate(AR).replace(',', '').replace('\u066c', ''))
                want = expect(m.group(1), 'EGP').replace(',', '')
                if want not in digits:
                    problems.append('%s: $%s should print EGP %s first, page prints %r'
                                    % (rel, m.group(1), expect(m.group(1), 'EGP'), text))
            for block, usd in containers(html):
                prices += 1
                got = dict(CUR.findall(block))
                for code in SHOW_CONTAINER:
                    if code not in got:
                        problems.append('%s: $%s has no %s figure' % (rel, usd, code))
                        continue
                    text = got[code].translate(AR).replace(',', '')
                    want = expect(usd, code)
                    if want.replace(',', '') not in text:
                        problems.append('%s: $%s should show %s %s, page shows %r'
                                        % (rel, usd, code, want, got[code]))
    for p in problems[:40]:
        print(p)
    print('\n%d price blocks checked, %d problem(s)' % (prices, len(problems)))
    return 1 if problems else 0


if __name__ == '__main__':
    sys.exit(main())

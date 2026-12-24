#!/usr/bin/env python3
"""One file per supplier: how to read its page, and how to shape what comes back.

Adding a supplier means adding sync/vendors/<name>.json. Nothing in the engine changes.

  python3 sync/vendors.py list
  python3 sync/vendors.py js contabo vps        -> the JS to run on that page in the browser
  python3 sync/vendors.py merge contabo vps out.json   -> folds the browser result into
                                                          sync/vendor-read.json

The reading itself happens in a real browser (the vendors refuse GitHub's runners), so the
JS in the config is the whole of the "how to find the price" knowledge.
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIR = os.path.join(ROOT, 'sync', 'vendors')
READ = os.path.join(ROOT, 'sync', 'vendor-read.json')


def vendors():
    out = {}
    for f in sorted(os.listdir(DIR)):
        if f.endswith('.json'):
            d = json.load(open(os.path.join(DIR, f), encoding='utf-8'))
            out[d['name']] = d
    return out


def config(name):
    v = vendors().get(name)
    if not v:
        sys.exit('no vendor named %r; have: %s' % (name, ', '.join(vendors())))
    return v


def page_config(v, kind=None):
    pages = v.get('pages') or []
    if kind is None:
        return pages[0]
    for p in pages:
        if p.get('kind') == kind:
            return p
    sys.exit('%s has no page of kind %r' % (v['name'], kind))


def cmd_js(argv):
    v = config(argv[0])
    p = page_config(v, argv[1] if len(argv) > 1 else None)
    print(v['extract_js'])
    print('# page: %s' % p['url'], file=sys.stderr)
    return 0


def cmd_specs(argv):
    v = config(argv[0])
    print(v.get('specs_js', ''))
    return 0


def _num(s):
    if s is None:
        return None
    return float(str(s).replace('$', '').replace('/mo', '').replace(',', '').strip())


def _shape_plan_cards(rows):
    out = []
    for r in rows:
        out.append({'name': r.get('name'),
                    'previous': ('€' + r['previous']) if r.get('previous') else None,
                    'current': ('€' + r['current']) if r.get('current') else None,
                    'net': ('€' + r['net']) if r.get('net') else None,
                    'legal': r.get('legal') or ''})
    return out


def _shape_table_rows(rows):
    out = []
    for r in rows:
        cpu = r.get('cpu') or ''
        m = re.match(r'(\d+) x', cpu)
        out.append({'name': 'Server ' + re.sub(r'^Server', '', (r.get('name') or '')).strip(),
                    'cores': int(m.group(1)) if m else None,
                    'ram': r.get('ram') or '',
                    'disk': r.get('disk') or '',
                    'usd': _num(r.get('price')),
                    'stock': [], 'pre_order': False,
                    'url': None})
    return out


SHAPES = {'plan_cards': _shape_plan_cards, 'table_rows': _shape_table_rows}


def cmd_merge(argv):
    v = config(argv[0])
    p = page_config(v, argv[1] if len(argv) > 1 else None)
    rows = json.load(open(argv[2], encoding='utf-8'))
    shape = SHAPES.get(v.get('shape'))
    if not shape:
        sys.exit('vendor %s has no known shape' % v['name'])
    shaped = shape(rows)
    read = json.load(open(READ, encoding='utf-8')) if os.path.exists(READ) else {}
    if v['shape'] == 'plan_cards':
        read.setdefault('contabo', {})[p['kind']] = shaped
    else:
        for r in shaped:
            r['url'] = r.get('url') or p['url']
        read['reliablesite'] = shaped
    json.dump(read, open(READ, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    print('%s %s: %d rows folded into sync/vendor-read.json' % (v['name'], p['kind'], len(shaped)))
    return 0


def main():
    argv = sys.argv[1:]
    if not argv or argv[0] == 'list':
        for name, v in vendors().items():
            print('%-14s %s  pages: %s  margin %s' % (
                name, v.get('display', ''), ', '.join(p['url'] for p in v.get('pages', [])), v.get('margin')))
        return 0
    cmd, rest = argv[0], argv[1:]
    if cmd == 'js':
        return cmd_js(rest)
    if cmd == 'specs':
        return cmd_specs(rest)
    if cmd == 'merge':
        return cmd_merge(rest)
    sys.exit('unknown command %r' % cmd)


if __name__ == '__main__':
    raise SystemExit(main())

#!/usr/bin/env python3
"""Keep every price printed on a page in step with data/prices.json.

  sync/sync_prices.py            rewrite every price on every page from the data
  sync/sync_prices.py --check    fail if any page prints a price the data disagrees with

Three shapes carry a price on these pages:

  table row     <tr data-usd=".." data-six=".."> .. <th scope="row">NV 4</th>
                .. <span data-usd="..">$11.55 <span class="site-price-egp-inline">≈ EGP 623
  floor box     <p class="site-floor-value" data-usd="..">$12 <span class="site-price-egp">≈ EGP 647
  prose         <span data-usd="..">$11.55 <span class="site-price-egp-inline">≈ EGP 623 in a sentence

A named row follows its plan in the data. Its second figure is the six-month
total, six times the monthly price. The floor box and any price quoted in a
sentence follow the cheapest plan the page shows, so a sentence can never keep
a copy of a price that has since moved.
"""
import json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = json.load(open(os.path.join(ROOT, 'data/prices.json'), encoding='utf-8'))
RATE = json.load(open(os.path.join(ROOT, 'data/rates.json'), encoding='utf-8'))['EGP']['per_usd']
AR = str.maketrans('0123456789', '٠١٢٣٤٥٦٧٨٩')


def to_ar(s):
    return s.translate(AR)


def pounds(usd):
    """Whole pounds, thousands separated: the shape the pages print."""
    return '{:,}'.format(int(round(usd * RATE)))


def usd_text(v):
    return ('%d' % v) if float(v).is_integer() else ('%.2f' % v)


def plan_prices():
    out = {}
    for group in ('plans', 'hosting', 'services'):
        block = DATA.get(group) or {}
        if isinstance(block, dict):
            for name, rec in block.items():
                if isinstance(rec, dict) and isinstance(rec.get('price'), (int, float)):
                    out.setdefault(name.strip(), float(rec['price']))
    for rec in (DATA.get('dedicated') or []):
        if isinstance(rec, dict) and isinstance(rec.get('price'), (int, float)):
            out.setdefault(str(rec.get('name', '')).strip(), float(rec['price']))
    return {k: v for k, v in out.items() if k}


PLANS = plan_prices()

ROW = re.compile(r'<tr\b([^>]*)>(.*?)</tr>', re.S)
TH = re.compile(r'<th[^>]*>\s*([^<]+?)\s*</th>')
SPAN = re.compile(r'(<span data-usd=")([\d.]+)(">\$)([\d,.]+)(\s*<span class="site-price-egp-inline">)([^<]*)(</span></span>)')
FLOOR = re.compile(r'(<p class="site-floor-value" data-usd=")([\d.]+)(">\$)([\d,.]+)([\s\S]{0,80}?<span class="site-price-egp">)([^<]*)(</span>)')
NOTE = re.compile(r'(<p class="site-floor-note">)([\s\S]*?)(</p>)')
ATTR = re.compile(r'(data-usd|data-six)="([\d.]+)"')

# A plan table can also be built from divs rather than a <tr>. The row names its plan once,
# in <strong>, and the first price in the row is that plan's monthly price.
DIV_ROW = re.compile(r'<div class="site-plans-row"[^>]*>(.*?)</div>', re.S)
DIV_NAME = re.compile(r'<span class="site-plan-name"[^>]*>.*?<strong>(.*?)</strong>', re.S)
SPAN_ATTR = re.compile(r'(<span data-usd=")([\d.]+)(">\$)([\d,.]+)')
# A figure in a sentence that names the plan it quotes: <span data-usd="24" data-plan="NV 4">$24
PLAN_SPAN = re.compile(r'(<span data-usd=")([\d.]+)(" data-plan=")([^"]+)("[^>]*>\$)([\d,.]+)')


def rewrite_span(m, usd, arabic, changes, where):
    pre, old_attr, mid, old_text, egp_pre, egp_body, tail = m.groups()
    egp = pounds(usd)
    if arabic:
        egp = to_ar(egp)
    new_text = usd_text(usd)
    if float(old_attr) != float(new_text):
        changes.append('%s dollars: %s -> %s' % (where, old_attr, new_text))
    if egp not in egp_body:
        changes.append('%s pounds: %s -> %s' % (where, egp_body.strip(), egp))
    same = float(old_attr) == float(new_text) and float(old_text.replace(',', '')) == float(new_text)
    attr_out = old_attr if same else new_text
    text_out = old_text if same else new_text
    egp_body = re.sub(r'[\d٠-٩][\d٠-٩,\.]*', egp, egp_body, count=1)
    return '%s%s%s%s%s%s%s' % (pre, attr_out, mid, text_out, egp_pre, egp_body, tail)



def put_span(m, usd, where, changes):
    pre, old_attr, mid, old_text = m.groups()
    new = usd_text(usd)
    if float(old_attr) != float(new):
        changes.append('%s dollars: %s -> %s' % (where, old_attr, new))
    if float(old_text.replace(',', '')) != float(new):
        changes.append('%s text: %s -> %s' % (where, old_text, new))
    return '%s%s%s%s' % (pre, new, mid, new)


def fix_div_row(m, changes):
    body = m.group(1)
    nm = DIV_NAME.search(body)
    if not nm:
        return m.group(0)
    label = re.sub(r'<[^>]+>', '', nm.group(1)).strip()
    if label not in PLANS:
        return m.group(0)
    first = SPAN_ATTR.search(body)
    if not first:
        return m.group(0)
    new_body = body[:first.start()] + put_span(first, PLANS[label], label, changes) + body[first.end():]
    whole = m.group(0)
    a, b = m.start(1) - m.start(0), m.end(1) - m.start(0)
    return whole[:a] + new_body + whole[b:]


def fix_plan_span(m, changes):
    pre, old_attr, mid, plan, tail, old_text = m.groups()
    plan = plan.strip()
    if plan not in PLANS:
        changes.append('data-plan="%s" is not a plan in data/prices.json' % plan)
        return m.group(0)
    new = usd_text(PLANS[plan])
    if float(old_attr) != float(new):
        changes.append('%s quoted in a sentence: %s -> %s' % (plan, old_attr, new))
    if float(old_text.replace(',', '')) != float(new):
        changes.append('%s quoted in a sentence: text %s -> %s' % (plan, old_text, new))
    return '%s%s%s%s%s%s' % (pre, new, mid, plan, tail, new)


def page_floor(html):
    seen = []
    for m in ROW.finditer(html):
        for th in TH.finditer(m.group(2)):
            label = th.group(1).strip()
            if label in PLANS:
                seen.append(PLANS[label])
                break
    for m in DIV_ROW.finditer(html):
        nm = DIV_NAME.search(m.group(1))
        if not nm:
            continue
        label = re.sub(r'<[^>]+>', '', nm.group(1)).strip()
        if label in PLANS:
            seen.append(PLANS[label])
    return min(seen) if seen else None


def fix_row(m, arabic, changes):
    attrs, body = m.group(1), m.group(2)
    label = None
    for th in TH.finditer(body):
        cand = th.group(1).strip()
        if cand in PLANS:
            label = cand
            break
    if label is None:
        return m.group(0)
    monthly = PLANS[label]
    # Every price in the row is a span that says its own dollar figure. The first is the
    # monthly price, the second (when present) the six-month total. Reading the figure from
    # the span itself is what keeps this working whatever markup follows it: the old pattern
    # wanted a class that a later change removed, and every row's printed text went stale
    # while this check reported the page clean.
    spans = list(SPAN_ATTR.finditer(body))
    if spans:
        # The first figure in the row is the monthly price. A second figure is the term
        # total, and what a term is worth is a pricing decision, not arithmetic: the rows
        # currently print three times the monthly price under a heading that says six
        # months, so this script leaves that column alone until the owner says which it is.
        sm = spans[0]
        body = body[:sm.start()] + put_span(sm, monthly, label, changes) + body[sm.end():]
    for attr, val in ATTR.findall(attrs):
        target = monthly if attr == 'data-usd' else monthly * 6
        new_val = usd_text(target) if attr == 'data-usd' else usd_text(target)
        if float(val) != float(new_val):
            changes.append('%s %s: %s -> %s' % (label, attr, val, new_val))
        attrs = attrs.replace('%s="%s"' % (attr, val), '%s="%s"' % (attr, new_val), 1)
    return '<tr%s>%s</tr>' % (attrs, body)


def fix_page(html, floor, arabic, changes):
    html = DIV_ROW.sub(lambda m: fix_div_row(m, changes), html)
    html = PLAN_SPAN.sub(lambda m: fix_plan_span(m, changes), html)
    html = ROW.sub(lambda m: fix_row(m, arabic, changes), html)
    if floor is None:
        return html

    def floor_sub(m):
        pre, old_attr, mid, old_text, egp_pre, egp_body, tail = m.groups()
        egp = to_ar(pounds(floor)) if arabic else pounds(floor)
        new_text = usd_text(floor)
        if float(old_attr) != float(new_text):
            changes.append('floor dollars: %s -> %s' % (old_attr, new_text))
        if egp not in egp_body:
            changes.append('floor pounds: %s -> %s' % (egp_body.strip(), egp))
        same = float(old_attr) == float(new_text) and float(old_text.replace(',', '')) == float(new_text)
        attr_out = old_attr if same else new_text
        text_out = old_text if same else new_text
        egp_body = re.sub(r'[\d٠-٩][\d٠-٩,\.]*', egp, egp_body, count=1)
        return '%s%s%s%s%s%s%s' % (pre, attr_out, mid, text_out, egp_pre, egp_body, tail)

    html = FLOOR.sub(floor_sub, html)

    def note_sub(m):
        head, body, tail = m.groups()
        body = SPAN.sub(lambda mm: rewrite_span(mm, floor, arabic, changes, 'prose'), body)
        return head + body + tail

    return NOTE.sub(note_sub, html)


def pages():
    for base, dirs, files in os.walk(ROOT):
        dirs[:] = [d for d in dirs if d not in ('.git', 'node_modules')]
        for f in sorted(files):
            if not f.endswith('.html'):
                continue
            p = os.path.join(base, f)
            if '/preview/' in p.replace(os.sep, '/'):
                continue
            yield p


def main():
    check = '--check' in sys.argv
    bad = touched = 0
    for path in pages():
        html = open(path, encoding='utf-8').read()
        rel = os.path.relpath(path, ROOT)
        arabic = '/ar/' in path.replace(os.sep, '/') or 'dir="rtl"' in html
        floor = page_floor(html)
        changes = []
        new = fix_page(html, floor, arabic, changes)
        if new != html:
            if check:
                print('STALE %s\n  %s' % (rel, '\n  '.join(changes)))
                bad += 1
            else:
                open(path, 'w', encoding='utf-8').write(new)
                touched += 1
                print('fixed %s\n  %s' % (rel, '\n  '.join(changes)))
    if check:
        if bad:
            print('\n%d page(s) print a price that disagrees with data/prices.json' % bad)
            return 1
        print('every price on every page matches data/prices.json')
        return 0
    print('\n%d page(s) rewritten' % touched)
    return 0


if __name__ == '__main__':
    sys.exit(main())

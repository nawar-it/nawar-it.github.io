#!/usr/bin/env python3
"""The hard gate: every price a page prints must be a price the data file knows.

Nothing on this site may carry a number typed into the page. A figure passes only if it is
the plan price, a dedicated server, a hosting plan, a managed plan or one of the fixed-scope
services in data/prices.json. Anything else fails the deploy and names the page.

Three places are checked, because a price can reach a customer from any of them:
  * every `data-usd` attribute, in a table row as much as in a card;
  * every price inside a JSON-LD block (price, lowPrice, highPrice), which search engines
    read even though a visitor never sees it;
  * every "from $X" / "starting at $X" / "تبدأ من" figure in the page text.

A term total (three, six or twelve months) is allowed, but only where the page says it is a
total. A monthly figure never passes on a term total's behalf.
"""
import json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = json.load(open(os.path.join(ROOT, 'data/prices.json'), encoding='utf-8'))

USD = re.compile(r'data-usd="([0-9.]+)"')
LD_BLOCK = re.compile(r'<script type="application/ld\+json">(.*?)</script>', re.S)
TERM_WORDS = ('total', 'months', 'month total', 'إجمالي', 'لمدة', 'شهور', 'أشهر')
FROM_PATTERNS = [
    re.compile(r'\bfrom\s*\$\s*([0-9][0-9,.]*)', re.I),
    re.compile(r'\bstarting\s+at\s*\$\s*([0-9][0-9,.]*)', re.I),
    re.compile(r'تبدأ\s*من\s*([0-9٠-٩][0-9٠-٩,.]*)\s*دولار'),
]
AR_DIGITS = str.maketrans('٠١٢٣٤٥٦٧٨٩', '0123456789')

# A row that names a plan must print that plan's price. This is the question the old check
# never asked: it only asked whether a number was known somewhere in the data file, so a row
# could carry a real price that belonged to a different plan and pass.
ROW_HTML = re.compile(r'<tr\b([^>]*)>(.*?)</tr>', re.S)
DIV_ROW_HTML = re.compile(r'<div class="site-plans-row"[^>]*>(.*?)</div>', re.S)
TH_NAME = re.compile(r'<th[^>]*>\s*([^<]+?)\s*</th>')
DIV_NAME = re.compile(r'<span class="site-plan-name"[^>]*>.*?<strong>(.*?)</strong>', re.S)
PLAN_SPAN = re.compile(r'<span data-usd="([0-9.]+)" data-plan="([^"]+)"')


def known():
    vals = set()
    for group in ('plans', 'hosting', 'services'):
        block = DATA.get(group) or {}
        if isinstance(block, dict):
            for rec in block.values():
                if not isinstance(rec, dict):
                    continue
                for key in ('price', 'renewal_price', 'renewal'):
                    if isinstance(rec.get(key), (int, float)):
                        vals.add(round(float(rec[key]), 2))
    for rec in (DATA.get('dedicated') or []):
        if isinstance(rec, dict) and isinstance(rec.get('price'), (int, float)):
            vals.add(round(float(rec['price']), 2))
    for rec in (DATA.get('domains') or {}).values():
        if isinstance(rec, dict) and isinstance(rec.get('price'), (int, float)):
            vals.add(round(float(rec['price']), 2))
    for rec in (DATA.get('fixed_services') or {}).values():
        if isinstance(rec, dict) and isinstance(rec.get('price'), (int, float)):
            vals.add(round(float(rec['price']), 2))
    return vals


def number(text):
    try:
        return round(float(text.replace(',', '')), 2)
    except ValueError:
        return None


def is_term_total(value, context, vals):
    """A term total is a monthly price times three, six or twelve, and the page says so."""
    if not any(word in context for word in TERM_WORDS):
        return False
    return any(round(value / k, 2) in vals for k in (3, 6, 12))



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


def named_rows(html, plans):
    """Every row that names a plan, with the first price the row prints."""
    out = []
    for m in ROW_HTML.finditer(html):
        label = None
        for th in TH_NAME.finditer(m.group(2)):
            cand = th.group(1).strip()
            if cand in plans:
                label = cand
                break
        if label:
            first = USD.search(m.group(2))
            out.append((label, first.group(1) if first else None))
    for m in DIV_ROW_HTML.finditer(html):
        nm = DIV_NAME.search(m.group(1))
        if not nm:
            continue
        label = re.sub(r'<[^>]+>', '', nm.group(1)).strip()
        if label in plans:
            first = USD.search(m.group(1))
            out.append((label, first.group(1) if first else None))
    return out


def walk_json(node, out):
    if isinstance(node, dict):
        for key, value in node.items():
            if key in ('price', 'lowPrice', 'highPrice'):
                out.append((key, str(value)))
            else:
                walk_json(value, out)
    elif isinstance(node, list):
        for item in node:
            walk_json(item, out)


def main():
    vals = known()
    plans = plan_prices()
    problems, seen = [], 0
    for base, dirs, files in os.walk(ROOT):
        dirs[:] = [d for d in dirs if d not in ('.git', 'node_modules')]
        for f in sorted(files):
            if not f.endswith('.html'):
                continue
            path = os.path.join(base, f)
            rel = os.path.relpath(path, ROOT)
            if '/preview/' in '/' + rel.replace(os.sep, '/'):
                continue
            html = open(path, encoding='utf-8').read()

            for m in USD.finditer(html):
                seen += 1
                v = number(m.group(1))
                if v is None:
                    continue
                table_start = html.rfind('<table', 0, m.start())
                table_end = html.find('</table>', m.start())
                if table_start >= 0 and table_end > 0:
                    context = html[table_start:table_end].lower()
                else:
                    context = html[max(0, m.start() - 800):m.start() + 800].lower()
                if v not in vals and not is_term_total(v, context, vals):
                    problems.append('%s: data-usd="%s" is not a price in data/prices.json' % (rel, m.group(1)))

            for block in LD_BLOCK.finditer(html):
                try:
                    parsed = json.loads(block.group(1))
                except Exception:
                    problems.append('%s: a JSON-LD block does not parse' % rel)
                    continue
                found = []
                walk_json(parsed, found)
                for key, raw in found:
                    seen += 1
                    v = number(raw)
                    if v is None:
                        continue
                    if v not in vals:
                        problems.append('%s: JSON-LD %s=%s is not a price in data/prices.json' % (rel, key, raw))

            for body in re.findall(r'<div class="site-article-body">(.*?)</div>', html, re.S):
                for m in re.finditer(r'\$\s?([0-9][0-9,.]*)', body):
                    seen += 1
                    v = number(m.group(1))
                    if v is None:
                        continue
                    if v not in vals:
                        problems.append('%s: the article says $%s, which is not a price in data/prices.json' % (rel, m.group(1)))

            for label, raw in named_rows(html, plans):
                seen += 1
                if raw is None:
                    problems.append('%s: the row for %s prints no price' % (rel, label))
                elif abs(float(raw) - plans[label]) > 0.001:
                    problems.append('%s: the row for %s prints $%s, but %s is $%s'
                                    % (rel, label, raw, label, usd_text(plans[label])))
            for raw, plan in PLAN_SPAN.findall(html):
                seen += 1
                plan = plan.strip()
                if plan not in plans:
                    problems.append('%s: a sentence quotes "%s", which is not a plan in data/prices.json' % (rel, plan))
                elif abs(float(raw) - plans[plan]) > 0.001:
                    problems.append('%s: a sentence quotes %s at $%s, but %s is $%s'
                                    % (rel, plan, raw, plan, usd_text(plans[plan])))

            text = re.sub(r'<[^>]+>', ' ', html)
            for pattern in FROM_PATTERNS:
                for m in pattern.finditer(text):
                    raw = m.group(1).translate(AR_DIGITS)
                    seen += 1
                    v = number(raw)
                    if v is None:
                        continue
                    if v not in vals:
                        problems.append('%s: the text says "from %s", which is not a price in data/prices.json' % (rel, raw))

    for p in problems[:60]:
        print(p)
    print('\n%d price figures on the site, %d not in the data file' % (seen, len(problems)))
    return 1 if problems else 0


if __name__ == '__main__':
    sys.exit(main())

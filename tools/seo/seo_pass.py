#!/usr/bin/env python3
"""Technical SEO audit for the static site. Reads every page, reports the gaps.

Run from the repo root. Writes seo/report.md. Changes nothing.
"""
import os, re, json
from collections import Counter

ROOT = os.getcwd()
OUT = os.path.join(ROOT, 'seo', 'report.md')
SKIP_DIRS = {'.git', '.github', 'assets', 'data', 'sync', 'node_modules', 'seo', 'preview', 'go'}


def pages():
    found = []
    for dirpath, dirnames, filenames in os.walk(ROOT):
        rel = os.path.relpath(dirpath, ROOT)
        parts = [] if rel == '.' else rel.split(os.sep)
        if any(p in SKIP_DIRS for p in parts):
            continue
        if 'index.html' in filenames:
            found.append(os.path.join(rel, 'index.html') if rel != '.' else 'index.html')
    if os.path.exists(os.path.join(ROOT, '404.html')):
        found.append('404.html')
    return sorted(found)


def url_of(path):
    if path == 'index.html':
        return 'https://nawar-it.github.io/'
    if path == '404.html':
        return 'https://nawar-it.github.io/404.html'
    return 'https://nawar-it.github.io/' + path[:-len('index.html')]


def get(pattern, text):
    m = re.search(pattern, text, re.S | re.I)
    return m.group(1).strip() if m else None


def ld_types(text):
    out = []
    for m in re.finditer(r'(?is)<script type="application/ld\+json">(.*?)</script>', text):
        try:
            d = json.loads(m.group(1))
        except Exception:
            out.append('INVALID-JSON')
            continue
        for node in (d.get('@graph') or [d]):
            t = node.get('@type')
            if isinstance(t, list):
                out.extend(t)
            elif t:
                out.append(t)
    return out


rows = []
for p in pages():
    raw = open(os.path.join(ROOT, p), encoding='utf-8', errors='replace').read()
    head = raw.split('</head>')[0]
    rows.append(dict(
        path=p, url=url_of(p),
        lang=get(r'<html[^>]*lang="([^"]+)"', raw),
        title=get(r'<title>(.*?)</title>', raw),
        desc=get(r'<meta name="description" content="([^"]*)"', head),
        canonical=get(r'<link rel="canonical" href="([^"]*)"', head),
        robots=get(r'<meta name="robots" content="([^"]*)"', head),
        hreflang=dict(re.findall(r'(?is)<link rel="alternate" hreflang="([^"]+)" href="([^"]*)"', head)),
        ld=ld_types(raw),
        h1=len(re.findall(r'(?i)<h1[\s>]', raw)),
    ))

sm_path = os.path.join(ROOT, 'sitemap.xml')
sm = open(sm_path, encoding='utf-8').read() if os.path.exists(sm_path) else ''
sm_urls = re.findall(r'<loc>([^<]+)</loc>', sm)
sm_has_alt = 'xhtml:link' in sm

page_urls = {r['url'] for r in rows if r['path'] != '404.html'}
L = ['# Technical SEO audit', '',
     'Pages found: %d - sitemap entries: %d - sitemap has hreflang alternates: %s' % (
         len(rows), len(sm_urls), sm_has_alt), '']


def section(title, items):
    L.append('## %s (%d)' % (title, len(items)))
    L.extend('- ' + i for i in items[:200])
    L.append('')


section('In sitemap but no file', sorted(set(sm_urls) - page_urls))
section('Page missing from sitemap', sorted(page_urls - set(sm_urls)))
section('Missing canonical', [r['url'] for r in rows if not r['canonical']])
section('Canonical does not match page URL',
        ['%s -> %s' % (r['url'], r['canonical']) for r in rows
         if r['canonical'] and r['canonical'].rstrip('/') != r['url'].rstrip('/')])
section('Missing meta description', [r['url'] for r in rows if not r['desc']])
section('Missing title', [r['url'] for r in rows if not r['title']])
dt = Counter(r['title'] for r in rows if r['title'])
section('Duplicate titles', ['%s (%d pages)' % (t, c) for t, c in dt.items() if c > 1])
dd = Counter(r['desc'] for r in rows if r['desc'])
section('Duplicate descriptions', ['%s (%d)' % ((d[:90] + '...') if len(d) > 90 else d, c) for d, c in dd.items() if c > 1])
section('Title over 65 chars', ['%d %s | %s' % (len(r['title']), r['url'], r['title']) for r in rows if r['title'] and len(r['title']) > 65])
section('Title under 25 chars', ['%d %s | %s' % (len(r['title']), r['url'], r['title']) for r in rows if r['title'] and len(r['title']) < 25])
section('Description over 165 chars', ['%d %s' % (len(r['desc']), r['url']) for r in rows if r['desc'] and len(r['desc']) > 165])
section('Description under 70 chars', ['%d %s | %s' % (len(r['desc']), r['url'], r['desc']) for r in rows if r['desc'] and len(r['desc']) < 70])
section('H1 count not 1', ['%d %s' % (r['h1'], r['url']) for r in rows if r['h1'] != 1 and r['path'] != '404.html'])
section('No structured data', [r['url'] for r in rows if not r['ld']])
section('Invalid JSON-LD', [r['url'] for r in rows if 'INVALID-JSON' in r['ld']])
section('No hreflang block', [r['url'] for r in rows if not r['hreflang']])
bad = []
for r in rows:
    h = r['hreflang']
    if not h:
        continue
    if not h.get('ar') or not h.get('en'):
        bad.append('incomplete %s %s' % (r['url'], sorted(h)))
    if 'x-default' not in h:
        bad.append('no x-default %s' % r['url'])
section('hreflang problems', bad)

byt = {}
for r in rows:
    key = r['path'].split('/')[0] if '/' in r['path'] else '(root)'
    byt.setdefault(key, Counter()).update(r['ld'])
L.append('## JSON-LD types by section')
for k in sorted(byt):
    L.append('- %s: %s' % (k, dict(byt[k])))
L.append('')
L.append('## Per-page table')
L.append('')
L.append('| page | lang | title | desc | canon | hreflang | ld | h1 |')
L.append('|---|---|---|---|---|---|---|---|')
for r in rows:
    L.append('| %s | %s | %s | %s | %s | %s | %s | %s |' % (
        r['path'], r['lang'] or '', len(r['title'] or ''), len(r['desc'] or ''),
        'y' if r['canonical'] else 'NO', len(r['hreflang']),
        ','.join(r['ld']) if r['ld'] else 'NONE', r['h1']))
os.makedirs(os.path.dirname(OUT), exist_ok=True)
open(OUT, 'w', encoding='utf-8').write('\n'.join(L) + '\n')
print('wrote', OUT, len(rows), 'pages')

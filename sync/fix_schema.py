#!/usr/bin/env python3
"""One consistent shape for Article and Service structured data.

- every Article node gets @id = <page canonical url>#article, image = that page's og:image
- every Service node gets areaServed (same value already used on five pages)
- no doubled slashes anywhere in an @id
Idempotent: a second run changes nothing.
"""
import glob, json, re, sys

BASE = 'https://nawar-it.github.io'
AREASERVED = 'Worldwide'
LD = re.compile(r'<script type="application/ld\+json">(.*?)</script>', re.S)

def canonical(path, html):
    m = re.search(r'<link rel="canonical" href="([^"]+)"', html)
    if m:
        return m.group(1)
    p = path.replace('index.html', '')
    return BASE + '/' + p

def og_image(html):
    m = re.search(r'<meta property="og:image" content="([^"]+)"', html)
    return m.group(1) if m else None

changed = []

def fix_node(node, page_url, image, where):
    if not isinstance(node, dict):
        return
    t = node.get('@type')
    if t == 'Article':
        want = page_url.rstrip('/') + '/#article'
        if node.get('@id') != want:
            node['@id'] = want
            changed.append(f'{where}: Article @id')
        if image and node.get('image') != image:
            node['image'] = image
            changed.append(f'{where}: Article image')
    if t == 'Service':
        if 'areaServed' not in node:
            node['areaServed'] = AREASERVED
            changed.append(f'{where}: Service areaServed')
    for k in ('@id', 'url', 'item'):
        v = node.get(k)
        if isinstance(v, str):
            fixed = re.sub(r'(?<!:)//+', '/', v)
            if fixed != v:
                node[k] = fixed
                changed.append(f'{where}: {k} slash')
    for k in ('@graph', 'mainEntity', 'itemListElement'):
        v = node.get(k)
        if isinstance(v, list):
            for x in v:
                fix_node(x, page_url, image, where)
        elif isinstance(v, dict):
            fix_node(v, page_url, image, where)

for path in sorted(glob.glob('**/index.html', recursive=True)):
    html = open(path, encoding='utf-8').read()
    page_url = canonical(path, html)
    image = og_image(html)
    out = html
    for m in LD.finditer(html):
        raw = m.group(1)
        try:
            data = json.loads(raw)
        except Exception:
            continue
        before = json.dumps(data, ensure_ascii=False, sort_keys=True)
        fix_node(data, page_url, image, path)
        if json.dumps(data, ensure_ascii=False, sort_keys=True) == before:
            continue
        new = '<script type="application/ld+json">' + json.dumps(
            data, ensure_ascii=False, separators=(',', ':')) + '</script>'
        out = out.replace(m.group(0), new, 1)
    if out != html:
        open(path, 'w', encoding='utf-8').write(out)

for c in changed:
    print(c)
print('changes:', len(changed))

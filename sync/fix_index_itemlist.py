#!/usr/bin/env python3
"""The list of articles on /ar/insights/ is built from the cards that are actually there.

The page carried an ItemList of five English article names from an earlier build while the
page itself listed 27, then 42. Structured data that disagrees with the page is the kind of
thing that makes a site look abandoned, so the list is regenerated from the cards.

  python3 sync/fix_index_itemlist.py --dry-run
  python3 sync/fix_index_itemlist.py
"""
import html as htmllib
import json
import os
import re
import sys

ROOT = os.environ.get('SITE_ROOT') or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAGE = os.path.join(ROOT, 'ar', 'insights', 'index.html')
BASE = 'https://nawar-it.github.io'
LIMIT = 10


def main():
    dry = '--dry-run' in sys.argv
    page = open(PAGE, encoding='utf-8').read()

    cards = re.findall(
        r'<article class="site-article-card"><a href="([^"]+)" class="site-article-link">'
        r'<h2 class="site-article-title">(.*?)</h2>', page)
    if not cards:
        print('FAIL: no cards found on the page')
        return 1

    items = []
    for pos, (href, title) in enumerate(cards[:LIMIT], 1):
        url = href if href.startswith('http') else BASE + href
        items.append({'@type': 'ListItem', 'position': pos,
                      'name': htmllib.unescape(re.sub(r'<[^>]+>', '', title)),
                      'url': url})
    new_list = {'@type': 'ItemList', 'numberOfItems': len(items), 'itemListElement': items}

    changed = False
    out = page
    for m in re.finditer(r'(?is)<script[^>]*application/ld\+json[^>]*>(.*?)</script>', page):
        block = m.group(1)
        if 'CollectionPage' not in block:
            continue
        data = json.loads(block)
        for node in data.get('@graph', [data]):
            if node.get('@type') == 'CollectionPage':
                old_node = node.get('mainEntity', {})
                old = old_node.get('numberOfItems')
                old_pairs = [(i.get('name'), i.get('url')) for i in old_node.get('itemListElement', [])]
                new_pairs = [(i['name'], i['url']) for i in items]
                node['mainEntity'] = new_list
                if old_pairs != new_pairs:
                    changed = True
        if changed:
            new_block = json.dumps(data, ensure_ascii=False, separators=(',', ':'))
            out = out.replace(block, new_block, 1)
            print('ItemList rebuilt: %s items -> %d items' % (old, len(items)))
        break

    if not changed:
        print('unchanged: the list already matches the cards (%d items)' % len(items))
        return 0
    if not dry:
        open(PAGE, 'w', encoding='utf-8').write(out)
    print('written' if not dry else 'dry run')
    return 0


if __name__ == '__main__':
    sys.exit(main())

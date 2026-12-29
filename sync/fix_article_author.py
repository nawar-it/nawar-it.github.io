#!/usr/bin/env python3
"""The article's author is the person who wrote it, not the article's own headline.

Six Arabic article pages were generated before the builder set the author correctly:
five name the headline as the author, and one points at the organization instead of
a person. A search result that says "author: السنابشوت ليس نسخة احتياطية" reads as
machine output, so it is corrected here. Nothing but the author field changes.

  python3 sync/fix_article_author.py --dry-run
  python3 sync/fix_article_author.py
"""
import os
import re
import sys

ROOT = os.environ.get('SITE_ROOT') or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AUTHOR = 'محمد نوار'
ABOUT = 'https://nawar-it.github.io/ar/about/'

PAGES = [
    'ar/insights/snapshot/index.html',
    'ar/insights/backup-test/index.html',
    'ar/insights/documentation/index.html',
    'ar/insights/migration-breaks/index.html',
    'ar/insights/renewals/index.html',
    'ar/insights/five-weaknesses/index.html',
]

PERSON = re.compile(r'"author":\{"@type":"Person","name":"[^"]*"')
ORG = re.compile(r'"author":\{"@id":"https://nawar-it\.github\.io/#organization"\}')


def main():
    dry = '--dry-run' in sys.argv
    changed = 0
    for rel in PAGES:
        path = os.path.join(ROOT, rel)
        text = open(path, encoding='utf-8').read()
        before = text
        text, n1 = PERSON.subn('"author":{"@type":"Person","name":"%s"' % AUTHOR, text)
        text, n2 = ORG.subn('"author":{"@type":"Person","name":"%s","url":"%s"}' % (AUTHOR, ABOUT), text)
        if text == before:
            print('unchanged:', rel)
            continue
        changed += 1
        print('fixed: %-46s person=%d org=%d' % (rel, n1, n2))
        if not dry:
            open(path, 'w', encoding='utf-8').write(text)
    print('%d page(s) %s' % (changed, 'would change' if dry else 'changed'))
    return 0


if __name__ == '__main__':
    sys.exit(main())

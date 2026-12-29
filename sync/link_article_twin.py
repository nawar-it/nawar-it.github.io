#!/usr/bin/env python3
"""An Arabic article that now has an English twin, and an English one that needs the link back.

Two things are corrected here, both metadata only:
1. the English page gets the Arabic hreflang it was missing, so the pair is declared both ways;
2. an English page whose preview image belongs to a different article gets the site cover
   instead, because a preview showing the wrong article is worse than a plain one.

  python3 sync/link_article_twin.py --dry-run
  python3 sync/link_article_twin.py
"""
import os
import re
import sys

ROOT = os.environ.get('SITE_ROOT') or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = 'https://nawar-it.github.io'
COVER = BASE + '/assets/og-cover.png'

# slug -> the banner the page should not be using
SLUGS = ['monitoring-that-works']


def main():
    dry = '--dry-run' in sys.argv
    for slug in SLUGS:
        path = os.path.join(ROOT, 'insights', slug, 'index.html')
        text = open(path, encoding='utf-8').read()
        before = text
        ar_url = BASE + '/ar/insights/' + slug + '/'

        if 'hreflang="ar"' not in text:
            text = re.sub(r'(<link rel="alternate" hreflang="en" href="[^"]*">)',
                          r'\1\n<link rel="alternate" hreflang="ar" href="%s">' % ar_url,
                          text, count=1)
            print('%s: ar hreflang added' % slug)

        og = re.search(r'<meta property="og:image" content="([^"]*)">', text)
        if og and ('/assets/articles/' in og.group(1)) and ('post-%s-wide' % slug) not in og.group(1):
            text = text.replace(og.group(1), COVER)
            text = re.sub(r'<meta name="twitter:image" content="[^"]*">',
                          '<meta name="twitter:image" content="%s">' % COVER, text, count=1)
            print('%s: preview image was another article\'s banner, set to the site cover' % slug)

        if text != before and not dry:
            open(path, 'w', encoding='utf-8').write(text)
    return 0


if __name__ == '__main__':
    sys.exit(main())

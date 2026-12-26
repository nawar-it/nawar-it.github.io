#!/usr/bin/env python3
"""The site's RSS feeds, built from the article pages themselves.

  sync/build_feed.py          write feed.xml and ar/feed.xml
  sync/build_feed.py --check  fail if either feed disagrees with the pages

One feed per language, because a feed carries one language: /feed.xml for English and
/ar/feed.xml for Arabic. Everything in an item comes from that article's own page, so the feed
cannot drift from the site the way a hand-kept list would.
"""
import glob, html, json, os, re, sys
from email.utils import format_datetime
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = 'https://nawar-it.github.io'

FEEDS = [
    ('insights', 'feed.xml', 'en', 'Nawar IT Solutions: Insights',
     'Plain answers about servers, hosting, security and backups for small companies.'),
    ('ar/insights', 'ar/feed.xml', 'ar', 'نوار لتقنية المعلومات: مقالات',
     'إجابات مباشرة عن السيرفرات والاستضافة والأمان والنسخ الاحتياطي للشركات الصغيرة.'),
]


def text(x):
    return html.unescape(re.sub(r'<[^>]+>', '', x)).strip()


def facts(path):
    s = open(path, encoding='utf-8').read()
    title = text(re.search(r'<h1[^>]*>(.*?)</h1>', s, re.S).group(1))
    desc = html.unescape(re.search(r'<meta name="description" content="([^"]*)"', s).group(1)).strip()
    published = re.search(r'"datePublished":\s*"([^"]+)"', s).group(1)
    canonical = re.search(r'<link rel="canonical" href="([^"]+)"', s)
    return title, desc, published, (canonical.group(1) if canonical else None)


def when(iso):
    d = datetime.fromisoformat(iso.replace('Z', '+00:00'))
    if d.tzinfo is None:
        d = d.replace(tzinfo=timezone.utc)
    return format_datetime(d)


def esc(x):
    return (x.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
             .replace('"', '&quot;'))


def build(base, out, lang, title, description):
    items = []
    for path in sorted(glob.glob(os.path.join(ROOT, base, '*/index.html'))):
        slug = os.path.dirname(path).rsplit('/', 1)[-1]
        t, d, published, canonical = facts(path)
        link = canonical or '%s/%s/%s/' % (BASE, base, slug)
        items.append((published, t, d, link))
    items.sort(key=lambda r: (r[0], r[3]), reverse=True)

    latest = when(items[0][0])
    lines = ['<?xml version="1.0" encoding="UTF-8"?>',
             '<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom">',
             '  <channel>',
             '    <title>%s</title>' % esc(title),
             '    <link>%s/%s/</link>' % (BASE, base),
             '    <description>%s</description>' % esc(description),
             '    <language>%s</language>' % lang,
             '    <lastBuildDate>%s</lastBuildDate>' % latest,
             '    <atom:link href="%s/%s" rel="self" type="application/rss+xml"/>' % (BASE, out)]
    for published, t, d, link in items:
        stamp = when(published)
        lines += ['    <item>',
                  '      <title>%s</title>' % esc(t),
                  '      <link>%s</link>' % esc(link),
                  '      <guid isPermaLink="true">%s</guid>' % esc(link),
                  '      <pubDate>%s</pubDate>' % stamp,
                  '      <description>%s</description>' % esc(d),
                  '    </item>']
    lines += ['  </channel>', '</rss>', '']
    return '\n'.join(lines), len(items)


def main():
    check = '--check' in sys.argv
    bad = 0
    for base, out, lang, title, description in FEEDS:
        xml, n = build(base, out, lang, title, description)
        path = os.path.join(ROOT, out)
        old = open(path, encoding='utf-8').read() if os.path.exists(path) else None
        if old != xml:
            bad += 1
            if check:
                print('STALE %s: it disagrees with the article pages' % out)
            else:
                open(path, 'w', encoding='utf-8').write(xml)
                print('wrote %s with %d items' % (out, n))
        elif not check:
            print('%s already current with %d items' % (out, n))
    if check:
        if bad:
            print('\n%d feed(s) need rebuilding' % bad)
            return 1
        print('feeds match the article pages')
    return 0


if __name__ == '__main__':
    sys.exit(main())

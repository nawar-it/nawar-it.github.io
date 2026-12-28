#!/usr/bin/env python3
"""Build article pages from a folder of markdown files, with the checks a bulk add needs.

Writers drop one markdown file per article into the inbox folder. Each file starts with a title
line and a small header block, then a rule, then the body:

    # The title of the article

    slug: choosing-a-backup-target
    lang: en
    description: One sentence, 60 to 160 characters, used as the meta description.
    date: 2026-12-28
    service_href: /managed-it-support/
    service_label: See managed IT support
    keywords: backups, restore, retention

    ---

    Body in markdown.

Every file is checked before anything is written, and the whole batch fails if any file fails:
a missing field, a bad slug, a duplicate title or description, a body under MIN_WORDS, or an article
too close to another one already published or in the same batch. Nothing is published that would
put thin or near-duplicate pages on the site.

Pages are written by sync/build_articles.py, so a bulk page is byte-for-byte the same shape as a
hand-built one. The sitemap entry is added at the same time, because nothing else writes it.

Usage:
  python3 sync/build_bulk_articles.py --inbox /path/to/inbox [--dry-run]
"""
import glob
import html as htmllib
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

ROOT = os.environ.setdefault('SITE_ROOT', os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import build_articles  # noqa: E402

SITEMAP = os.path.join(ROOT, 'sitemap.xml')
SITE = 'https://nawar-it.github.io'
REQUIRED = ('slug', 'lang', 'description', 'date')
OPTIONAL = ('service_href', 'service_label', 'keywords', 'kicker')
MIN_WORDS = 600
NEAR_DUPLICATE = 0.45
SHINGLE = 8
AR_MONTHS = {'01': 'يناير', '02': 'فبراير', '03': 'مارس', '04': 'أبريل', '05': 'مايو', '06': 'يونيو',
             '07': 'يوليو', '08': 'أغسطس', '09': 'سبتمبر', '10': 'أكتوبر', '11': 'نوفمبر', '12': 'ديسمبر'}
EN_MONTHS = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August',
             'September', 'October', 'November', 'December']
AR_DIGITS = str.maketrans('0123456789', '٠١٢٣٤٥٦٧٨٩')


def parse(path):
    text = open(path, encoding='utf-8').read()
    lines = text.split('\n')
    if not lines or not lines[0].startswith('# '):
        raise ValueError('first line must be "# Title"')
    title = lines[0][2:].strip()
    meta = {}
    body_start = None
    for idx in range(1, len(lines)):
        line = lines[idx].strip()
        if line in ('---', '***'):
            body_start = idx + 1
            break
        if not line:
            continue
        if ':' not in line:
            raise ValueError('header line without a colon: %r' % line[:40])
        key, value = line.split(':', 1)
        meta[key.strip()] = value.strip()
    if body_start is None:
        raise ValueError('no "---" rule after the header block')
    body = '\n'.join(lines[body_start:])
    return title, meta, body


def words(text):
    return len(re.findall(r'\w+', text))


def shingles(text):
    tokens = re.findall(r'\w+', text.lower())
    return {tuple(tokens[i:i + SHINGLE]) for i in range(max(0, len(tokens) - SHINGLE + 1))}


def existing_articles():
    out = []
    for path in glob.glob(os.path.join(ROOT, '**', 'insights', '*', 'index.html'), recursive=True):
        if '/snapshot/' in path:
            continue
        html = open(path, encoding='utf-8').read()
        h1 = re.search(r'<h1[^>]*>(.*?)</h1>', html, re.S)
        desc = re.search(r'<meta name="description" content="([^"]*)"', html)
        body = re.sub(r'<[^>]+>', ' ', html)
        out.append({'path': os.path.relpath(path, ROOT),
                    'title': htmllib.unescape(re.sub(r'<[^>]+>', '', h1.group(1))).strip() if h1 else '',
                    'description': desc.group(1) if desc else '',
                    'shingles': shingles(body)})
    return out


def date_human(lang, iso):
    year, month, day = iso.split('-')
    if lang == 'ar':
        return 'نُشر في %s %s %s' % (day.translate(AR_DIGITS), AR_MONTHS[month], year.translate(AR_DIGITS))
    return 'Published %s %s %s' % (int(day), EN_MONTHS[int(month) - 1], year)


def sitemap_block(lang, slug, iso):
    en = '%s/insights/%s/' % (SITE, slug)
    ar = '%s/ar/insights/%s/' % (SITE, slug)
    loc = ar if lang == 'ar' else en
    prio = '0.6' if lang == 'ar' else '0.7'
    return ('  <url>\n'
            '    <loc>%s</loc>\n'
            '    <lastmod>%s</lastmod>\n'
            '    <priority>%s</priority>\n'
            '    <xhtml:link rel="alternate" hreflang="en" href="%s"/>\n'
            '    <xhtml:link rel="alternate" hreflang="ar" href="%s"/>\n'
            '    <xhtml:link rel="alternate" hreflang="x-default" href="%s"/>\n'
            '  </url>\n' % (loc, iso, prio, en, ar, en))


def main():
    args = sys.argv[1:]
    inbox = args[args.index('--inbox') + 1] if '--inbox' in args else '/workspace/articles-inbox'
    dry = '--dry-run' in args

    files = sorted(glob.glob(os.path.join(inbox, '*.md')))
    if not files:
        print('no markdown files in %s' % inbox)
        return 0

    known = existing_articles()
    known_titles = {k['title'].lower() for k in known if k['title']}
    known_descs = {k['description'].lower() for k in known if k['description']}
    seen_titles, seen_descs, seen_slugs = set(), set(), set()

    problems = []
    good = []
    for path in files:
        name = os.path.basename(path)
        try:
            title, meta, body = parse(path)
        except ValueError as err:
            problems.append('%s: %s' % (name, err))
            continue

        missing = [k for k in REQUIRED if not meta.get(k)]
        if missing:
            problems.append('%s: missing %s' % (name, ', '.join(missing)))
            continue
        if not re.fullmatch(r'[a-z0-9]+(-[a-z0-9]+)*', meta['slug']):
            problems.append('%s: slug %r must be lowercase words joined by hyphens' % (name, meta['slug']))
            continue
        if meta['lang'] not in ('en', 'ar'):
            problems.append('%s: lang must be en or ar' % name)
            continue
        if not re.fullmatch(r'\d{4}-\d{2}-\d{2}', meta['date']):
            problems.append('%s: date must be YYYY-MM-DD' % name)
            continue
        if not 40 <= len(meta['description']) <= 200:
            problems.append('%s: description is %d characters; 40 to 200' % (name, len(meta['description'])))
            continue

        key = (meta['slug'], meta['lang'])
        if key in seen_slugs:
            problems.append('%s: %s/%s appears twice in this batch' % (name, meta['slug'], meta['lang']))
            continue
        out_dir = os.path.join(ROOT, 'ar' if meta['lang'] == 'ar' else '', 'insights', meta['slug'])
        if os.path.exists(out_dir):
            problems.append('%s: %s already exists on the site' % (name, os.path.relpath(out_dir, ROOT)))
            continue

        if title.lower() in known_titles or title.lower() in seen_titles:
            problems.append('%s: the title is already used on the site or in this batch' % name)
            continue
        if meta['description'].lower() in known_descs or meta['description'].lower() in seen_descs:
            problems.append('%s: the description is already used on the site or in this batch' % name)
            continue

        count = words(body)
        if count < MIN_WORDS:
            problems.append('%s: body is %d words; the minimum is %d' % (name, count, MIN_WORDS))
            continue

        mine = shingles(body)
        clash = None
        for other in known:
            if not other['shingles']:
                continue
            overlap = len(mine & other['shingles']) / float(len(mine | other['shingles']) or 1)
            if overlap >= NEAR_DUPLICATE:
                clash = '%s (%.0f%% overlap)' % (other['path'], overlap * 100)
                break
        if clash:
            problems.append('%s: too close to %s' % (name, clash))
            continue

        seen_slugs.add(key)
        seen_titles.add(title.lower())
        seen_descs.add(meta['description'].lower())
        known.append({'path': name, 'title': title, 'description': meta['description'], 'shingles': mine})
        good.append({'name': name, 'title': title, 'meta': meta, 'path': path})

    for problem in problems:
        print('REJECTED ' + problem)
    if problems:
        print('%d file(s) rejected; nothing was written' % len(problems))
        return 1

    if dry:
        print('%d file(s) would be built' % len(good))
        for item in good:
            print('  %s -> /insights/%s/ (%s)' % (item['name'], item['meta']['slug'], item['meta']['lang']))
        return 0

    present = {(item['meta']['slug'], item['meta']['lang']) for item in good}
    for item in good:
        meta = item['meta']
        lang = meta['lang']
        has_en = (meta['slug'], 'en') in present or os.path.exists(os.path.join(ROOT, 'insights', meta['slug'], 'index.html'))
        has_ar = (meta['slug'], 'ar') in present or os.path.exists(os.path.join(ROOT, 'ar', 'insights', meta['slug'], 'index.html'))
        build_articles.build(
            lang, meta['slug'], item['path'], meta['description'], meta['date'],
            date_human(lang, meta['date']),
            meta.get('service_href') or ('/ar/managed-it-support/' if lang == 'ar' else '/managed-it-support/'),
            meta.get('service_label') or ('شوف دعم IT المُدار' if lang == 'ar' else 'See managed IT support'),
            meta.get('kicker') or ('مقالات' if lang == 'ar' else 'Insights'),
            meta.get('keywords', ''),
            has_en=has_en, has_ar=has_ar,
        )
        print('built %s -> %sinsights/%s/' % (item['name'], 'ar/' if lang == 'ar' else '', meta['slug']))

    sitemap = open(SITEMAP, encoding='utf-8').read()
    added = 0
    for item in good:
        meta = item['meta']
        loc = '%s%s/insights/%s/' % (SITE, '/ar' if meta['lang'] == 'ar' else '', meta['slug'])
        if '<loc>%s</loc>' % loc in sitemap:
            continue
        sitemap = sitemap.replace('</urlset>', sitemap_block(meta['lang'], meta['slug'], meta['date']) + '</urlset>')
        added += 1
    open(SITEMAP, 'w', encoding='utf-8').write(sitemap)
    print('%d page(s) built, %d sitemap entr(ies) added' % (len(good), added))
    return 0


if __name__ == '__main__':
    sys.exit(main())

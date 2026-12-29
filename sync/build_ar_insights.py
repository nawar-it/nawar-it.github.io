#!/usr/bin/env python3
"""Build Arabic insight pages from the published working copies, in the site shell.

Reads sync/ar_batch1.json, fetches each source article, keeps its body, and wraps it in
the shell of an existing Arabic article page so the new page carries exactly what the
rest of the Arabic side carries: RTL, fonts, navigation, footer, beacon, CSP.

Also adds the sitemap entries and the cards on /ar/insights/.

  python3 sync/build_ar_insights.py --dry-run    print what it would do
  python3 sync/build_ar_insights.py              write pages, sitemap and cards
"""
import html as htmllib
import json
import os
import re
import sys
import urllib.parse
import urllib.request

ROOT = os.environ.get('SITE_ROOT') or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = 'https://nawar-it.github.io'
MANIFEST = os.path.join(ROOT, 'sync', 'ar_batch1.json')
TEMPLATE = os.path.join(ROOT, 'ar', 'insights', 'snapshot', 'index.html')
UA = {'User-Agent': 'Mozilla/5.0 (compatible; nawar-site-build)'}

AR_DIGITS = str.maketrans('0123456789', '٠١٢٣٤٥٦٧٨٩')
MONTHS = ['يناير', 'فبراير', 'مارس', 'أبريل', 'مايو', 'يونيو',
          'يوليو', 'أغسطس', 'سبتمبر', 'أكتوبر', 'نوفمبر', 'ديسمبر']


def fetch(url):
    parts = urllib.parse.urlsplit(url)
    safe = urllib.parse.urlunsplit((parts.scheme, parts.netloc, urllib.parse.quote(parts.path), parts.query, ''))
    req = urllib.request.Request(safe, headers=UA)
    with urllib.request.urlopen(req, timeout=45) as r:
        return r.read().decode('utf-8', 'replace')


def clean_body(article_html):
    """Keep the article body, drop the source's own title, byline and contact block."""
    body = re.sub(r'(?is)<h1[^>]*>.*?</h1>', ' ', article_html)
    body = re.sub(r'(?is)<address[^>]*>.*?</address>', ' ', body)
    # the source ends with its own contact block; the page shell carries contact already
    body = re.sub(r'(?is)<p>(?:(?!</p>).)*?Nawar IT Solutions\s*—.*?</p>', ' ', body)
    body = re.sub(r'(?is)<p>(?:(?!</p>).)*?wa\.me/201065666064.*?</p>', ' ', body)
    # headings: the site styles a section head as h2.site-h3
    body = re.sub(r'(?is)<h3[^>]*>', '<h2 class="site-h3">', body)
    body = body.replace('</h3>', '</h2>')
    body = re.sub(r'(?is)<h4[^>]*>', '<h3>', body)
    body = body.replace('</h4>', '</h3>')
    # strip every attribute except href on links
    def strip_attrs(m):
        tag = m.group(1).lower()
        if tag == 'a':
            href = re.search(r'href="([^"]*)"', m.group(0))
            if not href:
                return '<a>'
            rel = ' rel="nofollow"' if 'telegra.ph' in href.group(1) else ''
            return '<a href="%s"%s>' % (htmllib.escape(href.group(1), quote=True), rel)
        return '<%s>' % tag
    body = re.sub(r'(?is)<(p|ul|ol|li|strong|em|b|i|blockquote|br|a|span|div)(\s[^>]*)?>', strip_attrs, body)
    body = body.replace('<b>', '<strong>').replace('</b>', '</strong>')
    body = body.replace('<i>', '<em>').replace('</i>', '</em>')
    body = re.sub(r'(?is)<(span|div)>|</(span|div)>', '', body)
    body = re.sub(r'\s+', ' ', body).strip()
    return body


def with_extra(body, extra):
    """Append the sections written for the site, after the article's own ending."""
    if not extra:
        return body
    return body + extra.strip()


def ar_date(iso):
    y, m, d = iso.split('-')
    return 'نُشر في %s %s %s' % (d.translate(AR_DIGITS), MONTHS[int(m) - 1], y.translate(AR_DIGITS))


def build_page(entry, tpl, body):
    slug = entry['slug']
    title = entry['title']
    description = entry['description']
    date = entry['date']
    url = BASE + '/ar/insights/' + slug + '/'

    body_open = tpl.find('>', tpl.find('<body')) + 1
    main_marker = tpl.find('id="site-main"')
    main_start = tpl.rfind('<', 0, main_marker)
    footer_start = tpl.find('<footer')
    head, opener, tail = tpl[:body_open], tpl[body_open:main_start], tpl[footer_start:]

    def sub(pattern, repl, text, count=1):
        return re.sub(pattern, repl, text, count=count, flags=re.S)

    head = sub(r'<title>.*?</title>', '<title>%s</title>' % htmllib.escape(title), head)
    head = sub(r'<meta name="description" content="[^"]*">',
               '<meta name="description" content="%s">' % htmllib.escape(description, quote=True), head)
    head = sub(r'<link rel="canonical" href="[^"]*">', '<link rel="canonical" href="%s">' % url, head)
    # an article with an English twin links to it; one without must not advertise a page that is not there
    if entry.get('twin'):
        twin = BASE + '/insights/' + slug + '/'
        head = sub(r'(<link rel="alternate" hreflang="en" href=")[^"]*(")',
                   lambda m: m.group(1) + twin + m.group(2), head)
    else:
        head = re.sub(r'<link rel="alternate" hreflang="en" href="[^"]*">\s*', '', head)
    head = sub(r'(<link rel="alternate" hreflang="ar" href=")[^"]*(")', lambda m: m.group(1) + url + m.group(2), head)
    head = sub(r'(<link rel="alternate" hreflang="x-default" href=")[^"]*(")', lambda m: m.group(1) + url + m.group(2), head)
    head = sub(r'<meta property="og:title" content="[^"]*">',
               '<meta property="og:title" content="%s">' % htmllib.escape(title, quote=True), head)
    head = sub(r'<meta property="og:description" content="[^"]*">',
               '<meta property="og:description" content="%s">' % htmllib.escape(description, quote=True), head)
    head = sub(r'<meta property="og:url" content="[^"]*">', '<meta property="og:url" content="%s">' % url, head)
    # a page must not inherit the template article's banner: use its own when one exists,
    # otherwise the site cover, and declare the size of the image actually served
    img = entry.get('og_image') or (BASE + '/assets/og-cover.png')
    head = sub(r'<meta property="og:image" content="[^"]*">',
               '<meta property="og:image" content="%s">' % htmllib.escape(img, quote=True), head)
    head = sub(r'<meta name="twitter:image" content="[^"]*">',
               '<meta name="twitter:image" content="%s">' % htmllib.escape(img, quote=True), head)
    head = sub(r'<meta property="og:image:width" content="[^"]*">', '<meta property="og:image:width" content="1200">', head)
    head = sub(r'<meta property="og:image:height" content="[^"]*">', '<meta property="og:image:height" content="630">', head)
    head = sub(r'<meta property="og:image:alt" content="[^"]*">',
               '<meta property="og:image:alt" content="%s">' % htmllib.escape(title, quote=True), head)
    head = sub(r'<meta name="twitter:title" content="[^"]*">',
               '<meta name="twitter:title" content="%s">' % htmllib.escape(title, quote=True), head)
    head = sub(r'<meta name="twitter:description" content="[^"]*">',
               '<meta name="twitter:description" content="%s">' % htmllib.escape(description, quote=True), head)
    head = re.sub(r'<script type="application/ld\+json">.*?</script>\s*', '', head, flags=re.S)

    graph = {
        '@context': 'https://schema.org',
        '@graph': [
            {'@type': 'Article',
             'headline': title,
             'description': description,
             'inLanguage': 'ar',
             'datePublished': date,
             'dateModified': date,
             'author': {'@type': 'Person', 'name': 'محمد نوار', 'url': BASE + '/ar/about/'},
             'publisher': {'@type': 'Organization', 'name': 'نوار لتقنية المعلومات', 'url': BASE + '/',
                           'logo': {'@type': 'ImageObject', 'url': BASE + '/assets/logo.png'}},
             'mainEntityOfPage': {'@type': 'WebPage', '@id': url},
             'url': url},
            {'@type': 'BreadcrumbList', 'itemListElement': [
                {'@type': 'ListItem', 'position': 1, 'name': 'الرئيسية', 'item': BASE + '/ar/'},
                {'@type': 'ListItem', 'position': 2, 'name': 'مقالات', 'item': BASE + '/ar/insights/'},
                {'@type': 'ListItem', 'position': 3, 'name': title, 'item': url}]},
        ],
    }
    ld = '<script type="application/ld+json">\n' + json.dumps(graph, ensure_ascii=False, indent=1) + '\n</script>\n'
    head = head.replace('</head>', ld + '</head>', 1)

    arrow = ('<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" '
             'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false">'
             '<path d="M5 12h14M13 6l6 6-6 6"></path></svg>')
    main = (
        '<main id="site-main" class="site-main">'
        '<section class="site-banner"><div class="site-banner-inner"><div class="site-banner-copy">'
        '<p class="site-banner-eyebrow">مقالات</p><h1 class="site-banner-title">%s</h1></div></div></section>'
        '<section class="site-section site-article-page">'
        '<nav class="site-breadcrumb" aria-label="breadcrumb"><a href="%s/ar/insights/">مقالات</a>'
        '<span aria-hidden="true">/</span><span>%s</span></nav>'
        '<div class="site-article-layout"><div class="site-article-copy">'
        '<p class="site-lead">%s</p>'
        '<time class="site-article-date site-article-date--page" dateTime="%s">%s</time>'
        '<div class="site-article-body">%s</div>'
        '<p class="site-article-cta"><a href="%s" class="site-btn site-btn-accent">%s %s</a></p>'
        '</div></div></section></main>'
    ) % (htmllib.escape(title), BASE, htmllib.escape(title), htmllib.escape(description),
         date, ar_date(date), body, entry['service'], entry['service_label'], arrow)
    return head + opener + main + tail


def card(entry):
    return ('<article class="site-article-card"><a href="/ar/insights/%s/" class="site-article-link">'
            '<h2 class="site-article-title">%s</h2>'
            '<p class="site-article-summary">%s</p>'
            '<time class="site-article-date" dateTime="%s">%s</time>'
            '<span class="site-article-more">اقرأ المقال <svg width="18" height="18" viewBox="0 0 24 24" fill="none" '
            'stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" '
            'aria-hidden="true" focusable="false"><path d="M5 12h14M13 6l6 6-6 6"></path></svg></span></a></article>'
            ) % (entry['slug'], htmllib.escape(entry['title']), htmllib.escape(entry['description']),
                 entry['date'], ar_date(entry['date']))


def sitemap_block(entry):
    url = BASE + '/ar/insights/' + entry['slug'] + '/'
    return ('  <url>\n    <loc>%s</loc>\n    <lastmod>%s</lastmod>\n    <priority>0.6</priority>\n'
            '    <xhtml:link rel="alternate" hreflang="ar" href="%s"/>\n'
            '    <xhtml:link rel="alternate" hreflang="x-default" href="%s"/>\n  </url>\n'
            % (url, entry['date'], url, url))


def main():
    dry = '--dry-run' in sys.argv
    force = '--force' in sys.argv
    entries = json.load(open(MANIFEST, encoding='utf-8'))
    tpl = open(TEMPLATE, encoding='utf-8').read()

    built = []
    for entry in entries:
        page_path = os.path.join(ROOT, 'ar', 'insights', entry['slug'], 'index.html')
        if os.path.exists(page_path) and not force:
            print('skip (exists):', entry['slug'])
            continue
        if entry.get('body'):
            body = entry['body']
        else:
            raw = fetch(entry['source'])
            m = re.search(r'(?is)<article[^>]*>(.*?)</article>', raw)
            if not m:
                print('FAIL no article in', entry['source'])
                return 1
            body = clean_body(m.group(1))
        body = with_extra(body, entry.get('extra'))
        words = len(re.sub(r'(?s)<[^>]+>', ' ', body).split())
        if words < 250:
            print('FAIL too short (%d words): %s' % (words, entry['slug']))
            return 1
        page = build_page(entry, tpl, body)
        built.append((entry, page, words))
        print('built %-32s %4d words  %6d bytes' % (entry['slug'], words, len(page)))
        if not dry:
            os.makedirs(os.path.dirname(page_path), exist_ok=True)
            open(page_path, 'w', encoding='utf-8').write(page)

    if dry or not built:
        print('dry run: %d pages would be written' % len(built))
        return 0

    # sitemap
    sm_path = os.path.join(ROOT, 'sitemap.xml')
    sm = open(sm_path, encoding='utf-8').read()
    def in_sitemap(e):
        url = BASE + '/ar/insights/' + e['slug'] + '/'
        return ('<loc>%s</loc>' % url) in sm
    add = ''.join(sitemap_block(e) for e, _, _ in built if not in_sitemap(e))
    added = add.count('<url>')
    sm = sm.replace('</urlset>', add + '</urlset>')
    open(sm_path, 'w', encoding='utf-8').write(sm)
    print('sitemap: %d entries added' % added)

    # cards on /ar/insights/, newest first
    idx_path = os.path.join(ROOT, 'ar', 'insights', 'index.html')
    idx = open(idx_path, encoding='utf-8').read()
    first = idx.find('<article class="site-article-card">')
    cards = ''.join(card(e) for e, _, _ in built if '/ar/insights/%s/' % e['slug'] not in idx)
    idx = idx[:first] + cards + idx[first:]
    open(idx_path, 'w', encoding='utf-8').write(idx)
    print('index: %d cards added' % cards.count('site-article-card'))
    return 0


if __name__ == '__main__':
    sys.exit(main())

#!/usr/bin/env python3
"""Build the bilingual Insights articles from tools/seo/article_content.json.

Each new page is cloned from an existing article page so the header, footer and
styling stay identical, then the head, breadcrumb, banner, body and JSON-LD are
replaced. The Insights index pages get a new card and an updated ItemList.
Idempotent: a page that is already correct is left alone.
"""
import os, re, json, html

ROOT = os.getcwd()
SITE = 'https://nawar-it.github.io'
DATA = json.load(open(os.path.join(ROOT, 'tools/seo/article_content.json'), encoding='utf-8'))
TEMPLATE = {'en': 'insights/snapshot/index.html', 'ar': 'ar/insights/snapshot/index.html'}
INDEX = {'en': 'insights/index.html', 'ar': 'ar/insights/index.html'}
changed = []


def rd(p):
    return open(os.path.join(ROOT, p), encoding='utf-8').read()


def wr(p, s):
    full = os.path.join(ROOT, p)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    open(full, 'w', encoding='utf-8').write(s)


def esc(t):
    return html.escape(t, quote=False)


def card_from(template_text, href, title, summary, date, date_text):
    m = re.search(r'(?s)<article class="site-article-card">.*?</article>', template_text)
    card = m.group(0)
    card = re.sub(r'href="[^"]*"', 'href="%s"' % href, card, count=1)
    card = re.sub(r'(?s)(<h[1-6][^>]*site-article-title[^>]*>).*?(</h[1-6]>)', lambda m: m.group(1) + esc(title) + m.group(2), card, count=1)
    card = re.sub(r'(?s)(<p class="site-article-summary">).*?(</p>)', lambda m: m.group(1) + esc(summary) + m.group(2), card, count=1)
    card = re.sub(r'(?s)(<time class="site-article-date" dateTime=")[^"]*(">).*?(</time>)', lambda m: m.group(1) + date + m.group(2) + esc(date_text) + m.group(3), card, count=1)
    return card


def build(a):
    lang, slug = a['lang'], a['slug']
    path = ('%s/%s/index.html' % (TEMPLATE[lang].rsplit('/', 2)[0], slug))
    tpl = rd(TEMPLATE[lang])
    url = '%s/%s/' % (SITE, path[:-len('index.html')])
    other = '%s/%s/' % (SITE, ('ar/' + path) if lang == 'en' else path[len('ar/'):])
    en_url = url if lang == 'en' else other
    ar_url = other if lang == 'en' else url

    h = tpl
    h = re.sub(r'(?s)<title>.*?</title>', '<title>%s | Nawar IT Solutions</title>' % esc(a['title']), h, count=1)
    h = re.sub(r'(?s)(<meta name="description" content=")[^"]*(")', lambda m: m.group(1) + html.escape(a['desc']) + m.group(2), h, count=1)
    h = re.sub(r'(?s)(<meta name="keywords" content=")[^"]*(")', lambda m: m.group(1) + html.escape(a['title'] + ', ' + a['desc'][:60] + ', Nawar IT Solutions') + m.group(2), h, count=1)
    h = re.sub(r'(?s)(<link rel="canonical" href=")[^"]*(")', lambda m: m.group(1) + url + m.group(2), h, count=1)
    h = re.sub(r'(?s)(<link rel="alternate" hreflang="en" href=")[^"]*(")', lambda m: m.group(1) + en_url + m.group(2), h, count=1)
    h = re.sub(r'(?s)(<link rel="alternate" hreflang="ar" href=")[^"]*(")', lambda m: m.group(1) + ar_url + m.group(2), h, count=1)
    h = re.sub(r'(?s)(<link rel="alternate" hreflang="x-default" href=")[^"]*(")', lambda m: m.group(1) + en_url + m.group(2), h, count=1)
    for prop in ('og:title', 'twitter:title'):
        h = re.sub(r'(?s)(<meta (?:property|name)="%s" content=")[^"]*(")' % prop, lambda m: m.group(1) + html.escape(a['title']) + m.group(2), h, count=1)
    for prop in ('og:description', 'twitter:description'):
        h = re.sub(r'(?s)(<meta (?:property|name)="%s" content=")[^"]*(")' % prop, lambda m: m.group(1) + html.escape(a['desc']) + m.group(2), h, count=1)
    h = re.sub(r'(?s)(<meta property="og:url" content=")[^"]*(")', lambda m: m.group(1) + url + m.group(2), h, count=1)

    # JSON-LD
    body_text = re.sub(r'(?s)<[^>]+>', ' ', a['body'])
    body_text = re.sub(r'\s+', ' ', body_text).strip()
    ld = {"@context": "https://schema.org", "@graph": [{
        "@type": "Article",
        "@id": url + "#article",
        "headline": a['title'],
        "description": a['desc'],
        "url": url,
        "mainEntityOfPage": {"@id": url},
        "datePublished": a['date'],
        "dateModified": a['date'],
        "inLanguage": lang,
        "author": {"@type": "Person", "name": "Mohamed Nawar", "jobTitle": "IT Infrastructure & Security Consultant"},
        "publisher": {"@id": SITE + "/#organization"},
        "articleBody": body_text,
        "about": [{"@type": "Service", "name": r['label'], "url": SITE + r['href']} for r in a['related']]
    }, {
        "@type": "BreadcrumbList",
        "@id": url + "#breadcrumb",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Insights" if lang == 'en' else "مقالات", "item": SITE + ('/insights/' if lang == 'en' else '/ar/insights/')},
            {"@type": "ListItem", "position": 2, "name": a['title'], "item": url}
        ]
    }]}
    h = re.sub(r'(?s)(<script type="application/ld\+json">).*?(</script>)', lambda m: m.group(1) + json.dumps(ld, ensure_ascii=False, separators=(',', ':')) + m.group(2), h, count=1)

    # banner, breadcrumb, lead, date, body
    h = re.sub(r'(?s)(<h1 class="site-banner-title">).*?(</h1>)', lambda m: m.group(1) + esc(a['title']) + m.group(2), h, count=1)
    h = re.sub(r'(?s)(<nav class="site-breadcrumb"[^>]*>.*?<span aria-hidden="true">/</span><span>).*?(</span>)', lambda m: m.group(1) + esc(a['title']) + m.group(2), h, count=1)
    h = re.sub(r'(?s)<p class="site-lead">.*?</p>', '<p class="site-lead">%s</p>' % esc(a['lead']), h, count=1)
    h = re.sub(r'(?s)<time class="site-article-date site-article-date--page" dateTime="[^"]*">.*?</time>',
               '<time class="site-article-date site-article-date--page" dateTime="%s">%s</time>' % (a['date'], esc(a['dateText'])), h, count=1)
    h = re.sub(r'(?s)<div class="site-article-body">.*?</div>', '<div class="site-article-body">%s</div>' % a['body'], h, count=1)
    # hero image beside the article
    h = re.sub(r'(?s)(<aside class="site-article-media"><img src=")[^"]*(" alt=")[^"]*(")', lambda m: m.group(1) + a['image'] + m.group(2) + esc(a['title']) + m.group(3), h, count=1)
    # primary call to action
    h = re.sub(r'(?s)<a href="/contact/" class="site-btn site-btn-primary">.*?(<svg)', lambda m: '<a href="%s" class="site-btn site-btn-primary">%s %s' % (a['cta']['href'], esc(a['cta']['label']), m.group(1)), h, count=1)
    # related cards
    siblings = [x for x in DATA['articles'] if x['lang'] == lang and x['slug'] != slug]
    cards = ''
    for s in siblings[:2]:
        href = '/%s%s/%s/' % ('ar/' if lang == 'ar' else '', TEMPLATE[lang].rsplit('/', 2)[0].split('/')[-1], s['slug'])
        if lang == 'ar':
            href = '/ar/insights/%s/' % s['slug']
        else:
            href = '/insights/%s/' % s['slug']
        cards += card_from(tpl, href, s['title'], s['desc'], s['date'], s['dateText'])
    h = re.sub(r'(?s)(<div class="site-article-grid">).*?(</div></section></div><footer)', lambda m: m.group(1) + cards + m.group(2), h, count=1)

    old = rd(path) if os.path.exists(os.path.join(ROOT, path)) else ''
    if old != h:
        wr(path, h)
        changed.append('page: ' + path)


def repair_index_cards(a):
    """Fix the title text of a card that is already on the index page."""
    lang, slug = a['lang'], a['slug']
    p = INDEX[lang]
    txt = rd(p)
    href = ('/ar/insights/%s/' if lang == 'ar' else '/insights/%s/') % slug
    pat = re.compile(r'(?s)(<article class="site-article-card"><a href="' + re.escape(href) + r'".*?<h[1-6][^>]*site-article-title[^>]*>)(.*?)(</h[1-6]>)')
    new_txt, n = pat.subn(lambda m: m.group(1) + esc(a['title']) + m.group(3), txt, count=1)
    if n and new_txt != txt:
        wr(p, new_txt)
        changed.append('index card title fixed: ' + p + ' <- ' + slug)


def add_to_index(a):
    lang, slug = a['lang'], a['slug']
    p = INDEX[lang]
    txt = rd(p)
    href = ('/ar/insights/%s/' if lang == 'ar' else '/insights/%s/') % slug
    card = card_from(txt, href, a['title'], a['desc'], a['date'], a['dateText'])
    new = re.sub(r'(?s)(<div class="site-article-grid">)(?!\s*<article class="site-article-card"><a href="%s")' % re.escape(href),
                 lambda m: m.group(1) + card, txt, count=1)
    if new == txt:
        return
    # keep the ItemList in step
    def fix_ld(m):
        try:
            doc = json.loads(m.group(1))
        except Exception:
            return m.group(0)
        for node in doc.get('@graph', []):
            if node.get('@type') == 'ItemList':
                items = [i for i in node['itemListElement'] if i.get('url') != SITE + href]
                items.insert(0, {"@type": "ListItem", "position": 1, "name": a['title'], "url": SITE + href})
                for n, it in enumerate(items, 1):
                    it['position'] = n
                node['itemListElement'] = items
                node['numberOfItems'] = len(items)
        return '<script type="application/ld+json">' + json.dumps(doc, ensure_ascii=False, separators=(',', ':')) + '</script>'
    new = re.sub(r'(?s)<script type="application/ld\+json">(.*?)</script>', fix_ld, new, count=1)
    wr(p, new)
    changed.append('index card: ' + p + ' <- ' + slug)


for a in DATA['articles']:
    build(a)
for a in DATA['articles']:
    add_to_index(a)
for a in DATA['articles']:
    repair_index_cards(a)

os.makedirs(os.path.join(ROOT, 'seo'), exist_ok=True)
open(os.path.join(ROOT, 'seo/articles-report.md'), 'w', encoding='utf-8').write(
    '# Articles\n\n' + '\n'.join('- ' + c for c in changed) + '\n')
print('articles changed:', len(changed))

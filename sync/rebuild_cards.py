import re, glob, os, html

AR_D = {'01':'يناير','02':'فبراير','03':'مارس','04':'أبريل','05':'مايو','06':'يونيو','07':'يوليو','08':'أغسطس','09':'سبتمبر','10':'أكتوبر','11':'نوفمبر','12':'ديسمبر'}
AR_N = str.maketrans('0123456789','٠١٢٣٤٥٦٧٨٩')
EN_D = ['January','February','March','April','May','June','July','August','September','October','November','December']
SVG = '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false"><path d="M5 12h14M13 6l6 6-6 6"></path></svg>'

def page_facts(path):
    s = open(path, encoding='utf-8').read()
    h1 = re.search(r'<h1[^>]*>(.*?)</h1>', s, re.S)
    title = html.unescape(re.sub(r'<[^>]+>', '', h1.group(1))).strip()
    desc = re.search(r'<meta name="description" content="([^"]*)"', s).group(1)
    dp = re.search(r'"datePublished":\s*"([^"]+)"', s).group(1)[:10]
    return title, html.unescape(desc).strip(), dp

def card_ar(slug, title, desc, dp):
    y,m,d = dp.split('-')
    when = 'نُشر في ' + (f'{d} {AR_D[m]} {y}'.translate(AR_N))
    return (f'<article class="site-article-card"><a href="/ar/insights/{slug}/" class="site-article-link">'
            f'<h2 class="site-article-title">{html.escape(title)}</h2>'
            f'<p class="site-article-summary">{html.escape(desc)}</p>'
            f'<time class="site-article-date" dateTime="{dp}">{when}</time>'
            f'<span class="site-article-more">اقرأ المقال {SVG}</span></a></article>')

def card_en(slug, title, desc, dp):
    y,m,d = dp.split('-')
    when = f'Published {int(d)} {EN_D[int(m)-1]} {y}'
    return (f'<article class="site-article-card"><a href="/insights/{slug}/" class="site-article-link">'
            f'<h2 class="site-article-title">{html.escape(title)}</h2>'
            f'<p class="site-article-summary">{html.escape(desc)}</p>'
            f'<time class="site-article-date" dateTime="{dp}">{when}</time>'
            f'<span class="site-article-more">Read the article {SVG}</span></a></article>')

def rebuild(index_path, lang):
    s = open(index_path, encoding='utf-8').read()
    start = s.index('<div class="site-article-grid">') + len('<div class="site-article-grid">')
    end = s.index('</div></section>', start)
    base = 'ar/insights' if lang == 'ar' else 'insights'
    items = []
    for p in sorted(glob.glob(base + '/*/index.html')):
        slug = os.path.dirname(p).split('/')[-1]
        title, desc, dp = page_facts(p)
        items.append((dp, title, slug, desc))
    items.sort(key=lambda t: (t[0], t[2]), reverse=True)
    make = card_ar if lang == 'ar' else card_en
    cards = ''.join(make(slug, title, desc, dp) for dp, title, slug, desc in items)
    s = s[:start] + cards + s[end:]
    open(index_path, 'w', encoding='utf-8').write(s)
    return [(i[2], i[0]) for i in items]

print('AR', rebuild('ar/insights/index.html', 'ar'))
print('EN', rebuild('insights/index.html', 'en'))

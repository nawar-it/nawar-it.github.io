#!/usr/bin/env python3
"""Apply the technical SEO pass: meta overrides, LocalBusiness, sitemap, robots, 404.

Run from the repo root. Reads tools/seo/meta.json. Writes seo/apply-report.md.
Every change is idempotent: running it twice changes nothing the second time.
"""
import os, re, json, subprocess, html, sys

ROOT = os.getcwd()
SITE = 'https://nawar-it.github.io'
META = json.load(open(os.path.join(ROOT, 'tools/seo/meta.json'), encoding='utf-8'))
log = []


def rd(p):
    return open(os.path.join(ROOT, p), encoding='utf-8').read()


def wr(p, s):
    open(os.path.join(ROOT, p), 'w', encoding='utf-8').write(s)


def set_head_text(html_text, title=None, desc=None):
    before = html_text
    if title:
        t = html.escape(title, quote=False)
        html_text = re.sub(r'(?is)<title>.*?</title>', '<title>%s</title>' % t, html_text, count=1)
        html_text = re.sub(r'(?is)(<meta property="og:title" content=")[^"]*(")', lambda m: m.group(1) + html.escape(title) + m.group(2), html_text, count=1)
        html_text = re.sub(r'(?is)(<meta name="twitter:title" content=")[^"]*(")', lambda m: m.group(1) + html.escape(title) + m.group(2), html_text, count=1)
    if desc:
        d = html.escape(desc)
        html_text = re.sub(r'(?is)(<meta name="description" content=")[^"]*(")', lambda m: m.group(1) + d + m.group(2), html_text, count=1)
        html_text = re.sub(r'(?is)(<meta property="og:description" content=")[^"]*(")', lambda m: m.group(1) + d + m.group(2), html_text, count=1)
        html_text = re.sub(r'(?is)(<meta name="twitter:description" content=")[^"]*(")', lambda m: m.group(1) + d + m.group(2), html_text, count=1)
    return html_text, html_text != before


# ---- 0. build the articles ------------------------------------------------------
try:
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import build_articles  # runs the article builder on import
    log.append('articles: builder ran')
except Exception as e:  # never let the articles block the rest of the pass
    log.append('articles: builder failed: %r' % e)

# ---- 1. titles and descriptions ------------------------------------------------
for path in sorted(set(list(META['titles']) + list(META['descriptions']))):
    p = os.path.join(ROOT, path)
    if not os.path.exists(p):
        log.append('MISSING FILE %s' % path)
        continue
    txt = rd(path)
    new, changed = set_head_text(txt, META['titles'].get(path), META['descriptions'].get(path))
    if changed:
        wr(path, new)
        bits = []
        if path in META['titles']:
            bits.append('title')
        if path in META['descriptions']:
            bits.append('description')
        log.append('meta: %s (%s)' % (path, '+'.join(bits)))

# ---- 2. LocalBusiness on both home pages --------------------------------------
BUSINESS = {
    "@type": ["ProfessionalService", "LocalBusiness"],
    "@id": SITE + "/#business",
    "name": "Nawar IT Solutions",
    "url": SITE + "/",
    "image": SITE + "/assets/og-cover.png",
    "logo": SITE + "/assets/og-cover.png",
    "telephone": "+201065666064",
    "email": "nwarict@gmail.com",
    "description": "Remote IT infrastructure services for small and mid-sized companies: Linux and Windows servers, Proxmox virtualisation, cPanel/WHM, email, DNS, security hardening, backup and monitoring, sold at a fixed scope and a listed price.",
    "priceRange": "$12-$600",
    "currenciesAccepted": "USD",
    "paymentAccepted": "Bank transfer, card, PayPal",
    "address": {"@type": "PostalAddress", "addressLocality": "Damanhour", "addressRegion": "Beheira", "addressCountry": "EG"},
    "areaServed": [
        {"@type": "Country", "name": "Egypt"},
        {"@type": "Country", "name": "Saudi Arabia"},
        {"@type": "Country", "name": "United Arab Emirates"},
        {"@type": "Country", "name": "Kuwait"},
        {"@type": "Country", "name": "Qatar"},
        {"@type": "Country", "name": "United Kingdom"},
        {"@type": "Country", "name": "United States"}
    ],
    "availableLanguage": ["ar", "en"],
    "openingHoursSpecification": [{
        "@type": "OpeningHoursSpecification",
        "dayOfWeek": ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"],
        "opens": "09:00", "closes": "23:59"
    }],
    "sameAs": [
        "https://www.facebook.com/NawarITSolutions",
        "https://x.com/NawarITSol",
        "https://www.instagram.com/nawaritsolutions/"
    ],
    "hasOfferCatalog": {
        "@type": "OfferCatalog",
        "name": "Fixed-scope IT services",
        "itemListElement": [
            {"@type": "Offer", "itemOffered": {"@type": "Service", "name": "Linux VPS setup and hardening", "url": SITE + "/service/new-linux-vps-setup/"}},
            {"@type": "Offer", "itemOffered": {"@type": "Service", "name": "Proxmox VE installation and backup", "url": SITE + "/service/proxmox-ve-install/"}},
            {"@type": "Offer", "itemOffered": {"@type": "Service", "name": "WHM/cPanel installation", "url": SITE + "/service/whm-cpanel-setup/"}},
            {"@type": "Offer", "itemOffered": {"@type": "Service", "name": "Windows Server and Active Directory", "url": SITE + "/service/active-directory-domain-controller/"}},
            {"@type": "Offer", "itemOffered": {"@type": "Service", "name": "Email DNS authentication (SPF, DKIM, DMARC)", "url": SITE + "/service/email-dns-authentication/"}},
            {"@type": "Offer", "itemOffered": {"@type": "Service", "name": "Managed infrastructure and support", "url": SITE + "/managed-infrastructure/"}}
        ]
    }
}

for page in ('index.html', 'ar/index.html'):
    txt = rd(page)
    m = re.search(r'(?is)<script type="application/ld\+json">(.*?)</script>', txt)
    if not m:
        log.append('NO JSON-LD on %s' % page)
        continue
    try:
        doc = json.loads(m.group(1))
    except Exception as e:
        log.append('BAD JSON-LD on %s: %s' % (page, e))
        continue
    graph = doc.get('@graph', [])
    # one organisation entity for both languages
    for node in graph:
        if node.get('@type') == 'Organization':
            if node.get('@id') != SITE + '/#organization':
                node['@id'] = SITE + '/#organization'
                node['url'] = SITE + '/'
                log.append('organisation id unified on %s' % page)
            node['sameAs'] = BUSINESS['sameAs']
    graph = [n for n in graph if n.get('@id') != BUSINESS['@id']]
    graph.append(BUSINESS)
    doc['@graph'] = graph
    new_json = json.dumps(doc, ensure_ascii=False, separators=(',', ':'))
    txt = txt[:m.start(1)] + new_json + txt[m.end(1):]
    wr(page, txt)
    log.append('LocalBusiness added to %s' % page)

# ---- 3. 404 page: keep it out of the index ------------------------------------
p404 = os.path.join(ROOT, '404.html')
if os.path.exists(p404):
    txt = rd('404.html')
    if 'name="robots"' in txt:
        if 'noindex' not in txt:
            txt = re.sub(r'(?is)<meta name="robots" content="[^"]*">', '<meta name="robots" content="noindex,follow">', txt, count=1)
            wr('404.html', txt)
            log.append('404: robots set to noindex,follow')
    else:
        txt = txt.replace('<meta name="viewport"', '<meta name="robots" content="noindex,follow">\n<meta name="viewport"', 1)
        wr('404.html', txt)
        log.append('404: noindex,follow added')

# ---- 4. sitemap -----------------------------------------------------------------
SKIP = {'.git', '.github', 'assets', 'data', 'sync', 'node_modules', 'seo', 'preview', 'go', 'tools'}
pages = []
for dirpath, dirnames, filenames in os.walk(ROOT):
    rel = os.path.relpath(dirpath, ROOT)
    parts = [] if rel == '.' else rel.split(os.sep)
    if any(x in SKIP for x in parts):
        continue
    if 'index.html' in filenames:
        pages.append('' if rel == '.' else rel.replace(os.sep, '/') + '/')
pages.sort(key=lambda s: (s.count('/'), s))


def lastmod(rel_dir):
    path = (rel_dir + 'index.html') if rel_dir else 'index.html'
    try:
        out = subprocess.check_output(['git', 'log', '-1', '--format=%cs', '--', path], text=True).strip()
        return out or '2026-12-24'
    except Exception:
        return '2026-12-24'


def prio(rel):
    if rel == '':
        return '1.0'
    if rel == 'services/':
        return '0.9'
    if rel.startswith('service/'):
        return '0.8'
    if rel.startswith('insights/'):
        return '0.7'
    return '0.6'


def pair(rel):
    """English/Arabic counterpart of a page directory."""
    if rel.startswith('ar/'):
        return rel[3:], rel
    return rel, 'ar/' + rel


lines = ['<?xml version="1.0" encoding="UTF-8"?>',
         '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">']
known = set(pages)
for rel in pages:
    en, ar = pair(rel)
    en_url = SITE + '/' + en
    ar_url = SITE + '/' + ar
    has_pair = en in known and ar in known
    loc = SITE + '/' + rel
    lines.append('  <url>')
    lines.append('    <loc>%s</loc>' % loc)
    lines.append('    <lastmod>%s</lastmod>' % lastmod(rel))
    lines.append('    <priority>%s</priority>' % prio(rel))
    if has_pair:
        lines.append('    <xhtml:link rel="alternate" hreflang="en" href="%s"/>' % en_url)
        lines.append('    <xhtml:link rel="alternate" hreflang="ar" href="%s"/>' % ar_url)
        lines.append('    <xhtml:link rel="alternate" hreflang="x-default" href="%s"/>' % en_url)
    lines.append('  </url>')
lines.append('</urlset>')
sm = '\n'.join(lines) + '\n'
old = rd('sitemap.xml') if os.path.exists(os.path.join(ROOT, 'sitemap.xml')) else ''
if old != sm:
    wr('sitemap.xml', sm)
    log.append('sitemap: rewritten with %d urls, hreflang alternates, fresh lastmod' % len(pages))

# ---- 5. robots.txt --------------------------------------------------------------
robots = rd('robots.txt')
new_robots = 'User-agent: *\nAllow: /\nDisallow: /go/\nDisallow: /preview/\nDisallow: /seo/\n\nSitemap: %s/sitemap.xml\n' % SITE
if robots.strip() != new_robots.strip():
    wr('robots.txt', new_robots)
    log.append('robots.txt: rewritten')

# ---- 6. verify ------------------------------------------------------------------
problems = []
for rel in pages:
    txt = rd((rel + 'index.html') if rel else 'index.html')
    head = txt.split('</head>')[0]
    if '<link rel="canonical"' not in head:
        problems.append('no canonical: ' + rel)
    if len(re.findall(r'hreflang=', head)) < 3:
        problems.append('hreflang incomplete: ' + rel)
    if '<meta name="description"' not in head:
        problems.append('no description: ' + rel)
    for m in re.finditer(r'(?is)<script type="application/ld\+json">(.*?)</script>', txt):
        try:
            json.loads(m.group(1))
        except Exception:
            problems.append('broken JSON-LD: ' + rel)

os.makedirs(os.path.join(ROOT, 'seo'), exist_ok=True)
rep = ['# SEO apply report', '',
       'Pages in sitemap: %d' % len(pages), '',
       '## Changes (%d)' % len(log)]
rep += ['- ' + x for x in log]
rep += ['', '## Verification problems (%d)' % len(problems)]
rep += ['- ' + x for x in problems]
open(os.path.join(ROOT, 'seo/apply-report.md'), 'w', encoding='utf-8').write('\n'.join(rep) + '\n')
print('changes', len(log), 'problems', len(problems))

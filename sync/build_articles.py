#!/usr/bin/env python3
"""Turn one article markdown file into a page in the site shell.

The shell (head, header, footer, beacon) is copied from an existing article page so the
new page carries exactly what the rest of the site carries. Only the article part is new.
"""
import html as htmllib
import json
import os
import re

ROOT = os.environ.get('SITE_ROOT', '/tmp/chk2')
BASE = 'https://nawar-it.github.io'


def inline(text):
    text = htmllib.escape(text, quote=False)
    text = re.sub(r'`([^`]+)`', r'<code>\1</code>', text)
    text = re.sub(r'\*\*([^*]+)\*\*', r'<strong>\1</strong>', text)
    text = re.sub(r'(?<!\*)\*([^*]+)\*(?!\*)', r'<em>\1</em>', text)
    text = re.sub(r'\[([^\]]+)\]\(([^)]+)\)', r'<a href="\2">\1</a>', text)
    return text


def convert(md):
    lines = md.split('\n')
    out, i = [], 0
    para, items, ordered = [], [], False

    def flush_para():
        if para:
            out.append('<p>' + inline(' '.join(para).strip()) + '</p>')
            para.clear()

    def flush_list():
        nonlocal ordered
        if items:
            tag = 'ol' if ordered else 'ul'
            out.append('<%s>' % tag + ''.join('<li>' + inline(x) + '</li>' for x in items) + '</%s>' % tag)
            items.clear()

    while i < len(lines):
        line = lines[i].rstrip()
        stripped = line.strip()
        if not stripped:
            flush_para(); flush_list(); i += 1; continue
        if stripped.startswith('|'):
            flush_para(); flush_list()
            rows = []
            while i < len(lines) and lines[i].strip().startswith('|'):
                rows.append(lines[i].strip())
                i += 1
            cells = [[c.strip() for c in r.strip('|').split('|')] for r in rows]
            cells = [c for c in cells if not all(re.fullmatch(r':?-{2,}:?', x or '-') for x in c)]
            if cells:
                head, body = cells[0], cells[1:]
                table = ['<table class="site-table"><thead><tr>' + ''.join('<th>' + inline(c) + '</th>' for c in head) + '</tr></thead><tbody>']
                for row in body:
                    cells = []
                    for k, c in enumerate(row):
                        label = htmllib.escape(head[k], quote=True) if k < len(head) else ''
                        cells.append('<td data-label="%s">%s</td>' % (label, inline(c)))
                    table.append('<tr>' + ''.join(cells) + '</tr>')
                table.append('</tbody></table>')
                out.append(''.join(table))
            continue
        m = re.match(r'^!\[([^\]]*)\]\(([^)]+)\)$', stripped)
        if m:
            flush_para(); flush_list()
            alt, src = m.group(1), m.group(2)
            out.append('<figure class="site-article-figure" style="margin:26px 0">'
                       '<img src="%s" alt="%s" width="900" height="900" loading="lazy" decoding="async" '
                       'style="display:block;width:100%%;height:auto;max-width:100%%;border-radius:14px;border:1px solid #e3e9f2"/></figure>'
                       % (htmllib.escape(src, quote=True), htmllib.escape(alt, quote=True)))
            i += 1; continue
        if stripped.startswith('#'):
            flush_para(); flush_list()
            level = len(stripped) - len(stripped.lstrip('#'))
            text = stripped[level:].strip()
            if level == 1:
                i += 1; continue
            if level == 2:
                out.append('<h2 class="site-h3">' + inline(text) + '</h2>')
            else:
                out.append('<h3>' + inline(text) + '</h3>')
            i += 1; continue
        if stripped in ('---', '***', '___'):
            flush_para(); flush_list(); out.append('<hr>'); i += 1; continue
        if stripped.startswith('>'):
            flush_para(); flush_list()
            out.append('<blockquote>' + inline(stripped.lstrip('> ').strip()) + '</blockquote>')
            i += 1; continue
        m = re.match(r'^(\d+)\.\s+(.*)$', stripped)
        if m:
            flush_para()
            if items and not ordered:
                flush_list()
            ordered = True
            items.append(m.group(2))
            i += 1; continue
        if stripped.startswith('- '):
            flush_para()
            if items and ordered:
                flush_list()
            ordered = False
            item = stripped[2:]
            item = re.sub(r'^\[ \]\s*', '☐ ', item)
            items.append(item)
            i += 1; continue
        para.append(stripped)
        i += 1
    flush_para(); flush_list()
    return '\n'.join(out)


def strip_front(md):
    """Drop the working header (title line, keyword lines, the rule under them)."""
    lines = md.split('\n')
    if lines and lines[0].startswith('# '):
        title = lines[0][2:].strip()
        rest = lines[1:]
        # drop the metadata block up to the first horizontal rule
        for idx, line in enumerate(rest):
            if line.strip() in ('---', '***'):
                rest = rest[idx + 1:]
                break
        return title, '\n'.join(rest)
    return '', md


def build(lang, slug, md_path, description, date_iso, date_human, service_href, service_label, kicker, keywords='', has_en=True, has_ar=True, og_image=''):
    md = open(md_path, encoding='utf-8').read()
    title, body_md = strip_front(md)
    body = convert(body_md)

    template_path = os.path.join(ROOT, 'ar/insights/snapshot/index.html' if lang == 'ar' else 'insights/snapshot/index.html')
    tpl = open(template_path, encoding='utf-8').read()

    url = BASE + ('/ar' if lang == 'ar' else '') + '/insights/' + slug + '/'
    other = BASE + ('' if lang == 'ar' else '/ar') + '/insights/' + slug + '/'

    # the shell: everything before <main> and from the footer on
    head_end = tpl.find('<body')
    body_open = tpl.find('>', head_end) + 1
    main_start = tpl.find('id="site-main"')
    main_start = tpl.rfind('<', 0, main_start)
    footer_start = tpl.find('<footer')
    shell_head = tpl[:body_open]
    shell_open = tpl[body_open:main_start]
    shell_tail = tpl[footer_start:]

    # head: title, description, canonical, hreflang, og, structured data
    def sub(pattern, repl, text, count=1):
        return re.sub(pattern, repl, text, count=count, flags=re.S)

    shell_head = sub(r'<title>.*?</title>', '<title>%s</title>' % htmllib.escape(title), shell_head)
    shell_head = sub(r'<meta name="description" content="[^"]*">',
                     '<meta name="description" content="%s">' % htmllib.escape(description, quote=True), shell_head)
    shell_head = sub(r'<link rel="canonical" href="[^"]*">', '<link rel="canonical" href="%s">' % url, shell_head)
    shell_head = sub(r'(<link rel="alternate" hreflang="%s" href=")[^"]*(")' % ('ar' if lang == 'ar' else 'en'),
                     lambda m: m.group(1) + url + m.group(2), shell_head)
    shell_head = sub(r'(<link rel="alternate" hreflang="%s" href=")[^"]*(")' % ('en' if lang == 'ar' else 'ar'),
                     lambda m: m.group(1) + other + m.group(2), shell_head)
    shell_head = sub(r'(<link rel="alternate" hreflang="x-default" href=")[^"]*(")',
                     lambda m: m.group(1) + (url if lang == 'en' else other) + m.group(2), shell_head)
    # an article with no twin in the other language must not advertise one: a hreflang that
    # points at a page that does not exist is worse than no hreflang at all.
    if not has_en:
        shell_head = re.sub(r'<link rel="alternate" hreflang="en" href="[^"]*">\s*', '', shell_head)
        shell_head = sub(r'(<link rel="alternate" hreflang="x-default" href=")[^"]*(")',
                         lambda m: m.group(1) + url + m.group(2), shell_head)
    if not has_ar:
        shell_head = re.sub(r'<link rel="alternate" hreflang="ar" href="[^"]*">\s*', '', shell_head)
        shell_head = sub(r'(<link rel="alternate" hreflang="x-default" href=")[^"]*(")',
                         lambda m: m.group(1) + url + m.group(2), shell_head)
    shell_head = sub(r'<meta property="og:title" content="[^"]*">', '<meta property="og:title" content="%s">' % htmllib.escape(title, quote=True), shell_head)
    shell_head = sub(r'<meta property="og:description" content="[^"]*">', '<meta property="og:description" content="%s">' % htmllib.escape(description, quote=True), shell_head)
    shell_head = sub(r'<meta property="og:url" content="[^"]*">', '<meta property="og:url" content="%s">' % url, shell_head)
    if og_image:
        shell_head = sub(r'<meta property="og:image" content="[^"]*">',
                         '<meta property="og:image" content="%s">' % htmllib.escape(og_image, quote=True), shell_head)
        shell_head = sub(r'<meta name="twitter:image" content="[^"]*">',
                         '<meta name="twitter:image" content="%s">' % htmllib.escape(og_image, quote=True), shell_head)
        # the declared size must be the size of the image that is actually served
        shell_head = sub(r'<meta property="og:image:width" content="[^"]*">',
                         '<meta property="og:image:width" content="900">', shell_head)
        shell_head = sub(r'<meta property="og:image:height" content="[^"]*">',
                         '<meta property="og:image:height" content="900">', shell_head)
    shell_head = sub(r'<meta name="twitter:title" content="[^"]*">', '<meta name="twitter:title" content="%s">' % htmllib.escape(title, quote=True), shell_head)
    shell_head = sub(r'<meta name="twitter:description" content="[^"]*">', '<meta name="twitter:description" content="%s">' % htmllib.escape(description, quote=True), shell_head)
    if keywords:
        shell_head = sub(r'<meta name="keywords" content="[^"]*">', '<meta name="keywords" content="%s">' % htmllib.escape(keywords, quote=True), shell_head)
    shell_head = re.sub(r'<script type="application/ld\+json">.*?</script>\s*', '', shell_head, flags=re.S)

    author = 'محمد نوار' if lang == 'ar' else 'Mohamed Nawar'
    publisher = 'نوار لتقنية المعلومات' if lang == 'ar' else 'Nawar IT Solutions'
    crumb_home = 'الرئيسية' if lang == 'ar' else 'Home'
    crumb_section = 'مقالات' if lang == 'ar' else 'Insights'
    home_url = BASE + ('/ar/' if lang == 'ar' else '/')
    section_url = BASE + ('/ar/insights/' if lang == 'ar' else '/insights/')

    graph = {
        '@context': 'https://schema.org',
        '@graph': [
            {'@type': 'Article',
             'headline': title,
             'description': description,
             'inLanguage': 'ar' if lang == 'ar' else 'en',
             'datePublished': date_iso,
             'dateModified': date_iso,
             'author': {'@type': 'Person', 'name': author, 'url': BASE + ('/ar/about/' if lang == 'ar' else '/about/')},
             'publisher': {'@type': 'Organization', 'name': publisher, 'url': BASE + '/',
                           'logo': {'@type': 'ImageObject', 'url': BASE + '/assets/logo.png'}},
             'mainEntityOfPage': {'@type': 'WebPage', '@id': url},
             'url': url},
            {'@type': 'BreadcrumbList', 'itemListElement': [
                {'@type': 'ListItem', 'position': 1, 'name': crumb_home, 'item': home_url},
                {'@type': 'ListItem', 'position': 2, 'name': crumb_section, 'item': section_url},
                {'@type': 'ListItem', 'position': 3, 'name': title, 'item': url}]},
        ],
    }
    ld = '<script type="application/ld+json">\n' + json.dumps(graph, ensure_ascii=False, indent=1) + '\n</script>\n'
    shell_head = shell_head.replace('</head>', ld + '</head>', 1)

    arrow = ('<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" '
             'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false"><path d="M5 12h14M13 6l6 6-6 6"></path></svg>')
    main = (
        '<main id="site-main" class="site-main">'
        '<section class="site-banner"><div class="site-banner-inner"><div class="site-banner-copy">'
        '<p class="site-banner-eyebrow">%s</p><h1 class="site-banner-title">%s</h1></div></div></section>'
        '<section class="site-section site-article-page">'
        '<nav class="site-breadcrumb" aria-label="breadcrumb"><a href="%s">%s</a><span aria-hidden="true">/</span><span>%s</span></nav>'
        '<div class="site-article-layout"><div class="site-article-copy">'
        '<p class="site-lead">%s</p>'
        '<time class="site-article-date site-article-date--page" dateTime="%s">%s</time>'
        '<div class="site-article-body">%s</div>'
        '<p class="site-article-cta"><a href="%s" class="site-btn site-btn-accent">%s %s</a></p>'
        '</div></div></section></main>'
    ) % (kicker, htmllib.escape(title), section_url, crumb_section, htmllib.escape(title),
         htmllib.escape(description), date_iso, date_human, body, service_href, service_label, arrow)

    page = shell_head + shell_open + main + shell_tail
    out_dir = os.path.join(ROOT, ('ar/' if lang == 'ar' else '') + 'insights/' + slug)
    os.makedirs(out_dir, exist_ok=True)
    open(os.path.join(out_dir, 'index.html'), 'w', encoding='utf-8').write(page)
    print('wrote', out_dir + '/index.html', len(page), 'bytes')
    return title, description, url


if __name__ == '__main__':
    build('ar', 'vps-egypt', '/downloads/01-vps-egypt-ar-724b29b3.md',
          'إزاي تختار مواصفات سيرفر VPS وسعره من غير ما تدفع زيادة: الذاكرة والمعالج ونوع التخزين وسرعة المنفذ، وامتى تحتاج سيرفر في مصر.',
          '2026-12-25', 'نُشر في ٢٥ ديسمبر ٢٠٢٦', '/ar/vps/', 'شوف خطط VPS وأسعارها', 'مقالات', 'VPS مصر, سيرفر VPS, استضافة VPS, أسعار VPS')
    build('en', 'vps-egypt', '/downloads/01-vps-egypt-en-5a80dac3.md',
          'How to choose VPS specs and price without overpaying: memory, cores, storage type, port speed, and when a server in Egypt actually helps.',
          '2026-12-25', 'Published 25 December 2026', '/vps/', 'See the VPS plans and prices', 'Insights', 'VPS hosting Egypt, VPS Egypt, KVM VPS, VPS prices')
    build('ar', 'dedicated-vs-vps', '/downloads/02-dedicated-vs-vps-ar-c8ebb3c6.md',
          'الفرق الحقيقي بين السيرفر المخصص وVPS في التكلفة والتحكم والأداء، وامتى يستحق تدفع أكتر وامتى VPS يكفي.',
          '2026-12-25', 'نُشر في ٢٥ ديسمبر ٢٠٢٦', '/ar/dedicated/', 'شوف السيرفرات المخصصة', 'مقالات', 'سيرفر مخصص, VPS, مقارنة سيرفرات', has_en=False)
    build('ar', 'it-support-contract', '/downloads/05-it-support-contract-ar-c0cb68cd.md',
          'البنود اللي تحميك في عقد الدعم الفني والبنود اللي بتضرك: نطاق الخدمة ووقت الاستجابة والمسؤولية والخروج.',
          '2026-12-25', 'نُشر في ٢٥ ديسمبر ٢٠٢٦', '/ar/managed-it-support/', 'شوف دعم IT المُدار', 'مقالات', 'عقد دعم فني, دعم IT, اتفاقية مستوى خدمة', has_en=False)
    build('ar', 'proxmox-vs-vmware', '/downloads/04-proxmox-vs-vmware-ar-6101f2e5.md',
          'Proxmox ولا VMware؟ مقارنة في الترخيص والتكلفة والتحكم والنسخ الاحتياطي، وامتى تكون الحل المفتوح كافية لعملك.',
          '2026-12-25', 'نُشر في ٢٥ ديسمبر ٢٠٢٦', '/ar/dedicated/', 'شوف السيرفرات المخصصة', 'مقالات', 'سيرفر مخصص, VPS, مقارنة سيرفرات', has_en=False)
    build('ar', 'windows-hosting', '/downloads/03-windows-hosting-ar-650ad7a7.md',
          'امتى تحتاج استضافة ويندوز فعلاً وامتى لينكس أوفر وأسرع: الترخيص والتطبيقات والتحكم والنسخ الاحتياطي.',
          '2026-12-25', 'نُشر في ٢٥ ديسمبر ٢٠٢٦', '/ar/hosting/', 'شوف خطط الاستضافة', 'مقالات', 'استضافة ويندوز, ويندوز سيرفر, استضافة مواقع', has_en=False)

    build('ar', 'downtime-cost', '/downloads/06-downtime-cost-ar-0a972332.md',
          'طريقة حساب تكلفة توقف السيرفر بالجنيه: أجور الموظفين المتأثرين والإيراد المفقود والاستعادة والالتزامات، بجدول تملأه بأرقامك.',
          '2026-12-25', 'نُشر في ٢٥ ديسمبر ٢٠٢٦', '/ar/managed-it-support/', 'شوف دعم IT المُدار', 'مقالات', 'تكلفة توقف السيرفر, وقت التوقف, خطة استعادة, دعم IT', has_en=False)

    build('en', 'managed-it-egypt', '/downloads/07-managed-it-en-a4a21c3e.md',
          'What managed IT actually covers, the pricing models you will see in Egypt, what sits outside the contract, and the questions to ask before signing.',
          '2026-12-25', 'Published 25 December 2026', '/managed-it-support/', 'See managed IT support', 'Insights', 'managed IT services Egypt, IT support contract, managed IT pricing')
    build('ar', 'company-backup', '/downloads/08-backup-ar-d3ab21c4.md',
          'الأسئلة اللي بتحدد إذا كانت النسخة الاحتياطية هتنجح فعلاً: ماذا ترجّع، وامتى آخر اختبار، وقاعدة 3-2-1، والاحتفاظ والفدية.',
          '2026-12-25', 'نُشر في ٢٥ ديسمبر ٢٠٢٦', '/ar/managed-it-support/', 'شوف دعم IT المُدار', 'مقالات', 'النسخ الاحتياطي للشركات, استرجاع النسخة, قاعدة 3-2-1, RPO RTO', has_en=False)

    build('ar', 'managed-it-egypt', '/downloads/07-managed-it-ar-0a27dbc7.md',
          'إنت بتشتري إيه بالظبط في الدعم الفني المُدار: نطاق الخدمة، نماذج السعر في مصر، اللي بيفضل بره العقد، والأسئلة اللي تسألها قبل التوقيع.',
          '2026-12-25', 'نُشر في ٢٥ ديسمبر ٢٠٢٦', '/ar/managed-it-support/', 'شوف دعم IT المُدار', 'مقالات', 'الدعم الفني المُدار, إدارة أنظمة, سعر الدعم الفني')
    build('ar', 'email-hosting', '/downloads/09-email-hosting-ar-04d94967.md',
          'إزاي تختار استضافة البريد للشركة من غير ما تدفع مرتين: المساحة والحسابات والسبام والنسخ الاحتياطي والانتقال.',
          '2026-12-25', 'نُشر في ٢٥ ديسمبر ٢٠٢٦', '/ar/hosting/', 'شوف خطط الاستضافة', 'مقالات', 'استضافة بريد, بريد الشركات, SPF DKIM DMARC', has_en=False)
    build('ar', 'small-business-security', '/downloads/10-security-ar-e532cb55.md',
          'الأساسيات اللي بتقفل أكثر الأبواب المفتوحة في شركة صغيرة: الحسابات والتحقق بخطوتين والتحديثات والنسخ والصلاحيات.',
          '2026-12-25', 'نُشر في ٢٥ ديسمبر ٢٠٢٦', '/ar/managed-it-support/', 'شوف دعم IT المُدار', 'مقالات', 'أمن المعلومات, أمن الشركات الصغيرة, التحقق بخطوتين', has_en=False)

    build('ar', 'dedicated-server-specs', '/downloads/11-dedicated-server-specs-ar-864a46b2.md',
          'إزاي تحدد مواصفات السيرفر المخصص بالحمل مش بالسعر: القرص والذاكرة والمعالج والشبكة، والأرقام اللي تطلبها قبل الدفع.',
          '2026-12-25', 'نُشر في ٢٥ ديسمبر ٢٠٢٦', '/ar/dedicated/', 'شوف السيرفرات المخصصة', 'مقالات', 'مواصفات سيرفر, سيرفر مخصص, اختيار سيرفر', has_en=False)
    build('ar', 'choosing-host-egypt', '/downloads/12-choosing-host-egypt-ar-cefd8227.md',
          'اثنا عشر سؤالاً تسألهم لمزوّد الاستضافة قبل الدفع: الدعم والنسخ والترقية والانتقال ووقت الاستجابة والشروط.',
          '2026-12-25', 'نُشر في ٢٥ ديسمبر ٢٠٢٦', '/ar/hosting/', 'شوف خطط الاستضافة', 'مقالات', 'اختيار مزود استضافة, استضافة مصر, أسئلة الاستضافة', has_en=False)

    # the stylesheet link carries the file's own hash, so a deploy never leaves a stale copy
    try:
        import css_version
        css_version.main()
    except Exception as exc:
        print('css version step skipped:', exc)

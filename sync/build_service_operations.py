#!/usr/bin/env python3
"""Build the Managed IT Operations page in both languages.

The body text is the owner's, word for word in Arabic, with a faithful English translation.
Nothing here invents a price, a delivery time, a team or an office: this offering was given
without a price, so the page carries none, and the request button is the only call to action.
The shell (head, header, footer, beacon, tracker) is copied from an existing service page so
the new page is indistinguishable from its siblings.
"""
import os, re, json

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

SLUG = 'managed-it-operations'

AR_TITLE = 'خدمات إدارة وتشغيل البنية التحتية والدعم الفني الخارجي للشركات'
EN_TITLE = 'Outsourced IT, Infrastructure & Technical Operations'

AR = {
    'eyebrow': 'الخدمات',
    'lead': 'تقدم NAWAR IT SOLUTIONS خدمات إدارة وتشغيل البنية التحتية لتكنولوجيا المعلومات والدعم الفني الخارجي للشركات.',
    'overview': [
        'نعمل كشريك تقني خارجي وامتداد للفريق التقني لدى عملائنا، لتولي مسؤولية إدارة وتشغيل وصيانة وتأمين ومراقبة البنية التحتية التقنية، دون الحاجة إلى إنشاء وتوظيف قسم IT داخلي متكامل.',
    ],
    'included_title': 'تشمل خدماتنا',
    'included': [
        'توفير قسم IT خارجي لإدارة الأنظمة والدعم الفني للشركات.',
        'توفير فريق دعم البنية التحتية لشركات البرمجة وتطوير البرمجيات.',
        'إدارة وتشغيل البنية التحتية للسيرفرات التي تستضيف منصات SaaS والتطبيقات.',
        'عقود شهرية لإدارة وصيانة ومراقبة وتأمين السيرفرات.',
        'تقديم خدمات الدعم الفني الخلفي (White-Label IT Support) لشركات تقنية المعلومات وشركات البرمجة.',
        'إعداد وتجهيز وإدارة VPS والسيرفرات وبيئات الاستضافة.',
        'دعم عمليات نشر ونقل الأنظمة والتطبيقات من ناحية البنية التحتية.',
        'إدارة النسخ الاحتياطي واستعادة البيانات واستمرارية الأعمال.',
        'تأمين السيرفرات وإدارة الصلاحيات والجدران النارية.',
        'إدارة أنظمة Microsoft 365 والبريد الإلكتروني والأنظمة المؤسسية.',
        'إدارة طلبات الدعم الفني والتذاكر والمشكلات التقنية.',
    ],
    'contract_title': 'أنظمة التعاقد',
    'contract': [
        'نوفر تعاقدات شهرية ومشروعات مستقلة وساعات دعم فني، بالإضافة إلى اتفاقيات دعم جزئي أو دعم عن بُعد بدوام كامل، وفق احتياجات كل شركة وحجم بنيتها التحتية.',
        'يتم تحديد نطاق المسؤوليات والأنظمة المشمولة وساعات الدعم ومستويات الاستجابة والتكلفة والمهام المستثناة في كل اتفاقية قبل بدء العمل.',
    ],
    'goal_title': 'هدفنا',
    'goal': ['هدفنا هو أن نكون الامتداد التقني الموثوق لفريق العميل، ونتولى الجانب التشغيلي للبنية التحتية حتى يتمكن فريقه من التركيز على أعماله الأساسية وتطوير منتجاته وخدماته.'],
    'cta': 'اطلب هذه الخدمة',
    'side_label': 'التعاقد',
    'side_note': 'عقد شهري، أو مشروع مستقل، أو ساعات دعم فني.',
    'side_note2': 'النطاق وساعات الدعم ومستويات الاستجابة والتكلفة تُحدد قبل بدء العمل.',
    'side_wa': 'أو اسأل على واتساب',
    'cta_item': 'Managed IT Operations and Outsourced IT Support',
    'crumb': 'الخدمات',
    'desc': 'إدارة وتشغيل البنية التحتية لتكنولوجيا المعلومات والدعم الفني الخارجي للشركات: قسم IT خارجي، عقود شهرية، دعم خلفي White-Label، إدارة السيرفرات والنسخ الاحتياطي والتذاكر.',
}

EN = {
    'eyebrow': 'Services',
    'lead': 'NAWAR IT SOLUTIONS provides outsourced IT infrastructure and technical operations services for software development companies, SaaS providers, web development agencies, digital agencies, IT service providers, and growing businesses.',
    'overview': [
        'We act as an extended technical operations partner, helping organizations manage, maintain, secure, and monitor their IT infrastructure without the overhead of building and maintaining a full in-house infrastructure team.',
    ],
    'included_title': 'Our services include',
    'included': [
        'Outsourced IT Department: Ongoing remote IT administration and technical support for businesses requiring external IT expertise.',
        'Software Development House Support: Infrastructure and server administration for software development companies, allowing development teams to focus on software engineering while we handle infrastructure operations.',
        'SaaS Infrastructure Management: Server administration, hosting environments, infrastructure monitoring, security maintenance, backup management, and operational support for SaaS platforms.',
        'Monthly Server Management Contracts: Recurring administration, maintenance, monitoring, troubleshooting, and security management for Windows and Linux servers.',
        'White-Label Technical Support: Infrastructure and server management services delivered as a technical back-office partner for IT companies, MSPs, and development agencies.',
        'Hosting & Deployment Operations: VPS provisioning, server configuration, hosting environments, deployment support, and infrastructure migrations.',
        'Security & Business Continuity: Server hardening, access management, firewall configuration, backup monitoring, and recovery planning.',
        'IT Helpdesk & End-User Support: Remote technical assistance, ticket handling, troubleshooting, and IT operations support.',
    ],
    'contract_title': 'Flexible Engagement Models',
    'contract': [
        'We offer project-based engagements, hourly technical support, part-time and full-time remote support arrangements, and monthly managed IT contracts.',
        'Each engagement is defined by its infrastructure scope, number of supported systems, included support hours, availability requirements, responsibilities, and agreed commercial terms.',
    ],
    'goal_title': 'Our objective',
    'goal': ["Our objective is to become a reliable extension of our clients' technical teams, providing practical infrastructure expertise, operational continuity, and dependable IT support."],
    'cta': 'Request this service',
    'side_label': 'Engagement',
    'side_note': 'A monthly contract, a standalone project, or support hours.',
    'side_note2': 'Scope, support hours, response levels and cost are agreed before work starts.',
    'side_wa': 'Or ask on WhatsApp',
    'cta_item': 'Outsourced IT, Infrastructure & Technical Operations',
    'crumb': 'Services',
    'desc': 'Outsourced IT infrastructure and technical operations for software development companies, SaaS providers, agencies and IT service providers: outsourced IT department, server management contracts, white-label support, hosting and security.',
}

ICON_CHECK = ('<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" '
              'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false">'
              '<path d="M4 12.5l5 5L20 6.5"></path></svg>')
ICON_ARROW = ('<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" '
              'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false">'
              '<path d="M5 12h14M13 6l6 6-6 6"></path></svg>')


def esc(t):
    return (t.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;'))


def body(c, lang):
    ar = lang == 'ar'
    req = ('https://nawar-admin.nwarictpro.workers.dev/request?lang=' + ('ar' if ar else 'en')
           + '&item=' + c['cta_item'].replace(' ', '%20'))
    crumbs = '<a href="%s">%s</a>' % ('/ar/services/' if ar else '/services/', c['crumb'])
    out = []
    out.append('<section class="site-section site-section--banner"><section class="site-banner"><div class="site-banner-inner">'
               '<div class="site-banner-copy"><p class="site-banner-eyebrow">%s</p><h1 class="site-banner-title">%s</h1>'
               '<p class="site-banner-lead">%s</p></div></div></section></section>'
               % (esc(c['eyebrow']), esc(AR_TITLE if ar else EN_TITLE), esc(c['lead'])))
    out.append('<section class="site-section site-section-tight"><div class="site-detail-grid"><div class="site-detail-main">')
    out.append('<nav class="site-breadcrumb" aria-label="Breadcrumb">%s</nav>' % crumbs)
    out.append('<div class="site-block">')
    for p in c['overview']:
        out.append('<p class="site-prose">%s</p>' % esc(p))
    out.append('</div>')
    out.append('<div class="site-block"><h2 class="site-h3">%s</h2><ul class="site-check-list">' % esc(c['included_title']))
    for item in c['included']:
        out.append('<li>%s<span>%s</span></li>' % (ICON_CHECK, esc(item)))
    out.append('</ul></div>')
    out.append('<div class="site-block"><h2 class="site-h3">%s</h2>' % esc(c['contract_title']))
    for p in c['contract']:
        out.append('<p class="site-prose">%s</p>' % esc(p))
    out.append('</div>')
    out.append('<div class="site-block"><h2 class="site-h3">%s</h2>' % esc(c['goal_title']))
    for p in c['goal']:
        out.append('<p class="site-prose">%s</p>' % esc(p))
    out.append('</div>')
    out.append('<div class="site-block"><a class="site-btn site-btn-primary" href="%s">%s %s</a></div>'
               % (req, esc(c['cta']), ICON_ARROW))
    out.append('</div>')
    out.append('<aside class="site-detail-side"><div class="site-side-card">'
               '<p class="site-side-label">%s</p><p class="site-side-note">%s</p>'
               '<a class="site-btn site-btn-primary site-btn-block" href="%s">%s</a>'
               '<a class="site-side-link" href="https://wa.me/201065666064" rel="noreferrer">%s</a>'
               '<p class="site-side-note">%s</p></div></aside>'
               % (esc(c['side_label']), esc(c['side_note']), req, esc(c['cta']), esc(c['side_wa']), esc(c['side_note2'])))
    out.append('</div></section>')
    return ''.join(out)


def ldjson(lang, c):
    base = 'https://nawar-it.github.io'
    url = '%s/%sservice/%s/' % (base, 'ar/' if lang == 'ar' else '', SLUG)
    data = {
        "@context": "https://schema.org",
        "@graph": [
            {"@type": "Service", "@id": url + '#service', "name": AR_TITLE if lang == 'ar' else EN_TITLE,
             "serviceType": AR_TITLE if lang == 'ar' else EN_TITLE,
             "description": c['desc'], "url": url,
             "provider": {"@id": base + '/#organization'},
             "areaServed": "Worldwide", "availableChannel": {"@type": "ServiceChannel", "serviceUrl": url}},
            {"@type": "BreadcrumbList", "@id": url + '#breadcrumb', "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": "Home" if lang == 'en' else 'الرئيسية', "item": base + ('/ar/' if lang == 'ar' else '/')},
                {"@type": "ListItem", "position": 2, "name": c['crumb'], "item": base + ('/ar/services/' if lang == 'ar' else '/services/')},
                {"@type": "ListItem", "position": 3, "name": AR_TITLE if lang == 'ar' else EN_TITLE, "item": url},
            ]},
        ],
    }
    return json.dumps(data, ensure_ascii=False)


def build(lang):
    ar = lang == 'ar'
    tpl = 'ar/service/linux-hosting-panel/index.html' if ar else 'service/linux-hosting-panel/index.html'
    s = open(os.path.join(ROOT, tpl), encoding='utf-8').read()
    c = AR if ar else EN
    title = AR_TITLE if ar else EN_TITLE
    url = 'https://nawar-it.github.io/%sservice/%s/' % ('ar/' if ar else '', SLUG)
    en_url = 'https://nawar-it.github.io/service/%s/' % SLUG
    ar_url = 'https://nawar-it.github.io/ar/service/%s/' % SLUG
    # head
    s = re.sub(r'<title>.*?</title>', '<title>%s | Nawar IT Solutions</title>' % esc(title), s, count=1, flags=re.S)
    s = re.sub(r'<meta name="description" content="[^"]*">', '<meta name="description" content="%s">' % esc(c['desc']), s, count=1)
    s = re.sub(r'<meta name="keywords" content="[^"]*">', '', s, count=1)
    s = re.sub(r'(<link rel="canonical" href=")[^"]*(")', r'\g<1>%s\g<2>' % url, s, count=1)
    s = re.sub(r'(<link rel="alternate" hreflang="en" href=")[^"]*(")', r'\g<1>%s\g<2>' % en_url, s, count=1)
    s = re.sub(r'(<link rel="alternate" hreflang="ar" href=")[^"]*(")', r'\g<1>%s\g<2>' % ar_url, s, count=1)
    s = re.sub(r'(<link rel="alternate" hreflang="x-default" href=")[^"]*(")', r'\g<1>%s\g<2>' % en_url, s, count=1)
    s = re.sub(r'<meta property="og:title" content="[^"]*">', '<meta property="og:title" content="%s | Nawar IT Solutions">' % esc(title), s, count=1)
    s = re.sub(r'<meta property="og:description" content="[^"]*">', '<meta property="og:description" content="%s">' % esc(c['desc']), s, count=1)
    s = re.sub(r'<meta property="og:url" content="[^"]*">', '<meta property="og:url" content="%s">' % url, s, count=1)
    s = re.sub(r'<meta property="og:locale" content="[^"]*">', '<meta property="og:locale" content="%s">' % ('ar_AR' if ar else 'en_US'), s, count=1)
    s = re.sub(r'<meta name="twitter:title" content="[^"]*">', '<meta name="twitter:title" content="%s | Nawar IT Solutions">' % esc(title), s, count=1)
    s = re.sub(r'<meta name="twitter:description" content="[^"]*">', '<meta name="twitter:description" content="%s">' % esc(c['desc']), s, count=1)
    # structured data
    s = re.sub(r'<script type="application/ld\+json">.*?</script>',
               '<script type="application/ld+json">%s</script>' % ldjson(lang, c), s, count=1, flags=re.S)
    # main
    i = s.find('<div id="site-main"')
    j = s.find('<footer', i)
    assert i > 0 and j > i
    s = s[:i] + '<div id="site-main" class="site-main">' + body(c, lang) + '</div>' + s[j:]
    out = os.path.join(ROOT, ('ar/' if ar else '') + 'service/' + SLUG + '/index.html')
    os.makedirs(os.path.dirname(out), exist_ok=True)
    open(out, 'w', encoding='utf-8').write(s)
    return out


if __name__ == '__main__':
    for lang in ('en', 'ar'):
        print('wrote', build(lang))

import json, re, html, os

ROOT=os.environ.get('SITE_ROOT','/tmp/vok')
BASE='https://nawar-it.github.io'
d=json.load(open(ROOT+'/data/prices.json'))

def fam_plans(codes):
    ps=[v['price'] for k,v in d['plans'].items() if any(k.startswith(c) for c in codes) and v.get('price') and not v.get('hidden')]
    return len(ps), min(ps), max(ps)

host=[v['price'] for v in d['hosting'].values()]
mang=[v['price'] for v in d['services'].values()]
vp=fam_plans(['NV','NS']); dd=fam_plans(['ND'])

FAM={
 'en':[
  ('Shared hosting','/hosting/',len(host),min(host),max(host),'Websites, mailboxes and a control panel on a server we manage, with support 7 days a week.'),
  ('VPS servers','/vps/',vp[0],vp[1],vp[2],'KVM virtual servers with full root access, NVMe storage and IPv4, provisioned in Cairo time.'),
  ('Dedicated servers','/dedicated/',dd[0],dd[1],dd[2],'Single-tenant hardware with IPMI, RAID options and your choice of Linux or Windows.'),
  ('Managed care','/managed/',len(mang),min(mang),max(mang),'Monitoring, updates and routine maintenance for the servers you already run.'),
 ],
 'ar':[
  ('استضافة مشتركة','/ar/hosting/',len(host),min(host),max(host),'مواقع وبريد ولوحة تحكم على سيرفر احنا بنديره، ودعم ٧ أيام في الأسبوع.'),
  ('سيرفرات VPS','/ar/vps/',vp[0],vp[1],vp[2],'سيرفرات KVM بصلاحية كاملة، تخزين NVMe وIPv4، وبتتجهّز بتوقيت القاهرة.'),
  ('سيرفرات مخصصة','/ar/dedicated/',dd[0],dd[1],dd[2],'جهاز كامل لك وحدك، مع IPMI وخيارات RAID واختيار لينكس أو ويندوز.'),
  ('دعم شهري','/ar/managed/',len(mang),min(mang),max(mang),'مراقبة وتحديثات وصيانة دورية للسيرفرات اللي شغالة عندك بالفعل.'),
 ],
}
TXT={
 'en':dict(title='Plans and prices | Nawar IT',
           desc='Every plan on one page: shared hosting, VPS, dedicated servers and monthly managed care, with the starting price of each.',
           h1='Plans and prices',
           lead='Shared hosting, VPS, dedicated servers and monthly managed care on one page, with the starting price of each. Open the family that fits and compare its plans side by side.',
           month='a month', plans='plans', details='See the details',
           note='Prices are in US dollars. Switch the currency in the header to read them in Egyptian pounds, Saudi riyals, dirhams or Qatari riyals.',
           crumb='Plans'),
 'ar':dict(title='الخطط والأسعار | نوار',
           desc='كل الخطط في صفحة واحدة: استضافة مشتركة وسيرفرات VPS وسيرفرات مخصصة ودعم شهري، مع سعر البداية لكل عائلة.',
           h1='الخطط والأسعار',
           lead='استضافة مشتركة، سيرفرات VPS، سيرفرات مخصصة، ودعم شهري، كلهم في صفحة واحدة بسعر البداية لكل نوع. افتح النوع اللي يناسبك وقارن خططه جنب بعض.',
           month='شهرياً', plans='خطة', details='شوف التفاصيل',
           note='الأسعار بالدولار. غيّر العملة من الهيدر وتشوفها بالجنيه المصري أو الريال السعودي أو الدرهم أو الريال القطري.',
           crumb='الخطط'),
}

def build(lang):
    t=TXT[lang]
    tpl=open(ROOT+('/ar/vps/index.html' if lang=='ar' else '/vps/index.html'),encoding='utf-8').read()
    body_open=tpl.find('>',tpl.find('<body'))+1
    ms=tpl.find('id="site-main"'); ms=tpl.rfind('<',0,ms)
    fs=tpl.find('<footer')
    shell_head, shell_open, shell_tail = tpl[:body_open], tpl[body_open:ms], tpl[fs:]
    url=BASE+('/ar' if lang=='ar' else '')+'/plans/'
    other=BASE+('' if lang=='ar' else '/ar')+'/plans/'
    def sub(p,r,s,c=1): return re.sub(p,r,s,count=c,flags=re.S)
    shell_head=sub(r'<title>.*?</title>','<title>%s</title>'%html.escape(t['title']),shell_head)
    shell_head=sub(r'<meta name="description" content="[^"]*">','<meta name="description" content="%s">'%html.escape(t['desc'],quote=True),shell_head)
    shell_head=sub(r'<link rel="canonical" href="[^"]*">','<link rel="canonical" href="%s">'%url,shell_head)
    shell_head=sub(r'(<link rel="alternate" hreflang="%s" href=")[^"]*(")'%('ar' if lang=='ar' else 'en'),lambda m:m.group(1)+url+m.group(2),shell_head)
    shell_head=sub(r'(<link rel="alternate" hreflang="%s" href=")[^"]*(")'%('en' if lang=='ar' else 'ar'),lambda m:m.group(1)+other+m.group(2),shell_head)
    shell_head=sub(r'(<link rel="alternate" hreflang="x-default" href=")[^"]*(")',lambda m:m.group(1)+BASE+'/plans/'+m.group(2),shell_head)
    shell_head=sub(r'<meta property="og:title" content="[^"]*">','<meta property="og:title" content="%s">'%html.escape(t['title'],quote=True),shell_head)
    shell_head=sub(r'<meta property="og:description" content="[^"]*">','<meta property="og:description" content="%s">'%html.escape(t['desc'],quote=True),shell_head)
    shell_head=sub(r'<meta property="og:url" content="[^"]*">','<meta property="og:url" content="%s">'%url,shell_head)
    shell_head=sub(r'<meta name="twitter:title" content="[^"]*">','<meta name="twitter:title" content="%s">'%html.escape(t['title'],quote=True),shell_head)
    shell_head=sub(r'<meta name="twitter:description" content="[^"]*">','<meta name="twitter:description" content="%s">'%html.escape(t['desc'],quote=True),shell_head)
    shell_head=re.sub(r'<script type="application/ld\+json">.*?</script>\s*','',shell_head,flags=re.S)
    home=BASE+('/ar/' if lang=='ar' else '/')
    graph={'@context':'https://schema.org','@graph':[
      {'@type':'BreadcrumbList','itemListElement':[
        {'@type':'ListItem','position':1,'name':'الرئيسية' if lang=='ar' else 'Home','item':home},
        {'@type':'ListItem','position':2,'name':t['crumb'],'item':url}]},
      {'@type':'ItemList','name':t['h1'],'itemListElement':[
        {'@type':'ListItem','position':i+1,'name':name,'url':BASE+href,
         'item':{'@type':'Offer','price':str(lo),'priceCurrency':'USD','url':BASE+href}}
        for i,(name,href,cnt,lo,hi,desc) in enumerate(FAM[lang])]}]}
    style=('<style>'
      '.site-plans-grid{display:grid;grid-template-columns:1fr;gap:18px}'
      '@media(min-width:640px){.site-plans-grid{grid-template-columns:repeat(2,minmax(0,1fr))}}'
      '.site-plans-grid .site-article-card{display:flex;flex-direction:column;gap:6px;padding:20px}'
      '.site-plans-grid .site-article-title{margin:0}'
      '.site-plans-grid .site-floor-value{font-size:28px;line-height:1.15;margin:4px 0 0}'
      '.site-plans-grid .site-floor-unit{font-size:14px;font-weight:600;opacity:.75}'
      '.site-plans-grid .site-article-date{margin:0;opacity:.8}'
      '.site-plans-grid .site-article-summary{margin:6px 0 0}'
      '.site-plans-grid .site-article-more{margin:auto 0 0;padding-top:14px;text-align:center}'
      '.site-plans-grid .site-article-more a{display:inline-flex;align-items:center;gap:6px;font-weight:600}'
      '</style>\n')
    shell_head=shell_head.replace('</head>', style+'</head>',1)
    shell_head=shell_head.replace('</head>','<script type="application/ld+json">\n'+json.dumps(graph,ensure_ascii=False,indent=1)+'\n</script>\n</head>',1)
    arrow='<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false"><path d="M5 12h14M13 6l6 6-6 6"></path></svg>'
    cards=[]
    for name,href,cnt,lo,hi,desc in FAM[lang]:
        price='<p class="site-floor-value" data-usd="%d">$%d<span class="site-floor-unit"> %s</span></p>'%(lo,lo,t['month'])
        stat='<p class="site-article-date">%d %s · %s $%d %s $%d</p>'%(cnt,t['plans'],('from' if lang=='en' else 'من'),lo,('to' if lang=='en' else 'لـ'),hi)
        cards.append('<article class="site-article-card"><h2 class="site-article-title">%s</h2>%s%s<p class="site-article-summary">%s</p><p class="site-article-more"><a href="%s">%s %s</a></p></article>'
                     %(html.escape(name),price,stat,html.escape(desc),href,t['details'],arrow))
    main=('<main id="site-main" class="site-main">'
      '<section class="site-banner"><div class="site-banner-inner"><div class="site-banner-copy">'
      '<p class="site-banner-eyebrow">%s</p><h1 class="site-banner-title">%s</h1><p class="site-banner-lead">%s</p></div></div></section>'
      '<section class="site-section"><div class="site-plans-grid">%s</div><p class="site-article-summary">%s</p></section></main>'
      %(t['crumb'],html.escape(t['h1']),html.escape(t['lead']),''.join(cards),html.escape(t['note'])))
    out=ROOT+('/ar/plans' if lang=='ar' else '/plans')
    os.makedirs(out,exist_ok=True)
    open(out+'/index.html','w',encoding='utf-8').write(shell_head+shell_open+main+shell_tail)
    print('wrote',out,len(cards),'cards')

build('en'); build('ar')

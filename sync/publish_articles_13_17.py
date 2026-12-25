#!/usr/bin/env python3
"""Publish articles 13-17 in both languages through sync/build_articles.py."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_articles as ba

D = '2026-12-25'
AR = 'نُشر في ٢٥ ديسمبر ٢٠٢٦'
EN = 'Published 25 December 2026'

JOBS = [
 ('single-server', 'single-server',
  'ملف عملاء المكتب على سيرفر واحد: إيه اللي بيحصل لو وقع، وإيه البدائل العملية قبل ما تحصل مشكلة.',
  'Client files on a single office server: what happens when it dies, and the practical alternatives before it does.',
  '/ar/managed-infrastructure/', '/managed-infrastructure/',
  'شوف إدارة البنية التحتية', 'See managed infrastructure',
  'ملفات العملاء, سيرفر المكتب, نسخ احتياطي, مكتب محاماة',
  'law firm files, office server, backup, single point of failure'),
 ('email-spoofing', 'email-spoofing',
  'إزاي تعرف إن إيميل المكتب اتزوّر، وإيه اللي يمنع التزوير من الأصل: SPF وDKIM وDMARC خطوة بخطوة.',
  'How to tell your firm email was forged, and what stops it at the source: SPF, DKIM and DMARC step by step.',
  '/ar/managed-infrastructure/', '/managed-infrastructure/',
  'شوف إدارة البنية التحتية', 'See managed infrastructure',
  'تزوير إيميل, SPF, DKIM, DMARC, بريد الشركات',
  'email spoofing, SPF, DKIM, DMARC, business email'),
 ('employee-offboarding', 'employee-offboarding',
  'الموظف اللي مشي: إيه اللي لسه معاه من ملفات المكتب وإيميلاته، وقائمة تسليم تمنع التسريب بعد شهور.',
  'The employee who left: what they still hold of the firm files and mailbox, and a handover checklist that closes it.',
  '/ar/managed-it-support/', '/managed-it-support/',
  'شوف دعم IT المُدار', 'See managed IT support',
  'تسليم موظف, ملفات العملاء, صلاحيات, أمن المعلومات',
  'employee offboarding, access removal, client files, security'),
 ('client-file-retention', 'client-file-retention',
  'الاحتفاظ بملفات العملاء: مدة الاحتفاظ، ومين يقدر يفتح، وإيه المسؤولية اللي عليك، وإزاي تحذف بأمان.',
  'Keeping client files: how long to retain them, who can open them, what you are responsible for, and how to delete safely.',
  '/ar/contact/', '/contact/',
  'كلّمنا', 'Talk to us',
  'الاحتفاظ بالملفات, حذف آمن, خصوصية العملاء, مسؤولية',
  'file retention, secure deletion, client privacy, responsibility'),
 ('five-questions', 'five-questions',
  'خمس أسئلة تسألها لأي حد بيقول إنه بيعمل IT، والإجابة اللي تطمّنك والإجابة اللي تقلقك لكل سؤال.',
  'Five questions to ask anyone who says they do IT, with the answer that reassures you and the answer that should worry you.',
  '/ar/services/', '/services/',
  'شوف الخدمات', 'See the services',
  'أسئلة IT, اختيار مزود, دعم فني, استعادة النسخ',
  'questions to ask an IT provider, choosing a provider, backups'),
]

for i, (slug, folder, ar_desc, en_desc, ar_svc, en_svc, ar_lab, en_lab, ar_kw, en_kw) in enumerate(JOBS, start=13):
    stem = 'sync/articles/%02d-%s' % (i, folder)
    ba.build('ar', slug, stem + '-ar.md', ar_desc, D, AR, ar_svc, ar_lab, 'مقالات', ar_kw)
    ba.build('en', slug, stem + '-en.md', en_desc, D, EN, en_svc, en_lab, 'Insights', en_kw)
    print('built', slug)

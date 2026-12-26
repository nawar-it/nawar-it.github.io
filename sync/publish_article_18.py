#!/usr/bin/env python3
"""Publish article 18, the backup restore piece, in both languages."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_articles as ba

D = '2026-12-26'
AR = 'نُشر في ٢٦ ديسمبر ٢٠٢٦'
EN = 'Published 26 December 2026'

ba.build('en', 'the-backup-nobody-ever-restored', 'sync/articles/18-backup-restore-en.md',
         'Why a backup that runs every night can still fail the day you need it: five common failures, and a ten-minute restore test anyone can run.',
         D, EN, '/managed-infrastructure/', 'See managed infrastructure', 'Insights',
         'backup restore test, backup fails, restore verification, backup management',
         og_image='https://nawar-it.github.io/assets/articles/18-backup-restore-1-en.png')
ba.build('ar', 'the-backup-nobody-ever-restored', 'sync/articles/18-backup-restore-ar.md',
         'ليه النسخة الاحتياطية اللي بتشتغل كل ليلة ممكن تفشل في اليوم اللي تحتاجها: خمس أسباب شائعة، واختبار رجوع في عشر دقايق.',
         D, AR, '/ar/managed-infrastructure/', 'شوف إدارة البنية التحتية', 'مقالات',
         'اختبار استعادة النسخة, النسخ الاحتياطي, التحقق من النسخة, إدارة النسخ',
         og_image='https://nawar-it.github.io/assets/articles/18-backup-restore-1.png')
print('built 18')

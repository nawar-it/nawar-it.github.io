#!/usr/bin/env python3
"""One row of plain links in the footer to the directories this business is listed on.

Only a site we have actually submitted to or been listed on belongs in DIRS. The block is
rebuilt in place on every run, so adding a directory is one line here and one command.
"""
import glob, re, sys

BADGE = ('https://vpsgrade.com/wp-content/mu-plugins/vpsgrade-core/assets/badge/'
         'listed-on-vpsgrade-dark-sm.svg')

TB_BADGE = 'https://cdn.techbehemoths.com/public/static/validation/tb-verified-logo.svg'
AD_BADGE = 'https://another.directory/badges/listed-dark.svg'

# name, url, badge image, attributes the directory asks for on its own link, badge size
DIRS = [
    ('Listed on VPSchart', 'https://vpschart.com/', None, '', ''),
    ('VPSGrade', 'https://vpsgrade.com/specs-and-prices/?ref=badge', BADGE, '', ' width="120" height="40"'),
    ('TechBehemoths', 'https://techbehemoths.com/company/nawar-it-solutions', TB_BADGE,
     ' data-techbehemoths-verification', ' style="height:28px;width:auto;display:block"'),
    ('Another Directory', 'https://another.directory/tools/nawar-it-solutions', AD_BADGE, '',
     ' width="214" height="48"'),
]

LABEL = {'en': 'Find us on', 'ar': 'تلاقينا على'}
BLOCK = re.compile(r'<div class="nx-f-dirs">.*?</div>', re.S)


def item(name, url, badge, attrs='', dims='', alt=None):
    """A text link, or an image link when the directory requires its own badge."""
    if not badge:
        return '<a class="nx-f-dir" href="%s" target="_blank" rel="noopener"%s>%s</a>' % (url, attrs, name)
    alt = alt or ('Listed on %s' % name)
    # The badge keeps the directory's own alt text, at its intrinsic size so the drawing
    # is never squashed; the row centres it against the 12px text.
    box = ('background:#fff;border-radius:6px;padding:4px 7px;align-self:center;display:flex'
           if 'data-techbehemoths-verification' in attrs else 'align-self:center;display:flex')
    return ('<a class="nx-f-dir" href="%s" target="_blank" rel="noopener" title="Listed on %s"%s'
            ' style="%s">'
            '<img src="%s" alt="%s"%s loading="lazy"></a>'
            % (url, name, attrs, box, badge, alt, dims))


def block(lang):
    links = ''.join(item(name, url, badge, attrs, dims) for name, url, badge, attrs, dims in DIRS)
    return ('<div class="nx-f-dirs"><span class="nx-f-dirs-label">%s</span>%s</div>'
            % (LABEL[lang], links))


def main(root='.'):
    changed = 0
    for path in glob.glob(root + '/**/*.html', recursive=True):
        s = open(path, encoding='utf-8').read()
        if '<div class="nx-f-base">' not in s:
            continue
        lang = 'ar' if re.search(r'<html[^>]+lang="ar"', s) else 'en'
        new_block = block(lang)
        if BLOCK.search(s):
            s2 = BLOCK.sub(new_block, s, count=1)
        else:
            s2 = s.replace('<div class="nx-f-base">', new_block + '<div class="nx-f-base">', 1)
        if s2 != s:
            open(path, 'w', encoding='utf-8').write(s2)
            changed += 1
    print('footer directory row written into %d pages' % changed)


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else '.')

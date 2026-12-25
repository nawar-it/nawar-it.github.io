#!/usr/bin/env python3
"""One row of plain links in the footer to the directories this business is listed on.

Only a site we have actually submitted to or been listed on belongs in DIRS. The block is
rebuilt in place on every run, so adding a directory is one line here and one command.
"""
import glob, re, sys

DIRS = [
    ('WHTop', 'https://www.whtop.com'),
    ('VPSChart', 'https://www.vpschart.com'),
    ('VPSHostingRadar', 'https://www.vpshostingradar.com'),
]

LABEL = {'en': 'Find us on', 'ar': 'تلاقينا على'}
BLOCK = re.compile(r'<div class="nx-f-dirs">.*?</div>', re.S)


def block(lang):
    links = ''.join('<a class="nx-f-dir" href="%s" target="_blank" rel="noopener">%s</a>' % (url, name)
                    for name, url in DIRS)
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

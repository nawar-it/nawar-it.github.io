#!/usr/bin/env python3
"""The one place the page policy's image hosts are written.

Every page carries its own copy of the Content-Security-Policy meta tag, so a new host has to
go into all of them at once or the pages drift. Run this after adding a host to IMG_HOSTS.
"""
import glob, re, sys

IMG_HOSTS = [
    'https://static.cloudflareinsights.com',
    'https://nawar-account.nwarictpro.workers.dev',
    'https://vpsgrade.com',  # the VPSGrade listing badge in the footer
    'https://cdn.techbehemoths.com',  # the TechBehemoths verification badge in the footer
    'https://another.directory',  # the Another Directory badge in the footer
]

META = re.compile(r'<meta http-equiv="Content-Security-Policy" content="[^"]*">')
IMG_SRC = re.compile(r"img-src 'self' data:[^;]*;")


def meta(old):
    policy = 'img-src \'self\' data: ' + ' '.join(IMG_HOSTS) + ';'
    new, n = IMG_SRC.subn(policy, old, count=1)
    assert n == 1, old[:200]
    return new


def main(root='.'):
    changed = 0
    for path in glob.glob(root + '/**/*.html', recursive=True):
        s = open(path, encoding='utf-8').read()
        if '<meta http-equiv="Content-Security-Policy"' not in s:
            continue
        s2 = META.sub(lambda m: meta(m.group(0)), s)
        if s2 != s:
            open(path, 'w', encoding='utf-8').write(s2)
            changed += 1
    print('policy image hosts written into %d pages' % changed)


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else '.')

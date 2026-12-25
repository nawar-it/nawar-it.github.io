#!/usr/bin/env python3
"""Nothing in this repository is private.

The repository is public and every file in it is readable, including files no page links
to and robots.txt blocks: a URL is enough. This check fails the build when a file says
where the plans come from or what they cost us, and it names the directories that are
not part of the site so they can be moved out instead of published.
"""
import re
import subprocess
import sys

TEXT = ('.html', '.htm', '.md', '.json', '.txt', '.yml', '.yaml', '.py', '.js', '.css', '.xml')

PHRASES = [
    (r'\bthe supplier\b', 'names a supplier'),
    (r"supplier'?s (page|cost|price|prices|margin)", 'points at a supplier price source'),
    (r'from the supplier', 'points at a supplier as a source'),
    (r'margin on (their|the) cost', 'states the margin on supplier cost'),
    (r'wholesale (cost|price)', 'states a wholesale price'),
    (r'\bvendor (cost|price|margin)\b', 'states a vendor cost'),
    (r'\bcost price\b', 'states a cost price'),
    (r'\b(contabo|reliablesite|bluehost|hetzner|digitalocean|vultr|linode|ovh)\b', 'names a supplier'),
]

SITE_DIRS = {'ar', 'assets', 'data', 'go', 'sync', 'worker', '.github'}


def tracked():
    out = subprocess.run(['git', 'ls-files'], capture_output=True, text=True, check=True).stdout
    return [p for p in out.splitlines() if p.strip()]


def main():
    marker = 'Nothing in this repository is private'
    files = [p for p in tracked() if p.lower().endswith(TEXT)]
    problems = []
    for path in files:
        try:
            text = open(path, encoding='utf-8', errors='ignore').read()
        except OSError:
            continue
        if marker in text:
            continue
        for pattern, why in PHRASES:
            m = re.search(pattern, text, re.I)
            if m:
                problems.append('%s: %s ("%s")' % (path, why, m.group(0).strip()))
    top = {p.split('/')[0] for p in files if '/' in p}
    page_dirs = {p.split('/')[0] for p in tracked()
                 if p.endswith('/index.html') and p.count('/') <= 2}
    strays = sorted(d for d in top if d not in SITE_DIRS and d not in page_dirs)
    if problems:
        print('FAIL: something in this public repository should not be readable:')
        for p in problems:
            print('  ' + p)
        return 1
    print('checked %d text files: nothing names a supplier or a cost price' % len(files))
    if strays:
        print('not part of the site (readable by anyone with the URL, move out when you can): ' + ', '.join(strays))
    return 0


if __name__ == '__main__':
    sys.exit(main())

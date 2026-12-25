#!/usr/bin/env python3
"""Own the domain-ownership tags in the head of a page.

  sync/verifications.py           rewrite every page's tag block from data/site-verifications.json
  sync/verifications.py --check   fail if a page's block disagrees with the data file

A verification tag is a claim on a domain that a directory checks once and forgets. Keeping
them in the page by hand means nobody remembers which service a stray tag belongs to, or
whether it is still needed. They live in the data file instead, one entry each with the date
it went in and the condition for taking it out; the page carries only the block between the
markers, and the script rewrites that block whole, so deleting an entry deletes the tag.
"""
import json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = json.load(open(os.path.join(ROOT, 'data/site-verifications.json'), encoding='utf-8'))
START = '<!-- verification-tags:start -->'
END = '<!-- verification-tags:end -->'
HEAD = '</title>'


def tag(rec):
    # the exact shape the service asked for: single quotes, self-closing
    return "<meta name='%s' content='%s' />" % (rec['name'], rec['content'])


def block(records):
    lines = [START]
    for rec in records:
        lines.append(tag(rec))
    lines.append(END)
    return '\n'.join(lines) + '\n'


VERIF = re.compile(r"[ \t]*<meta name=['\"][a-z0-9-]+-verification['\"][^>]*>\n?")


def apply(html, records, rel):
    """The block is the only place a verification tag may live.

    Everything outside it is stripped, so a tag that was once typed into the page by hand
    cannot survive beside the managed copy, and deleting an entry in the data file is the
    whole removal procedure."""
    if START in html and END in html:
        head, rest = html.split(START, 1)
        _, tail = rest.split(END, 1)
    else:
        at = html.find(HEAD)
        assert at != -1, rel + ' has no <title> to anchor the block after'
        at += len(HEAD)
        head, tail = html[:at], html[at:]
    head = VERIF.sub('', head).rstrip('\n') + '\n'
    tail = VERIF.sub('', tail).lstrip('\n')
    return head + block(records) + tail


def main():
    check = '--check' in sys.argv
    bad = 0
    for rel, records in DATA['pages'].items():
        path = os.path.join(ROOT, rel)
        html = open(path, encoding='utf-8').read()
        new = apply(html, records, rel)
        if new != html:
            bad += 1
            if check:
                print('STALE %s: its verification block disagrees with data/site-verifications.json' % rel)
            else:
                open(path, 'w', encoding='utf-8').write(new)
                print('rewrote %s' % rel)
        # the block must hold exactly the tags the data file names, in order
        got = [m.group(1) for m in re.finditer(
            r"<meta name='([a-z0-9-]+)' content='[^']+' />", new)]
        want = [rec['name'] for rec in records]
        if got != want:
            bad += 1
            print('WRONG %s: the page carries %s, the data file says %s' % (rel, got, want))
    if check:
        if bad:
            print('\n%d page(s) disagree with data/site-verifications.json' % bad)
            return 1
        print('verification tags match data/site-verifications.json')
        return 0
    return 0


if __name__ == '__main__':
    sys.exit(main())

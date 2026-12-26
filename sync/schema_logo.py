#!/usr/bin/env python3
"""The logo pair every Organization in the page schema points at.

Search engines and directories want a square mark and a wide lockup, so both are declared: the
square first for avatars and knowledge panels, the lockup after it for anywhere a wide banner
fits. The edit is textual so the rest of each block keeps its bytes and its formatting.
"""
import glob, json, re, sys

BASE = 'https://nawar-it.github.io/assets/'
SQUARE = {'@type': 'ImageObject', 'url': BASE + 'logo-512.png', 'width': 512, 'height': 512}
WIDE = {'@type': 'ImageObject', 'url': BASE + 'logo-lockup.png', 'width': 1600, 'height': 271}

SCRIPT = re.compile(r'(<script type="application/ld\+json">)(.*?)(</script>)', re.S)
LOGO = re.compile(r'"logo"\s*:\s*')


def value_span(text, start):
    """End index of the JSON value that begins at or after `start`."""
    i = start
    while i < len(text) and text[i] in ' \t\r\n':
        i += 1
    if i >= len(text):
        return None
    ch = text[i]
    if ch == '"':
        j = i + 1
        while j < len(text):
            if text[j] == '\\':
                j += 2
                continue
            if text[j] == '"':
                return j + 1
            j += 1
        return None
    pairs = {'{': '}', '[': ']'}
    if ch in pairs:
        depth, j, in_str = 0, i, False
        while j < len(text):
            c = text[j]
            if in_str:
                if c == '\\':
                    j += 2
                    continue
                if c == '"':
                    in_str = False
            elif c == '"':
                in_str = True
            elif c == ch:
                depth += 1
            elif c == pairs[ch]:
                depth -= 1
                if depth == 0:
                    return j + 1
            j += 1
        return None
    m = re.compile(r'[^,}\]]*').match(text, i)
    return m.end()


def rewrite(block):
    compact = '\n' not in block.strip()
    out, last = [], 0
    for m in LOGO.finditer(block):
        if m.start() < last:
            continue
        end = value_span(block, m.end())
        if end is None:
            continue
        line_start = block.rfind('\n', 0, m.start()) + 1
        indent = re.match(r'[ \t]*', block[line_start:]).group(0)
        if compact:
            new = json.dumps([SQUARE, WIDE], ensure_ascii=False, separators=(',', ':'))
        else:
            new = json.dumps([SQUARE, WIDE], ensure_ascii=False, indent=1)
            new = ('\n' + indent).join(new.split('\n'))
        out.append(block[last:m.end()])
        out.append(new)
        last = end
    out.append(block[last:])
    return ''.join(out)


def main(root='.'):
    changed = 0
    for path in glob.glob(root + '/**/*.html', recursive=True):
        s = open(path, encoding='utf-8').read()
        if '"Organization"' not in s:
            continue
        new = SCRIPT.sub(lambda m: m.group(1) + rewrite(m.group(2)) + m.group(3), s)
        if new != s:
            open(path, 'w', encoding='utf-8').write(new)
            changed += 1
    print('logo pair written into the schema of %d pages' % changed)


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else '.')

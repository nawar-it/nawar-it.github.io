#!/usr/bin/env python3
"""Give every cell of a site-table the name of its column, so a phone can show it stacked.

The label lives in data-label on each td; the stylesheet prints it above the value below
640px. Tables with an empty header cell get no label for that column.
"""
import glob, html, re, sys

ROW = re.compile(r'<tr>(.*?)</tr>', re.S)
CELL = re.compile(r'<(th|td)([^>]*)>(.*?)</\1>', re.S)
TABLE = re.compile(r'(<table class="site-table">.*?</table>)', re.S)


def fix_table(table):
    head = re.search(r'<thead>(.*?)</thead>', table, re.S)
    if not head:
        return table
    labels = [re.sub('<[^>]+>', '', m.group(3)).strip() for m in CELL.finditer(head.group(1))]
    if not labels:
        return table

    def fix_row(m):
        row = m.group(1)
        idx = [0]

        def fix_cell(c):
            i = idx[0]; idx[0] += 1
            tag, attrs, inner = c.group(1), c.group(2), c.group(3)
            if tag != 'td' or 'data-label=' in attrs:
                return c.group(0)
            if i >= len(labels) or not labels[i]:
                return c.group(0)
            return '<td%s data-label="%s">%s</td>' % (attrs, html.escape(labels[i], quote=True), inner)

        return '<tr>' + CELL.sub(fix_cell, row) + '</tr>'

    body = re.search(r'<tbody>(.*?)</tbody>', table, re.S)
    if not body:
        return table
    new_body = ROW.sub(fix_row, body.group(1))
    return table.replace(body.group(1), new_body)


def main(paths):
    changed = 0
    for p in paths:
        s = open(p, encoding='utf-8').read()
        if 'class="site-table"' not in s:
            continue
        new = TABLE.sub(lambda m: fix_table(m.group(1)), s)
        if new != s:
            open(p, 'w', encoding='utf-8').write(new)
            changed += 1
    print('pages labelled:', changed)


if __name__ == '__main__':
    args = sys.argv[1:] or sorted(glob.glob('insights/**/*.html', recursive=True) + glob.glob('ar/insights/**/*.html', recursive=True))
    main(args)

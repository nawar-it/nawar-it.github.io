#!/usr/bin/env python3
"""The compare table header has to stay with its numbers, and it has to be readable.

On a phone the table used to lose its header row under the sticky site header, so a reader
saw two money figures and nothing saying which was the month and which the six months.
Below 700px the table now lays out as flex rows with a header that sticks under the site
header, so the labels stay in view the whole way down. Above 700px nothing changes: the
table stays a table and its header scrolls with the page.
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

CSS = """.site-compare{scrollbar-width:thin;scrollbar-color:#5b2d8e #ece8f4;overscroll-behavior-x:contain}
.site-compare::-webkit-scrollbar{height:10px}
.site-compare::-webkit-scrollbar-track{background:#ece8f4;border-radius:8px}
.site-compare::-webkit-scrollbar-thumb{background:#5b2d8e;border-radius:8px}
.site-compare-table{width:100%;min-width:0}
.site-compare-table th,.site-compare-table td{white-space:normal;padding:9px 8px}
.site-compare-table tbody th{white-space:nowrap}
.site-compare-table td.site-compare-price>span{white-space:nowrap}
.site-compare-table td.site-compare-price .site-price-local{display:block;font-size:.92em;opacity:.85;margin-top:2px;white-space:nowrap}
@media (max-width:700px){
.site-compare{overflow:visible}
.site-compare-table{display:block;width:100%}
.site-compare-table caption{display:block;width:100%;text-align:start;font-size:12px;color:#64748b;padding:0 0 8px}
.site-compare-table tbody{display:block;width:100%}
.site-compare-table thead{display:block;width:100%;position:sticky;top:var(--compare-sticky-top,135px);z-index:5;background:#f7f5fb;box-shadow:inset 0 -1px 0 #ece8f4}
.site-compare-table thead tr,.site-compare-table tbody tr{display:flex;width:100%;align-items:flex-start}
.site-compare-table thead th{flex:0 0 36%;padding:9px 5px;font-size:11.5px;background:transparent}
.site-compare-table thead th:first-child{flex:0 0 28%}
.site-compare-table tbody th{flex:0 0 28%;padding:7px 6px;font-size:12px;white-space:nowrap;display:block}
.site-compare-table tbody td{flex:0 0 36%;padding:7px 5px;font-size:11.5px;display:block;min-width:0}
.site-compare-table tbody tr{border-bottom:1px solid #ece8f4}
.site-compare-table tbody td.site-compare-price>span{white-space:normal}
.site-compare-table tbody td.site-compare-price .site-price-local{white-space:normal}
.site-compare-table th:nth-child(2),.site-compare-table td:nth-child(2),
.site-compare-table th:nth-child(3),.site-compare-table td:nth-child(3),
.site-compare-table th:nth-child(4),.site-compare-table td:nth-child(4),
.site-compare-table th:nth-child(5),.site-compare-table td:nth-child(5),
.site-compare-table th:nth-child(6),.site-compare-table td:nth-child(6),
.site-compare-table th:nth-child(7),.site-compare-table td:nth-child(7){display:none}
}
"""

JS = """/* Keep the compare-table header just below the sticky site header on a phone. */
(function () {
  var head = document.querySelector('.site-header');
  if (!head) return;
  function place() {
    var h = Math.round(head.getBoundingClientRect().height);
    document.documentElement.style.setProperty('--compare-sticky-top', h + 'px');
  }
  place();
  window.addEventListener('resize', place);
  window.addEventListener('load', place);
})();
"""

LINK = '<link rel="stylesheet" href="/assets/compare.css">'
SCRIPT = '<script src="/assets/compare-header.js" defer></script>'
PAGES = ['vps/index.html', 'ar/vps/index.html']


def main():
    problems = []
    open(os.path.join(ROOT, 'assets', 'compare.css'), 'w', encoding='utf-8').write(CSS)
    open(os.path.join(ROOT, 'assets', 'compare-header.js'), 'w', encoding='utf-8').write(JS)
    print('wrote assets/compare.css and assets/compare-header.js')

    for rel in PAGES:
        path = os.path.join(ROOT, rel)
        html = open(path, encoding='utf-8').read()
        if SCRIPT in html:
            print('script already linked:', rel)
            continue
        if LINK not in html:
            problems.append('%s: compare.css link missing' % rel)
            continue
        html = html.replace(LINK, LINK + SCRIPT, 1)
        open(path, 'w', encoding='utf-8').write(html)
        print('linked compare-header.js in', rel)

    if problems:
        for p in problems:
            print('FAIL:', p)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())

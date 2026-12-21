#!/usr/bin/env python3
"""Wire the site assistant into every page of the repo.

    python3 inject.py /path/to/nawar-it.github.io

Adds, on every *.html except the /go/ affiliate redirects:
    <link rel="stylesheet" href="/assets/chat.css">    before </head>
    <script src="/assets/chat.js" defer></script>      before </body>

Idempotent: a page that already has /assets/chat.js is left alone.
Copy assets/chat.js and assets/chat.css into the repo's assets/ folder first.
"""
import os
import sys

LINK = '<link rel="stylesheet" href="/assets/chat.css">'
SCRIPT = '<script src="/assets/chat.js" defer></script>'

root = sys.argv[1] if len(sys.argv) > 1 else "."
changed = already = skipped = 0
for dirpath, dirs, files in os.walk(root):
    dirs[:] = [d for d in dirs if d not in (".git", "_preview")]
    rel = os.path.relpath(dirpath, root)
    if rel.split(os.sep)[0] == "go":
        skipped += 1
        continue
    for name in files:
        if not name.endswith(".html"):
            continue
        path = os.path.join(dirpath, name)
        html = open(path, encoding="utf-8").read()
        if "/assets/chat.js" in html:
            already += 1
            continue
        if "</head>" in html:
            html = html.replace("</head>", LINK + "</head>", 1)
        if "</body>" in html:
            html = html.replace("</body>", SCRIPT + "</body>", 1)
        else:
            html += SCRIPT
        open(path, "w", encoding="utf-8").write(html)
        changed += 1
print("pages updated: %d, already wired: %d, /go/ dirs skipped: %d" % (changed, already, skipped))

#!/usr/bin/env python3
"""The visitor counter, written into every page's own HTML.

Why inline: the counter used to be an external script (nawar-visits .../v.js) and the
page policy's script-src does not list that host, so every page blocked it and no visit
was ever recorded. The policy already allows inline script, and a page that carries the
code cannot lose it to a proxy, an ad-blocker or a missing file.

What it records, in the shape the visits worker already reads:
  pv    a page view: path, referrer, utm
  leave the time spent on the page
  click a whatsapp / phone / email / form click

The city and the country are not sent from the page: the worker reads them off the
request itself. Nothing here blocks rendering (the code sits at the end of the body),
nothing throws (every branch is wrapped), and a visitor never sees an error when the
collector is unreachable (sendBeacon, then a keepalive fetch, both fire-and-forget).

Usage:
  python3 sync/visit_tag.py --apply   write the counter into every page, fix the policy
  python3 sync/visit_tag.py --check   exit 1 when a page is missing it
"""
import glob
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HOST = 'https://nawar-visits.nwarictpro.workers.dev'
MARK = 'data-nv-visit'

SNIPPET = (
    "<script " + MARK + ">(function(){try{"
    "var EP='" + HOST + "/e';"
    "var S=(function(){try{var s=sessionStorage.getItem('nv_sid');"
    "if(!s){s=Date.now().toString(36)+Math.random().toString(36).slice(2,10);sessionStorage.setItem('nv_sid',s);}return s;}"
    "catch(e){return Date.now().toString(36)+Math.random().toString(36).slice(2,10);}})();"
    "function send(ev){try{var b=JSON.stringify({sid:S,events:ev});"
    "if(navigator.sendBeacon){if(navigator.sendBeacon(EP,new Blob([b],{type:'text/plain;charset=UTF-8'})))return;}"
    "fetch(EP,{method:'POST',body:b,headers:{'content-type':'text/plain;charset=UTF-8'},keepalive:true}).catch(function(){});}catch(e){}}"
    "function utm(){var o={},p;try{p=new URLSearchParams(location.search);}catch(e){return o;}"
    "['utm_source','utm_medium','utm_campaign'].forEach(function(k){var v=p.get(k);if(v)o[k.replace('utm_','')]=v.slice(0,80);});return o;}"
    "var t0=Date.now(),left=false;"
    "send([{t:'pv',ts:Date.now(),path:location.pathname,ref:document.referrer||'',utm:utm()}]);"
    "function leave(){if(left)return;left=true;send([{t:'leave',ts:Date.now(),path:location.pathname,dur:Date.now()-t0}]);}"
    "addEventListener('pagehide',leave);"
    "addEventListener('visibilitychange',function(){try{if(document.visibilityState==='hidden')leave();}catch(e){}});"
    "document.addEventListener('click',function(e){try{var a=e.target&&e.target.closest?e.target.closest('a,button'):null;if(!a)return;"
    "var h=a.getAttribute('href')||'',l=a.getAttribute('data-track')||'';"
    "if(/wa\\.me|whatsapp/i.test(h))l='whatsapp';else if(/^tel:/i.test(h))l='phone';else if(/^mailto:/i.test(h))l='email';else if(!l)return;"
    "send([{t:'click',ts:Date.now(),path:location.pathname,label:l,extra:h.slice(0,200)}]);}catch(e){}},true);"
    "document.addEventListener('submit',function(e){try{var f=e.target;if(!f)return;"
    "send([{t:'click',ts:Date.now(),path:location.pathname,label:'form',extra:(f.getAttribute('action')||'').slice(0,200)}]);}catch(e){}},true);"
    "}catch(e){}})();</script>"
)

EXTERNAL = re.compile(r"<script[^>]*src=['\"]https://nawar-visits\.nwarictpro\.workers\.dev/v\.js['\"][^>]*>\s*</script>")
EXISTING = re.compile(r"<script " + MARK + r">.*?</script>", re.S)
CONNECT = re.compile(r"(connect-src[^;\"]*);")


def policy(html):
    """The page policy must allow the collector's own host on connect-src."""
    def fix(m):
        hosts = m.group(1).split()
        if HOST not in hosts:
            hosts.append(HOST)
        return ' '.join(hosts) + ';'
    return CONNECT.sub(fix, html, count=1)


def apply(html):
    html = EXTERNAL.sub('', html)
    html = policy(html)
    if MARK in html:
        return EXISTING.sub(SNIPPET, html, count=1)
    if '</body>' not in html:
        return html
    return html.replace('</body>', SNIPPET + '\n</body>', 1)


def pages(root):
    for path in sorted(glob.glob(os.path.join(root, '**', '*.html'), recursive=True)):
        yield path, os.path.relpath(path, root).replace(os.sep, '/')


def main():
    root = sys.argv[2] if len(sys.argv) > 2 else ROOT
    check = '--check' in sys.argv
    missing, unpolicy, changed = [], [], 0
    for path, rel in pages(root):
        html = open(path, encoding='utf-8').read()
        if check:
            if MARK not in html:
                missing.append(rel)
            elif HOST not in html.split('connect-src')[1].split(';')[0] if 'connect-src' in html else True:
                unpolicy.append(rel)
            continue
        new = apply(html)
        if new != html:
            open(path, 'w', encoding='utf-8').write(new)
            changed += 1
    if check:
        if missing:
            print('visitor counter (%d page(s) without it): %s' % (len(missing), ', '.join(missing[:8])))
        if unpolicy:
            print('visitor counter (%d page(s) whose policy blocks it): %s' % (len(unpolicy), ', '.join(unpolicy[:8])))
        if missing or unpolicy:
            return 1
        print('visitor counter: inline in every page and allowed by every policy')
        return 0
    print('visitor counter written into %d page(s)' % changed)
    return 0


if __name__ == '__main__':
    sys.exit(main())

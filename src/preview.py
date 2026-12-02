#!/usr/bin/env python3
"""Make a self-contained preview copy of the built site with relative links.

The live site uses root-relative links (/services/). This copy rewrites them to
relative paths that end in index.html, so it works when opened from a folder,
a ZIP or any preview host without a web server.

Usage: python3 src/build.py && python3 src/preview.py OUTPUT_DIR
"""
import os, re, shutil, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKIP = {'.git', 'src', 'node_modules'}


def rel(target, from_dir):
    path, _, frag = target.partition('#')
    path, _, query = path.partition('?')
    if path.endswith('/') or path == '':
        path = path + 'index.html'
    r = os.path.relpath(path.lstrip('/') or 'index.html', from_dir or '.')
    return r + ('#' + frag if frag else '')


def main(out):
    if os.path.exists(out):
        shutil.rmtree(out)
    for d, dirs, files in os.walk(ROOT):
        dirs[:] = [x for x in dirs if x not in SKIP and not x.startswith('.')]
        reld = os.path.relpath(d, ROOT)
        reld = '' if reld == '.' else reld
        for f in files:
            if f.startswith('.') or f in ('README.md', 'CNAME'):
                continue
            src = os.path.join(d, f)
            dst = os.path.join(out, reld, f)
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            if f.endswith('.html'):
                s = open(src, encoding='utf-8').read()
                s = re.sub(r'(href|src|poster|data-src)="(/[^"/][^"]*|/)"', lambda m: '%s="%s"' % (m.group(1), rel(m.group(2), reld)), s)
                s = s.replace('<script>document.documentElement', '<script>/* preview copy: links are relative */document.documentElement')
                open(dst, 'w', encoding='utf-8').write(s)
            elif f.endswith('.css'):
                s = open(src, encoding='utf-8').read()
                s = re.sub(r'url\((/[^)]+)\)', lambda m: 'url(%s)' % os.path.relpath(m.group(1).lstrip('/'), reld), s)
                open(dst, 'w', encoding='utf-8').write(s)
            else:
                shutil.copy2(src, dst)
    print('preview written to', out)


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, '..', 'goatfactor-preview'))

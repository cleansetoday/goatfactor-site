import re,os,sys,json,glob,html
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def words(path):
    s=open(path,encoding='utf-8').read()
    m=re.search(r'<main id="main">(.*)</main>',s,re.S);s=m.group(1) if m else s
    s=re.sub(r'<nav class="crumbs.*?</nav>','',s,flags=re.S)
    s=re.sub(r'<(script|style|video|svg|figcaption)[^>]*>.*?</\1>',' ',s,flags=re.S)
    s=re.sub(r'<[^>]+>',' ',s);s=html.unescape(s)
    return len(s.split())
pages={'/':'index.html'}
for f in glob.glob(os.path.join(ROOT,'*','index.html'))+glob.glob(os.path.join(ROOT,'*','*','index.html')):
    rel='/'+os.path.relpath(os.path.dirname(f),ROOT)+'/'
    if rel.startswith('/src') or rel.startswith('/assets'):continue
    pages[rel]=os.path.relpath(f,ROOT)
out={p:words(os.path.join(ROOT,f)) for p,f in sorted(pages.items())}
print(json.dumps(out,indent=0))
if len(sys.argv)>1: json.dump(out,open(sys.argv[1],'w'))

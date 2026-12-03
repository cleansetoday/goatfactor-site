#!/usr/bin/env python3
"""Goat Factor static site builder.

Pages live in src/pages/*.html and articles in src/insights/*.html.
Each file starts with a front-matter comment block, then the page body HTML.
Run:  python3 src/build.py    (writes the site into the repository root)
No dependencies beyond the Python 3 standard library.
"""
import html, json, os, re, glob, datetime
from hashlib import sha256
from pathlib import Path

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, 'src')
SITE = {
    'name': 'Goat Factor',
    'url': 'https://goatfactor.co',
    'tagline': 'B2B SaaS video marketing',
    # ---- Fill these in when they exist (see README). Empty means "not connected yet". ----
    'BOOKING_URL': 'https://goatfactor.zohobookings.in/507888000000030046',
    'BOOKING_EMBED': 'https://goatfactor.zohobookings.in/portal-embed#/507888000000030046',      # e.g. a Google Calendar appointment schedule or Cal.com link
    'CONTACT_EMAIL': 'play@goatfactor.co',    # e.g. hello@goatfactor.co once Zoho Mail is set up
    'FORM_ENDPOINT': 'https://api.web3forms.com/submit',    # e.g. https://api.web3forms.com/submit
    'FORM_KEY': '5b403149-dbc1-455f-b0fd-8b2dde5ad6cd',         # public access key for the form service, if it needs one
    'AUTHOR': 'Pavan Nittur',      # founder name as it should appear publicly
}
TODAY = datetime.date.today().isoformat()

LOGO = ('<svg viewBox="0 0 120 120" aria-hidden="true" focusable="false"><rect x="8" y="34" width="104" height="70" rx="20" fill="{f}"/>'
        '<path d="M50 52L80 68L50 84Z" fill="{t}" stroke="{t}" stroke-width="9" stroke-linejoin="round"/>'
        '<path d="M43 54C36 32 24 18 8 20C22 28 34 38 57 52Z" fill="#FF642D"/><path d="M53 55C52 30 44 13 27 7C42 22 51 36 68 55Z" fill="#FF642D"/>'
        '<circle cx="60" cy="64" r="3.6" fill="{f}"/></svg>')

NAV = [
    ('Services', '/services/', [
        ('/services/buyer-intelligence/', 'Buyer & Competitor Research', 'What buyers search, ask and compare'),
        ('/services/video-production/', 'SaaS Video Production', 'Demos, tutorials and comparisons'),
        ('/services/saas-youtube-marketing/', 'SaaS YouTube Marketing', 'Run your YouTube channel'),
        ('/services/organic-distribution/', 'Video SEO & Distribution', 'Google, AI search and your site'),
        ('/services/performance-intelligence/', 'Content & Conversion Tracking', 'What videos actually did'),
        ('/services/', 'All services', 'How they fit together'),
    ]),
    ('How We Work', '/how-we-work/', [
        ('/how-we-work/', 'Cue. Shoot. Play. Replay.', 'Our process'),
        ('/90-day-growth-program/', '90-day program', 'The main engagement'),
        ('/video-marketing-audit/', 'Opportunity Audit', 'Offered after a strategy call'),
    ]),
    ('Research', '/lab/', None),
    ('Insights', '/insights/', None),
    ('About', '/about/', None),
]


def parse(path):
    raw = open(path, encoding='utf-8').read()
    m = re.match(r'\s*<!--(.*?)-->(.*)', raw, re.S)
    meta, body = {}, raw
    if m:
        for line in m.group(1).strip().splitlines():
            if ':' in line:
                k, v = line.split(':', 1)
                meta[k.strip()] = v.strip()
        body = m.group(2)
    meta['_body'] = body
    meta['_file'] = path
    return meta


def esc(s):
    return html.escape(s or '', quote=True)


def load_all():
    pages = [parse(p) for p in sorted(glob.glob(os.path.join(SRC, 'pages', '*.html')))]
    arts = [parse(p) for p in sorted(glob.glob(os.path.join(SRC, 'insights', '*.html')))]
    for a in arts:
        a.setdefault('path', '/insights/%s/' % os.path.basename(a['_file'])[:-5])
        a['schema'] = 'Article'
        a['section'] = 'insights'
    arts.sort(key=lambda a: a.get('date', ''), reverse=True)
    return pages, arts


def is_noindex(p):
    if p.get('noindex') == 'true':
        return True
    if p.get('needs') == 'booking' and not SITE['BOOKING_URL']:
        return True
    if p.get('needs') == 'form' and not SITE['FORM_ENDPOINT']:
        return True
    return False


def header(cur):
    items = []
    for label, href, sub in NAV:
        active = cur.startswith(href) and href != '/'
        if sub:
            links = ''.join('<a href="%s"%s>%s<span>%s</span></a>' % (h, ' aria-current="page"' if h == cur else '', esc(t), esc(d)) for h, t, d in sub)
            items.append('<li><details><summary%s>%s</summary><div class="drop">%s</div></details></li>' % (' class="is-active"' if active else '', esc(label), links))
        else:
            items.append('<li><a href="%s"%s>%s</a></li>' % (href, ' aria-current="page"' if active else '', esc(label)))
    items.append('<li class="cta-li"><a href="/book-a-call/" data-track="cta_book_call_nav">Book a call</a></li>')
    return ('<a class="skip" href="#main">Skip to content</a><header class="site-header"><div class="wrap nav">'
            '<a class="brand" href="/" aria-label="goatfactor home">%s<span>goat<em>factor</em></span></a>'
            '<button class="menu-toggle" aria-expanded="false" aria-controls="menu">Menu</button>'
            '<nav aria-label="Main"><ul class="menu" id="menu">%s</ul></nav></div></header>') % (LOGO.format(f='#171A22', t='#fff'), ''.join(items))


def footer():
    cols = [
        ('Services', [('/services/', 'All services'), ('/services/buyer-intelligence/', 'Buyer & Competitor Research'), ('/services/video-production/', 'SaaS Video Production'), ('/services/saas-youtube-marketing/', 'SaaS YouTube Marketing'), ('/services/organic-distribution/', 'Video SEO & Distribution'), ('/services/performance-intelligence/', 'Content & Conversion Tracking')]),
        ('Engage', [('/how-we-work/', 'How we work'), ('/90-day-growth-program/', '90-day program'), ('/video-marketing-audit/', 'Opportunity Audit'), ('/book-a-call/', 'Book a strategy call'), ('/contact/', 'Contact')]),
        ('Proof', [('/lab/', 'Goat Factor Lab'), ('/insights/', 'Insights')]),
        ('Company', [('/about/', 'About'), ('/ai-info/', 'AI information'), ('/privacy-policy/', 'Privacy policy'), ('/terms/', 'Terms of use')]),
    ]
    c = ''.join('<div><h2>%s</h2><ul>%s</ul></div>' % (h, ''.join('<li><a href="%s">%s</a></li>' % (u, t) for u, t in ls)) for h, ls in cols)
    return ('<footer class="site-footer"><div class="wrap"><div class="foot-grid"><div class="foot-brand">'
            '<a class="brand" href="/" aria-label="goatfactor home">%s<span>goat<em>factor</em></span></a>'
            '<p style="margin-top:14px;max-width:34ch">B2B SaaS video marketing: YouTube, search and product videos.</p></div>%s</div>'
            '<div class="foot-bottom"><span>&copy; %d Goat Factor</span><span>B2B SaaS video marketing. Founder-led.</span></div></div></footer>') % (LOGO.format(f='#FFFFFF', t='#171A22'), c, datetime.date.today().year)


def crumbs(p, index):
    if p['path'] == '/':
        return '', None
    parts = [x for x in p['path'].strip('/').split('/') if x]
    trail, acc = [('/', 'Home')], '/'
    for x in parts:
        acc += x + '/'
        t = index.get(acc, {}).get('crumb') or index.get(acc, {}).get('nav_title') or x.replace('-', ' ').capitalize()
        trail.append((acc, t))
    lis = ''.join('<li>%s</li>' % ('<a href="%s">%s</a>' % (u, esc(t)) if i < len(trail) - 1 else '<span aria-current="page">%s</span>' % esc(t)) for i, (u, t) in enumerate(trail))
    data = {'@context': 'https://schema.org', '@type': 'BreadcrumbList', 'itemListElement': [{'@type': 'ListItem', 'position': i + 1, 'name': t, 'item': SITE['url'] + u} for i, (u, t) in enumerate(trail)]}
    return '<nav class="crumbs wrap" aria-label="Breadcrumb"><ol>%s</ol></nav>' % lis, data


VIDEOS = {}  # filled from src/videos.json


def video_tag(args):
    kv = dict(re.findall(r'(\w+)="([^"]*)"', args))
    flags = set(re.findall(r'\b(autoplay|vertical|controls)\b', re.sub(r'\w+="[^"]*"', '', args)))
    v = VIDEOS[kv['name']]
    cls = 'vid' + (' vertical' if 'vertical' in flags else '')
    attrs = 'muted playsinline loop preload="none"' if 'autoplay' in flags else 'playsinline preload="none"'
    if 'controls' in flags:
        attrs = 'playsinline preload="none" controls'
    auto = ' data-autoplay' if 'autoplay' in flags else ''
    btn = '' if 'controls' in flags else '<button class="vid-btn" type="button">Play</button>'
    cap = '<figcaption class="vid-cap">%s</figcaption>' % kv['cap'] if kv.get('cap') else ''
    track = ''
    if v.get('vtt'):
        track = '<track kind="captions" srclang="en" label="English" src="%s">' % v['vtt']
    return ('<div><figure class="%s"><video %s%s poster="%s" data-src="%s" data-name="%s" aria-label="%s" width="%d" height="%d">%s</video>%s</figure>%s</div>'
            % (cls, attrs, auto, v['poster'], v['src'], kv['name'], esc(v['title']), v['w'], v['h'], track, btn, cap))


def cards_for(paths, index, cls='g3'):
    out = []
    for u in paths:
        p = index[u]
        out.append('<article class="card link-card reveal"><p class="pill">%s</p><h3><a class="stretch" href="%s">%s</a></h3><p class="mut">%s</p><span class="more" aria-hidden="true">Read more</span></article>'
                   % (esc(p.get('kind', 'Page')), u, esc(p.get('card_title') or p.get('nav_title') or p['title']), esc(p.get('summary', ''))))
    return '<div class="grid %s">%s</div>' % (cls, ''.join(out))


def cta_band(kind='call'):
    if kind == 'audit':
        return ('<div class="cta-band reveal"><div><h2>Not sure video is worth it yet?</h2><p>Start with the audit. It tells you whether there is a real opportunity before you commit to a program.</p></div>'
                '<div class="btn-row"><a class="btn btn-primary" href="/book-a-call/" data-track="cta_book_call">Book a strategy call</a></div></div>')
    return ('<div class="cta-band reveal"><div><h2>Find out if video marketing makes sense for your SaaS.</h2><p>A 30-minute call about your product, your buyers and whether there is a real opportunity. No obligation.</p></div>'
            '<div class="btn-row"><a class="btn btn-primary" href="/book-a-call/" data-track="cta_book_call">Book a strategy call</a></div></div>')


def label_card_table(match):
    table = match[0]
    head, body = table.split('<tbody>', 1)
    headings = re.findall(r'<th>([^<]+)</th>', head)
    if not headings:
        raise ValueError('A responsive card table needs plain-text column headings')

    def label_row(row_match):
        cells = list(re.finditer(r'<td(?: [^>]*)?>(.*?)</td>', row_match[1], re.S))
        if len(cells) != len(headings):
            raise ValueError('Card table row does not match its column headings')
        row = row_match[1]
        for cell, heading in reversed(list(zip(cells, headings))):
            start, end = cell.span(1)
            row = (row[:start] + f'<span class="table-label" aria-hidden="true">{heading}</span>'
                   + f'<span class="table-value">{row[start:end]}</span>' + row[end:])
        return f'<tr role="row">{row}</tr>'

    head = head.replace('<thead>', '<thead role="rowgroup">').replace('<tr>', '<tr role="row">')
    head = head.replace('<th>', '<th scope="col" role="columnheader">')
    body = re.sub(r'<tr>(.*?)</tr>', label_row, body, flags=re.S)
    body = re.sub(r'<td(?=[ >])', '<td role="cell"', body)
    return head.replace('<table ', '<table role="table" ', 1) + '<tbody role="rowgroup">' + body


def render(p, index, arts):
    body = re.sub(r'<table class="table-cards(?: [^"]*)?">.*?</table>',
                  label_card_table, p['_body'], flags=re.S)
    body = re.sub(r'\{\{video (.*?)\}\}', lambda m: video_tag(m.group(1)), body)
    body = re.sub(r'\{\{cards (.*?)\}\}', lambda m: cards_for([x.strip() for x in m.group(1).split(',')], index), body)
    body = re.sub(r'\{\{cards2 (.*?)\}\}', lambda m: cards_for([x.strip() for x in m.group(1).split(',')], index, 'g2'), body)
    body = body.replace('{{cta}}', cta_band()).replace('{{cta_audit}}', cta_band('audit'))
    body = re.sub(r'\{\{insights (\d+)\}\}', lambda m: cards_for([a['path'] for a in arts[:int(m.group(1))]], index), body)
    body = re.sub(r'\{\{insightlist (\d+)\}\}', lambda m: '<ul class="ilist">' + ''.join('<li><a href="%s">%s</a><span>%s</span></li>' % (a['path'], a.get('card_title') or a['title'].split(' | ')[0], a.get('category','Insight')) for a in arts[:int(m.group(1))]) + '</ul>', body)
    body = body.replace('{{insights_all}}', cards_for([a['path'] for a in arts], index))
    body = body.replace('{{AUTHOR}}', esc(SITE['AUTHOR']))
    # booking block
    if SITE['BOOKING_URL']:
        book = ('<p><a class="btn btn-primary" href="%s" target="_blank" rel="noopener" data-track="booking_open">Choose a time</a></p>'
                '<div id="booking-inline" style="min-height:720px;border:1px solid #E4E5E8;border-radius:16px;overflow:hidden"></div>'
                '<script src="https://bookings.nimbuspop.com/assets/embed.js" defer></script>'
                '<script>window.addEventListener("load",function(){try{Bookings.inlineEmbed({url:%s,parent:"#booking-inline",height:"720px"});}catch(e){}});</script>') % (esc(SITE['BOOKING_URL']), json.dumps(SITE.get('BOOKING_EMBED') or SITE['BOOKING_URL']))
    else:
        book = '<div class="form-status info">Online booking is being set up and will open here shortly.%s</div>' % (
            ' In the meantime, email <a href="mailto:%s">%s</a>.' % (SITE['CONTACT_EMAIL'], SITE['CONTACT_EMAIL']) if SITE['CONTACT_EMAIL'] else '')
    body = body.replace('{{booking}}', book)
    email = '<a href="mailto:%s">%s</a>' % (SITE['CONTACT_EMAIL'], SITE['CONTACT_EMAIL']) if SITE['CONTACT_EMAIL'] else 'the <a href="/contact/">contact page</a>'
    body = body.replace('{{email}}', email)

    title = p['title'] if p['path'] == '/' else '%s | Goat Factor' % p['title']
    desc = p.get('description', '')
    url = SITE['url'] + p['path']
    nav = header(p['path'])
    cr, crdata = crumbs(p, index)
    ld = []
    org = {'@type': 'Organization', '@id': SITE['url'] + '/#org', 'name': 'Goat Factor', 'url': SITE['url'] + '/', 'logo': SITE['url'] + '/assets/img/logo.png',
           'description': 'Goat Factor is a founder-led B2B SaaS video marketing specialist: research, video production, YouTube and search distribution, and measurement.'}
    if p['path'] == '/':
        ld += [dict(org, **{'@context': 'https://schema.org'}), {'@context': 'https://schema.org', '@type': 'WebSite', 'name': 'Goat Factor', 'url': SITE['url'] + '/'}]
    sch = p.get('schema', 'WebPage')
    if sch == 'Service':
        ld.append({'@context': 'https://schema.org', '@type': 'Service', 'name': p['title'], 'description': desc, 'url': url, 'serviceType': p.get('nav_title', p['title']), 'provider': {'@id': SITE['url'] + '/#org'}})
    elif sch == 'Article':
        ld.append({'@context': 'https://schema.org', '@type': 'Article', 'headline': p['title'], 'description': desc, 'datePublished': p.get('date'), 'dateModified': p.get('updated', p.get('date')),
                   'author': {'@type': 'Person', 'name': SITE['AUTHOR'], 'url': SITE['url'] + '/about/'}, 'publisher': {'@id': SITE['url'] + '/#org'}, 'mainEntityOfPage': url, 'image': SITE['url'] + '/assets/img/og.png'})
    elif sch in ('AboutPage', 'ContactPage', 'CollectionPage'):
        ld.append({'@context': 'https://schema.org', '@type': sch, 'name': p['title'], 'url': url, 'description': desc})
    for name in re.findall(r'\{\{video name="([^"]+)"', p['_body']):
        v = VIDEOS[name]
        if v.get('schema'):
            ld.append({'@context': 'https://schema.org', '@type': 'VideoObject', 'name': v['title'], 'description': v['desc'], 'thumbnailUrl': SITE['url'] + v['poster'],
                       'contentUrl': SITE['url'] + v['src'], 'uploadDate': v['date'], 'duration': v['duration']})
    if crdata:
        ld.append(crdata)
    ld_html = ''.join('<script type="application/ld+json">%s</script>' % json.dumps(x, ensure_ascii=False) for x in ld)
    robots = '<meta name="robots" content="noindex,follow">' if is_noindex(p) else ''
    if p.get('schema') == 'Article':
        bl = ('<header class="wrap article page-hero"><p class="eyebrow">%s</p><h1>%s</h1><p class="lead">%s</p>'
              '<div class="byline"><span>By <a href="/about/">%s</a>, founder</span><span>Published %s</span>%s<span>%s min read</span></div></header>') % (
            esc(p.get('category', 'Insights')), esc(p['title']), esc(p.get('summary', '')), esc(SITE['AUTHOR']), human(p.get('date')),
            ('<span>Updated %s</span>' % human(p['updated'])) if p.get('updated') and p.get('updated') != p.get('date') else '', reading_time(body))
        rel = [a['path'] for a in arts if a['path'] != p['path']][:2]
        extra = [x.strip() for x in p.get('services', '').split(',') if x.strip()]
        body = bl + '<div class="wrap"><div class="article">' + body + '</div></div>' + \
            '<section class="section tight paper"><div class="wrap"><h2>Keep reading</h2>%s</div></section>' % cards_for(rel + extra[:1], index) + \
            '<section class="section tight"><div class="wrap">%s</div></section>' % cta_band()
    cfg = json.dumps({'formEndpoint': SITE['FORM_ENDPOINT'], 'formKey': SITE['FORM_KEY'], 'email': SITE['CONTACT_EMAIL']})
    og_title = esc(p.get('og_title') or p['title'])
    return ('<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            '<title>%s</title><meta name="description" content="%s"><link rel="canonical" href="%s">%s'
            '<meta property="og:type" content="%s"><meta property="og:site_name" content="Goat Factor"><meta property="og:title" content="%s"><meta property="og:description" content="%s">'
            '<meta property="og:url" content="%s"><meta property="og:image" content="%s/assets/img/og.png"><meta name="twitter:card" content="summary_large_image">'
            '<link rel="icon" href="/favicon.svg" type="image/svg+xml"><link rel="icon" href="/favicon.ico" sizes="32x32"><link rel="apple-touch-icon" href="/assets/img/apple-touch-icon.png">'
            '<meta name="theme-color" content="#171A22">'
            '<link rel="preload" href="/assets/fonts/outfit-latin-800-normal.woff2" as="font" type="font/woff2" crossorigin>'
            '<link rel="preload" href="/assets/fonts/open-sans-latin-400-normal.woff2" as="font" type="font/woff2" crossorigin>'
            '<link rel="preload" href="/assets/fonts/montserrat-latin-700-normal.woff2" as="font" type="font/woff2" crossorigin>'
            '<link rel="stylesheet" href="/assets/css/site.css?v=%s">'
            '<script>document.documentElement.classList.add("js");window.GF=%s</script>%s</head><body>%s%s<main id="main">%s</main>%s'
            '<script src="/assets/js/site.js?v=%s" defer></script></body></html>') % (
        esc(title), esc(desc), url, robots, 'article' if sch == 'Article' else 'website', og_title, esc(desc), url, SITE['url'], CSS_VERSION, cfg, ld_html, nav, cr, body, footer(), VERSION)


def human(d):
    try:
        return datetime.date.fromisoformat(d).strftime('%-d %B %Y')
    except Exception:
        return d or ''


def reading_time(body):
    words = len(re.sub(r'<[^>]+>', ' ', body).split())
    return max(2, round(words / 230))


CRAWL_EXCLUSIONS = ('/src/', '/privacy-policy/', '/terms/')

VERSION = TODAY.replace('-', '')
CSS_VERSION = sha256((Path(ROOT) / 'assets/css/site.css').read_bytes()).hexdigest()[:12]


def main():
    global VIDEOS
    VIDEOS = json.load(open(os.path.join(SRC, 'videos.json')))
    pages, arts = load_all()
    allp = pages + arts
    index = {p['path']: p for p in allp}
    written = []
    for p in allp:
        out = render(p, index, arts)
        if p['path'] == '/404/':
            dest = os.path.join(ROOT, '404.html')
        else:
            d = os.path.join(ROOT, p['path'].strip('/'))
            os.makedirs(d, exist_ok=True)
            dest = os.path.join(d, 'index.html')
        open(dest, 'w', encoding='utf-8').write(out)
        written.append(p)
    # redirects for moved pages (static hosting: meta refresh + canonical)
    REDIRECTS = {'/buyer-intelligence-audit/': '/video-marketing-audit/'}
    for old, new in REDIRECTS.items():
        d = os.path.join(ROOT, old.strip('/')); os.makedirs(d, exist_ok=True)
        open(os.path.join(d, 'index.html'), 'w').write('<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Moved</title><meta name="robots" content="noindex"><link rel="canonical" href="%s%s"><meta http-equiv="refresh" content="0; url=%s"></head><body><p>This page has moved to <a href="%s">%s</a>.</p></body></html>' % (SITE['url'], new, new, new, new))
    # sitemap and robots
    urls = [
        p for p in written
        if not is_noindex(p) and p['path'] != '/404/'
        and not p['path'].startswith(CRAWL_EXCLUSIONS)
    ]
    sm = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for p in urls:
        sm.append('<url><loc>%s%s</loc><lastmod>%s</lastmod></url>' % (SITE['url'], p['path'], p.get('updated') or p.get('date') or TODAY))
    sm.append('</urlset>')
    open(os.path.join(ROOT, 'sitemap.xml'), 'w').write('\n'.join(sm))
    robots = ['User-agent: *', *(f'Disallow: {path}' for path in CRAWL_EXCLUSIONS),
              '', f"Sitemap: {SITE['url']}/sitemap.xml", '']
    (Path(ROOT) / 'robots.txt').write_text('\n'.join(robots), encoding='utf-8')
    # link report data
    json.dump({p['path']: {'title': p['title'], 'noindex': is_noindex(p)} for p in written}, open(os.path.join(SRC, 'pages.json'), 'w'), indent=1)
    print('built %d pages, %d in sitemap' % (len(written), len(urls)))


if __name__ == '__main__':
    main()

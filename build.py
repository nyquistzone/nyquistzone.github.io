#!/usr/bin/env python3
"""Builds the static site from content/ into _site/.

    python3 build.py            # build
    python3 build.py --serve    # build, then preview at http://localhost:8000

Needs: jinja2, beautifulsoup4 (pip install jinja2 beautifulsoup4).
Content layout:
    content/site.json                     name, author, links, platforms
    content/series/rfsoc.json             series title, text and the ten parts
    content/pages/about.html              About page body
    content/tutorials/<slug>/meta.json    title, date, facts, attachments, ...
    content/tutorials/<slug>/body.html    the article (clean HTML)
    content/tutorials/<slug>/img/, files/ copied as-is
"""
import datetime as dt
import html
import json
import re
import shutil
import sys
import time
from pathlib import Path

from bs4 import BeautifulSoup
from jinja2 import Environment, FileSystemLoader, select_autoescape

ROOT = Path(__file__).resolve().parent
C = ROOT / 'content'
OUT = ROOT / '_site'
env = Environment(loader=FileSystemLoader(ROOT / 'templates'), autoescape=select_autoescape(['html']))
site = json.loads((C / 'site.json').read_text())
BASE = site['base_url'].rstrip('/') + '/'
PLAT = {p['id']: p['name'] for p in site['platforms']}
BUILD_ID = str(int(time.time()))
TEXT_EXT = {'.c', '.h', '.tcl', '.diff', '.py', '.m', '.v', '.sv', '.vhd', '.xdc', '.txt', '.sh', '.cpp', '.grc'}


def slugify(s):
    return re.sub(r'[^a-z0-9]+', '-', s.lower()).strip('-')[:60] or 'section'


def human(d):
    return dt.date.fromisoformat(d).strftime('%-d %B %Y')


def process_body(raw):
    """Adds heading ids and anchors, wraps tables, lazy-loads images; returns (html, toc)."""
    soup = BeautifulSoup(raw, 'html.parser')
    seen, toc = set(), []
    for h in soup.find_all(['h2', 'h3']):
        hid = h.get('id') or slugify(h.get_text())
        while hid in seen:
            hid += '-x'
        seen.add(hid)
        h['id'] = hid
        toc.append({'level': int(h.name[1]), 'id': hid, 'text': h.get_text(' ', strip=True)})
        a = soup.new_tag('a', href='#' + hid, attrs={'class': 'anchor', 'aria-label': 'Link to this section'})
        a.string = '#'
        h.append(a)
    for t in soup.find_all('table'):
        if t.parent and 'table-wrap' in (t.parent.get('class') or []):
            continue
        w = soup.new_tag('div', attrs={'class': 'table-wrap'})
        t.wrap(w)
    for img in soup.find_all('img'):
        img['loading'] = 'lazy'
        img['decoding'] = 'async'
    return str(soup), toc


INSIGHT_LABEL = {'insight': "Engineer's insight", 'pitfall': 'Common pitfall', 'industry': 'In industry',
                 'rule': 'Rule of thumb'}


def quiz_html(slug, n, qz):
    qs = ''.join(
        f'<li class="quiz-q" data-answer="{q["answer"]}"><p class="q">{q["q"]}</p><div class="opts">'
        + ''.join(f'<button type="button" class="opt" data-i="{i}"><span class="key">{"ABCDE"[i]}</span><span>{o}</span></button>'
                  for i, o in enumerate(q['options']))
        + f'</div><div class="explain" hidden>{q["explain"]}</div></li>' for q in qz['questions'])
    return (f'<section class="quiz" id="quiz-{n}" data-quiz="{slug}:{n}" data-total="{len(qz["questions"])}">'
            f'<div class="quiz-head"><span class="quiz-tag">Quiz</span><div class="quiz-title">{html.escape(qz["title"])}</div>'
            f'<span class="quiz-count">{len(qz["questions"])} questions</span></div><ol class="quiz-qs">{qs}</ol>'
            f'<div class="quiz-foot"><span class="quiz-result">Pick an answer to see the explanation.</span>'
            f'<button type="button" class="quiz-reset" hidden>Try again</button></div></section>')


def insight_html(it):
    kind = it.get('kind', 'insight')
    return (f'<aside class="insight {kind}"><div class="insight-label">{INSIGHT_LABEL[kind]}</div>'
            f'<div class="insight-title">{it["title"]}</div>{it["html"]}</aside>')


def place(soup, slug, after, frag_html):
    """Inserts frag_html at the end of the section that starts with heading id `after` ('end' = end of body)."""
    frag = BeautifulSoup(frag_html, 'html.parser')
    if after == 'end':
        soup.append(frag)
        return
    h = soup.find(id=after)
    if not h or h.name not in ('h2', 'h3'):
        sys.exit(f'{slug}/extras.json: no h2/h3 with id "{after}"')
    stop = ('h2',) if h.name == 'h2' else ('h2', 'h3')
    nxt = h.find_next(lambda t: t.name in stop)
    if nxt:
        nxt.insert_before(frag)
    else:
        soup.append(frag)


def add_extras(body, slug, extras, toc):
    """Adds insight boxes and quizzes from extras.json; returns the new body and quiz count."""
    soup = BeautifulSoup(body, 'html.parser')
    for it in extras.get('insights', []):
        place(soup, slug, it['after'], insight_html(it))
    nq = 0
    for n, qz in enumerate(extras.get('quizzes', []), 1):
        place(soup, slug, qz['after'], quiz_html(slug, n, qz))
        nq += len(qz['questions'])
        if qz['after'] == 'end':
            toc.append({'level': 2, 'id': f'quiz-{n}', 'text': qz['title']})
    return str(soup), nq


def load_tutorials():
    tuts = []
    for d in sorted((C / 'tutorials').iterdir()):
        if not (d / 'meta.json').exists():
            continue
        m = json.loads((d / 'meta.json').read_text())
        m['slug'] = d.name
        m['dir'] = d
        m['date_human'] = human(m['date'])
        m['platform_ids'] = m.get('platforms', [])
        m['platform_names'] = [PLAT[p] for p in m['platform_ids']]
        m.setdefault('thumb', m['cover'])
        for a in m.get('attachments', []):
            f = d / 'files' / a['file']
            if not f.exists():
                sys.exit(f'{d.name}: attachment missing: files/{a["file"]}')
            if f.suffix.lower() in TEXT_EXT and f.stat().st_size < 80_000:
                a['preview'] = f.read_text(errors='replace')
        ex = d / 'extras.json'
        m['extras'] = json.loads(ex.read_text()) if ex.exists() else {}
        m['quiz_count'] = sum(len(q['questions']) for q in m['extras'].get('quizzes', []))
        tuts.append(m)
    tuts.sort(key=lambda t: t['date'], reverse=True)
    return tuts


def jsonld(t):
    return json.dumps({
        '@context': 'https://schema.org', '@type': 'TechArticle', 'headline': t['title'],
        'description': t['summary'], 'datePublished': t['date'], 'author': {'@type': 'Person', 'name': site['author']},
        'image': BASE + f'tutorials/{t["slug"]}/{t["cover"]}', 'url': BASE + f'tutorials/{t["slug"]}/',
        'proficiencyLevel': t.get('difficulty', ''),
    }, ensure_ascii=False)


def page(rel, url_path, title, description, image=None, og_type='website', og_title=None):
    return {'title': title, 'description': description, 'url': BASE + url_path,
            'image': image or BASE + site['default_image'], 'og_type': og_type, 'og_title': og_title}


def write(rel, template, **ctx):
    depth = rel.count('/')
    ctx.setdefault('root', '../' * depth)
    out = OUT / rel
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(env.get_template(template).render(site=site, year=dt.date.today().year, build_id=BUILD_ID, **ctx))


def build():
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir()
    shutil.copytree(ROOT / 'static', OUT / 'assets')
    tuts = load_tutorials()
    series = json.loads((C / 'series' / 'rfsoc.json').read_text())
    by_slug = {t['slug']: t for t in tuts}
    for p in series['parts']:
        if p.get('slug') and p['slug'] not in by_slug:
            sys.exit(f'series part points at a missing tutorial: {p["slug"]}')
    used = sorted({p for t in tuts for p in t['platform_ids']}, key=lambda p: list(PLAT).index(p))
    platforms = [{'id': p, 'name': PLAT[p]} for p in used]

    write('index.html', 'index.html', nav='tutorials', tutorials=tuts, platforms=platforms, series=series,
          quiz_total=sum(t['quiz_count'] for t in tuts),
          page=page('index.html', '', f'{site["brand"]} · FPGA & RFSoC tutorials', site['tagline']))

    for t in tuts:
        body, toc = process_body((t['dir'] / 'body.html').read_text())
        if t['extras']:
            body, _ = add_extras(body, t['slug'], t['extras'], toc)
        if t.get('attachments') or t.get('repos'):
            toc.append({'level': 2, 'id': 'code', 'text': 'Code and files'})
        prev = nxt = None
        if t.get('series'):
            parts = series['parts']
            i = t['series']['part'] - 1
            prev = parts[i - 1] if i > 0 else None
            nxt = parts[i + 1] if i + 1 < len(parts) else None
        t['jsonld'] = jsonld(t)
        dest = f'tutorials/{t["slug"]}/'
        for sub in ('img', 'files'):
            if (t['dir'] / sub).exists():
                shutil.copytree(t['dir'] / sub, OUT / dest / sub)
        write(dest + 'index.html', 'tutorial.html', t=t, body=body, toc=toc, series=series, prev=prev, next=nxt,
              page=page(dest, dest, f'{t["title"]} · {site["brand"]}', t['summary'],
                        image=BASE + dest + t['cover'], og_type='article', og_title=t['title']))

    series_parts = [by_slug[p['slug']] for p in series['parts'] if p.get('slug')]
    write('series/rfsoc/index.html', 'series.html', nav='series', series=series, parts=series_parts,
          page=page('series/rfsoc/', 'series/rfsoc/', f'{series["title"]} · {site["brand"]}', series['lead']))
    write('about/index.html', 'page.html', nav='about', heading='About', body=(C / 'pages' / 'about.html').read_text(),
          page=page('about/', 'about/', f'About · {site["brand"]}', site['author_blurb']))
    write('404.html', 'page.html', root='/', heading='Page not found',
          body='<p>That page doesn\'t exist. <a href="/">Go to the tutorials</a>.</p>',
          page=page('404.html', '404.html', 'Page not found', 'Page not found'))

    # sitemap, robots, feed
    urls = ['', 'series/rfsoc/', 'about/'] + [f'tutorials/{t["slug"]}/' for t in tuts]
    (OUT / 'sitemap.xml').write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
                                     + ''.join(f'  <url><loc>{BASE}{u}</loc></url>\n' for u in urls) + '</urlset>\n')
    (OUT / 'robots.txt').write_text(f'User-agent: *\nAllow: /\nSitemap: {BASE}sitemap.xml\n')
    entries = ''.join(
        f'<entry><title>{html.escape(t["title"])}</title><link href="{BASE}tutorials/{t["slug"]}/"/>'
        f'<id>{BASE}tutorials/{t["slug"]}/</id><updated>{t["date"]}T00:00:00Z</updated>'
        f'<summary>{html.escape(t["summary"])}</summary></entry>\n' for t in tuts)
    (OUT / 'feed.xml').write_text(
        f'<?xml version="1.0" encoding="utf-8"?>\n<feed xmlns="http://www.w3.org/2005/Atom"><title>{html.escape(site["name"])}</title>'
        f'<link href="{BASE}"/><id>{BASE}</id><updated>{tuts[0]["date"]}T00:00:00Z</updated>'
        f'<author><name>{html.escape(site["author"])}</name></author>\n{entries}</feed>\n')
    (OUT / '.nojekyll').write_text('')
    print(f'built {len(tuts)} tutorials -> {OUT}')


if __name__ == '__main__':
    build()
    if '--serve' in sys.argv:
        import functools
        import http.server
        h = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(OUT))
        print('preview: http://localhost:8000  (Ctrl+C to stop)')
        http.server.ThreadingHTTPServer(('127.0.0.1', 8000), h).serve_forever()

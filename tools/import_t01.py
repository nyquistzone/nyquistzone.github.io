#!/usr/bin/env python3
"""Imports a tutorial of the RFSoC series (hackster-series/Txx-...) into content/tutorials/<slug>/.

    python3 tools/import_t01.py <path to hackster-series/T01-first-tone> rfsoc-part-1-first-tone

Reads source/<name>.html (the PDF master), source/hackster.json and the generated hackster/attachments/,
and writes body.html, meta.json, img/ and files/. Re-run it whenever the tutorial changes.
"""
import json
import re
import shutil
import sys
from pathlib import Path

from bs4 import BeautifulSoup, Comment

T = Path(sys.argv[1]).resolve()
SLUG = sys.argv[2]
SERIES_PART = int(re.match(r'T(\d+)', T.name).group(1))
OUT = Path(__file__).resolve().parent.parent / 'content' / 'tutorials' / SLUG
if OUT.exists():
    shutil.rmtree(OUT)
(OUT / 'img').mkdir(parents=True)
(OUT / 'files').mkdir()

src = T / 'source' / f'{T.name}.html'
meta_h = json.loads((T / 'source' / 'hackster.json').read_text())
soup = BeautifulSoup(src.read_text(encoding='utf-8'), 'html.parser')
wrap = soup.select_one('div.wrap')

# ---------------------------------------------------------------- cover -> metadata
cover = wrap.select_one('section.cover')
facts = []
for d in cover.select('.meta div'):
    k = d.find('b').get_text(strip=True)
    d.find('b').decompose()
    facts.append([k, d.get_text(' ', strip=True)])
subtitle = cover.select_one('.sub').get_text(' ', strip=True)
roadmap = cover.find('img')['src']
cover.decompose()
for x in wrap.select('nav.toc, span.src, .endmark'):
    x.decompose()
for c in wrap.find_all(string=lambda s: isinstance(s, Comment)):
    c.extract()
for tr in wrap.find_all('tr'):                      # PDF-only conventions (placeholder boxes)
    if 'placeholder' in tr.get_text():
        tr.decompose()


def asset_png(rel):
    """../assets/diagrams/F05.svg -> copy the PNG twin into img/ and return its new path."""
    p = (T / 'source' / rel).resolve()
    png = p.with_suffix('.png')
    if not png.exists():
        sys.exit(f'no PNG for {rel}')
    shutil.copy(png, OUT / 'img' / png.name)
    return f'img/{png.name}'


# ---------------------------------------------------------------- numbering, figures, screenshots
labels = {}
n = 0
for fig in wrap.find_all('figure'):
    img = fig.find('img')
    img['src'] = asset_png(img['src'])
    cap = fig.find('figcaption')
    if cap:
        n += 1
        b = soup.new_tag('b'); b.string = f'Figure {n}.'
        cap.insert(0, ' '); cap.insert(0, b)
        if fig.get('id'):
            labels[fig['id']] = f'Figure {n}'
n = 0
for tb in wrap.find_all('table'):
    cap = tb.find('caption')
    if cap:
        n += 1
        b = soup.new_tag('b'); b.string = f'Table {n}.'
        cap.insert(0, ' '); cap.insert(0, b)
        if tb.get('id'):
            labels[tb['id']] = f'Table {n}'
for k, el in enumerate(wrap.select('div.shot[data-file]'), 1):
    sid = f'S{k:02d}'
    f = el['data-file']
    shutil.copy(T / 'assets' / 'screenshots' / f, OUT / 'img' / f)
    title = el.select_one('.title')
    fig = soup.new_tag('figure', attrs={'class': 'shot', 'id': f'shot-{sid}'})
    img = soup.new_tag('img', src=f'img/{f}', alt=title.get_text(' ', strip=True))
    cap = soup.new_tag('figcaption')
    b = soup.new_tag('b'); b.string = f'Screenshot {sid}.'
    cap.append(b); cap.append(' ')
    for c in list(title.contents):
        cap.append(c)
    fig.append(img); fig.append(cap)
    el.replace_with(fig)
for a in wrap.select('a.xref'):
    key = a['href'][1:]
    if key not in labels:
        sys.exit(f'unresolved cross-reference #{key}')
    a.string = labels[key]
    del a['class']

# the series roadmap (on the PDF cover) opens the article
fig = soup.new_tag('figure', attrs={'class': 'wide'})
fig.append(soup.new_tag('img', src=asset_png(roadmap), alt='Series roadmap'))
cap = soup.new_tag('figcaption'); cap.string = meta_h.get('intro_caption', '')
fig.append(cap)
wrap.insert(0, fig)

for ans in wrap.select('div.answers'):
    d = soup.new_tag('details', attrs={'class': 'answers'})
    s = soup.new_tag('summary'); s.string = 'Show answers'
    lab = ans.find('b')
    if lab and lab.get_text(strip=True).lower().startswith('answers'):
        lab.decompose()
    d.append(s)
    for c in list(ans.contents):
        d.append(c)
    ans.replace_with(d)

leftover = [i['src'] for i in wrap.find_all('img') if not i['src'].startswith('img/')]
if leftover:
    sys.exit(f'unconverted images: {leftover}')
body = ''.join(str(c) for c in wrap.contents).strip()
(OUT / 'body.html').write_text(body + '\n', encoding='utf-8')

# ---------------------------------------------------------------- files and metadata
shutil.copy(T / 'assets' / 'cover' / f'{T.name.split("-")[0]}-cover.png', OUT / 'img' / 'cover.png')
pdf = T / f'{T.name}.pdf'
shutil.copy(pdf, OUT / 'files' / pdf.name)
att = []
for c in meta_h['code']:
    shutil.copy(T / 'hackster' / 'attachments' / c['file'], OUT / 'files' / c['file'])
    att.append({'file': c['file'], 'note': re.sub(r';\s*also embed.*$', '.', c['note'])})
title = meta_h['title'].split(':', 1)[1].strip() if ':' in meta_h['title'] else meta_h['title']
meta = {
    'title': title.replace(' DAC', ' RF-DAC') if 'RF-DAC' not in title else title,
    'subtitle': subtitle,
    'summary': meta_h['pitch'],
    'date': meta_h.get('date', '2026-12-16'),
    'series': {'id': 'rfsoc', 'part': SERIES_PART},
    'difficulty': meta_h['difficulty'],
    'duration': meta_h['duration'],
    'platforms': ['rfsoc'],
    'cover': 'img/cover.png',
    'facts': facts,
    'pdf': f'files/{pdf.name}',
    'hackster_url': meta_h.get('hackster_url', ''),
    'attachments': att,
    'things': [
        {'name': 'Hardware', 'items': [f'{h["name"]} × {h["qty"]}' for h in meta_h['hardware']]},
        {'name': 'Software', 'items': meta_h['software']},
    ],
}
(OUT / 'meta.json').write_text(json.dumps(meta, indent=2, ensure_ascii=False) + '\n')
print(f'{SLUG}: {len(list((OUT / "img").iterdir()))} images, {len(att)} attachments, body {len(body) // 1024} KB')

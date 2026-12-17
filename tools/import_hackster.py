#!/usr/bin/env python3
"""Imports a Hackster.io project, saved from the browser, into content/tutorials/<slug>/.

Hackster blocks scripted downloads of its pages, so save each project in the
browser first (Ctrl+S, "Webpage, Complete"), then run:

    python3 tools/import_hackster.py "<saved page>.html" <slug> --platforms adrv9009,gnuradio

Optional: --date YYYY-MM-DD, --difficulty, --duration (used when the page doesn't
show them), --title (to shorten the Hackster title for the site), --files DIR
(original code files: Hackster's code preview stops after 1000 lines).

Pictures are downloaded from Hackster's image CDN at full size; code files come
from the page's Code section; schematics and other attachments are downloaded.
"""
import argparse
import html
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path
from urllib.parse import urlparse, unquote

from bs4 import BeautifulSoup, Comment, NavigableString

ROOT = Path(__file__).resolve().parent.parent
KEEP_INLINE = {'a', 'strong', 'b', 'em', 'i', 'code', 'br', 'sub', 'sup', 'u', 's', 'kbd'}
IMG_EXT = {'.png', '.jpg', '.jpeg', '.gif', '.webp', '.svg'}
MONTHS = 'January|February|March|April|May|June|July|August|September|October|November|December'
MON = {m: i + 1 for i, m in enumerate(MONTHS.split('|'))}

ap = argparse.ArgumentParser()
ap.add_argument('page')
ap.add_argument('slug')
ap.add_argument('--platforms', required=True, help='comma-separated ids from content/site.json')
ap.add_argument('--date')
ap.add_argument('--difficulty')
ap.add_argument('--duration')
ap.add_argument('--title')
ap.add_argument('--files', help='folder of original code files; these replace the (truncated) page previews')
args = ap.parse_args()

site = json.loads((ROOT / 'content' / 'site.json').read_text())
known = {p['id'] for p in site['platforms']}
platforms = [p.strip() for p in args.platforms.split(',') if p.strip()]
for p in platforms:
    if p not in known:
        sys.exit(f'unknown platform "{p}"; add it to content/site.json first (known: {", ".join(sorted(known))})')

soup = BeautifulSoup(Path(args.page).read_text(encoding='utf-8', errors='replace'), 'html.parser')
OUT = ROOT / 'content' / 'tutorials' / args.slug
if OUT.exists():
    shutil.rmtree(OUT)
(OUT / 'img').mkdir(parents=True)
(OUT / 'files').mkdir()
warnings = []


def fetch(url, dest):
    """Downloads url to dest; returns dest (with its real extension) or None."""
    url = html.unescape(url)
    r = subprocess.run(['curl', '-sSLf', '--http1.1', '--retry', '4', '--retry-all-errors', '--max-time', '90', '-A', 'Mozilla/5.0', '-o', str(dest), url],
                       capture_output=True, text=True)
    if r.returncode or not dest.exists() or dest.stat().st_size == 0:
        warnings.append(f'download failed: {url} ({r.stderr.strip()[:80]})')
        return None
    if dest.suffix.lower() not in IMG_EXT and dest.suffix.lower() != '.pdf':
        kind = subprocess.run(['file', '-b', '--mime-type', str(dest)], capture_output=True, text=True).stdout.strip()
        ext = {'image/png': '.png', 'image/jpeg': '.jpg', 'image/gif': '.gif', 'image/webp': '.webp'}.get(kind)
        if ext:
            dest = dest.rename(dest.with_suffix(ext))
    return dest


def url_ext(url):
    return Path(unquote(urlparse(html.unescape(url)).path)).suffix.lower()


def text(el):
    return re.sub(r'\s+', ' ', el.get_text(' ', strip=True)).strip() if el else ''


# ---------------------------------------------------------------- header
title = args.title or text(soup.select_one('h1[itemprop=name]'))
pitch = text(soup.select_one('p[itemprop=description]'))
canon = soup.find('link', rel='canonical')
og_url = soup.find('meta', property='og:url')
hackster_url = (canon and canon.get('href')) or (og_url and og_url.get('content')) or ''
hackster_url = hackster_url.split('?')[0]
if not title:
    sys.exit('no project title found: is this a saved Hackster project page?')

story_root = soup.select_one('#story') or soup
head_text = ''
for el in soup.select_one('h1[itemprop=name]').find_all_next(string=True):
    if el.find_parent(id='description') or el.find_parent(id='story'):
        break
    if isinstance(el, Comment) or el.parent.name in ('script', 'style'):
        continue
    head_text += ' ' + el.strip()
whole = soup.get_text(' ')

difficulty = args.difficulty
if not difficulty:
    m = re.search(r'\b(Beginner|Intermediate|Advanced)\b', head_text)
    difficulty = m.group(1) if m else ''
duration = args.duration
if not duration:
    m = re.search(r'\b(\d+(?:\.\d+)?\s*(?:minutes?|hours?|days?))\b', head_text)
    duration = m.group(1) if m else ''
date = args.date
if not date:
    for sel, attr in (('meta[property="article:published_time"]', 'content'), ('[itemprop=datePublished]', 'content'),
                      ('[itemprop=datePublished]', 'datetime'), ('time[datetime]', 'datetime')):
        el = soup.select_one(sel)
        if el and el.get(attr):
            date = el[attr][:10]
            break
if not date:
    m = re.search(rf'\b({MONTHS})\s+(\d{{1,2}}),\s+(\d{{4}})', head_text)
    if m:
        date = f'{m.group(3)}-{MON[m.group(1)]:02d}-{int(m.group(2)):02d}'
if not date:
    sys.exit('publication date not found on the page; pass --date YYYY-MM-DD')

# ---------------------------------------------------------------- cover
cover = 'img/cover.png'
og = soup.find('meta', property='og:image')
if og and og.get('content'):
    url = re.sub(r'[?].*$', '', html.unescape(og['content'])) + '?auto=compress&w=1600&fm=jpg'
    got = fetch(url, OUT / 'img' / 'cover.jpg')
    if got:
        cover = 'img/' + got.name

# ---------------------------------------------------------------- things used
things = []
tbl = soup.select_one('#things table.project-parts-table')
if tbl:
    for tr in tbl.find_all('tr', recursive=False) or tbl.select(':scope > tbody > tr'):
        if 'head' in (tr.get('class') or []):
            things.append({'name': text(tr), 'items': []})
            continue
        tds = tr.find_all('td', recursive=False)
        if len(tds) < 2 or not things:
            continue
        name = text(tds[1])
        qty = tr.select_one('td.quantity')
        if name:
            things[-1]['items'].append(name + (f' × {text(qty)}' if qty and text(qty) else ''))
    things = [g for g in things if g['items']]

# ---------------------------------------------------------------- story
fig_no = 0


def clean_inline(el):
    """Returns the inner HTML of el with only simple inline tags kept."""
    for c in el.find_all(string=lambda s: isinstance(s, Comment)):
        c.extract()
    for t in el.find_all(True):
        if t.name in KEEP_INLINE:
            href = t.get('href') if t.name == 'a' else None
            t.attrs = {}
            if href:
                t['href'] = href
                if href.startswith('http'):
                    t['rel'] = 'noopener'
        elif t.name in ('ul', 'ol', 'li', 'p'):
            t.attrs = {}
        else:
            t.unwrap()
    return ''.join(str(c) for c in el.contents).strip()


def carousel(script):
    global fig_no
    raw = script.string or ''
    raw = raw.strip()
    if raw.startswith('<!--'):
        raw = raw[4:-3]
    out = []
    for im in json.loads(raw).get('images', []):
        url = im['image_urls'].get('lightbox_url') or im['image_urls'].get('headline_url')
        fig_no += 1
        ext = url_ext(url) if url_ext(url) in IMG_EXT else '.png'
        got = fetch(url, OUT / 'img' / f'fig-{fig_no:02d}{ext}')
        if not got:
            continue
        cap = (im.get('caption') or '').strip()
        alt = html.escape(cap or f'Figure {fig_no}', quote=True)
        out.append(f'<figure><img src="img/{got.name}" alt="{alt}">'
                   + (f'<figcaption>{html.escape(cap)}</figcaption>' if cap else '') + '</figure>')
    return '\n'.join(out)


def node(el):
    if isinstance(el, NavigableString):
        s = str(el).strip()
        return f'<p>{html.escape(s)}</p>' if s and not isinstance(el, Comment) else ''
    name = el.name
    if name == 'script':
        return carousel(el) if el.get('data-hypernova-key') == 'ImageCarousel' else ''
    if name in ('h1', 'h2', 'h3', 'h4', 'h5'):
        level = {'h1': 2, 'h2': 2, 'h3': 2, 'h4': 3, 'h5': 3}[name]
        t = text(el)
        return f'<h{level}>{html.escape(t)}</h{level}>' if t else ''
    if name == 'p':
        inner = clean_inline(el)
        return f'<p>{inner}</p>' if el.get_text(strip=True) or el.find('img') else ''
    if name in ('ul', 'ol'):
        for li in el.find_all('li'):
            li.attrs = {}
        return f'<{name}>{clean_inline(el)}</{name}>'
    if name == 'blockquote':
        return f'<blockquote>{clean_inline(el)}</blockquote>'
    if name == 'pre':
        for br in el.find_all('br'):
            br.replace_with('\n')
        return f'<pre><code>{html.escape(el.get_text())}</code></pre>'
    if name == 'table':
        for t in el.find_all(True):
            t.attrs = {k: v for k, v in t.attrs.items() if k in ('colspan', 'rowspan')}
        el.attrs = {}
        return str(el)
    if name == 'div':
        if el.get('data-hypernova-key') == 'ImageCarousel':
            return ''  # rendered from its JSON <script>
        frame = el.find('iframe')
        if frame and frame.get('src'):
            src = html.unescape(frame['src'])
            if src.startswith('//'):
                src = 'https:' + src
            return f'<iframe src="{html.escape(src, quote=True)}" loading="lazy" allowfullscreen></iframe>'
        inner = ''.join(node(c) for c in el.children)
        if not inner.strip() and el.get_text(strip=True):
            warnings.append(f'dropped block: {str(el)[:120]}')
        return inner
    if name == 'figure':
        # Hackster video embeds: <figure class="youtube"><div data-html="<iframe src=...>">
        src = ''
        frame = el.find('iframe')
        if frame:
            src = frame.get('src', '')
        else:
            holder = el.find(attrs={'data-html': True})
            m = re.search(r'src="([^"]+)"', html.unescape(holder['data-html'])) if holder else None
            src = m.group(1) if m else ''
        cap = text(el.find('figcaption'))
        if src:
            src = 'https:' + src if src.startswith('//') else src
            return (f'<figure class="video"><iframe src="{html.escape(src, quote=True)}" title="{html.escape(cap or "Video", quote=True)}" '
                    f'loading="lazy" allowfullscreen></iframe>' + (f'<figcaption>{html.escape(cap)}</figcaption>' if cap else '') + '</figure>')
        img = el.find('img')
        if img and img.get('src', '').startswith('http'):
            global fig_no
            fig_no += 1
            ext = url_ext(img['src']) if url_ext(img['src']) in IMG_EXT else '.png'
            got = fetch(img['src'], OUT / 'img' / f'fig-{fig_no:02d}{ext}')
            if got:
                return f'<figure><img src="img/{got.name}" alt="{html.escape(cap, quote=True)}">' + (
                    f'<figcaption>{html.escape(cap)}</figcaption>' if cap else '') + '</figure>'
        warnings.append(f'figure without video or image: {cap or str(el)[:80]}')
        return ''
    if name == 'hr':
        return '<hr>'
    if el.get_text(strip=True):
        warnings.append(f'unknown <{name}> kept as text: {text(el)[:80]}')
        return f'<p>{html.escape(text(el))}</p>'
    return ''


story = soup.select_one('[itemprop=text]')
if not story:
    sys.exit('story section not found')
body = '\n'.join(x for x in (node(c) for c in story.children) if x)

# ---------------------------------------------------------------- schematics, CAD, code
schematics, attachments, repos = [], [], []
used_names = set()


def unique(name):
    base, ext, n = Path(name).stem, Path(name).suffix, 2
    while name in used_names:
        name = f'{base}-{n}{ext}'
        n += 1
    used_names.add(name)
    return name


for sec_id in ('schematics', 'cad'):
    for att in soup.select(f'#{sec_id} .project-attachment'):
        t = text(att.select_one('h3')) or sec_id.title()
        dl = att.select_one('a[href*="/uploads/"], a[title=Download]')
        url = dl['href'] if dl else ''
        img = att.select_one('img')
        if not url and img:
            url = img.get('src', '')
        if not url.startswith('http'):
            frame = att.find('iframe')
            if frame and 'github' in frame.get('src', ''):
                repos.append({'title': t, 'url': frame['src']})
            else:
                warnings.append(f'{sec_id}: no downloadable file for "{t}"')
            continue
        fname = unique(re.sub(r'_[A-Za-z0-9]{10}(?=\.)', '', Path(unquote(urlparse(url).path)).name))
        if url_ext(url) in IMG_EXT:
            got = fetch(url, OUT / 'img' / f'schematic-{len(schematics) + 1}{url_ext(url)}')
            if got:
                schematics.append({'title': t, 'file': 'img/' + got.name})
        else:
            got = fetch(url, OUT / 'files' / fname)
            if got:
                attachments.append({'file': got.name, 'note': t})

for pane in soup.select('#code .preview-pane'):
    fname = text(pane.select_one('.title h3')) or text(pane.select_one('h3'))
    lang = text(pane.select_one('.title .hckui__typography__pebble'))
    pre = pane.select_one('pre')
    if not fname or not pre:
        continue
    safe = unique(re.sub(r'[^\w.+-]+', '_', fname))
    orig = Path(args.files) / fname if args.files else None
    if orig and orig.is_file():
        shutil.copy(orig, OUT / 'files' / safe)
    else:
        code = pre.get_text()
        (OUT / 'files' / safe).write_text(code, encoding='utf-8')
        if code.rstrip().splitlines()[-1:] == ['...'] or len(code.splitlines()) >= 1000:
            warnings.append(f'code file {fname} looks truncated by Hackster; rerun with --files <folder holding it>')
    attachments.append({'file': safe, 'note': lang or 'Source file'})
for a in soup.select('#code a[href*="github.com"], #code a[href*="gitlab.com"]'):
    url = a['href'].split('?')[0]
    if url not in {r['url'] for r in repos}:
        repos.append({'title': text(a) or url, 'url': url})
for att in soup.select('#code .project-attachment'):
    if att.select_one('.preview-pane'):
        continue
    dl = att.select_one('a[title=Download]')
    if dl and dl.get('href', '').startswith('http') and 'code_files' not in dl['href']:
        got = fetch(dl['href'], OUT / 'files' / unique(Path(unquote(urlparse(dl['href']).path)).name))
        if got:
            attachments.append({'file': got.name, 'note': text(att.select_one('h3')) or 'Download'})

# ---------------------------------------------------------------- write
facts = []
if difficulty:
    facts.append(['Level', difficulty])
if duration:
    facts.append(['Time', duration])
hw = next((g['items'] for g in things if 'hardware' in g['name'].lower()), [])
if hw:
    facts.append(['Hardware', ' · '.join(re.sub(r' × \d+$', '', h) for h in hw[:3])])
meta = {
    'title': title, 'summary': pitch or title, 'date': date,
    'difficulty': difficulty, 'duration': duration, 'platforms': platforms,
    'cover': cover, 'facts': facts, 'hackster_url': hackster_url,
    'things': things, 'schematics': schematics, 'attachments': attachments, 'repos': repos,
}
(OUT / 'meta.json').write_text(json.dumps(meta, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
sys.path.insert(0, str(Path(__file__).resolve().parent))
from normalize import normalize  # same headings, boxes, captions and spacing as every other tutorial
(OUT / 'body.html').write_text(normalize(args.slug, body) + '\n', encoding='utf-8')

print(f'{args.slug}: "{title}" ({date}, {difficulty or "?"}, {duration or "?"})')
print(f'  {fig_no} figures, {len(schematics)} schematics, {len(attachments)} files, {len(repos)} repos, '
      f'{len(things)} thing groups, body {len(body) // 1024} KB')
for w in warnings:
    print('  WARN', w)

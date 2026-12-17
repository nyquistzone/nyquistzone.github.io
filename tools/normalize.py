#!/usr/bin/env python3
"""Gives every tutorial body the same structure and formatting as the RFSoC series.

    python3 tools/normalize.py            # all tutorials except the RFSoC series
    python3 tools/normalize.py <slug>...  # selected tutorials

Rules for every tutorial:
  - h2 = main section (underlined), h3 = sub-section, h4 = minor step; "Step N"
    headings get the level in SPEC (default h3), "N.M ..." lines become h4
  - no emoji; no trailing colons in headings; broken bold/italic repaired
  - "Note:", "Tip:", "Important:" paragraphs become the same boxes Part 1 uses
  - captions read "<b>Figure N.</b> text"; stray code-language labels removed
SPEC adds what can't be detected reliably: which bold lines are headings, renames,
and a few text fixes. Safe to run again on already-normalised bodies.
"""
import html
import re
import sys
from pathlib import Path

from bs4 import BeautifulSoup, NavigableString

ROOT = Path(__file__).resolve().parent.parent
EMOJI = re.compile('[\U0001F000-\U0001FAFF☀-➿⬀-⯿⏩-⏺⌚⌛️‍⃣]')
INLINE = ('strong', 'b', 'em', 'i', 'code')
BLOCK = {'p', 'div', 'ul', 'ol', 'li', 'pre', 'figure', 'table', 'blockquote', 'br', 'h2', 'h3', 'h4'}
NOTE = re.compile(r'^[\s*!]*(very important|important tip|important|pro tip|top tips|tip|note|warning)\s*:\s*', re.I)
NOTE_KIND = {'very important': 'warn', 'important tip': 'warn', 'important': 'warn', 'warning': 'warn',
             'pro tip': 'tip', 'top tips': 'tip', 'tip': 'tip', 'note': 'note'}
LABEL = {'warn': 'Important', 'tip': 'Tip', 'note': 'Note'}

# Spelling and grammar slips in the original text (prose, captions and alt text only, never code).
# '~' marks a pattern that brings its own boundaries
TYPOS = [(re.compile(a[1:] if a[0] == '~' else r'\b' + a + r'\b'), b) for a, b in [
    ('Conact', 'Concat'), ('Confgure', 'Configure'), ('Genertor', 'Generator'), ('Initalization', 'Initialization'),
    ('Microwve', 'Microwave'), ('Ouput', 'Output'), ('acheive', 'achieve'), ('frequnecy', 'frequency'),
    ('fromat', 'format'), ('parallell', 'parallel'), ('paramters', 'parameters'), ('Paramters', 'Parameters'),
    ('talsie', 'talise'), ('trasnmit', 'transmit'), ('vaildate', 'validate'), ('gneric', 'generic'),
    ('soit isme', 'some'), ('tutotrial', 'tutorial'), ('succesfully', 'successfully'), ('Assisstant', 'Assistant'),
    ('assitant', 'assistant'), ('Confiuration', 'Configuration'), ('Conncectivity', 'Connectivity'),
    ('beteen', 'between'), ('charachteristics', 'characteristics'), ('conncted', 'connected'),
    ('persistant', 'persistent'), ('Completeted', 'Completed'), ('automaticlally', 'automatically'),
    ('enevelope', 'envelope'), ('excatly', 'exactly'), ('identidfied', 'identified'), ('poinst', 'points'),
    ('specifc', 'specific'), ('trested', 'treated'), ('Hardaware', 'Hardware'), ('Selcting', 'Selecting'),
    ('auxilary', 'auxiliary'), ('defalult', 'default'), ('doesnot', 'does not'), ('outpur', 'output'),
    ('picoscpe', 'PicoScope'), ('zynw', 'Zynq'), ('the zynq', 'the Zynq'), ('your should', 'you should'),
    ('th projects', 'the projects'), ('This setup require', 'This setup requires'), ('cane see', 'can see'),
    ('a value a frequency', 'a frequency'), (r'~(?<=\d)\s?Mhz\b', ' MHz'), ('Mhz', 'MHz'), ('~talsie_', 'talise_'),
    ('petalinux (tool chain|installed|project)', r'PetaLinux \1'), ('[Pp]icoscope', 'PicoScope'), ('Uart', 'UART'),
    ('Click Ok', 'Click OK'), ('ie - it', 'i.e., it'), ('the the', 'the'), ('of of', 'of'), ('PuTTy', 'PuTTY'),
    ('Petalinux', 'PetaLinux'), ('Petalinux’s', 'PetaLinux’s'),
]]


def fix_typos(t):
    for pat, rep in TYPOS:
        t = pat.sub(rep, t)
    return t



def k(t):
    """Matching key: no emoji, single spaces, no trailing colon, lower case."""
    t = re.sub(r'\s+', ' ', EMOJI.sub('', t)).strip(' *')
    return re.sub(r'\s*:$', '', t).lower()


SPEC = {
    'adrv9009-zcu102-digital-loopback': {
        'rename': {'9. settiing up the hardware': '9. Setting Up the Hardware'},
        'h3': ['receive side', 'transmit side', 'hardware', 'tools', 'prerequisites', 'basics of jesd204 interface in adc-dac systems',
               'the transmit side (dac): handling two consecutive samples in parallel',
               'the receive side (adc): one sample per clock for both channels'],
        'h4': ['key parameters in jesd204', 'parallel sample input explained', 'sequential sample output explained'],
        'sub': [(r'<strong>transmission \(Tx\) os</strong> samples', '<strong>transmission (Tx)</strong> of samples'),
                (r'<li><strong>ADRV9009 W/PCBZ</strong> \(Radio Verse\)Evaluation BoardHigh',
                 '<li><strong>ADRV9009 W/PCBZ (Radio Verse) Evaluation Board.</strong> High'),
                (r'<li>Xilinx ZCU102 FPGA BoardHosts', '<li><strong>Xilinx ZCU102 FPGA Board.</strong> Hosts'),
                (r'<li><strong>Vivado Design Suite</strong> \(2024\.2 or compatible\)For',
                 '<li><strong>Vivado Design Suite (2024.2 or compatible).</strong> For'),
                (r'<li>Vitis / No-OS SDKMinimal', '<li><strong>Vitis / No-OS SDK.</strong> Minimal'),
                (r'<li>\s*(Foundation Established|Reusable Data Path Template|Focus on Your Algorithm|Easy Application Integration|'
                 r'Scalable Design Approach|Production-Ready Starting Point|Unlimited Possibilities)\s*', r'<li><strong>\1.</strong> ')],
    },
    'adrv9009-zcu102-gnu-radio-rx': {
        'step': 2,
        'h3': ['why use the adi kuiper image?', "what you'll need", 'step-by-step guide', 'troubleshooting tips', 'prerequisites',
               'download and build libiio', 'recommended approach (2026 context)', 'important notes before starting',
               'on the zcu102 side (via uart console)', 'on the host pc side (ubuntu)', 'test connectivity',
               'verify adrv9009 detection via iio', 'troubleshooting quick hits', 'launch gnu radio companion', "key blocks we'll use",
               'step-by-step: build the flow graph'],
        'sub': [(r'<p><strong>1\.</strong>Download the Latest ADI Kuiper Linux ImageHead to',
                 '<p><strong>1. Download the Latest ADI Kuiper Linux Image.</strong> Head to'),
                (r'build\.ymlL</a>ook for', 'build.yml</a>. Look for'),
                (r'<a href="http://Image\.ui"[^>]*>Image\.ui</a>', '<code>Image</code>')],
    },
    'adrv9009-zcu102-petalinux-build': {
        'step': 4,
        'rename': {'introduction': '1. Introduction', 'ob jective': 'Objective', 'to ols & environment': 'Tools & Environment',
                   'en d goal': 'End Goal', '7: packaging the sd card image': '7. Packaging the SD Card Image'},
        'h3': ['ob jective', 'to ols & environment', 'en d goal', 'create a working directory', 'source the petalinux environment',
               'cloning required repositories', 'create a new petalinux project',
               '(c) the “fun” part — custom device tree modifications', '(d) modifying the device tree'],
        'h4': ['error 1: license checksum mismatch', 'error 2: fetch error', 'error 3: kernel version sanity check failed',
               'what’s the goal?', 'final notes', 'command overview', 'full command example', 'what to expect', 'flashing the sd card'],
        'split_tail': ['Error 1: License Checksum Mismatch'],
        'head_before': [('(a)', 3, '(a) Import the Hardware and Add the ADI Layer'), ('(b)', 3, '(b) Select the Device Tree')],
        'sub': [(r'the\.x<code>sa f</code>ile —not the\.x <code>sa f</code>ile itself',
                 'the <code>.xsa</code> file — not the <code>.xsa</code> file itself'),
                (r'which includes:</p>\s*<p>ADRV9009 transceiver chain</p>', 'which includes:</p>'),
                (r'ready:</p>\s*<p>(<strong>Petalinux 2024\.2</strong>[^<]*)</p>\s*<p>(The <strong>custom HDL hardware \(\.xsa\)</strong>[^<]*)</p>',
                 r'ready:</p>\n<ul><li>\1</li><li>\2</li></ul>')],
    },
    'adrv9009-zcu102-signal-tx-rx': {
        'h3': ['adrv9009', 'zcu102', 'jesd204b high-speed data interface'],
        'h4': ['on windows', 'on linux'],
        'sub': [(r'<h2>2\. Introduction to Hardware Kits</h2>', '<h2>2. Hardware Kits</h2>')],
    },
    'vitis-model-composer-ip-core': {
        'guard': 'story',
        'rename': {'story': 'Introduction', 'introduction': 'The Problem: Detecting a Pulse in Noise',
                   'fdatoolpulse detection output model composer flow': 'FDATool', 'adding custom to vivado': 'Adding the Custom IP to Vivado',
                   'code/ip generation': 'Code and IP Generation'},
        'h2': ['code/ip generation'],
        'h3': ['final result', 'board selection', 'model creation', 'gateway in/out', 'algorithm replication for ip generation',
               'fdatoolpulse detection output model composer flow', 'decimation', 'filtering', 'final block diagram',
               'final result (model composer flow)', 'analysis', 'export'],
        'sub': [(r'As a senior official at BAE Systems stated: “[^”]*”', 'As Dr. David Haessig of BAE Systems put it:'),
                (r'<blockquote>(.*?)</blockquote>\s*<p>Dr\. David Haessig, BAE Systems</p>',
                 r'<blockquote><p>\1</p><cite>Dr. David Haessig, BAE Systems</cite></blockquote>')],
    },
    'zybo-z7-matlab-hardware-in-the-loop': {
        'intro': True,
        'h3': ['how to define properties'],
    },
    'zybo-z7-xadc-digitizing': {
        'intro': True,
        'h3': ['static configuration via xadc wizard', 'dynamic configuration via xsysmon.h', 'control via fpga logic',
               'single channel mode', 'continuous sampling mode', '16-bit conversion results', 'averaging for enhanced precision',
               'settling period terminology', 'maximum sampling rate', 'adjusting sampling rates', 'guaranteed analog bandwidth',
               'practical considerations'],
    },
}


def in_code(s):
    return s.find_parent(['pre', 'code']) is not None


def edge_char(node, forward):
    """The character next to `node` (after it if forward, before it otherwise), looking through siblings."""
    sib = node.next_sibling if forward else node.previous_sibling
    while sib is not None:
        if getattr(sib, 'name', None) in BLOCK:
            return ''
        t = str(sib) if isinstance(sib, NavigableString) else sib.get_text()
        if t:
            return t[0] if forward else t[-1]
        sib = sib.next_sibling if forward else sib.previous_sibling
    return ''


def clean_text(soup):
    for s in list(soup.find_all(string=True)):
        if in_code(s) and s.find_parent('pre'):
            continue
        t = EMOJI.sub('', str(s))
        if not in_code(s):
            t = re.sub(r'[ \t ]{2,}', ' ', t)
            t = re.sub(r'(?<=\w) +([,.;:!?])(?=\s|$)', r'\1', t)
            t = re.sub(r'([a-z]{2})\.([A-Z][a-z])', r'\1. \2', t)
            t = re.sub(r'(?<![\w.])(\d)\.([A-Z][a-z])', r'\1. \2', t)
            t = re.sub(r'([a-z])([:?!])([A-Z][a-z])', r'\1\2 \3', t)
            t = fix_typos(t)
        if t != str(s):
            s.replace_with(t)
    for tag in soup.find_all(['img', 'iframe']):
        for a in ('alt', 'title'):
            if tag.get(a):
                tag[a] = fix_typos(re.sub(r'\s+', ' ', EMOJI.sub('', tag[a])).strip())


def repair_emphasis(soup):
    # "<b>Designer</b><b>Assistance</b>" -> one tag with a space
    # "<b>2.</b><b>Write ...</b>" (a list number split from its label) is merged the same way
    for t in soup.find_all(INLINE):
        n = t.next_sibling
        if t.name == 'code' or n is None or getattr(n, 'name', None) != t.name:
            continue
        a, b = t.get_text(), n.get_text()
        if (a[-1:].isalnum() or re.fullmatch(r'\d+\.', a.strip())) and b[:1].isalnum():
            t.append(' ')
            for c in list(n.contents):
                t.append(c)
            n.decompose()
    # "<b>On Linux:</b>You can" -> "<b>On Linux:</b> You can"
    for t in soup.find_all(['strong', 'b', 'em', 'i']):
        n = t.next_sibling
        if isinstance(n, NavigableString) and re.search(r'[:.?!]$', t.get_text()) and n[:1].isalpha():
            n.replace_with(' ' + str(n))
    # emphasis starting or ending inside a word was shifted by the editor: drop it
    for t in soup.find_all(INLINE):
        if t.name == 'code' or t.find_parent('pre'):
            continue
        tx = t.get_text()
        if not tx.strip():
            continue
        if (edge_char(t, False).isalnum() and tx[0].isalnum()) or (tx[-1].isalnum() and edge_char(t, True).isalnum()):
            t.unwrap()
    for t in soup.find_all(INLINE):
        if not t.get_text().strip() and not t.find('img'):
            t.unwrap() if t.get_text() else t.decompose()
    soup.smooth()


def trim_blocks(soup):
    blocks = soup.find_all(['p', 'li', 'h2', 'h3', 'h4', 'figcaption', 'blockquote'])
    if getattr(soup, 'name', None) in ('p', 'li'):
        blocks.insert(0, soup)
    for b in blocks:
        strs = b.find_all(string=True)
        if strs and not in_code(strs[0]):
            strs[0].replace_with(str(strs[0]).lstrip())
        strs = b.find_all(string=True)
        if strs and not in_code(strs[-1]):
            strs[-1].replace_with(str(strs[-1]).rstrip())


def drop_prefix(el, n):
    """Removes the first n characters of el's text, across nested tags."""
    for s in list(el.find_all(string=True)):
        if n <= 0:
            break
        L = len(s)
        s.replace_with('' if L <= n else str(s)[n:])
        n -= L
    for t in el.find_all(True):
        if not t.get_text().strip() and t.name not in ('br', 'img'):
            t.decompose()


def notes_to_boxes(soup):
    for el in list(soup.find_all(['p', 'blockquote'], recursive=False)):
        raw = el.get_text()
        m = NOTE.match(raw)
        if not m:
            continue
        kind = NOTE_KIND[m.group(1).lower()]
        drop_prefix(el, m.end())
        box = soup.new_tag('div', attrs={'class': f'box {kind}'})
        lab = soup.new_tag('b')
        lab.string = LABEL[kind]
        box.append(lab)
        el.insert_before(box)
        if el.get_text().strip():
            if el.name == 'blockquote':
                el.name = 'p'
            box.append(el.extract())
        else:
            el.decompose()
            nxt = box.find_next_sibling()
            if nxt is not None and nxt.name in ('p', 'ul', 'ol'):
                box.append(nxt.extract())


def make_heading(soup, el, level, text):
    h = soup.new_tag(f'h{level}')
    h.string = text
    el.replace_with(h)
    return h


def headings(soup, spec):
    lv = {}
    for n in (2, 3, 4):
        for t in spec.get(f'h{n}', []):
            lv[k(t)] = n
    ren = {k(a): b for a, b in spec.get('rename', {}).items()}
    if spec.get('guard') and not any(k(h.get_text()) == spec['guard'] for h in soup.find_all(['h2', 'h3'])):
        ren = {}  # already renamed on an earlier run
    step = spec.get('step', 3)
    for el in list(soup.find_all(['h2', 'h3', 'h4', 'p'], recursive=False)):
        text = re.sub(r'\s+', ' ', EMOJI.sub('', el.get_text(' ' if el.name != 'p' else ''))).strip()
        key = k(text)
        if not key or len(key) > 110:
            continue
        level = lv.get(key)
        if level is None and re.match(r'^(step\s*\d+\s*[:–-]|final step\s*:)', key):
            level = step
        if level is None and el.name == 'p' and re.match(r'^\d+\.\d+\s*[a-z]', key) and len(key) < 80:
            level = 4
        if level is None and el.name != 'p':
            level = int(el.name[1])
        if level is None:
            continue
        new = ren.get(key) or re.sub(r'\s*:$', '', text)
        new = re.sub(r'^(Step\s*\d+)\s*[:]\s*', r'\1: ', new)
        new = re.sub(r'^(\d+\.\d+)(?=[A-Za-z])', r'\1 ', new)
        if el.name != f'h{level}' or el.get_text() != new:
            make_heading(soup, el, level, new)


def captions(soup):
    for fc in soup.find_all('figcaption'):
        if fc.find('b') and fc.contents and getattr(fc.contents[0], 'name', None) == 'b':
            continue
        t = re.sub(r'\s+', ' ', fc.get_text()).strip()
        m = re.match(r'^(Figure|Fig\.?|Video|Table)\s*(\d+)\s*[:.\-–]?\s*(.*)$', t, re.I | re.S)
        if not m:
            continue
        word = {'fig': 'Figure', 'fig.': 'Figure'}.get(m.group(1).lower(), m.group(1).capitalize())
        fc.clear()
        b = soup.new_tag('b')
        b.string = f'{word} {m.group(2)}.'
        fc.append(b)
        if m.group(3):
            fc.append(' ' + m.group(3))


SECTION_PREFIX = re.compile(r'^\s*(\d+\.\s*|step\s*\d+\s*[:–-]\s*|final step\s*:\s*)', re.I)


def number_sections(soup):
    """Every main section reads "N. Title", as in the RFSoC series; the conclusion stays unnumbered."""
    n = 0
    for h in soup.find_all('h2', recursive=False):
        title = SECTION_PREFIX.sub('', h.get_text()).strip()
        if title.lower() == 'conclusion':
            text = title
        else:
            n += 1
            text = f'{n}. {title}'
        if h.get_text() != text:
            h.clear()
            h.string = text


def normalize(slug, body, spec=None):
    spec = SPEC.get(slug, {}) if spec is None else spec
    soup = BeautifulSoup(body, 'html.parser')
    clean_text(soup)
    repair_emphasis(soup)
    clean_text(soup)
    trim_blocks(soup)
    for tail in spec.get('split_tail', []):
        for p in soup.find_all('p', recursive=False):
            t = p.get_text()
            if t.rstrip().endswith(tail) and t.strip() != tail:
                drop = len(t.rstrip()) - len(tail)
                keep_len = len(t.rstrip()[:drop].rstrip())
                # cut the tail text off the end of the paragraph
                total, cut = len(t), len(t) - keep_len
                for s in reversed(list(p.find_all(string=True))):
                    if cut <= 0:
                        break
                    L = len(s)
                    s.replace_with('' if L <= cut else str(s)[:L - cut])
                    cut -= L
                new = soup.new_tag('p')
                new.string = tail
                p.insert_after(new)
    for prefix, level, text in spec.get('head_before', []):
        for p in soup.find_all('p', recursive=False):
            if p.get_text().strip().startswith(prefix):
                drop_prefix(p, p.get_text().index(prefix) + len(prefix))
                trim_blocks(p)
                h = soup.new_tag(f'h{level}')
                h.string = text
                p.insert_before(h)
                break
    headings(soup, spec)
    notes_to_boxes(soup)
    captions(soup)
    for fig in soup.find_all('figure'):
        cls = fig.get('class') or []
        if fig.find('img') and 'video' not in cls and 'shot' not in cls:
            fig['class'] = cls + ['shot']  # same framed look as the screenshots in Part 1
    for p in soup.find_all('p', recursive=False):
        if p.get_text().strip().lower() in ('bash', 'text', 'shell', 'console') and getattr(p.find_next_sibling(), 'name', '') == 'pre':
            p.decompose()
    for p in soup.find_all('p'):
        if not p.get_text().strip() and not p.find(['img', 'iframe', 'br']):
            p.decompose()
    first = next((c for c in soup.contents if getattr(c, 'name', None)), None)
    if spec.get('intro') and first is not None and first.name != 'h2':
        h = soup.new_tag('h2')
        h.string = 'Introduction'
        first.insert_before(h)
    number_sections(soup)
    out = re.sub(r'</(strong|b|em)>\s+([:;,.])(?=\s)', r'</\1>\2', str(soup))  # "<b>SDK</b> :" -> "<b>SDK</b>:"
    for pat, rep in spec.get('sub', []):
        out = re.sub(pat, rep, out, flags=re.S)
    return re.sub(r'\n\s*\n+', '\n', out)


if __name__ == '__main__':
    slugs = sys.argv[1:] or [d.name for d in sorted((ROOT / 'content' / 'tutorials').iterdir())
                             if d.is_dir() and not d.name.startswith('rfsoc-')]
    for slug in slugs:
        f = ROOT / 'content' / 'tutorials' / slug / 'body.html'
        before = f.read_text()
        after = normalize(slug, before)
        f.write_text(after)
        s = BeautifulSoup(after, 'html.parser')
        print(f'{slug}: h2={len(s.find_all("h2"))} h3={len(s.find_all("h3"))} h4={len(s.find_all("h4"))} '
              f'boxes={len(s.select(".box"))}{"" if before != after else "  (unchanged)"}')

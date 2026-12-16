"""Turn print/zenkai.html into a flat list of blocks for the Word builder."""
import json, sys
from bs4 import BeautifulSoup, NavigableString
src, out = sys.argv[1], sys.argv[2]
s = BeautifulSoup(open(src, encoding='utf-8'), 'html.parser')

def runs(el, fmt=None):
    fmt = fmt or {}
    res = []
    for c in el.children:
        if isinstance(c, NavigableString):
            t = str(c).replace('\n', '')
            if t: res.append(dict(fmt, text=t))
        elif c.name == 'br':
            res.append({'br': True})
        elif c.name in ('b', 'strong'):
            res += runs(c, dict(fmt, bold=True))
        elif c.name == 'em':
            res += runs(c, dict(fmt, italic=True))
        elif c.name == 'sub':
            res += runs(c, dict(fmt, sub=True))
        elif c.name == 'sup':
            res += runs(c, dict(fmt, sup=True))
        else:
            res += runs(c, fmt)
    return res

blocks = []
hero = s.select_one('header.hero')
blocks.append({'type': 'title', 'runs': runs(hero.h1)})
blocks.append({'type': 'subtitle', 'runs': runs(hero.select_one('.subtitle'))})
blocks.append({'type': 'authors', 'runs': runs(hero.select_one('.auth'))})
ab = hero.select_one('.abstract')
if ab is not None:  # the poster dropped its abstract in December 2026; keep older builds working
    ab.select_one('b.label').decompose()
    blocks.append({'type': 'h1', 'runs': [{'text': '摘要'}]})
    blocks.append({'type': 'para', 'indent': True, 'runs': runs(ab)})

def table(t):
    rows = []
    for tr in t.find_all('tr'):
        cells = []
        for c in tr.find_all(['th', 'td']):
            cls = c.get('class') or []
            cells.append({'runs': runs(c), 'th': c.name == 'th', 'span': int(c.get('colspan', 1)),
                          'red': 'red' in cls or 'fail' in cls, 'muted': 'na' in cls})
        rows.append({'cells': cells, 'key': 'key-row' in (tr.get('class') or []), 'sep': 'sep' in (tr.get('class') or [])})
    return {'type': 'table', 'id': t.get('id') or 'verdict', 'rows': rows}

def walk(el):
    for c in el.children:
        if isinstance(c, NavigableString) or c.name is None:
            continue
        cls = c.get('class') or []
        if c.name == 'h2':
            blocks.append({'type': 'h1', 'runs': runs(c)})
        elif c.name == 'h3':
            blocks.append({'type': 'h2', 'runs': runs(c)})
        elif c.name == 'p':
            if 'note' in cls:
                blocks.append({'type': 'note', 'runs': runs(c)})
            else:
                flush = c.find_parent(class_='gloss') is not None or 'rq-main' in cls
                blocks.append({'type': 'para', 'indent': not flush, 'runs': runs(c)})
        elif c.name == 'div' and 'note' in cls:
            blocks.append({'type': 'note', 'runs': runs(c)})
        elif c.name == 'figure':
            svg = c.find('svg')
            key = svg.get('id') or 'flowchart'
            blocks.append({'type': 'image', 'name': key})
        elif c.name == 'table':
            blocks.append(table(c))
        elif c.name in ('ul', 'ol'):
            # Research questions carry their own P1–P5 labels, so they get no list marker.
            kind = 'ref' if 'references' in cls else 'rq' if 'rq' in cls else 'numbered' if c.name == 'ol' else 'bullet'
            for li in c.find_all('li', recursive=False):
                blocks.append({'type': kind, 'runs': runs(li)})
        elif c.name == 'div' and 'box' in cls:
            blocks.append({'type': 'box_start'})
            walk(c)
            blocks.append({'type': 'box_end'})
        else:
            walk(c)

for sec in s.select('main section'):
    walk(sec)
json.dump(blocks, open(out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(len(blocks), 'blocks')

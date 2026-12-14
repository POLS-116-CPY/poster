"""Assemble the 全開 portrait print edition.

python scripts/build_print.py

Figures and the ΔIC table are copied verbatim from index.html, which is no longer published
but stays the source of those blocks. Numbers and references in the print text are checked
against the research exports and the paper by verify_evidence.py, which reads print/zenkai.html.
"""
from pathlib import Path
import re
import sys

root = Path(__file__).resolve().parents[1]
web = (root / 'index.html').read_text(encoding='utf-8')
template = (root / 'print' / 'zenkai.template.html').read_text(encoding='utf-8')


def block(tag, marker):
    # Figures without an id are matched by a distinctive attribute fragment instead.
    m = re.search(rf'<{tag}\b[^>]*{re.escape(marker)}[^>]*>.*?</{tag}>', web, re.S)
    if not m:
        sys.exit(f'{tag} with {marker!r} not found in index.html')
    return m.group(0)


# Labels in the copied blocks that the print wording replaces; numbers and data attributes stay as copied
# (verify_evidence.py compares them with the source).
RELABEL = {'排名 p：亂配網路不輸真實網路的比例（無條件排列）': '排名 p：置換網路不輸真實網路的比例（無條件置換）'}


def inject(m):
    kind, key = m.group(1), m.group(2)
    attr = key if '=' in key else f'id="{key}"'
    out = block(kind, attr)
    for old, new in RELABEL.items():
        out = out.replace(old, new)
    return out


out = re.sub(r'<!--@(svg|table):?([^>]*?)-->', inject, template)
assert '<!--@' not in out, 'unresolved placeholder'
assert '亂配' not in out, 'informal term 亂配 left in print'
(root / 'print' / 'zenkai.html').write_text(out, encoding='utf-8')
han = len(re.findall(r'[一-鿿]', re.sub(r'<[^>]+>', ' ', out)))
print(f'print/zenkai.html: {han} Han characters')

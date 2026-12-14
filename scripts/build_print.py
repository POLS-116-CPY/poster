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


def inject(m):
    kind, key = m.group(1), m.group(2)
    attr = key if '=' in key else f'id="{key}"'
    return block(kind, attr)


out = re.sub(r'<!--@(svg|table):?([^>]*?)-->', inject, template)
assert '<!--@' not in out, 'unresolved placeholder'
(root / 'print' / 'zenkai.html').write_text(out, encoding='utf-8')
han = len(re.findall(r'[一-鿿]', re.sub(r'<[^>]+>', ' ', out)))
print(f'print/zenkai.html: {han} Han characters')

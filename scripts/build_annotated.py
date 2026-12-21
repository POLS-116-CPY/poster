"""Build print/zenkai-v2-annotated.html: the built v2 poster, copied verbatim, with explanation and FAQ cards around it.

Run scripts/build_print.py --name zenkai-v2 first; this reads its output rather than the template,
so the annotated board always shows exactly the poster that was printed.
"""
import html
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
KIND = {'abstract': ('k-abs', '摘要'), 'brief': ('k-brief', '口頭版'), 'guide': ('k-guide', '導讀'),
        'say': ('k-say', '說明'), 'faq': ('k-faq', '問答'), 'ref': ('k-ref', '文獻')}


def card(c):
    cls, label = KIND[c['kind']]
    head = '' if c['kind'] in ('abstract', 'brief', 'guide') else f'<div class="ch"><span class="cid">{c["id"]}</span><span class="kind">{label}</span></div>'
    cite = f'<p class="cite">{c["cite"]}</p>' if c['kind'] == 'ref' else ''
    return f'<article class="card {cls}" id="card-{c["id"]}">{head}<h4>{c["title"]}</h4>{cite}{c["body"]}</article>'


def main():
    poster = (ROOT / 'print/zenkai-v2.html').read_text(encoding='utf-8')
    styles = ''.join(re.findall(r'<style>.*?</style>', poster, flags=re.S))
    body = re.search(r'<body[^>]*>(.*)</body>', poster, flags=re.S).group(1).strip()
    assert body.startswith('<div class="page">') and '<script' not in body, 'unexpected poster body'
    data = json.loads((ROOT / 'print/annotations.json').read_text(encoding='utf-8'))
    regions, cards = data['regions'], data['cards']
    by_region = {r['id']: [c for c in cards if c['region'] == r['id']] for r in regions}
    assert sum(map(len, by_region.values())) == len(cards), 'card in unknown region'

    top = by_region['A']
    assert [(c['id'], c['kind']) for c in top][:2] == [('A0', 'abstract'), ('A1', 'brief')] and [c['id'] for c in top] == ['A0', 'A1', 'A2', 'A3', 'A4'], 'top band expects A0 abstract, A1 brief, A2–A4'
    t = {c['id']: c for c in top}
    parts = ['<div class="topband" data-region="A"><div class="glabel"><span class="gid">A</span>頁首：摘要與整體問答</div>',
             '<div class="stack">' + card(t['A2']) + '</div>', '<div class="stack">' + card(t['A0']) + card(t['A1']) + '</div>',
             '<div class="stack pair">' + card(t['A3']) + card(t['A4']) + '</div></div>']
    for r in regions:
        if r['side'] == 'top' or not by_region[r['id']]:
            continue
        parts.append(f'<div class="grp {r["side"]}" data-region="{r["id"]}"><div class="glabel"><span class="gid">{r["id"]}</span>{html.escape(r["label"])}</div>'
                     + ''.join(card(c) for c in by_region[r['id']]) + '</div>')

    tpl = (ROOT / 'print/annotated.template.html').read_text(encoding='utf-8')
    out = (tpl.replace('<!--@poster-style-->', styles)
              .replace('<!--@poster-->', body)
              .replace('<!--@cards-->', '\n'.join(parts))
              .replace('<!--@regions-->', json.dumps(regions, ensure_ascii=False)))
    assert '<!--@' not in out, 'unfilled placeholder'
    (ROOT / 'print/zenkai-v2-annotated.html').write_text(out, encoding='utf-8')
    print(f'{len(cards)} cards in {sum(1 for v in by_region.values() if v)} regions')


if __name__ == '__main__':
    main()

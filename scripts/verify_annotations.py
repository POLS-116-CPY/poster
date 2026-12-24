"""Trace every number in the annotated edition's cards to the poster or to the cited research text.

The cards add numbers the poster does not print (sample periods, grid values, simulation counts).
Each card lists its sources; a number passes only if it appears as a token in the built v2 poster
or in one of those sources. Four-digit years also pass if they appear in the paper's reference list,
since citations are checked there rather than repeated in every card's sources.

Usage: python scripts/verify_annotations.py --research-root /path/to/POLS-116-CPY
"""
import argparse
import html
import json
import re
import sys

import subprocess

import scale_facts
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NUM = re.compile(r'\d+(?:[.,]\d+)*')


def tokens(text):
    # LaTeX thousands separators ("2{,}304") and plain commas both normalise to bare digits.
    text = text.replace('{,}', ',')
    return {t.replace(',', '') for t in NUM.findall(text)}


def plain(fragment):
    return html.unescape(re.sub(r'<[^>]+>', ' ', fragment))


def section(lines, prefix):
    """Text of the markdown section whose heading starts with prefix, up to the next heading of the same or higher level."""
    starts = [i for i, l in enumerate(lines) if l.startswith(prefix)]
    assert len(starts) == 1, f'heading {prefix!r} matched {len(starts)} times'
    i = starts[0]
    level = len(lines[i]) - len(lines[i].lstrip('#'))
    j = i + 1
    while j < len(lines):
        l = lines[j]
        if l.startswith('#'):
            lv = len(l) - len(l.lstrip('#'))
            if lv <= level:
                break
        j += 1
    return '\n'.join(lines[i:j])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--research-root', required=True, type=Path)
    # The annotated board cites the thesis as it stood when the poster was printed; see verify_evidence.py.
    ap.add_argument('--paper-rev', default='522e4b3f4e24c35c8834beed3261cc2bda9abf6e')
    a = ap.parse_args()
    paper = subprocess.run(['git', '-C', str(a.research_root), 'show', f'{a.paper_rev}:docs/paper/paper.md'],
                           capture_output=True, check=True).stdout.decode('utf-8').splitlines()
    proposal = (a.research_root / 'docs/proposal/Research_Proposal_v2_中文版_潤稿版.md').read_text(encoding='utf-8').splitlines()
    poster_html = (ROOT / 'print/zenkai-v2.html').read_text(encoding='utf-8')
    body = poster_html[poster_html.index('<body'):]
    poster = tokens(plain(re.sub(r'<style.*?</style>', ' ', body, flags=re.S)))
    years = tokens(section(paper, '## 參考文獻'))
    # The scale cards cite numbers the thesis does not print; they pass only against a fresh measurement.
    scale_text = (ROOT / 'print/scale_facts.json').read_text(encoding='utf-8')
    assert json.loads(scale_text) == scale_facts.compute(a.research_root, a.paper_rev), 'print/scale_facts.json is stale: run scripts/scale_facts.py --write'
    scale = tokens(scale_text)

    data = json.loads((ROOT / 'print/annotations.json').read_text(encoding='utf-8'))
    regions = {r['id'] for r in data['regions']}
    failures, checked = [], 0
    for c in data['cards']:
        assert c['region'] in regions, f"{c['id']}: unknown region {c['region']}"
        assert c['kind'] in {'abstract', 'brief', 'guide', 'say', 'faq', 'ref'}, f"{c['id']}: kind {c['kind']}"
        allowed = set()
        for s in c['src']:
            if s == 'poster':
                allowed |= poster
            elif s == 'scale':
                allowed |= scale
            elif s.startswith('paper:'):
                allowed |= tokens(section(paper, s[6:]))
            elif s.startswith('proposal:'):
                hits = [l for l in proposal if s[9:] in l]
                assert len(hits) == 1, f"{c['id']}: proposal anchor {s[9:]!r} matched {len(hits)} lines"
                allowed |= tokens(hits[0])
            else:
                raise AssertionError(f"{c['id']}: bad source {s!r}")
        for t in sorted(tokens(plain(c['title'] + ' ' + c.get('cite', '') + ' ' + c['body']))):
            checked += 1
            if t in allowed or (len(t) == 4 and t in years):
                continue
            failures.append(f"{c['id']}: {t} not found in {c['src']}")
    # A check that never fails proves nothing: a number no source contains must be rejected.
    assert '987654' not in poster and '987654' not in tokens('\n'.join(paper)), 'sentinel present in sources'
    for f in failures:
        print('FAIL', f)
    print(f'{len(data["cards"])} cards, {checked} numbers checked, {len(failures)} untraced')
    sys.exit(1 if failures else 0)


if __name__ == '__main__':
    main()

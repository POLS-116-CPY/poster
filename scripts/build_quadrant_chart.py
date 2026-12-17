"""Draw the pooled R² against ΔIC figure (market baseline, four models) for the v2 print poster.

python scripts/build_quadrant_chart.py --research-root /path/to/POLS-116-CPY
Reads results/10_stats/ic.csv (mean IC of M0 and M1 per model, industry and horizon) and
results/16_decompose/decomposition.csv (pooled out-of-sample R² of M1 against M0), and writes
print/quadrant-chart.svg, which build_print.py inlines. verify_evidence.py re-derives every point.
"""
from pathlib import Path
import argparse
import csv

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--research-root', type=Path, required=True)
args = parser.parse_args()
root = Path(__file__).resolve().parents[1]


def rows(path):
    return list(csv.DictReader((args.research_root / path).read_text(encoding='utf-8-sig').splitlines()))


ic = {(r['model'], r['industry'], r['horizon'], r['spec']): float(r['mean_ic']) for r in rows('results/10_stats/ic.csv')}
decomp = rows('results/16_decompose/decomposition.csv')
assert len(decomp) == 32, len(decomp)

# Shared with scripts/verify_evidence.py, which re-derives every coordinate from these constants.
X0, X1, XLO, XHI = 92, 640, -0.065, 0.01
Y0, Y1, YLO, YHI = 64, 404, -0.008, 0.022
MODELS = [('ridge', 'Ridge（裁定模型）'), ('xgboost', 'XGBoost'), ('lightgbm', 'LightGBM'), ('catboost', 'CatBoost')]


def sx(v):
    return X0 + (v - XLO) / (XHI - XLO) * (X1 - X0)


def sy(v):
    return Y1 - (v - YLO) / (YHI - YLO) * (Y1 - Y0)


def f(v):
    return f'{v:.2f}'.rstrip('0').rstrip('.')


def mark(model, x, y, attrs=''):
    # Shape as well as colour, so the four models stay apart in a greyscale print. The colours are not
    # reused elsewhere on the poster: orange is the equivalence bound, teal is track B, blue is track A.
    edge = 'stroke="#FFF" stroke-width="1.2"'
    if model == 'ridge':
        return f'<circle {attrs} cx="{f(x)}" cy="{f(y)}" fill="#FFF" r="6.5" stroke="var(--ink-3)" stroke-width="2.2"></circle>'
    if model == 'xgboost':
        return f'<circle {attrs} cx="{f(x)}" cy="{f(y)}" fill="#1B2A4A" r="6.5" {edge}></circle>'
    if model == 'lightgbm':
        return f'<rect {attrs} fill="#6B6B6B" height="12" width="12" x="{f(x - 6)}" y="{f(y - 6)}" {edge}></rect>'
    return f'<path {attrs} d="M{f(x)} {f(y - 7)} L{f(x + 7)} {f(y + 5.5)} L{f(x - 7)} {f(y + 5.5)} Z" fill="#7A4FA3" {edge}></path>'


points = []
for r in decomp:
    key = (r['model'], r['industry'], r['horizon'])
    points.append((*key, ic[key + ('M1',)] - ic[key + ('M0',)], float(r['r2_pooled'])))
tree_pos = [p for p in points if p[0] != 'ridge' and p[4] > 0]
quad = [p for p in tree_pos if p[3] < 0]

H = Y1 + 58
out = [f'<svg aria-labelledby="quad-title quad-desc" id="quadrant-chart" role="img" viewbox="0 0 660 {H}">',
       '<title id="quad-title">合併樣本外 R² 與 ΔIC（市場基準，四種模型 × 兩產業 × 四期距）</title>',
       '<desc id="quad-desc">每點為一格。橫軸為 ΔIC，縱軸為合併樣本外 R²。左上象限為合併 R² 上升而排序能力下降的格。</desc>']
# Quadrant where pooled R² rises while ranking falls.
out.append(f'<rect fill="#C8791E" fill-opacity="0.10" height="{f(sy(0) - Y0)}" width="{f(sx(0) - X0)}" x="{X0}" y="{Y0}"></rect>')
for k in range(-6, 2):
    v = k / 100
    out.append(f'<line stroke="var(--grid)" x1="{f(sx(v))}" x2="{f(sx(v))}" y1="{Y0}" y2="{Y1}"></line>')
    label = '0' if k == 0 else f'{v:+.2f}'.replace('-', '−')
    out.append(f'<text fill="var(--ink-2)" font-size="13" text-anchor="middle" x="{f(sx(v))}" y="{Y1 + 20}">{label}</text>')
for k in range(-1, 5):
    v = k * 0.005
    out.append(f'<line stroke="var(--grid)" x1="{X0}" x2="{X1}" y1="{f(sy(v))}" y2="{f(sy(v))}"></line>')
    label = '0' if k == 0 else f'{v:+.3f}'.replace('-', '−')
    out.append(f'<text fill="var(--ink-2)" font-size="13" text-anchor="end" x="{X0 - 6}" y="{f(sy(v) + 4.5)}">{label}</text>')
out.append(f'<line stroke="var(--ink-3)" stroke-width="1.4" x1="{f(sx(0))}" x2="{f(sx(0))}" y1="{Y0}" y2="{Y1}"></line>')
out.append(f'<line stroke="var(--ink-3)" stroke-width="1.4" x1="{X0}" x2="{X1}" y1="{f(sy(0))}" y2="{f(sy(0))}"></line>')
out.append(f'<text fill="var(--ink-2)" font-size="13" text-anchor="middle" x="{f((X0 + X1) / 2)}" y="{Y1 + 44}">ΔIC = IC(M1) − IC(M0)（右側為排序改善）</text>')
out.append(f'<text fill="var(--ink-2)" font-size="13" text-anchor="middle" transform="rotate(-90 22 {f((Y0 + Y1) / 2)})" x="22" y="{f((Y0 + Y1) / 2)}">合併樣本外 R²（上方為誤差減少）</text>')
# The quadrant label goes after the grid so the lines pass behind it; the halo is the tinted quadrant's colour.
out.append(f'<text fill="#9A5A12" font-size="14" paint-order="stroke" stroke="#FAF2E8" stroke-width="5" stroke-linejoin="round" x="{X0 + 8}" y="{Y0 + 20}">合併 R² 上升、排序下降（{len(quad)} 格）</text>')
# Legend above the plot.
lx = 24
for model, label in MODELS:
    out.append(mark(model, lx, 22))
    out.append(f'<text fill="var(--ink-2)" font-size="13" x="{lx + 12}" y="{27}">{label}</text>')
    lx += 26 + 13 * len(label) * (0.62 if label.isascii() else 0.78)
for model, ind, h, dic, r2 in sorted(points, key=lambda p: p[0] == 'ridge'):
    attrs = f'data-model="{model}" data-industry="{ind}" data-horizon="{h}" data-dic="{dic!r}" data-r2="{r2!r}"'
    out.append(mark(model, sx(dic), sy(r2), attrs))
out.append('</svg>')
(root / 'print' / 'quadrant-chart.svg').write_text('\n'.join(out) + '\n', encoding='utf-8')
print(f'print/quadrant-chart.svg: {len(points)} points; tree cells with pooled R² > 0: {len(tree_pos)}, of which ΔIC < 0: {len(quad)}')

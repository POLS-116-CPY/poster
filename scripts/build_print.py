"""Assemble the 全開 portrait print edition.

python scripts/build_print.py [--name zenkai-v2]

--name picks print/<name>.template.html and writes print/<name>.html (default: zenkai).

Figures and the ΔIC table are copied verbatim from index.html, which is no longer published
but stays the source of those blocks. Numbers and references in the print text are checked
against the research exports and the paper by verify_evidence.py, which reads print/zenkai.html.
"""
from pathlib import Path
import argparse
import re
import sys

parser = argparse.ArgumentParser()
parser.add_argument('--name', default='zenkai')
name = parser.parse_args().name
root = Path(__file__).resolve().parents[1]
web = (root / 'index.html').read_text(encoding='utf-8')
template = (root / 'print' / f'{name}.template.html').read_text(encoding='utf-8')


def block(tag, marker):
    # Figures without an id are matched by a distinctive attribute fragment instead.
    m = re.search(rf'<{tag}\b[^>]*{re.escape(marker)}[^>]*>.*?</{tag}>', web, re.S)
    if not m:
        sys.exit(f'{tag} with {marker!r} not found in index.html')
    return m.group(0)


# Labels in the copied blocks that the print wording replaces; numbers and data attributes stay as copied
# (verify_evidence.py compares them with the source).
RELABEL = {
    '「網路有幫助」的單尾 p（只檢驗「變好」這一個方向）': 'ΔIC 為正之單尾檢定 <i>p</i> 值（Newey–West）',
    '排名 p：亂配網路不輸真實網路的比例（無條件排列）': '排列檢定排名 <i>p</i> 值（無條件排列）',
    '以下兩列是 p 值，不是 ΔIC：各取八個組合中最小者（未經多重比較校正），低於 0.05 才算支持「網路有幫助」，三種基準皆未達到':
        '以下兩列為各基準八格中的最小 <i>p</i> 值（未經多重比較校正），皆未低於顯著水準 0.05',
    '過去報酬、波動、周轉率、大盤等': '過去報酬、波動、週轉率、市場報酬等',
    '再加鄰居的近期報酬、網路位置等（合計約 42 個）': '加入鄰居的近期報酬、網路位置等（合計約 42 個）',
    'M0 與 M1 用同一種模型比較：': 'M0 與 M1 採用同一種模型比較：',
    '每個預測日，兩者各排股票名次，與之後 H 日累積報酬的實際名次比對，再取平均（IC）': '每個預測日，兩者各自排序股票，與未來 <tspan font-style="italic">H</tspan> 日累積報酬的實際名次比較，並於評估期取平均（IC）',
    '之後逐季擴張重訓': '之後逐季擴張並重新訓練',
    '期距 H＝5／20／30／60': '期距 <tspan font-style="italic">H</tspan> = 5／20／30／60',
    '五項命題依事前判準（合併 R² 與 Clark–West 檢定）裁定': '五項命題依事前指定的裁定規則裁定',
    '聯詠–瑞昱 +1.000': '聯詠–瑞昱 ≈+1.000',
    # Variables in italics, names and abbreviations upright (ISO 80000-2 style).
    '>B − wᵐᵏᵗ</text>': '><tspan font-style="italic">B</tspan> − <tspan font-style="italic">w</tspan>ᵐᵏᵗ</text>',
    '>B − c</text>': '><tspan font-style="italic">B</tspan> − <tspan font-style="italic">c</tspan></text>',
    '>B − a·c</text>': '><tspan font-style="italic">B</tspan> − <tspan font-style="italic">a</tspan>·<tspan font-style="italic">c</tspan></text>',
    '>市場 B − w<sup>mkt</sup></th>': '>市場 <i>B</i> − <i>w</i><sup>mkt</sup></th>',
    '>產業 B − c</th>': '>產業 <i>B</i> − <i>c</i></th>',
    '>配置 B − a·c</th>': '>配置 <i>B</i> − <i>a</i>·<i>c</i></th>',
    '台積電–其餘 ': '台積電–其餘三檔 ',
    # Track B was drawn in the negative/不支持 red; it is neither, so it gets its own hue.
    'stroke="var(--neg)" stroke-width="1.5" width="112" x="318"': 'stroke="var(--trackb)" stroke-width="1.5" width="112" x="318"',
    'fill="var(--neg)" font-size="9" font-weight="600" text-anchor="middle" x="374"': 'fill="var(--trackb)" font-size="9" font-weight="600" text-anchor="middle" x="374"',
    'fill="var(--neg)" font-size="9" text-anchor="middle" x="374"': 'fill="var(--trackb)" font-size="9" text-anchor="middle" x="374"',
    '+0.763～+0.999': '+0.763 至 +0.999',
    '−0.910～−0.885': '−0.910 至 −0.885',
    '餘弦 ≥ +0.5（線寬隨絕對值）': '餘弦 ≥ +0.5（線寬隨絕對值增大）',
    '圖中只畫 |餘弦| ≥ 0.5；預測用的軌道 A 則連餘弦 &gt; τ = 0.05 的正相似鄰居，負相似不連。': '圖中僅繪示 |餘弦| ≥ 0.5 者；預測所用的軌道 A 僅連結餘弦 &gt; <tspan font-style="italic">τ</tspan> = 0.05 的正相似鄰居。',
    '界限以右為「未能排除」': '界限右側為「無法排除」',
}


# Further rewording for the v2 edition, applied after RELABEL.
RELABEL_V2 = {
    'ΔIC 為正之單尾檢定 <i>p</i> 值（Newey–West）': '單尾 <i>p</i> 值（對立假設：ΔIC 為正）',
    '排列檢定排名 <i>p</i> 值（無條件排列）': '排名 <i>p</i> 值（無條件排列）',
    '以下兩列為各基準八格中的最小 <i>p</i> 值（未經多重比較校正），皆未低於顯著水準 0.05':
        '以下兩列為各基準八格中最小的 <i>p</i> 值（未經多重比較校正），三種基準皆未低於 0.05',
}
relabel = {**RELABEL, **(RELABEL_V2 if name != 'zenkai' else {})}


def heat(table):
    """Shade the 24 ΔIC cells by size of the decline with letter classes, so no digit enters the markup."""
    def shade(m):
        v = float(m.group(2).replace('−', '-'))
        level = 'abcde'[min(4, int(-v / 0.01))] if v < 0 else 'p'
        return f'<td class="{m.group(1)} hz-{level}">{m.group(2)}</td>'
    rows = table.split('</tr>')
    for i, row in enumerate(rows):
        cells = re.split(r'(?=<td)', row)
        # Columns 3–5 of the eight industry × horizon rows are ΔIC; column 2 is IC(M0) and the key rows are p values.
        if '日</td>' in row and len(cells) >= 6:
            for j in (3, 4, 5):
                cells[j] = re.sub(r'<td class="([^"]*)">([−+-]?0\.\d+)</td>', shade, cells[j])
            rows[i] = ''.join(cells)
    return '</tr>'.join(rows)


def inject(m):
    kind, key = m.group(1), m.group(2)
    if kind == 'file':
        return (root / 'print' / key).read_text(encoding='utf-8')
    key, _, mod = key.partition('|')
    attr = key if '=' in key else f'id="{key}"'
    out = block(kind, attr)
    for old, new in relabel.items():
        out = out.replace(old, new)
    if mod == 'heat':
        out = heat(out)
        assert out.count(' hz-') == 24, 'heat map must shade the 24 ΔIC cells'
    return out


out = re.sub(r'<!--@(svg|table|file):?([^>]*?)-->', inject, template)
assert '<!--@' not in out, 'unresolved placeholder'
assert '亂配' not in out, 'informal term 亂配 left in print'
# A relabel whose source text changed would silently do nothing.
for old, new in RELABEL.items():
    final = RELABEL_V2.get(new, new) if name != 'zenkai' else new
    assert final in out, f'relabel did not apply: {old[:30]}'
(root / 'print' / f'{name}.html').write_text(out, encoding='utf-8')
han = len(re.findall(r'[一-鿿]', re.sub(r'<[^>]+>', ' ', out)))
print(f'print/{name}.html: {han} Han characters')

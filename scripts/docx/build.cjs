const fs = require('fs');
const path = require('path');
const d = require('docx');
const { Document, Packer, Paragraph, TextRun, ImageRun, Table, TableRow, TableCell, WidthType, AlignmentType,
  BorderStyle, ShadingType, LevelFormat, Footer, PageNumber, HeadingLevel, VerticalAlign } = d;
const [blocksPath, figDir, outPath] = process.argv.slice(2);
const blocks = JSON.parse(fs.readFileSync(blocksPath, 'utf8'));
const sizes = JSON.parse(fs.readFileSync(path.join(figDir, 'sizes.json'), 'utf8'));

const BODY = { ascii: 'Times New Roman', hAnsi: 'Times New Roman', eastAsia: '新細明體', cs: 'Times New Roman' };
const HEAD = { ascii: 'Arial', hAnsi: 'Arial', eastAsia: '微軟正黑體', cs: 'Arial' };
const TEXT_W = 11906 - 2 * 1440;  // A4 width minus 1-inch margins, in DXA
const RED = 'B23830', MUTED = '596579';

const toRuns = (runs, extra = {}) => runs.map(r => r.br ? new TextRun({ break: 1 }) : new TextRun({
  text: r.text, bold: r.bold || extra.bold, italics: r.italic, subScript: r.sub, superScript: r.sup,
  color: extra.color, size: extra.size, font: extra.font,
}));

const captions = { flowchart: '圖 1　研究設計：M0 與 M1 的比較流程', 'network-chart': '圖 2　2023Q4 示例：三種去偏基準下五檔半導體股的餘弦相似度網路',
  'equivalence-chart': '圖 3　ΔIC 的單尾上界與等效界限 δH', 'delta-table': '表 1　Ridge 模型加入網路後的 ΔIC（M1 − M0）', verdict: '表 2　研究命題的正式裁定' };
// δH in captions is set with a subscripted H, as in the text.
const capRuns = text => text.split(/(δH)/).filter(Boolean).map(s => s === 'δH'
  ? [new TextRun({ text: 'δ', size: 20, font: HEAD }), new TextRun({ text: 'H', size: 20, font: HEAD, subScript: true })]
  : [new TextRun({ text: s, size: 20, font: HEAD })]).flat();
const caption = text => new Paragraph({ alignment: AlignmentType.CENTER, spacing: { before: 60, after: 200 }, keepLines: true, children: capRuns(text) });

const thin = { style: BorderStyle.SINGLE, size: 4, color: 'BFBFBF' };
const none = { style: BorderStyle.NONE, size: 0, color: 'FFFFFF' };
function buildTable(t) {
  const isDelta = t.id === 'delta-table';
  const widths = isDelta ? [2026, 1700, 1766, 1767, 1767] : [2300, 1200, 5526];
  const rows = t.rows.map((row, ri) => new TableRow({
    tableHeader: ri === 0, cantSplit: true,
    children: row.cells.map((c, ci) => {
      const span = c.span || 1;
      const w = widths.slice(ci, ci + span).reduce((a, b) => a + b, 0);
      const right = isDelta && ci > 0 && !row.sep;
      return new TableCell({
        columnSpan: span > 1 ? span : undefined,
        width: { size: w, type: WidthType.DXA },
        verticalAlign: VerticalAlign.CENTER,
        margins: { top: 60, bottom: 60, left: 100, right: 100 },
        shading: (row.key || row.sep || c.th && ri === 0) ? { type: ShadingType.CLEAR, color: 'auto', fill: ri === 0 ? 'E8EBF0' : 'F4F2ED' } : undefined,
        borders: { top: ri === 0 ? { style: BorderStyle.SINGLE, size: 8, color: '1B2A4A' } : none, left: none, bottom: thin, right: none },
        children: [new Paragraph({ alignment: right ? AlignmentType.RIGHT : AlignmentType.LEFT, spacing: { line: 276 },
          children: toRuns(c.runs, { size: 19, color: c.red ? RED : c.muted ? MUTED : undefined }) })],
      });
    }),
  }));
  return new Table({ width: { size: TEXT_W, type: WidthType.DXA }, columnWidths: widths, rows });
}

const children = [];
let inBox = false;
// Schema order for borders is top, left, bottom, right.
const boxBorder = { top: { style: BorderStyle.SINGLE, size: 6, color: '1B2A4A', space: 4 }, left: { style: BorderStyle.SINGLE, size: 6, color: '1B2A4A', space: 6 },
  bottom: { style: BorderStyle.SINGLE, size: 6, color: '1B2A4A', space: 4 }, right: { style: BorderStyle.SINGLE, size: 6, color: '1B2A4A', space: 6 } };
for (const b of blocks) {
  switch (b.type) {
    case 'title': children.push(new Paragraph({ heading: HeadingLevel.TITLE, alignment: AlignmentType.CENTER, children: toRuns(b.runs) })); break;
    case 'subtitle': children.push(new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 120 }, children: toRuns(b.runs, { size: 28, font: HEAD }) })); break;
    case 'authors': children.push(new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 360 }, children: toRuns(b.runs, { size: 21, color: '39475C' }) })); break;
    case 'h1': children.push(new Paragraph({ heading: HeadingLevel.HEADING_1, children: toRuns(b.runs) })); break;
    case 'h2': children.push(inBox
      ? new Paragraph({ border: boxBorder, shading: { type: ShadingType.CLEAR, color: 'auto', fill: 'FFFFFF' }, spacing: { before: 120, after: 60 }, keepNext: true, children: toRuns(b.runs, { bold: true, color: '1B2A4A', font: HEAD }) })
      : new Paragraph({ heading: HeadingLevel.HEADING_2, children: toRuns(b.runs) })); break;
    case 'para': children.push(new Paragraph({ indent: b.indent ? { firstLine: 480 } : undefined, alignment: AlignmentType.JUSTIFIED,
      border: inBox ? boxBorder : undefined, shading: inBox ? { type: ShadingType.CLEAR, color: 'auto', fill: 'FFFFFF' } : undefined,
      spacing: { after: 120 }, children: toRuns(b.runs) })); break;
    case 'note': children.push(new Paragraph({ spacing: { after: 160 }, children: toRuns(b.runs, { size: 19, color: MUTED }) })); break;
    case 'numbered': children.push(new Paragraph({ numbering: { reference: 'rq', level: 0 }, alignment: AlignmentType.JUSTIFIED, spacing: { after: 80 }, children: toRuns(b.runs) })); break;
    case 'rq': children.push(new Paragraph({ indent: { left: 360 }, alignment: AlignmentType.JUSTIFIED, spacing: { after: 80 }, children: toRuns(b.runs) })); break;
    case 'bullet': children.push(new Paragraph({ numbering: { reference: 'concl', level: 0 }, alignment: AlignmentType.JUSTIFIED, spacing: { after: 120 }, children: toRuns(b.runs) })); break;
    case 'ref': children.push(new Paragraph({ indent: { left: 720, hanging: 720 }, spacing: { after: 80, line: 300 }, children: toRuns(b.runs, { size: 21 }) })); break;
    case 'box_start': inBox = true; break;
    case 'box_end': inBox = false; break;
    case 'image': {
      const [w, h] = sizes[b.name];
      const width = b.name === 'equivalence-chart' ? 520 : 600;
      children.push(new Paragraph({ alignment: AlignmentType.CENTER, spacing: { before: 120 }, keepNext: true, children: [new ImageRun({ type: 'png',
        data: fs.readFileSync(path.join(figDir, b.name + '.png')), transformation: { width, height: Math.round(width * h / w) },
        altText: { title: captions[b.name], description: captions[b.name], name: b.name } })] }));
      children.push(caption(captions[b.name]));
      break;
    }
    case 'table':
      children.push(new Paragraph({ spacing: { before: 120, after: 60 }, keepNext: true, alignment: AlignmentType.CENTER, children: [new TextRun({ text: captions[b.id], size: 20, font: HEAD })] }));
      children.push(buildTable(b));
      children.push(new Paragraph({ spacing: { after: 60 }, children: [] }));
      break;
  }
}

const doc = new Document({
  creator: '黃晨瑋、鐘珮甄、黃苡晴',
  title: '去偏的 ETF 共同持股網路與價格共動網路能改善股票報酬的橫斷面排序嗎？',
  styles: {
    default: { document: { run: { font: BODY, size: 24 }, paragraph: { spacing: { line: 360 } } } },
    paragraphStyles: [
      { id: 'Title', name: 'Title', basedOn: 'Normal', next: 'Normal', run: { font: HEAD, size: 36, bold: true, color: '1B2A4A' }, paragraph: { spacing: { before: 0, after: 160, line: 300 }, keepNext: true } },
      { id: 'Heading1', name: 'Heading 1', basedOn: 'Normal', next: 'Normal', quickFormat: true, run: { font: HEAD, size: 30, bold: true, color: '1B2A4A' }, paragraph: { spacing: { before: 360, after: 160 }, keepNext: true, outlineLevel: 0 } },
      { id: 'Heading2', name: 'Heading 2', basedOn: 'Normal', next: 'Normal', quickFormat: true, run: { font: HEAD, size: 26, bold: true, color: '1B2A4A' }, paragraph: { spacing: { before: 240, after: 100 }, keepNext: true, outlineLevel: 1 } },
    ],
  },
  numbering: { config: [{ reference: 'rq', levels: [{ level: 0, format: LevelFormat.DECIMAL, text: '%1.', alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 480, hanging: 360 } } } }] }, { reference: 'concl', levels: [{ level: 0, format: LevelFormat.DECIMAL, text: '%1.', alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 480, hanging: 360 } } } }] }] },
  sections: [{
    properties: { page: { size: { width: 11906, height: 16838 }, margin: { top: 1440, bottom: 1440, left: 1440, right: 1440 } } },
    footers: { default: new Footer({ children: [new Paragraph({ alignment: AlignmentType.CENTER, children: [
      new TextRun({ text: '© 2026 黃晨瑋、鐘珮甄、黃苡晴｜國立臺灣師範大學 學習科學學士學位學程 116 級畢業專題　　', size: 16, color: MUTED }),
      new TextRun({ children: [PageNumber.CURRENT], size: 16, color: MUTED })] })] }) },
    children,
  }],
});
Packer.toBuffer(doc).then(buf => { fs.writeFileSync(outPath, buf); console.log('wrote', outPath, buf.length); });

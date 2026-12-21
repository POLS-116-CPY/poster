// node scripts/export_annotated.cjs [out-dir]
// Renders print/zenkai-v2-annotated.html to poster-v2-annotated.pdf (one page, board-sized, digital only)
// and rasterises that PDF to poster-v2-annotated.jpg. Fails on any layout or PDF defect, and on any
// difference between the poster copied into the board and the printed v2 poster.
// PREVIEW=1 only writes a low-resolution preview.png and the layout report to the out-dir.
const { chromium } = require('playwright');
const fs = require('node:fs');
const path = require('node:path');
const assert = require('node:assert/strict');
const { execFileSync } = require('node:child_process');

const MM = 96 / 25.4;
const FLOOR_PT = 12;
const DPI = 150;

(async () => {
  const root = path.resolve(__dirname, '..');
  const out = path.resolve(process.argv[2] || path.join(root, 'review', 'annotated'));
  fs.mkdirSync(out, { recursive: true });
  const pdfPath = path.join(root, 'poster-v2-annotated.pdf');
  const browser = await chromium.launch({ headless: true, executablePath: process.env.PW_CHROMIUM || undefined });
  let m;
  try {
    // The poster alone, as printed: its markup is the reference the board's copy must match.
    const ref = await browser.newPage({ viewport: { width: 2975, height: 4127 } });
    await ref.goto('file://' + path.join(root, 'print', 'zenkai-v2.html'), { waitUntil: 'networkidle' });
    const refHtml = await ref.evaluate(() => document.querySelector('.page').outerHTML);

    const page = await browser.newPage({ viewport: { width: 7000, height: 4000 } });
    await page.goto('file://' + path.join(root, 'print', 'zenkai-v2-annotated.html'), { waitUntil: 'networkidle' });
    await page.waitForFunction(() => window.__ANN, null, { timeout: 60000 });
    m = await page.evaluate((FLOOR) => {
      const a = window.__ANN;
      const fonts = [['Noto Sans TC', '400'], ['Noto Sans TC', '700'], ['Noto Serif TC', '900']].map(([f, w]) => [`${f} ${w}`, document.fonts.check(`${w} 16px "${f}"`, '去偏網路')]);
      const small = [...document.querySelectorAll('.card *, .glabel')].filter(e => e.childNodes.length && [...e.childNodes].some(n => n.nodeType === 3 && n.textContent.trim()))
        .map(e => parseFloat(getComputedStyle(e).fontSize) * 0.75).filter(pt => pt < FLOOR);
      // A card taller than its text means a layout bug; text wider than its card means clipped words.
      const escapes = [...document.querySelectorAll('.card')].filter(c => c.scrollWidth > c.clientWidth + 1).map(c => c.id);
      return { ...a, fonts, small: small.length, escapes, posterHtml: document.querySelector('#slot .page').outerHTML };
    }, FLOOR_PT);
    const posterHtml = m.posterHtml; delete m.posterHtml;
    if (process.env.PREVIEW) {
      await page.setViewportSize({ width: Math.ceil(m.w * MM), height: Math.ceil(m.h * MM) });
      await page.screenshot({ path: path.join(out, 'preview.png'), fullPage: true, scale: 'css' });
      console.log(JSON.stringify(m, null, 2));
      return;
    }
    assert.deepEqual(m.problems, [], 'layout problems');
    for (const [f, ok] of m.fonts) assert(ok, `font not loaded: ${f}`);
    assert.equal(m.small, 0, `text below ${FLOOR_PT} pt`);
    assert.deepEqual(m.escapes, [], 'cards with overflowing text');
    assert.equal(posterHtml, refHtml, 'the poster on the board differs from the printed v2 poster');
    await page.setViewportSize({ width: Math.ceil(m.w * MM), height: Math.ceil(m.h * MM) });
    await page.pdf({ path: pdfPath, preferCSSPageSize: true, printBackground: true });
  } finally {
    await browser.close();
  }
  if (process.env.PREVIEW) return;

  const info = execFileSync('pdfinfo', [pdfPath], { encoding: 'utf8' });
  const pages = +info.match(/Pages:\s+(\d+)/)[1];
  const [w, h] = info.match(/Page size:\s+([\d.]+) x ([\d.]+)/).slice(1).map(Number);
  assert.equal(pages, 1, `PDF has ${pages} pages`);
  assert(Math.abs(w / 72 * 25.4 - m.w) < 1 && Math.abs(h / 72 * 25.4 - m.h) < 1, `page is ${w} x ${h} pt, board ${m.w} x ${m.h} mm`);
  const fonts = execFileSync('pdffonts', [pdfPath], { encoding: 'utf8' });
  const notEmbedded = fonts.split('\n').slice(2).filter(l => l.trim() && !/\byes\s+(yes|no)\s+(yes|no)\s+\d+/.test(l));
  assert.deepEqual(notEmbedded, [], 'fonts not embedded');
  const foreign = [...new Set(fonts.split('\n').slice(2).map(l => l.split(/\s+/)[0].replace(/^[A-Z]+\+/, '')).filter(f => f && !f.startsWith('Noto')))];
  assert.deepEqual(foreign, [], 'non-Noto fonts in PDF');
  const text = execFileSync('pdftotext', [pdfPath, '-'], { encoding: 'utf8', maxBuffer: 64 << 20 });
  for (const s of ['研究背景與動機', '讀這張海報需要的五個詞', '結論到底是']) assert(text.includes(s), `PDF text lacks ${s}`);

  const jpgPath = path.join(root, 'poster-v2-annotated.jpg');
  execFileSync('pdftoppm', ['-r', String(DPI), '-jpeg', '-jpegopt', 'quality=88', '-singlefile', pdfPath, jpgPath.replace(/\.jpg$/, '')], { stdio: ['ignore', 'ignore', 'ignore'] });
  const px = execFileSync('sips', ['-g', 'pixelWidth', '-g', 'pixelHeight', jpgPath], { encoding: 'utf8' });
  const [pw, ph] = ['pixelWidth', 'pixelHeight'].map(k => +px.match(new RegExp(k + ':\\s+(\\d+)'))[1]);
  assert(Math.abs(pw - m.w / 25.4 * DPI) < 3 && Math.abs(ph - m.h / 25.4 * DPI) < 3, `JPG is ${pw} x ${ph}`);
  const report = { board_mm: [m.w, m.h], cards: m.cards, boxes: m.boxes, pdf: { pages }, jpg: { px: [pw, ph], dpi: DPI, mb: +(fs.statSync(jpgPath).size / 1e6).toFixed(1) } };
  fs.writeFileSync(path.join(out, 'export.json'), JSON.stringify(report, null, 2) + '\n');
  console.log(JSON.stringify(report, null, 2));
})().catch(e => { console.error(e.message); process.exit(1); });

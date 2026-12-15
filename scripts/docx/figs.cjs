const { chromium } = require('playwright');
const fs = require('fs');
(async () => {
  const [src, outDir] = process.argv.slice(2);
  const html = fs.readFileSync(src, 'utf8');
  const head = html.slice(0, html.indexOf('</style>') + 8);
  const b = await chromium.launch({ executablePath: process.env.PW_CHROMIUM });
  const p = await b.newPage({ viewport: { width: 1100, height: 900 }, deviceScaleFactor: 3 });
  // Each figure alone on a blank page with the poster's styles, so nothing else can overlap it.
  const ids = { flowchart: /<svg[^>]*aria-label="Research design flowchart[\s\S]*?<\/svg>/, 'network-chart': /<svg[^>]*id="network-chart"[\s\S]*?<\/svg>/, 'equivalence-chart': /<svg[^>]*id="equivalence-chart"[\s\S]*?<\/svg>/ };
  const sizes = {};
  for (const [name, re] of Object.entries(ids)) {
    const svg = html.match(re)[0];
    const page = `${head}<body style="background:#fff;margin:0"><figure id="fig" style="width:1000px;margin:0;padding:8px;background:#fff">${svg}</figure></body></html>`;
    fs.writeFileSync(`${outDir}/${name}.html`, page);
    await p.goto('file://' + `${outDir}/${name}.html`, { waitUntil: 'networkidle' });
    await p.evaluate(() => document.fonts.ready);
    const el = await p.$('#fig');
    const box = await el.boundingBox();
    await el.screenshot({ path: `${outDir}/${name}.png` });
    sizes[name] = [Math.round(box.width), Math.round(box.height)];
  }
  console.log(JSON.stringify(sizes));
  await b.close();
})();

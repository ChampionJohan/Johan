// 사용법: node build_brief.js [미리보기폴더]  (brief.html -> PDF)
const { chromium } = require('playwright'); const path = require('path'); const fs = require('fs');
(async () => {
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 794, height: 1123 } });
  await p.goto('file://' + path.join(__dirname, 'brief.html'));
  await p.evaluate(() => document.fonts.ready);
  const o = await p.evaluate(() => [...document.querySelectorAll('.page')].map((pg, i) => {
    const f = pg.querySelector('.ftr').getBoundingClientRect().top; let m = 0;
    pg.querySelectorAll(':scope > *:not(.ftr)').forEach(e => m = Math.max(m, e.getBoundingClientRect().bottom));
    return [i + 1, Math.round(f - m)];
  }));
  console.log('gap(px) per page', JSON.stringify(o));
  await p.pdf({ path: path.join(__dirname, '..', 'IM_Malaysia_2026-11-12_간략선교소식.pdf'), width: '210mm', height: '297mm', printBackground: true });
  const prev = process.argv[2];
  if (prev) { fs.mkdirSync(prev, { recursive: true }); const els = await p.$$('.page'); for (let i = 0; i < els.length; i++) await els[i].screenshot({ path: path.join(prev, `b${i + 1}.png`) }); }
  await b.close();
})();

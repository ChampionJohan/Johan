// 사용법: node build.js  (Playwright로 newsletter.html -> PDF, 쪽별 PNG 미리보기)
const { chromium } = require('playwright');
const path = require('path');
const fs = require('fs');

(async () => {
  const dir = __dirname;
  const out = path.join(dir, '..', 'IM_Malaysia_November_2026_Mission_Newsletter.pdf');
  const prev = process.argv[2]; // 미리보기 PNG 폴더(선택)
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 794, height: 1123 }, deviceScaleFactor: 1 });
  await page.goto('file://' + path.join(dir, 'newsletter.html'));
  await page.evaluate(() => document.fonts.ready);
  // 넘침 검사: 각 쪽의 내용이 하단 푸터 위(약 60px 여유)를 넘으면 경고
  const over = await page.evaluate(() => [...document.querySelectorAll('.page')].map((p, i) => {
    const pb = p.getBoundingClientRect();
    const ftr = p.querySelector('.ftr');
    const limit = ftr ? ftr.getBoundingClientRect().top : pb.bottom - 40;
    let maxB = 0;
    p.querySelectorAll(':scope > *:not(.ftr)').forEach(e => { maxB = Math.max(maxB, e.getBoundingClientRect().bottom); });
    return { page: i + 1, contentBottom: Math.round(maxB - pb.top), footerTop: Math.round(limit - pb.top), gap: Math.round(limit - maxB) };
  }));
  console.log(JSON.stringify(over));
  await page.pdf({ path: out, width: '210mm', height: '297mm', printBackground: true, margin: { top: 0, right: 0, bottom: 0, left: 0 } });
  if (prev) {
    fs.mkdirSync(prev, { recursive: true });
    const els = await page.$$('.page');
    for (let i = 0; i < els.length; i++) await els[i].screenshot({ path: path.join(prev, `p${i + 1}.png`) });
  }
  await browser.close();
  console.log('saved', out);
})();

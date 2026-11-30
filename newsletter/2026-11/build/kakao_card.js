// 사용법: node kakao_card.js  -> ../IM_Malaysia_2026-11_kakao_card.png (1080x1350, 2배 해상도)
const { chromium } = require('playwright');
const path = require('path');
(async () => {
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 1080, height: 1350 }, deviceScaleFactor: 2 });
  await p.goto('file://' + path.join(__dirname, 'kakao_card.html'));
  await p.evaluate(() => document.fonts.ready);
  const over = await p.evaluate(() => { const w=document.querySelector('.wrap').getBoundingClientRect().bottom, f=document.querySelector('.ftr').getBoundingClientRect().top; return {wrapBottom:Math.round(w), footerTop:Math.round(f)}; });
  console.log(JSON.stringify(over));
  await p.screenshot({ path: path.join(__dirname, '..', 'IM_Malaysia_2026-11_kakao_card.png') });
  await b.close();
})();

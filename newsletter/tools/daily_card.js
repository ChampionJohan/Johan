// 매일 카드뉴스 생성기 (Playwright)
// 사용법: node newsletter/tools/daily_card.js newsletter/daily/2026-12-03/meta.json
// meta.json 필드:
//   date    "2026-12-03"
//   altar   "교육 제단" | "비즈니스 제단" | "교회 제단" | "선교 제단"
//   title   카드 제목 (2줄 이내 권장)
//   photos  ["photos/01.jpg", "photos/02.jpg"]  (1~2장, meta.json 기준 상대경로, 없으면 사진 없는 카드)
//   caption 사진 설명 (선택)
//   lines   ["본문 한 줄", ...]  (3~5줄 권장)
//   prayer  기도 제목 (선택)
// 결과: meta.json과 같은 폴더에 card.png (1080x1350, 2배 해상도)
const { chromium } = require('playwright');
const path = require('path');
const fs = require('fs');

const esc = s => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');

(async () => {
  const metaPath = path.resolve(process.argv[2] || '');
  if (!fs.existsSync(metaPath)) { console.error('meta.json 경로를 지정하세요'); process.exit(1); }
  const dir = path.dirname(metaPath);
  const m = JSON.parse(fs.readFileSync(metaPath, 'utf8'));
  const [y, mo, d] = m.date.split('-').map(Number);
  const photos = (m.photos || []).slice(0, 2).map(p => 'file://' + path.resolve(dir, p));
  const photoH = photos.length ? 500 : 0;
  const html = `<!doctype html><html lang="ko"><head><meta charset="utf-8"><style>
*{box-sizing:border-box;margin:0;padding:0}
body{width:1080px;height:1350px;font-family:'Noto Serif KR',serif;background:#f7f6f2;color:#222;position:relative;overflow:hidden}
.bar{position:absolute;left:0;top:0;right:0;height:18px;background:#1f5c4a}
.photos{display:grid;grid-template-columns:repeat(${photos.length || 1},1fr);gap:6px;height:${photoH}px;margin-top:18px;background:#222}
.photos img{width:100%;height:100%;object-fit:cover;display:block}
.cap{position:absolute;left:0;right:0;top:${36 + photoH - 44}px;height:44px;background:rgba(20,30,50,.7);color:#fff;font-size:24px;padding:7px 40px}
.body{padding:${photos.length ? 66 : 90}px 72px 0}
.meta{display:flex;align-items:center;gap:16px}
.chip{background:#b08a4e;color:#fff;font-weight:700;font-size:26px;padding:4px 20px;border-radius:24px}
.date{color:#6b6b66;font-size:26px}
h1{margin-top:18px;color:#1b2a4a;font-size:52px;line-height:1.3;font-weight:700;word-break:keep-all}
.rule{width:120px;height:5px;background:#b08a4e;margin:26px 0 24px}
.lines p{font-size:29px;line-height:1.6;color:#2a2a2a;margin-bottom:6px;word-break:keep-all}
.pray{margin-top:24px;background:#1f5c4a;color:#fff;border-radius:18px;padding:22px 30px;font-size:29px;line-height:1.55;word-break:keep-all}
.pray b{color:#e9d29d;margin-right:8px}
.ftr{position:absolute;left:72px;right:72px;bottom:44px;border-top:2px solid #d9d4c7;padding-top:18px;display:flex;justify-content:space-between;font-size:24px;color:#6b6b66}
.ftr b{color:#1f5c4a}
</style></head><body><div class="bar"></div>
${photos.length ? `<div class="photos">${photos.map(p => `<img src="${p}">`).join('')}</div>${m.caption ? `<div class="cap">${esc(m.caption)}</div>` : ''}` : ''}
<div class="body">
  <div class="meta"><span class="chip">${esc(m.altar)}</span><span class="date">${y}.${String(mo).padStart(2, '0')}.${String(d).padStart(2, '0')}</span></div>
  <h1>${esc(m.title).replace(/\n/g, '<br>')}</h1>
  <div class="rule"></div>
  <div class="lines">${(m.lines || []).map(l => `<p>${esc(l)}</p>`).join('')}</div>
  ${m.prayer ? `<div class="pray"><b>기도 제목</b>${esc(m.prayer)}</div>` : ''}
</div>
<div class="ftr"><b>가서 제자 삼고 · 훈련하며 · 변화시키다</b><span>IM Malaysia</span></div>
</body></html>`;
  const tmp = path.join(dir, '.card.html');
  fs.writeFileSync(tmp, html);
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 1080, height: 1350 }, deviceScaleFactor: 2 });
  await p.goto('file://' + tmp);
  await p.evaluate(() => document.fonts.ready);
  await p.waitForFunction(() => [...document.images].every(i => i.complete));
  const chk = await p.evaluate(() => ({ bodyBottom: Math.round(document.querySelector('.body').getBoundingClientRect().bottom), footerTop: Math.round(document.querySelector('.ftr').getBoundingClientRect().top) }));
  if (chk.bodyBottom > chk.footerTop) console.warn('경고: 본문이 푸터와 겹칩니다. lines를 줄이세요.', JSON.stringify(chk));
  await p.screenshot({ path: path.join(dir, 'card.png') });
  await b.close();
  fs.unlinkSync(tmp);
  console.log('saved', path.join(dir, 'card.png'), JSON.stringify(chk));
})();

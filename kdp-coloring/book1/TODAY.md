# 1권 제작 — 오늘 작업 순서

| 단계 | 작업 | 예상 시간 | 결과물 |
|---|---|---|---|
| 1 | 캐릭터 시트 5장 생성 (카피·김미·바나·페피·라미) | 1시간 | 컬러 참조 이미지 5장 |
| 2 | 시험 장면 3장 생성 (01, 12, 23번) → 스타일 확정 | 1시간 | 확정 프롬프트 |
| 3 | 나머지 47장 생성 → 검수 | 4~6시간 | `pages/01.png ~ 50.png` |
| 4 | 속지 PDF 생성 | 5분 | `interior.pdf` |
| 5 | 표지 앞·뒤 디자인 → 표지 PDF 생성 | 1~2시간 | `cover.pdf` |
| 6 | KDP에 입력 → 미리보기 검수 → 출간 신청 | 30분 | 심사 대기 (최대 72시간) |

현실적인 목표: **오늘은 1~2단계를 끝내고 3단계를 최대한 진행**합니다. 50장을 하루에 끝내기는 빠듯합니다.

## 1단계: 캐릭터 시트
- 도구: ChatGPT 이미지 생성, Midjourney, Ideogram 중 하나 (선화 품질은 ChatGPT/Midjourney가 무난)
- 프롬프트 = `characters.md` 컬러용 공통 스타일 + 캐릭터 문장 + `character turnaround sheet, front view, side view, back view`
- 마음에 드는 1장을 고르고, 이후 모든 장면 생성 때 **참조 이미지로 첨부**

## 2단계: 시험 장면 3장
- 프롬프트 = 선화용 공통 스타일 + 캐릭터 문장 + `scenes.md`의 장면 프롬프트
- 벤치마크(Coco Wyo)와 나란히 놓고 비교: 선 굵기, 여백, 디테일 밀도
- 확정된 프롬프트는 이후 바꾸지 않기

## 3단계: 47장 생성 + 검수
- `scenes.md` 하단 체크리스트로 1장씩 검수
- 회색이 섞여도 4단계 스크립트가 옅은 회색은 흰색으로 정리하지만, **진한 음영은 다시 생성**
- 해상도가 부족하면 업스케일 (예: Upscayl 무료 프로그램) → 2250px 이상

## 4단계: 속지 PDF
```bash
cd kdp-coloring
python3 tools/build_interior.py book1 --author "필명"
```
→ `book1/interior.pdf`, 출력된 **총 페이지 수**(그림 50장이면 106)를 기억

## 5단계: 표지
```bash
python3 tools/build_cover.py book1 --pages 106
```
→ `book1/cover/guide.png` (안내선)를 Canva 등에 깔고 앞·뒤 표지 디자인
→ `cover/front.png`, `cover/back.png` (각 2588×2625px)로 저장 후 같은 명령을 다시 실행하면 `book1/cover.pdf`
- 앞표지: 제목 + 캐릭터 5명 컬러 단체 컷 (벤치마크처럼 밝은 파스텔)
- 뒤표지: 내지 샘플 4~6장 축소 배치, 오른쪽 아래 바코드 자리 비우기

## 6단계: KDP 입력
kdp.amazon.com → `+ Create new title or series` → **Paperback**
- Details: `listing.md` 내용 복사
- Content: 무료 ISBN → Black & white / White paper → 8.5x8.5 → **No bleed** → Matte → interior.pdf / cover.pdf 업로드 → **Launch Previewer**로 전 페이지 확인
- Rights & Pricing: 전 세계 판매, 가격 입력 → Publish

# Kapi — KDP 컬러링북 시리즈 (세계 24권 + 한국 24권 = 48권)

전체 기획: `SERIES_PLAN.md`

미국에서 온 카피바라 아이 **카피**가 한국 간식 친구들과 세계를 여행한 뒤 한국을 여행하는 어린이·청소년용(8~14세) 컬러링북 시리즈입니다.

## 폴더 구성

```
kdp-coloring/
  characters.md         캐릭터 12명 설정 + 이미지 프롬프트 (전 권 공통)
  kapi_sheet.md         주인공 카피 캐릭터 시트 프롬프트 (컬러·표정·포즈·선화)
  friends_sheets.md     김미·바나·페피·라미 시트 프롬프트 + 5명 단체 라인업
  book1/
    TODAY.md            ★ 1권 오늘 작업 순서 (여기부터 보세요)
    scenes.md           50장 장면 목록 + 장면별 프롬프트
    listing.md          아마존 등록 문구 (제목·설명·키워드·카테고리)
    pages/              완성 선화 이미지를 01.png ~ 40.png 로 저장
    cover/              front.png / back.png 저장
  book2/scenes.md       2권 Convenience Store Days 50장
  world/usa/            세계 시리즈 1권 미국 (50장 + Kapi Asks! 문구) ← 첫 출간
  book3/scenes.md       3권 Street Food Night Market 50장
  tools/
    build_interior.py   pages/ → KDP 속지 PDF (8.5x8.5, 단면 인쇄)
    build_cover.py      front/back → KDP 표지 PDF (책등 폭 자동 계산)
```

## 명령어

```bash
python3 tools/build_interior.py book1
python3 tools/build_cover.py book1 --pages 106
```

의존성: Python 3, Pillow, reportlab (`pip install pillow reportlab`)

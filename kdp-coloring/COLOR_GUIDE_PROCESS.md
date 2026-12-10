# 컬러 가이드 이북 — 전 과정 (나라별 반복용)

목표: 색칠책 한 권마다 "컬러 가이드" 이북(고정 레이아웃 EPUB) + 전용 표지 + 업로드 가이드 PDF.
핵심 규칙: **색칠책과 선이 100% 같아야 하고, 그 쪽에 나온 캐릭터만** 나온다. 단체 장면 인원도 색칠책 그대로.

## 1. 선화 원본
- 사용자가 준 최종 PDF(예: Korea.pdf)에서 `pdfimages -png`로 3200px 장면 그림 50장을 뽑아 `world/<나라>/color_guide/line/NN.png`(1264px 흑백)로 저장. 미국은 `pages/NN.png`.
## 2. 쪽마다 Canva 채색 (수작업 호출)
1. `create-upload-url` → `curl -X POST -H "Content-Type: application/octet-stream" --data-binary @NN.png URL` → mediaId
2. `generate-image` (imageReferences=[MEDIA id], SQUARE_1_1). 프롬프트: "Color in this exact line drawing. It contains only <그 쪽 등장인물>. Do NOT add any other character; do NOT change, add or remove any line; add no text. Fill existing regions with flat soft pastel storybook colors. <캐릭터별 색> <배경 색>"
3. `get-generate-image-job` 로 완료 확인(결과는 200px 썸네일이라 쓰지 않음, media id만)
4. `create-design`(Instagram Post Square, 이미지 1장만 reference, "edge to edge, no text") → `get-create-design-async-job`(15초·10초 간격)
5. `export-design` png 1264x1264 → curl 로 `raw/NN_raw.png` (URL 서명 오타 주의: 받은 뒤 파일이 PNG인지 확인)
- 한 번에 8개 이상 generate 하면 스키마 오류, 약 28회 연속이면 quota_cooldown → 대기 후 재개(send_later).
## 3. 평탄화 (AI가 선을 바꾸므로 AI 색만 쓰고 선은 원본으로 덮음)
- `DIL=3 python3 -I tools/flatten_color_guide.py NN ...` (영역이 배경으로 번지면 DIL=4). 환경변수 WORLD=korea 등.
- 일부 영역 색 지정: `color_guide/overrides/NN.json` = [[x,y,"#RRGGBB"],...] (700px 좌표). 한 영역에 합쳐진 부분은 `*_post.py`로 좌표 칠하기.
## 4. 검수 (미국과 같은 순서)
- 10쪽씩 contact sheet → 쪽마다 등장인물 수·누구인지, 캐릭터 정규 색(CLAUDE.md), 얼굴 색, 신발(찌니 왼 빨강·오른 파랑), 패니 얼굴 주황·딸기 빨강, 카피 갈색 얼굴·빨간 모자, 코코 분홍 모자, 단체 장면 인원 확인 → 틀린 곳 수정.
## 5. 이북 빌드
- 전용 표지: `tools/make_color_guide_cover.py` (색칠책 표지 + COLOR GUIDE 띠 + 전/후 비교 + 안내). 표지 PDF도 함께 만든다.
- `python3 -I tools/build_color_guide_ebook.py world/<나라> <나라>` → epub, 미리보기 pdf, cover.jpg
## 6. KDP 업로드 안내
- `tools/make_kdp_guide_pdf.py` 로 업로드 가이드 PDF. 주의: 70% 로열티는 전송비 MB당 $0.15 → 파일이 크면 35% 옵션이 유리. AI 생성 콘텐츠 신고 "예". Kindle Previewer 로 사전 확인.
## 7. 마무리
- 커밋·푸시(푸터 규칙), SendUserFile 로 전달, 알려진 흠은 솔직히 보고.

## 캐릭터 색 정본 보충
- 배추(Bechu): 얼굴 연한 노랑초록, 흰 머리띠, 머리 위 잎은 **왼쪽 반 초록 / 오른쪽 반 빨간 김치 잎(고춧가루 점)**, 흰 태권도복+검정 띠, 배에 태극 무늬(외곽선), 빨간 운동화(양쪽 같음).

## 어두운 영역 보정 (평탄화 직후 필수)
- `WORLD=<usa|korea> python3 -I tools/lighten_dark_regions.py` → 선이 아닌 어두운 칠 영역(검정·짙은 회색)을 같은 색상의 진한 중간 톤으로 올림. 눈동자(작고 둥근 것)와 밤하늘 같은 큰 배경은 제외, 원본은 `color_guide/pre_lighten/` 에 백업(재실행 안전).
- 그 뒤 이북을 다시 빌드한다. 외곽선 굵기(선화와 동일)는 일부러 유지한다.

# 배추(Bechu) 캐릭터 시트 — 장면 생성 전에 먼저 확정

패니처럼 나중에 붙이지 않도록, 아래 2장을 먼저 만들어 승인한 뒤 50장 생성을 시작합니다.

## 1. 컬러 시트 (참조용)
```
Cute kawaii chibi character illustration, bold black outlines, flat pastel colors, soft cheerful palette, white background, sticker style, high detail, no text.
Character turnaround sheet: front view, side view, back view.
Bechu: a cheerful BOY, a round chubby kid whose head is a napa cabbage kimchi (layered crinkly pale-green and white leaf head with a few tiny red chili-flake dots), big sparkling eyes, a determined little smile, wearing a plain white taekwondo uniform with a plain belt tied at the waist, round mitten hands, white socks and white sneakers.
```

## 2. 선화 시트 (색칠책 선 기준)
```
Black and white coloring book character sheet, thick bold clean black outlines of uniform thickness, no shading, no gray, pure white background, no letters.
Bechu from three views plus three poses: standing and bowing, a high kick, a victory pose.
Round mitten hands with no pointing fingers, two legs joined to the body, both shoes with socks visible.
```

## 3. 확정 전 점검 (7항목)
1. 눈 2개·입, 배추 잎 머리 모양이 세 방향에서 같은가
2. 양손 둥근 모양(손가락 없음), 양 발 신발·다리 연결
3. 띠는 단색 한 줄(무늬·글자 없음), 도복에 로고 없음
4. 카피·김미·패니와 나란히 놓아도 크기·선 굵기가 비슷한가
5. 회색 얼룩·번짐 없음
6. 이름이 김미와 헷갈리지 않는가 (Bechu)
7. 승인 후 `characters/faces/Bechu.png` 로 얼굴 컷 추출 (`tools/make_faces.py` REGION에 배추 추가)

## 생성 결과 (2026-12, Canva)
- 컬러 시트: Canva 미디어 `MAHdFRT1UJo` → `characters/bechu_color_sheet.png` (작은 미리보기 200px)
- 선화 포즈 시트: Canva 미디어 `MAHdFTCwask` → `characters/bechu_line_sheet.png` (작은 미리보기 200px)
- 원본 해상도 파일은 이 환경에서 내려받지 못해(Canva 다운로드 주소 차단) Canva 링크에서 직접 받아야 합니다.

## 다른 디자인 후보 (Canva 미디어 ID)
- 기존(양배추 머리 소년): MAHdFRT1UJo
- A 양배추 몸통: MAHdFVXi5oQ
- B 김치 항아리: MAHdFbz5Bt8
- C 양배추 잎 모자 쓴 아이: MAHdFX--gT0

## 잎이 하늘로 솟은 디자인 (참고 이미지 반영)
- D 둥근 흰 얼굴 + 솟은 배추잎 + 도복: MAHdFTyMofg
- E 둥근 양배추 몸통 + 솟은 잎 + 머리띠: MAHdFfUvj78
- 선화 포즈 시트(엄지척·발차기·인사): MAHdFd8rKuE → `characters/bechu_line_sheet_leaves_up.png` (1920×1080 원본)
- 다운로드는 export-download.canva.com 허용 후 Canva 디자인 내보내기로 받음 (미디어는 직접 내보낼 수 없어 디자인에 올려 내보냄)

## 반반 색·승리 V 디자인
- F 잎 한쪽 빨강·한쪽 초록: MAHdFYWFzLg
- G 승리 V 손짓 + V자로 벌어진 잎(초록): MAHdFZnDh6M
- H F+G 합침(V자 잎 한쪽 빨강, 승리 포즈): MAHdFVUsvSI
- 색칠책이라 선화에서는 빨강/초록 차이를 잎 무늬(빨강 쪽은 양념 점무늬)로만 구분합니다.
- V 손짓은 손바닥이 앞을 향한 평화 V만 사용(뒤집힌 V 금지).

## 캐릭터화 F 후보 (Canva media id)
- F2 food style (큰 둥근 배추 머리+작은 도복 몸): MAHdFfT11mg
- F3 cabbage body (배추 통째 몸+머리띠): MAHdFdCEmTg
- F2 line sheet (엄지척·발차기·인사): MAHdFayClN4

## I 조합안 (사용자 참고: 배추 몸 + 초록/빨강 반반 잎 머리)
- color: MAHdFVAmSk0
- line: MAHdFbQvJxM

## I2 수정안 (옆모습 눈 앞으로, 빨간 신발, 검은 띠)
- color: MAHdFSQp8SY
- line: MAHdFbV2jKE

## I3 (배에 태극문양 추가, 고해상도 1920x1080)
- color: MAHdFXPLxBo -> characters/bechu_color_sheet_hi.png
- line: MAHdFXlk-Ns -> characters/bechu_line_sheet_hi.png

## 확정 (2026-12)
I3 확정: characters/bechu_color_sheet_hi.png, bechu_line_sheet_hi.png. 선화 손은 프롬프트에서 mitten fists로 고정. make_prompts.py DNA 갱신, prompts_full.md 재생성.

## 시험 장면 (Canva media)
- 02: MAHdFReSKsM
- 26: MAHdFcm_1dA
- 23: MAHdFTiclGI

## 재시험 (outline-only, 4명 분할)
- 선화 시트(띠 윤곽만): MAHdFQ3YixM
- 02A: MAHdFfhaqak / 26A: MAHdFfsvzlo / 24: MAHdFWHKdL4

## v3 (시트 업로드 참고 MAHdFtsapm8 = characters/intro.png)
- 02A: MAHdFvGIVZc / 26A: MAHdFiniu1Q / 24: MAHdFuRL7uc

## v4 (시트 첨부 + 글자·옷 금지, 1600px 정사각 내보내기)
- 02A: MAHdFgFtjRg / 26A: MAHdFgltNY0 / 24: MAHdFlaeCSY

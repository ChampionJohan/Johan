# 1편 5분판 진행 상황 (2026-12-11)

영상 파일은 git 제외 → 아래 Canva 영상 ID 로 다시 받을 수 있음(Canva 프로젝트에 저장됨). 로컬: longform/mini/ep1f/ (신규), ep1n/ (구 8클립).

## 신규(ep1f) — 검수 통과
| 번호 | 내용 | Canva 영상 ID |
|---|---|---|
| 1 | 프롤로그: 늙은 동물 탐험가가 별 봉랍 편지를 보냄 | VAHdbUEPeVM |
| 2 | 카피(브라질 강가) 편지 받음 | VAHdbUfzMpA |
| 3 | 라미(한국 재래시장 분식점) | VAHdbZbEDU4 |
| 4 | 찌니(대만 찜기 가게) | VAHdbUlz1yg |
| 5 | 필레몬(런던 도서관)·타비타(멕시코시티 화랑, 서쪽) | VAHdbQxZyEA |
| 7 | 필레몬 열쇠, 카피가 일기를 읽자 빛남, 라미 "Wow!" | VAHdbnAlKaU |
| 11 | 타비타가 바람을 느껴 비밀 통로로 안내 | VAHdbpyVt10 |
| 13 | 자정 종소리, 네 방향 빛이 바닥 나침반에 모임 | VAHdbuwXmtM |
| 6 | 다섯 친구가 뉴욕 미술관 뒷문에서 만남, 로코가 지켜봄 | VAHdbWny1kM |

## 재사용 후보(ep1n, 구 클립) — 7번 이후에 맞게 수정 필요
구 클립1(일기 발견, 시험 생성) VAHdbNHVA2E · 구2(별 지도) VAHdbPV6NR8 · 구3(로코·브루노) VAHdbOwILyY · 구4(공룡 추격) VAHdbCUIdwQ · 구5(묶음) VAHdbMGCN10 · 구6(찐빵 나눔) VAHdbLKMuQU · 구7(로코 탈출) VAHdbP66mYs · 구8(낙서·일출) VAHdbOgiaW8

## 남은 일(7~20)
계획서 EP1_5MIN_PLAN.md 의 승·전·결 표 참고. 수정 요청 3건(Wow 앞당기기, 지도 1개, 로코 입 클로즈업) 반영.
조립: `python3 -I tools/make_native_ep.py longform/mini/ep1f lines.json --music longform/mini/ep1s/music.wav --out EP1_v4.mp4` (lines.json 에 a,b 구간과 자막 문구; 의성어 자막 기능은 아직 미구현 → 추가 필요).

## 검수 때 반드시 확인
한 장면에 같은 캐릭터 2명 중복(찌니 중복 사례 있었음), 알파벳 글자·간판 글자, 사람 모습, 얼굴 가려진 늙은 탐험가의 동물다움.

## 재사용 확정(구 클립 → 신 번호, ep1f 에 복사함)
8=구2(별 지도) · 9=구3(로코·브루노) · 10=구4(공룡 추격) · 12=구5(묶음) · 14=구6(찐빵 나눔). 
새로 만들 것: 11(타비타 통로) · 13(자정 종소리) · 15 · 16(구7 로코 입 보강 재제작) · 17(지붕 추격) · 18(구8 지도 1개 재제작) · 19 · 20.

- 클립15 VAHdbviw1Rs 통과 (브루노 열쇠 위치)
- 클립16 v2 VAHdcPRAgHo 통과 (카피가 밧줄을 벗고 일어섬 → 17번과 연결; v1 VAHdbqbi6WM 폐기)
- 클립17 VAHdcEoQUQ8 통과 (지붕 추격, 타비타 손전등)
- 클립18 VAHdcO3UpL0 통과 (지도 1장, 낙서)
- 클립19 VAHdcPvLHwI 통과 (나침반·필레몬 쪽지)
- 클립20 VAHdcNVRmS0 통과 (엔딩)
- 조립 완료: ep1f/EP1_Starlight_v4.mp4 (301.7초, 20클립, 영어 자막 + 5분 배경음악)

## 오프닝 영상 (2026-12-12, 검수 통과, 사람 없음·캐릭터 중복 없음)
- 오프닝 1부(다섯 친구 각자 달림) Canva VAHdegQXY2E → ep1v3/open_a.mp4
- 오프닝 2부(다섯 친구 함께, 별을 향해 달려감) Canva VAHdehAClSU → ep1v3/open_b.mp4
- 조립: ep1v3/OPENING.mp4 (27.5초 = 1부 15초 + 2부 12.5초, FINAL_opening.mp3 v8 음악)

## 오프닝 v2 (2026-12-12, 새 디자인: 필레몬 빨강 넥타이·허그윙·찌니 중국·필레몬 뉴욕)
- 1부 VAHde0XUcCc → ep1v3/open_a2.mp4, 2부 VAHdexxawtk → ep1v3/open_b2.mp4, 조립 ep1v3/OPENING_v2.mp4 (27.5초)
- 주의: 허그윙 날개가 깃털 날개처럼 나옴(날개막 아님); 일부 컷에서 눈 감은 표정.

## 오프닝 v3 (2026-12-12): 허그윙 비막 교정 + 라미 국자
- 허그윙 컷 VAHdexl9F2s(ep1v3/hug_glide2.mp4, 기준 시안 MAHde8gCpog), 라미 국자 컷 VAHde4E0L3c(rami_ladle.mp4), 2부 VAHdezWWADE(open_b3.mp4), 1부의 카피·찌니·필레몬 컷은 open_a2(VAHde0XUcCc) 재사용.
- 조립 ep1v3/OPENING_v3.mp4 (27.5초). 남은 점검: 2부에서 라미 머리에 흰 요리사 모자가 얹힌 컷, 허그윙 꼬리가 줄무늬(너구리처럼) 보이는 컷.

## 오프닝 v4 (2026-12-12): 허그윙 지상 이동·라미 베레모만·필레몬 꼬리 없음
- 2부 VAHdfOjWzzk(open_b4), 허그윙 걷기 VAHdfCxyhUM(hug_walk), 필레몬 꼬리 없음 VAHdfKy49lQ(phil_notail), 라미 국자 VAHde4E0L3c, 카피·찌니 open_a2(VAHde0XUcCc)
- 조립 ep1v3/OPENING_v4.mp4 (27.5초)

## 오프닝 v5 (2026-12-12): 단체 컷 소품 제거(국자 없음), 뒷모습 구간 제외
- 2부 VAHdfJ8ZfCA(open_b5, 앞 10초 사용). 조립 ep1v3/OPENING_v5.mp4 (27.5초)

## 본편 제작 로그 (새 디자인 기준, 2026-12-12)
- 클립 3 통과 VAHdfD_qurg → ep1v3/c03.mp4 (흰 망토 탐험가 1명, 어린 로코 사진, 금 별 봉랍 5개, 종이 새, 대사 "One last journey. One last chance." 음성 확인). 주의: 의자 뒤로 줄무늬 꼬리가 보임(너구리처럼) → 필요하면 후속에서 보정.

- 클립3 v4 후처리: 첫 5초 상단 확대 크롭으로 의자 꼬리 제거, 0~9.6초 오디오 무음 처리(책상 시계 똑딱 소리 제거, 대사 구간만 유지).
- 클립3 재수정: 효과음 복원(원본 오디오), 5초 지점 0.6초 크로스페이드로 컷 전환 완화.
- 클립3: 0~9.6초 앰비언스(시계 똑딱) 음량 20%로 축소.
- 클립3: 시계 똑딱 지점(약 0.57초 간격)만 국소 감쇠, 종이 소리 보존; 원본 음량 복원.
- 클립3: 0~9.4초 원본 앰비언스(시계/테엽 소리) 제거, 합성 룸톤+종이 바스락으로 대체. 대사는 원본.
- 클립3: 오디오 원본 그대로 복원(효과음 가공 모두 취소), 5초 크로스페이드만 유지.

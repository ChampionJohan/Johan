# KDP 등록 정보 — Kapi's World Trip: England (페이퍼백만, 전자책 없음)

## 1. 올릴 파일 (2개)
| 항목 | 파일 | 규격 |
|---|---|---|
| 본문 | `interior.pdf` | 110쪽, 8.5×8.5in, 흑백, 한 면 인쇄 |
| 표지 | `KDP_England_cover.pdf` (= `cover.pdf`) | 앞·뒤·책등 한 장, 17.5×8.75in(블리드 포함), 책등 약 0.25in (110쪽, 흰 종이 기준) |
| 쪽수 변경 시 | `python3 tools/build_cover.py world/england --pages N` | 책등 다시 계산 |

## 2. 책 정보 — KDP "Paperback Details" 화면
| 칸 | 입력값 |
|---|---|
| Language | English |
| Book Title | Kapi's World Trip |
| Subtitle | England: A Storybook Coloring Book with Questions and a Union Jack to Color for Ages 4-14 |
| Series | Kapi's World Trip (Book 3 — USA 1권, Korea 2권 번호에 맞출 것) |
| Author | Jaehyuk Choi (Korea 편과 동일하게 유지) |
| Contributors | 없음 |
| Age range | 4–14 (Reading age 4–14) |
| Adult content | No |

## 3. 책 소개 (Description, 복사용)
> Welcome to England with Kapi the capybara and friends!
>
> Kapi, his twin sister Coco and their snack friends fly to England, where a roast-beef girl named Roasty joins the fun. Ride a red double-decker bus, meet Big Ben, enjoy afternoon tea, play tennis, then travel to Stonehenge, Edinburgh and the Cotswolds before a train takes them to France.
>
> Inside:
> - 50 big coloring pages with simple, bold lines
> - A short story on every page, with the hint to a fun question hidden inside
> - "Friends Ask!" questions about England, with an answer key at the end
> - A Union Jack flag page to color
> - Single-sided pages so markers will not bleed through
>
> Color, read and answer your way around England. Next stop: France!

## 4. 키워드 7칸 (각 50자 이내)
1. england coloring book for kids
2. storybook coloring book with questions
3. london big ben double decker coloring pages
4. capybara coloring book ages 4-8
5. travel around the world coloring book
6. learn about england and united kingdom for children
7. kawaii cute coloring book for kids

## 5. 카테고리 (2~3개 선택)
- Books › Children's Books › Activities, Crafts & Games › Coloring Books
- Books › Children's Books › Geography & Cultures › Explore the World
- Books › Children's Books › Education & Reference › Travel (노출이 적으면 교체)

## 6. 가격·배포 — KDP "Paperback Rights & Pricing" 화면
| 항목 | 값 |
|---|---|
| 가격(Amazon.com) | **$9.99** |
| 인쇄 | Black & white interior, **White paper**, Matte cover |
| 인쇄비(참고) | 흑백 110쪽 대략 $2.1~2.4, 로열티 약 60% → 권당 약 $3.6 (최종 값은 KDP 로열티 계산기에서 확인) |
| 판매 지역 | All territories, 다른 마켓 가격은 자동 환산 후 확인 |
| 전자책 | 만들지 않음 |

## 7. KDP 화면 순서대로 따라 하기
1. KDP → Bookshelf → **+ Create → Paperback**
2. Paperback Details: 위 2·3·4·5번 입력 → Save and Continue
3. Paperback Content
   - ISBN: **Get a free KDP ISBN** (Imprint: Independently published)
   - Print Options: Interior **Black & white interior with white paper** / Trim size **8.5 x 8.5 in** / Bleed **No bleed** (본문) / Cover finish **Matte**
   - Manuscript: `interior.pdf` 업로드
   - Book Cover: **Upload a cover you already have (print-ready PDF)** → `KDP_England_cover.pdf` 업로드
   - AI-generated content 질문: 그림은 AI 도구로 만들었으므로 **Yes** 로 정직하게 응답 (images 항목)
   - **Launch Previewer** 로 110쪽, 테두리 잘림, 책등 위치, 뒷표지 오른쪽 아래 바코드 빈칸 확인 → Approve
4. Paperback Rights & Pricing: 6번 입력 → Save
5. (권장) **Order proof copy** 1권으로 선 굵기·표지 색 확인 → 이상 없으면 Publish

## 8. 출간 전 마지막 점검
1. Previewer 오류가 0개인지 (본문·표지 둘 다)
2. 표지 글자 "Kapi's World Trip / England" 철자, 뒷표지 문구 확인
3. 정답 페이지(마지막 쪽) 번호·정답이 본문 질문과 맞는지 (1~50번)
4. 다음 권: France (49·50번에서 예고)

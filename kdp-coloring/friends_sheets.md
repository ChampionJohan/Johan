# 김미·바나·찌니·라미 캐릭터 시트 프롬프트

> 방식은 `kapi_sheet.md`와 같습니다. **A(컬러 기준) → B(표정) → C(포즈) → D(선화)** 순서로 만들고, B~D는 A 이미지를 첨부해 생성합니다.
> 각 캐릭터의 **DNA 문장은 매번 똑같이 복사**하십시오. 단어를 바꾸면 외형이 바뀝니다.

## 키 비율 (단체 장면용, 카피 = 100)

| 카피 | 바나 | 김미 | 라미 | 찌니 |
|---|---|---|---|---|
| 100 | 90 | 80 | 75 | 50 |

---

## 1. 김미 (Kimmy): 삼각김밥, 수줍은 가이드

**DNA**
```
Kimmy, a cute triangle rice ball character with softly rounded corners, a white rice body with tiny rice grain dots,
a dark green seaweed sheet wrapped around the lower half like a little dress, a small orange filling peeking out at the top like a hair tuft,
big round shiny eyes, a shy small smile, pink blush, tiny arms and short legs, holding a small red triangle guide flag
```

| 요소 | HEX |
|---|---|
| 밥 | `#FAF7F0` |
| 김 | `#2F3B2F` |
| 속재료(머리 술) | `#F4A261` |
| 깃발 | `#E85D5D` |
| 볼터치 | `#F4A7B9` |

**주의**: 특정 편의점 삼각김밥 포장지(비닐, 번호 띠, 로고)는 그리지 않습니다.

---

## 2. 바나 (Bana): 한옥 지붕을 쓴 바나나우유 팩, 다정한 언니

**DNA**
```
Bana, a cute banana-yellow box-shaped milk carton character whose top is a traditional Korean hanok tiled roof (a small curved giwa roof with gently upturned eaves) instead of a carton top, a pink bendy straw poking out of the roof like a chimney, a gentle face on the front: half-moon smiling eyes and soft pink blush, a small flower hairpin tucked under the roof eave, a little hanbok norigae tassel ornament hanging on one side, small round hands, short legs
```

| 요소 | HEX |
|---|---|
| 몸통 | `#FFE27A` |
| 한옥 기와지붕 | `#5B6770` (기와) / `#C68B59` (처마 나무) |
| 빨대(굴뚝) | `#F4A7B9` |
| 노리개 술 | `#E85D5D` |
| 꽃핀 | `#F4A7B9` |

**콘셉트**: 우유팩의 뾰족한 윗부분 대신 **한옥 기와지붕**을 얹고, 빨대는 굴뚝처럼 지붕 위로 나옵니다. 노리개와 꽃핀으로 조선 아가씨 분위기를 냅니다.
- 실제 바나나우유의 단지 모양과 완전히 다른 실루엣이라 상표 위험이 사라집니다.
- 한국적인 요소가 한눈에 보여 해외 독자에게도 특징이 분명합니다.

**주의**: 특정 인물이나 기존 캐릭터를 모델로 삼지 않습니다. 정면에 반드시 얼굴이 오도록 `the face is always on the front panel`을 덧붙이십시오.

---

## 3. 찌니 (Jjinny): 매운 병아리, 열정 사고뭉치

**DNA**
```
Jjinny, a tiny round baby chick, bright red fluffy body, a single small flame-shaped tuft on the head (orange and yellow),
big sparkling excited eyes, a small orange beak, tiny wings, small orange feet,
a mint-green sporty headband, little white sneakers, often with a small sweat drop
```

| 요소 | HEX |
|---|---|
| 몸통 | `#E84A3A` |
| 불꽃 깃털 | `#FF9F1C` / `#FFD23F` |
| 부리·발 | `#F4A261` |
| 머리띠 | `#8FD3C7` |
| 운동화 | `#FFFFFF` |

**주의 (가장 중요)**: 빨간 매운맛 닭 캐릭터는 실제 라면 브랜드의 마스코트와 혼동될 위험이 가장 큽니다.
- 완성 후 **실제 브랜드 마스코트와 나란히 놓고 비교**하십시오. 체형, 얼굴, 불꽃 모양, 포즈가 닮았으면 다시 만듭니다.
- 차별화 포인트 3가지(**아기 병아리 체형, 민트 머리띠, 흰 운동화**)는 빼지 마십시오.
- 이름, 표정, 포즈에서 특정 라면 포장을 떠올리게 하는 요소는 넣지 않습니다.

---

## 4. 라미 (Rami): 컵라면, 느긋한 야식왕 (2권 편의점 점장)

**DNA**
```
Rami, a cute noodle cup character, a cream paper cup body with a simple wavy line pattern band and no logo or letters,
fluffy curly yellow noodle hair piled on top, a tiny green onion flake and a small egg slice in the hair,
a pair of wooden chopsticks crossed in the hair like a hairpin, sleepy half-closed eyes, a relaxed happy smile,
small curly steam lines above the head, small hands, short legs
```

| 요소 | HEX |
|---|---|
| 컵 | `#FFF3D6` |
| 물결 띠 | `#E07A5F` |
| 면 머리 | `#F6D365` |
| 젓가락 | `#C68B59` |
| 파 | `#7BC47F` |

**주의**: 특정 컵라면 디자인(색 조합, 로고 위치, 글자)은 따라 하지 않습니다. 2권에서는 줄무늬 앞치마를 입힙니다: `wearing a striped store apron`.

---

## 공통 프롬프트 템플릿

**A. 컬러 기준 시트**
```
Character design turnaround sheet of [DNA 붙여넣기].
Cute kawaii chibi style for a kids and teens coloring book series,
three views side by side: front view, side view, back view, full body, standing pose,
thick bold black outlines, flat pastel colors, no gradients, no shading,
plain white background, evenly spaced, same size in each view, no text, no labels
```

**B. 표정 시트** (A 첨부)
```
Using the exact same character as the attached image, create an expression sheet:
a 3x2 grid of portraits showing happy smile, sleepy, surprised, excited with sparkles, confused with a question mark, shy blush.
Keep every design detail identical. Thick bold black outlines, flat pastel colors, white background, no text
```

**C. 포즈 시트** (A 첨부, 캐릭터별 포즈는 아래 표 참고)
```
Using the exact same character as the attached image, create a pose sheet with 6 full-body poses in a 3x2 grid:
[포즈 6개].
Keep proportions, details and colors identical. Thick bold black outlines, flat pastel colors, white background, no text
```

| 캐릭터 | 포즈 6개 (영문) |
|---|---|
| 김미 | `waving the guide flag, pointing at a map, bowing politely, walking, eating with chopsticks, hiding shyly behind hands` |
| 바나 | `waving hello, pouring a drink, reading a book, hugging, holding an umbrella, giving a thumbs up` |
| 찌니 | `jumping with joy, running fast, eating spicy food with flames, cheering with wings up, kicking in taekwondo, sweating and fanning` |
| 라미 | `yawning, stirring a pot of noodles, sitting at a store counter, sweeping, sleeping on a stool, giving a relaxed peace sign` |

**D. 선화 기준 시트** (A 첨부)
```
Convert the attached character into black and white coloring book line art:
front view and side view, full body, the same proportions and details,
thick clean black outlines of uniform thickness, large simple shapes, no shading, no gray,
no color fill, pure white background, no text
```

---

## E. 단체 라인업 (5명 A 시트를 모두 첨부한 뒤)

```
Using the exact same five characters as the attached images, create a group lineup:
from left to right Bana, Kimmy, Kapi in the center, Rami, Jjinny, all standing side by side and smiling at the viewer.
Height ratio: Kapi 100, Bana 90, Kimmy 80, Rami 75, Jjinny 50.
Cute kawaii chibi style, thick bold black outlines, flat pastel colors, white background, no text
```

이 단체 컷은 **1권 앞표지의 기본 그림**으로도 쓸 수 있습니다.

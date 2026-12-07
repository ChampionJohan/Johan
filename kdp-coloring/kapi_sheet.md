# 카피(Kapi) 캐릭터 시트 프롬프트

> 사용 도구: ChatGPT 이미지 생성 (Midjourney·Color Koala에도 그대로 사용 가능)
> 순서: **A(컬러 기준 시트) → B(표정) → C(포즈) → D(선화)**. A에서 마음에 드는 1장이 나오면, 이후에는 그 이미지를 첨부하고 생성합니다.

## 카피 DNA (모든 프롬프트에 똑같이 복사, 단어를 바꾸지 마십시오)

**콘셉트 (2026-12 변경)**: 미국에서 온 카피바라 아이. 아마존 주 독자인 미국 아이들이 "나와 같은 아이"로 느끼도록 미국 스타일로 바꿨습니다.

```
Kapi, a chubby round capybara kid from America, short stubby legs, small round ears, a wide gentle snout with a big flat nose, small calm dot eyes with soft pink blush, warm light-brown fur, wearing a red baseball cap slightly tilted, a blue denim jacket over a white t-shirt with a small yellow star, red high-top sneakers, a small yellow backpack with a red heart keychain, a mint-green camera on a strap
```

| 요소 | 색상 | HEX |
|---|---|---|
| 털 | 따뜻한 연갈색 | `#B8875A` |
| 볼터치 | 연분홍 | `#F4A7B9` |
| 야구모자 | 빨강 | `#E63946` |
| 청재킷 | 데님 파랑 | `#4A7BB7` |
| 티셔츠 / 별 | 흰색 / 노랑 | `#FFFFFF` / `#F7C948` |
| 하이탑 운동화 | 빨강 | `#E63946` |
| 배낭 | 노랑 | `#F7C948` |
| 카메라 | 민트 | `#8FD3C7` |

**주의**: 성조기 무늬, 실제 야구팀·브랜드 로고는 넣지 않습니다. 모자 앞면은 비워 두거나 작은 별만 넣습니다.

## A. 컬러 기준 시트 (턴어라운드) — 가장 먼저

```
Character design turnaround sheet of [카피 DNA 붙여넣기].
Cute kawaii chibi style for a kids and teens coloring book series, 2.5 heads tall,
three views side by side: front view, side view, back view, full body, standing pose,
thick bold black outlines, flat pastel colors, no gradients, no shading,
plain white background, evenly spaced, same size in each view, no text, no labels
```

**검수**: 정면·옆·뒤 모두 야구모자, 청재킷, 배낭, 카메라 위치가 같은지 확인합니다. 다르면 다시 생성합니다.

## B. 표정 시트 (A 이미지 첨부 후)

```
Using the exact same character as the attached image, create an expression sheet:
a 3x2 grid of head-and-shoulders portraits showing
happy smile, sleepy, surprised, excited with sparkles, confused with a question mark, shy blush.
Keep the red baseball cap, denim jacket and fur color identical in every portrait.
Thick bold black outlines, flat pastel colors, white background, no text
```

## C. 포즈 시트 (A 이미지 첨부 후)

```
Using the exact same character as the attached image, create a pose sheet with 6 full-body poses
in a 3x2 grid: waving hello, walking with a suitcase, sitting and eating noodles with chopsticks,
taking a photo with the camera, sleeping curled up, jumping with joy.
Keep proportions, outfit and colors identical. Thick bold black outlines, flat pastel colors,
white background, no text
```

## D. 선화 기준 시트 (A 이미지 첨부 후) — 속지 일관성용

```
Convert the attached character into black and white coloring book line art:
front view and side view, full body, the same proportions and outfit,
thick clean black outlines of uniform thickness, large simple shapes, no shading, no gray,
no color fill, pure white background, no text
```

이후 모든 속지 장면을 생성할 때 **A(컬러)와 D(선화) 두 장을 함께 첨부**하면 외형이 가장 잘 유지됩니다.

## 자주 생기는 문제와 해결

| 문제 | 해결 문장 (프롬프트 끝에 추가) |
|---|---|
| 카피가 너무 사실적으로 나옴 | `simple cartoon, not realistic, no fur texture` |
| 장마다 모자 색·모양이 바뀜 | `the red baseball cap must look exactly like the reference` |
| 선이 가늘어짐 | `outline thickness about 6 pixels at 2048px width` |
| 글자가 들어감 | `absolutely no letters, words or numbers anywhere` |
| 다른 동물(햄스터·곰)처럼 보임 | `capybara with a long rectangular snout, not a hamster or bear` |

## 다른 캐릭터에도 같은 방식 적용

`characters.md`의 캐릭터 문장을 "카피 DNA" 자리에 넣고 A → D 순서로 똑같이 만듭니다. 1권에 필요한 캐릭터는 카피, 김미, 바나, 호토, 라미 5명입니다.

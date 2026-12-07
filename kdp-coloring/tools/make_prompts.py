#!/usr/bin/env python3
"""scenes.md + 캐릭터 DNA → 장면별 '복사해서 바로 붙여넣는' 완성 프롬프트(prompts_full.md) 생성.
사용: python3 tools/make_prompts.py book1
"""
import re
import sys

STYLE = ("Black and white coloring book page for kids and teens, cute kawaii chibi characters, "
         "thick bold clean black outlines of uniform thickness, large simple shapes, not too many tiny details, "
         "large open areas that are easy to color, simple background with at most 5 big objects, no patterns on seats, fabric or walls, no tiny repeated textures, "
         "no shading, no gray tones, no color fill, pure white background, square 1:1 composition, "
         "rounded rectangle border frame, absolutely no letters, words or numbers anywhere, no watermark. "
         "Every character has round mitten hands (never pointing fingers), two legs joined to the body and both shoes with socks visible, "
         "every prop (sticks, marshmallows, flags, bowls) uses the same thick outline as the characters with rounded corners, "
         "all eyes, noses and mouths are clean closed outlines with no smudges and no gray fill. "
         "IMPORTANT: draw belts, skirts, shoes, sneakers, hats, sashes and flags as OUTLINES ONLY with an empty white interior, "
         "absolutely NO solid black or dark filled areas anywhere (only the small round eye dots may be black), nothing is colored in or red, "
         "no part of any prop covers a character's face, snout or nose. "
         "Never draw the Korean national flag or any trigram bars: if a flag or banner is needed draw it as a plain EMPTY rectangle with nothing inside (the real flag is added later by a tool).")

DNA = {
    "카피": "Kapi: a chubby round capybara kid (clearly a capybara, not a bear: a long wide rectangular snout with a big flat nose, tiny round ears on top) with short stubby legs, small calm dot eyes, a baseball cap slightly tilted, a denim jacket over a t-shirt with a small star, high-top sneakers, a small backpack with a heart keychain, a camera on a strap",
    "김미": "Kimmy: a cute soft triangle rice ball girl with very rounded corners, a big red ribbon bow and a small salmon-bun tuft on top, a pleated skirt wrapped around the lower half, drawn as an outline with an empty white interior (not filled), big round sparkling eyes, rosy cheeks, tiny arms holding a small triangle guide flag, mary-jane shoes",
    "바나": "Bana: a snowman-shaped girl made of two stacked parts (an egg-shaped oval head, a round chubby body), pale banana-yellow color, half-moon smiling eyes and rosy cheeks, a small traditional Korean hanok roof with red roof tiles on top of the head, a bright yellow bendy straw poking out of the roof like a chimney, a banana-shaped hairpin, a hanbok skirt, a norigae tassel, Korean flower-pattern rubber shoes (kkotgomusin)",
    "찌니": "Jjinny: a BOY, a round chubby white steamed-bun (jjinppang) character, NOT a chick and not yellow, with a soft pure white fluffy steamed-bun body (NOT red), a puff of white curly steam rising from the top of the head (steam, never fire or flame), big sparkling eyes, a small yellow beak, tiny wings with a white wristband, mismatched high-top sneakers drawn as outlines with empty white interior (left and right differ only in a small star on the left and stripe on the right)",
    "라미": "Rami: a laid-back BOY, a round ball of wavy ramen noodles with a cute face, thick bold eyebrows, a mischievous grin, the noodles hanging down like reggae dreadlocks, a yellow pot lid worn on top like a tilted beret, a fried egg hair clip, chopsticks tucked in the noodles, a wide cheerful grin, red sandals with white socks",
    "코코": "Coco, Kapi's twin sister: a chubby round capybara girl (long wide rectangular snout, tiny round ears) with a pink backwards baseball cap, a side ponytail with a scrunchie, a denim overall dress over a striped tee, pink high-top sneakers, a heart-shaped crossbody bag",
    "떡이·볶이": "Tteoki and Bokki: two small cylindrical rice cake twins with sauce-red cheeks and playful grins",
    "도기": "Doggy: a corn dog character with crispy potato cube coating, a sugar sprinkle and a sporty headband",
    "붕순이": "Bungi: a fish-shaped pastry with golden waffle texture and a heart-shaped belly",
    "패니": "Panny: an American cheerleader girl with a simple clean face (two big round eyes, tiny nose dot, small smile; the whipped cream hair sits clearly above the face and never overlaps it) whose body is a stack of three fluffy pancakes, a puffy whipped cream hairdo with a strawberry on top like a tiny hat, big bright eyes and a big smile, a blue-and-white cheerleader skirt with a white star, star pom-poms, white sneakers with red laces",
    "배추": "Bechu: a cute food-mascot (NOT a human kid, no hair, no skin): a plump pale-yellow-green napa-cabbage body with a big round face (two oval black eyes with highlights, pink blush, small open smile) and a white headband; on top of the head ruffled cabbage leaves with veins, the LEFT half plain leaf and the RIGHT half red kimchi leaf with chili-flake dots, split down the center and sitting directly above the face; a small round taegeuk (yin-yang swirl) emblem on the belly above a plain belt band knotted at the waist, drawn as an outline with an empty white interior (never filled black); round mitten fists, short legs, white socks and RED sneakers (same on both feet); in side view the eye and cheek are on the front of the face",
    "호떡 할아버지": "Grandpa Hotteok: a flat round pancake grandpa with a honey drip mustache, small round glasses and a vest",
}
ALL = ["카피", "코코", "김미", "바나", "찌니", "라미"]


def main():
    book = sys.argv[1]
    rows = []
    for line in open(f"{book}/scenes.md", encoding="utf-8"):
        m = re.match(r"\| (\d\d) \| (.+?) \| (.+?) \| `(.+)` \|", line)
        if m:
            rows.append(m.groups())
    out = [f"# {book} 장면별 완성 프롬프트 ({len(rows)}장)\n",
           "각 블록을 **통째로 복사**해 ChatGPT·Gemini 등에 붙여 넣으십시오.",
           "캐릭터 시트(컬러 기준 이미지)가 있으면 **함께 첨부**하면 외형이 유지됩니다.",
           "저장 파일명: 블록 제목의 번호 그대로 `01.png` ~ `50.png`\n"]
    for no, title, cast, scene in rows:
        names = [n for n in DNA if n in cast]
        if "전원" in cast:
            names = ALL + [n for n in names if n not in ALL]
        chars = " ".join(DNA[n] + "." for n in names)
        count = (f"Exactly {len(names)} {"character appears" if len(names) == 1 else "characters appear"} in this picture, no more and no fewer: "
                 + ", ".join(n.split(":")[0].split(",")[0] for n in (DNA[x] for x in names)) + ". ")
        if "카피" in names or "코코" in names:
            count += ("Kapi and Coco are capybaras in every angle: in side or three-quarter view keep the long wide blunt rectangular snout with a big flat nose "
                      "and tiny round ears on top of the head, never a bear or dog face. ")
        count += "Every character keeps the same outfit as in the reference sheet; no costume changes. "
        out.append(f"## {no}. {title}\n\n```\n{STYLE}\n{count}\nCharacters: {chars}\nScene: {scene}.\n```\n")
    path = f"{book}/prompts_full.md"
    open(path, "w", encoding="utf-8").write("\n".join(out))
    print(f"{path}: {len(rows)}장")


if __name__ == "__main__":
    main()

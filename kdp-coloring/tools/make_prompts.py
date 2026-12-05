#!/usr/bin/env python3
"""scenes.md + 캐릭터 DNA → 장면별 '복사해서 바로 붙여넣는' 완성 프롬프트(prompts_full.md) 생성.
사용: python3 tools/make_prompts.py book1
"""
import re
import sys

STYLE = ("Black and white coloring book page for kids and teens, cute kawaii chibi characters, "
         "thick bold clean black outlines of uniform thickness, large simple shapes, not too many tiny details, "
         "no shading, no gray tones, no color fill, pure white background, square 1:1 composition, "
         "rounded rectangle border frame, absolutely no letters, words or numbers anywhere, no watermark.")

DNA = {
    "카피": "Kapi: a chubby round capybara kid (clearly a capybara, not a bear: a long wide rectangular snout with a big flat nose, tiny round ears on top) with short stubby legs, small calm dot eyes, a baseball cap slightly tilted, a denim jacket over a t-shirt with a small star, high-top sneakers, a small backpack with a heart keychain, a camera on a strap",
    "김미": "Kimmy: a cute soft triangle rice ball girl with very rounded corners, a big red ribbon bow and a small salmon-bun tuft on top, a pleated seaweed skirt wrapped around the lower half, big round sparkling eyes, rosy cheeks, tiny arms holding a small triangle guide flag, mary-jane shoes",
    "바나": "Bana: a cute rounded soft-cornered milk carton girl (not a jar, not boxy) whose top is a small traditional Korean hanok tiled roof with upturned eaves, a bendy straw poking out of the roof like a chimney, a banana-shaped hairpin under the eave, half-moon smiling eyes on the front, a hanbok skirt with a small banana pattern, a norigae tassel, small round hands, short legs",
    "페피": "Peppy: a round chubby blue chick (not red, no flame) with a red chili-pepper-shaped tuft on the head, a red-and-blue taegeuk swirl circle on the belly, big sparkling eyes, a small yellow beak, tiny wings with a sporty wristband, bold red high-top sneakers",
    "라미": "Rami: a cute yellow Korean aluminum ramen pot with two little handles as arms, the pot lid worn like a tilted beret, curly noodle hair spilling out, a fried egg hair clip, chopsticks tucked in the hair, a cheerful sleepy-eyed smile, comfy slippers",
    "카피걸": "Kapi's twin sister: a chubby round capybara girl (long wide rectangular snout, tiny round ears) with a pink backwards baseball cap, a side ponytail with a scrunchie, a denim overall dress over a striped tee, pink high-top sneakers, a heart-shaped crossbody bag",
    "떡이·볶이": "Tteoki and Bokki: two small cylindrical rice cake twins with sauce-red cheeks and playful grins",
    "도기": "Doggy: a corn dog character with crispy potato cube coating, a sugar sprinkle and a sporty headband",
    "붕순이": "Bungi: a fish-shaped pastry with golden waffle texture and a heart-shaped belly",
    "패니": "Panny: a cheerful retro diner roller-skating pancake girl, round pancake body with blueberry freckles, a butter pat worn like a waitress cap, maple syrup bangs, a red-and-white checkered apron, a syrup-bottle backpack, red roller skates",
    "호떡 할아버지": "Grandpa Hotteok: a flat round pancake grandpa with a honey drip mustache, small round glasses and a vest",
}
ALL = ["카피", "김미", "바나", "페피", "라미"]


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
        out.append(f"## {no}. {title}\n\n```\n{STYLE}\nCharacters: {chars}\nScene: {scene}.\n```\n")
    path = f"{book}/prompts_full.md"
    open(path, "w", encoding="utf-8").write("\n".join(out))
    print(f"{path}: {len(rows)}장")


if __name__ == "__main__":
    main()

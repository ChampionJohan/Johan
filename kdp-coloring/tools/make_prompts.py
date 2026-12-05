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
    "김미": "Kimmy: a cute triangle rice ball with softly rounded corners, a seaweed sheet wrapped around the lower half like a little dress, a small filling tuft on top, big round shiny eyes, a shy smile, tiny arms and legs, a small triangle guide flag",
    "바나": "Bana: a cute box-shaped milk carton whose top is a small traditional Korean hanok tiled roof with upturned eaves, a bendy straw poking out of the roof like a chimney, a gentle face with half-moon smiling eyes on the front, a flower hairpin under the eave, a small norigae tassel ornament, small round hands, short legs",
    "페피": "Peppy: a tiny round fluffy baby chick with a single small flame-shaped tuft on the head, big sparkling eyes, a small beak, tiny wings, a sporty headband, little sneakers",
    "라미": "Rami: a cute noodle cup with a simple wavy band pattern and no logo, curly noodle hair piled on top with a small egg slice, chopsticks crossed in the hair like a hairpin, sleepy half-closed eyes, a relaxed smile",
    "떡이·볶이": "Tteoki and Bokki: two small cylindrical rice cake twins with sauce-red cheeks and playful grins",
    "도기": "Doggy: a corn dog character with crispy potato cube coating, a sugar sprinkle and a sporty headband",
    "붕순이": "Bungi: a fish-shaped pastry with golden waffle texture and a heart-shaped belly",
    "패니": "Panny: a cute stack of three fluffy pancakes with a small butter pat on top like a hat, maple syrup dripping like bangs, rosy cheeks, a cheerful open smile, small arms and legs",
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

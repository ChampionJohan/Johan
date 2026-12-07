#!/usr/bin/env python3
"""다시 그릴 장면의 ChatGPT·Gemini 용 완성 프롬프트 만들기 → world/usa/prompts_redo.md
- 단체 장면: 7명 모두(각 1번씩) / 2인 장면: 카피 대신 다른 친구(카피 비중 줄이기)
사용: python3 tools/make_redo_prompts.py world/usa
"""
import re
import sys

book = sys.argv[1]
full = open(f"{book}/prompts_full.md", encoding="utf-8").read()
STYLE = re.search(r"```\n(Black and white coloring book page.+?)\n", full).group(1)
NAMES = ["Kapi", "Coco", "Kimmy", "Bana", "Jjinny", "Rami", "Panny"]
DESC = {}
for n in NAMES:
    m = re.search(r"(" + n + r"(?:, Kapi's twin sister)?: .+?)(?= (?:" + "|".join(NAMES) + r")(?:, Kapi's twin sister)?: |\n)", full)
    DESC[n] = m.group(1)
KO = {"카피": "Kapi", "코코": "Coco", "김미": "Kimmy", "바나": "Bana", "찌니": "Jjinny", "라미": "Rami", "패니": "Panny"}
GROUP = {"25", "30", "41"}                   # 패니가 빠졌던 단체 장면 → 7명
SWAP = {"06": "Coco", "07": "Coco", "08": "Coco", "12": "Panny", "16": "Coco", "22": "Rami", "23": "Bana",
        "24": "Coco", "26": "Coco", "27": "Jjinny", "29": "Coco", "31": "Kimmy", "34": "Coco", "36": "Rami",
        "37": "Panny", "40": "Coco", "42": "Coco", "43": "Jjinny", "44": "Coco", "45": "Kimmy"}

out = ["# 다시 그릴 23장 — ChatGPT·Gemini 용 프롬프트\n",
       "각 블록을 통째로 복사해 붙여 넣고, 가능하면 캐릭터 시트(characters/intro.png)를 함께 첨부하십시오.",
       "저장 이름은 블록 제목의 번호 그대로(예: 41.png). 만든 그림을 이 대화에 올려 주시면 7명 여부·바나 빨대·찌니 얼굴을 확인해 책에 넣습니다.\n"]
for line in open(f"{book}/scenes.md", encoding="utf-8"):
    m = re.match(r"\| (\d\d) \| (.+?) \| (.+?) \| `(.+?)` \|", line)
    if not m or (m.group(1) not in GROUP and m.group(1) not in SWAP):
        continue
    no, title, cast, scene = m.groups()
    if no in GROUP:
        who = NAMES
        scene = scene.replace("friends", "all seven friends")
        rule = ("EXACTLY SEVEN characters, each one appears ONCE (no duplicates, nobody missing): "
                "Kapi, Coco, Kimmy, Bana, Jjinny, Rami and Panny.")
        head = f"## {no}. {title} — 7명 모두"
    else:
        new = SWAP[no]
        who = []
        for n in [x.strip() for x in cast.split(",")]:
            e = KO.get(n)
            who.append(new if e == "Kapi" else e)
        who = list(dict.fromkeys(w for w in who if w))
        scene = scene.replace("Kapi", new)
        rule = f"EXACTLY {len(who)} characters: {', '.join(who)}. Kapi the capybara boy does NOT appear."
        head = f"## {no}. {title} — 카피 → {new}"
    chars = " ".join(DESC[w] for w in who)
    out += [head, "", "```", STYLE, f"Characters ({rule}) {chars}", f"Scene: {scene}.", "```", ""]
open(f"{book}/prompts_redo.md", "w", encoding="utf-8").write("\n".join(out))
print("저장:", f"{book}/prompts_redo.md", sum(1 for l in out if l.startswith("## ")), "장")

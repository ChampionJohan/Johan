#!/usr/bin/env python3
"""카피 대신 다른 친구가 나오는 2인 장면 13장을 '서로 바라보며 움직이는' 그림으로 새로 받기 위한 프롬프트
→ world/usa/prompts_swap.md  (오려 붙이기는 정면 차렷 자세뿐이라 생동감이 없어 새로 그린다)
사용: python3 tools/make_swap_prompts.py world/usa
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

LIVELY = ("Both characters are in lively action poses, turned three-quarters toward each other (not standing stiffly "
          "facing the viewer), making eye contact or looking together at the same thing, with big expressive faces "
          "(open-mouth smiles, surprise, laughing), arms and legs in motion, one slightly in front of the other "
          "for depth. Each character appears ONCE.")

# 쪽: (제목, 두 친구, 장면 — 서로 주고받는 동작까지)
PAGES = {
    "07": ("브루클린 다리 산책", ["Coco", "Kimmy"],
           "walking path on a stone suspension bridge with big cables, city skyline far away; Coco skipping ahead and "
           "turning back to wave at Kimmy, Kimmy hurrying after her with a big laugh"),
    "08": ("자연사 박물관 공룡", ["Coco", "Jjinny"],
           "museum hall with a giant dinosaur skeleton; Jjinny jumping back in surprise looking up at the dinosaur, "
           "Coco beside him pointing up at the skull and grinning at Jjinny"),
    "12": ("슈퍼볼 하프타임 쇼", ["Panny", "Bana"],
           "football field with a marching band (drum, trumpet) in the background; Panny cheering with star pom-poms "
           "raised high, Bana dancing next to her mid-spin, the two smiling at each other"),
    "16": ("국회의사당", ["Coco", "Bana"],
           "big white building with a tall round dome on a hill, wide steps, cherry blossom trees; Bana climbing the "
           "steps and counting with her fingers, Coco one step behind holding up a camera toward Bana"),
    "23": ("옐로스톤 간헐천", ["Bana", "Jjinny"],
           "geyser shooting water high into the sky, wooden boardwalk; Jjinny jumping in surprise with wings up, "
           "Bana grabbing his arm and laughing, both looking up at the geyser"),
    "26": ("국립공원 레인저", ["Coco", "Kimmy"],
           "park ranger station with maps on the wall; Coco wearing a too-big wide-brimmed ranger hat and saluting, "
           "Kimmy giggling and holding a trail map out toward her"),
    "27": ("거대한 세쿼이아 숲", ["Jjinny", "Rami"],
           "forest of giant tree trunks; Jjinny and Rami tiny next to one huge tree, both leaning back with mouths "
           "open in amazement looking up at it, Rami pointing up, Jjinny holding his head"),
    "29": ("서핑 해변", ["Coco", "Jjinny"],
           "sunny beach with waves and a palm tree; Jjinny riding a small wave on a surfboard waving, Coco at the "
           "shore cheering and jumping with both arms up toward him"),
    "31": ("옥수수밭 미로", ["Kimmy", "Bana"],
           "tall corn maze with paths and a friendly scarecrow; Kimmy peeking around a corner pointing the way, "
           "Bana following close behind tiptoeing, both curious and excited"),
    "36": ("노란 스쿨버스", ["Rami", "Bana"],
           "classic yellow school bus at a stop; Rami running toward the bus with his backpack bouncing, "
           "Bana by the door waving at him with a big smile"),
    "40": ("워싱턴 D.C. 기념탑", ["Coco", "Kimmy"],
           "long reflecting pool with a tall white monument and cherry trees; Kimmy holding an open map, "
           "Coco leaning in and pointing at the monument, both talking happily"),
    "43": ("흰머리수리", ["Coco", "Kimmy"],
           "mountain lake with pine trees and a big eagle flying overhead; Coco pointing up excitedly, Kimmy "
           "shading her eyes with one hand and gasping, both turned toward the eagle"),
    "45": ("기념품 가게", ["Kimmy", "Jjinny"],
           "souvenir shop with postcards, snow globes and toy buses; Jjinny posing in star-shaped sunglasses, "
           "Kimmy laughing and holding up a mirror for him"),
}

out = ["# 2인 장면 13장 새로 그리기 — 서로 바라보는 생동감 있는 자세 (ChatGPT·Gemini 용)\n",
       "- 블록을 통째로 복사해 붙여 넣고, 캐릭터 시트(characters/intro.png)를 함께 첨부하십시오.",
       "- 저장 이름은 번호 그대로(예: 07.png). 여러 장을 한꺼번에 올려 주셔도 됩니다.",
       "- 받은 그림은 인원·캐릭터 특징(바나 빨대, 찌니 연기, 패니 딸기)·회색 얼룩을 확인해 책에 넣습니다.\n"]
for no, (title, who, scene) in PAGES.items():
    rule = f"EXACTLY 2 characters: {who[0]} and {who[1]}. Kapi the capybara boy does NOT appear."
    out += [f"## {no}. {title} — {who[0]}, {who[1]}", "", "```", STYLE,
            f"Characters ({rule}) " + " ".join(DESC[w] for w in who),
            f"Poses: {LIVELY}", f"Scene: {scene}.", "```", ""]
open(f"{book}/prompts_swap.md", "w", encoding="utf-8").write("\n".join(out))
print("저장:", f"{book}/prompts_swap.md", len(PAGES), "장")

#!/usr/bin/env python3
"""scenes.md → Canva generate-image 용 짧은 프롬프트 + 참조 시트 ID (장면별 JSON 줄)."""
import json, re, sys
STYLE = ("Black and white coloring book page for kids ages 4-14, square 1:1, keep each character exactly like the reference line-art sheets. "
         "Thick bold clean black outlines of uniform thickness, large simple shapes with big open areas that are easy to color, "
         "simple background with at most 5 big objects, no patterns on fabric, seats or walls, no tiny repeated textures, "
         "no shading, no gray, no color fill, pure white background, rounded rectangle border frame, absolutely no letters, words, numbers or logos.")
TAG = {
 "카피": ("Kapi (capybara boy, long wide snout, baseball cap, denim jacket with star tee, backpack, camera)", "MAHc2WD5zhU"),
 "코코": ("Coco (Kapi's twin sister, the SAME capybara face as Kapi with a big rounded-rectangle muzzle and Y-shaped nose, backwards cap, side ponytail, overall dress, heart bag)", "MAHc2lmq0UA"),
 "김미": ("Kimmy (rounded triangle rice ball girl, ribbon bow, pleated seaweed skirt)", "MAHc2ajxhTU"),
 "바나": ("Bana (egg-shaped face with happy closed curved eyes and a gentle smile, small hanok tiled roof hat with bendy straw, hanbok skirt, flower rubber shoes)", "MAHc2v1JgcA"),
 "찌니": ("Jjinny (small round chick boy with a curly steam puff on his head, high-top sneakers)", "MAHc2s1RBpA"),
 "라미": ("Rami (human-like boy with NO animal nose, wavy ramen noodle dreadlocks, pot-lid beret, egg clip, chopsticks)", "MAHc2i6Z8po"),
 "패니": ("Panny (pancake-stack cheerleader girl, whipped cream hair with strawberry, star pom-poms)", "MAHc2mVgm_s"),
}
ALL = ["카피", "코코", "김미", "바나", "찌니", "라미", "패니"]   # 전원 = 7명 모두 (패니 포함)
book = sys.argv[1]; only = set(sys.argv[2:])
for line in open(f"{book}/scenes.md", encoding="utf-8"):
    m = re.match(r"\| (\d\d) \| (.+?) \| (.+?) \| `(.+?)` \|", line)
    if not m or (only and m.group(1) not in only):
        continue
    no, _, cast, scene = m.groups()
    names = []
    for n in [x.strip() for x in cast.split(",")]:
        names += ALL if n == "전원" else [n]
    names = [n for n in dict.fromkeys(names) if n in TAG]
    chars = "; ".join(TAG[n][0] for n in names)
    print(json.dumps({"no": no, "prompt": f"{STYLE} Characters: {chars}. Scene: {scene}.",
                      "refs": [TAG[n][1] for n in names]}, ensure_ascii=False))

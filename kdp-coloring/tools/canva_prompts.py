#!/usr/bin/env python3
"""Canva generate-image 용 짧은 프롬프트. 사용: python3 tools/canva_prompts.py world/korea 01 03 04 ...
참고 이미지 2장(친구 시트 + 배추 선화)을 함께 첨부해야 한다."""
import re, sys
CH = {
 "카피": "Kapi (capybara boy: cap, denim jacket with star, camera, backpack, sneakers)",
 "코코": "Coco (capybara girl: backwards cap, side ponytail, striped tee with overall dress, heart bag, sneakers)",
 "패니": "Panny (pancake-stack cheerleader: strawberry whipped-cream hair above the face, big sparkly eyes, cheer skirt, star pom-poms)",
 "김미": "Kimmy (triangle rice-ball girl: big ribbon bow, pleated skirt, mary-jane shoes)",
 "바나": "Bana (banana-yellow snowman-shaped girl: small hanok roof hat with bendy straw, hanbok dress, flower shoes)",
 "찌니": "Jjinny (round white fluffy steamed-bun boy, NOT a chick: steam puff on head, small beak, tiny wings, mismatched sneakers)",
 "라미": "Rami (a BOY: round ramen-noodle boy with thick bold eyebrows and a mischievous grin, no eyelashes, no long lashes, noodle dreadlocks, pot-lid beret, fried-egg clip, bow tie, overalls)",
 "로스티": "Roasty (girl whose head is a slice of roast beef with concentric rings, wavy blonde hair, rosemary sprig, tartan pleated skirt with bow, children Mary Jane shoes, holding a gravy boat; exactly as in the reference sheet)",
 "배추": "Bechu (cabbage mascot exactly as in the second reference image: headband, taekwondo uniform with belt and round taegeuk emblem on the belly)",
}
HEAD = ("Black and white coloring book page, same art style as the first reference image (the friends sheet). "
 "Draw these EXACT {n} characters, no others, each exactly as on the sheet: {chars}. "
 "Everyone keeps the normal sheet outfit. Capybara faces: round head, small rounded-square nose, Y-shaped mouth, no swollen cheeks. "
 "Thick bold clean outlines, large simple shapes, simple background with at most 5 big objects, no shading, no gray, no color fill, pure white background, square composition, rounded rectangle border frame. "
 "ABSOLUTELY NO text, letters, numbers or flags with symbols anywhere: signs and banners are plain blank shapes. Belts, skirts, shoes outlines only with empty white interiors, no solid black fills. "
 "Round mitten hands, both shoes visible, all characters fully inside the frame with faces visible, props never cover faces.\nScene: {scene}.")
def rows(d):
    for l in open(d + "/scenes.md"):
        m = re.match(r"\| (\d\d) \| ([^|]+) \| ([^|]+) \| `([^`]+)`", l)
        if m: yield m.group(1), m.group(3).strip(), m.group(4)
if __name__ == "__main__":
    want = set(sys.argv[2:])
    for no, cast, scene in rows(sys.argv[1]):
        if want and no not in want: continue
        names = [c.strip() for c in cast.split(",") if c.strip() in CH]
        print(f"=== {no} ({len(names)}) ===")
        print(HEAD.format(n=len(names), chars="; ".join(CH[c] for c in names), scene=scene) + "\n")

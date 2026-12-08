#!/usr/bin/env python3
"""장면표(scenes.md) 인원 검사: 단체 장면 인원, 프롬프트와 등장 열 일치, 친구별 등장 횟수, 질문 규칙.
사용: python3 tools/check_cast.py world/korea   (문제가 있으면 종료 코드 1)
그림을 받은 뒤에는 이 표를 보며 장면마다 한 명씩 세어 확인합니다."""
import re
import sys

EN = {"카피": "Kapi", "코코": "Coco", "패니": "Panny", "김미": "Kimmy", "바나": "Bana", "찌니": "Jjinny", "라미": "Rami", "배추": "Bechu"}
EN_ENGLAND = {"카피": "Kapi", "코코": "Coco", "김미": "Kimmy", "바나": "Bana", "찌니": "Jjinny", "라미": "Rami", "로스티": "Roasty"}
CAMEO = {"호떡 할아버지": "Hotteok"}
FULL = set(EN)                                   # 8명
STOP = {"what", "which", "who", "how", "do", "does", "did", "is", "are", "the", "a", "an", "of", "in", "on", "to", "we", "you", "it", "its", "for", "and", "from", "by", "with", "many", "people", "koreans"}


def main():
    global EN, FULL
    book = sys.argv[1]
    if "england" in book:
        EN = EN_ENGLAND
        FULL = set(EN)
    errs, warns, rows = [], [], []
    for line in open(f"{book}/scenes.md", encoding="utf-8"):
        c = [x.strip() for x in line.strip().strip("|").split("|")]
        if len(c) >= 7 and re.fullmatch(r"\d\d", c[0]):
            rows.append(c)
    if len(rows) != 50:
        errs.append(f"장면 수 {len(rows)}장 (50장이어야 함)")
    cnt = {k: 0 for k in EN}
    groups = []
    for no, title, cast, prompt, q, a, story in [r[:7] for r in rows]:
        names = [n.strip() for n in cast.split(",")]
        core = [n for n in names if n in EN]
        for n in names:
            if n not in EN and n not in CAMEO:
                errs.append(f"{no}: 알 수 없는 이름 '{n}'")
        if len(set(core)) != len(core):
            errs.append(f"{no}: 같은 친구가 두 번 적힘")
        for n in core:
            cnt[n] += 1
            if EN[n] not in prompt:
                errs.append(f"{no}: 프롬프트에 {EN[n]} 이름이 없음")
        for k, v in EN.items():                  # 프롬프트에만 있는 친구(열에 없음)
            if k not in core and re.search(rf"\b{v}\b", prompt):
                errs.append(f"{no}: 프롬프트에 {v} 가 있는데 등장 열에 없음")
        if len(core) >= 6:
            groups.append((no, len(core), sorted(FULL - set(core))))
        elif len(core) > 4:
            errs.append(f"{no}: {len(core)}명 (단체 장면이 아니면 4명 이하)")
        if len(core) == 0:
            errs.append(f"{no}: 등장 없음")
        for k, v in EN.items():                  # 이야기 속 말하는 친구는 등장해야 함
            if k not in core and re.search(rf"\b{v}\b", story):
                errs.append(f"{no}: 이야기에 {v} 가 나오는데 등장 열에 없음")
        qw = re.findall(r"[a-z']+", q.lower())
        if len(qw) > 8:
            errs.append(f"{no}: 질문이 {len(qw)}단어 (8단어 이하)")
        aw = [w for w in re.findall(r"[a-z]+", a.lower()) if w not in STOP]
        if len(re.findall(r"[A-Za-z']+", a)) > 4:
            warns.append(f"{no}: 답이 4단어 초과")
        hit = [w for w in aw if w in re.findall(r"[a-z]+", q.lower())]
        if hit:
            errs.append(f"{no}: 질문에 답 단어 포함 {hit}")
        low = story.lower()
        if not any(w in low for w in aw if len(w) > 2):
            warns.append(f"{no}: 이야기에 답 힌트가 없는 듯함 ({a})")
        if q.startswith("Who") and not re.search(r"king|guard|person|man|woman", a.lower()):
            warns.append(f"{no}: Who 질문인데 답이 사람이 아닌 듯함 ({a})")
    print("친구별 등장 장 수:")
    for k, v in sorted(cnt.items(), key=lambda x: -x[1]):
        print(f"  {k:3}({EN[k]:6}) {v:2}장  {'■' * v}")
    lo = min(v for k, v in cnt.items() if k != "카피")
    hi = max(v for k, v in cnt.items() if k != "카피")
    if cnt["카피"] not in range(23, 28):
        errs.append(f"카피 {cnt['카피']}장 (23~27장이어야 함)")
    if hi - lo > 6 or lo < 18:
        errs.append(f"다른 친구 등장 편차 큼: 최소 {lo}, 최대 {hi}")
    print("\n단체 장면(6명 이상):")
    for no, n, miss in groups:
        print(f"  {no}: {n}명" + (f"  (빠진 친구: {', '.join(miss)})" if miss else "  (8명 전원 ✓)"))
    for e in errs:
        print("오류:", e)
    for w in warns:
        print("주의:", w)
    print(f"\n결과: 오류 {len(errs)}건, 주의 {len(warns)}건")
    sys.exit(1 if errs else 0)


if __name__ == "__main__":
    main()

# 아이디어 다이제스트

혼자 만들어 파는 사람들의 공개 글을 매일 모아, 네 가지 조건으로 걸러 놓는 곳이다.

| 조건 | 배점 | 자동 판정 방법 |
|---|---|---|
| 이미 재정 창출되는 것 | 25 | `$1.2k MRR`, `profitable`, `paying customers`, `매출` 같은 표현 |
| 혼자 관리 가능한 것 | 25 | `solo`, `indie`, `bootstrapped`, `혼자` / `we raised`·`hiring` 은 감점 |
| 마케팅 비용이 들지 않는 것 | 25 | `organic`, `SEO`, `word of mouth` / `paid ads`·`CAC` 는 감점 |
| 내가 직접 써볼 것 | 25 | 일상용 앱 키워드 / `kubernetes`·`enterprise`·`SOC 2` 는 감점 |

40점을 넘긴 글만 본문에 올린다. 나머지는 아래쪽에 제목만 모아 둔다.

**점수는 참고용이다.** 중요한 건 각 항목에 같이 적히는 *걸린 표현*이고, 판단은 그걸
보고 하면 된다. `!` 가 붙은 표현은 감점 사유다 (`!we raised` → 혼자 운영 조건에서 멀어짐).

---

## 어떻게 도는가

`.github/workflows/idea-digest.yml` 이 **매일 한국시간 아침 7시**에 돌면서
`ideas/YYYY-MM-DD.md` 를 만들어 이 저장소에 커밋한다. 아침에 `git pull` 만 하면 된다.

수집하는 곳은 전부 열쇠가 필요 없는 공개 API 다.

- **Show HN** — 자기가 만든 걸 들고 나오는 사람들이 모이는 곳
- **HN 검색** — `MRR`, `bootstrapped`, `side project revenue`, `indie hacker`
- **레딧** — r/SideProject, r/indiehackers, r/microsaas, r/SaaS, r/EntrepreneurRideAlong

한 소스가 죽어도 나머지는 그대로 돈다. 어느 소스가 몇 건을 줬는지는 다이제스트 맨 위에
적힌다. 매일 같은 소스가 `실패` 로 찍히면 그 소스가 막힌 것이니 규칙을 손봐야 한다.

직접 돌려보려면:

```bash
python3 tools/idea_digest.py --dry-run     # 파일로 쓰지 않고 화면에만
python3 tools/idea_digest.py --self-test   # 네트워크 없이 채점 규칙만 검사
python3 tools/idea_digest.py --hours 72    # 사흘 치를 한 번에
```

조건을 바꾸고 싶으면 `tools/idea_digest.py` 위쪽의 표현 목록(`REVENUE_HIT`,
`SOLO_HIT`, `ORGANIC_HIT`, `DOGFOOD_HIT` 와 각 `_MISS`)만 고치면 된다.
고친 뒤에는 `--self-test` 를 꼭 돌려볼 것. 규칙을 깨뜨리면 거기서 걸린다.

---

## X(트위터)는 왜 자동으로 못 긁는가

**X API 는 2026년 2월 6일부터 무료 티어가 없어졌다.** 지금은 읽기 1건당 과금이고,
게시물 읽기가 건당 $0.005 다. 하루 200건만 읽어도 월 30달러다. 매일 도는 수집기에
넣기에는 비용이 계속 나간다.

그래서 **X 는 사람이 직접 보는 쪽**으로 둔다. 어차피 X 에서 가장 값있는 건 숫자가 아니라
맥락이라, 눈으로 보는 게 낫기도 하다.

### 커뮤니티

- **Build in Public** — X 커뮤니티 탭에서 가장 큰 인디 개발자 모임. 진행 상황·수익 인증·출시 소식
- **BuildinPublic Community** — 1인 개발자, 노코드 제작자, 초기 창업자
- [buildinpublic.com](https://buildinpublic.com) — X 밖으로 확장된 쪽

### 매출을 공개하는 사람들

X 에서 이름으로 찾으면 나온다. 핸들은 바뀔 수 있어 이름으로 적는다.

| 사람 | 만든 것 | 왜 볼 만한가 |
|---|---|---|
| **Pieter Levels** (@levelsio) | Nomad List, Remote OK, Photo AI | 대시보드를 통째로 공개하는 1인 개발의 원형 |
| **Marc Lou** | ShipFast 외 다수 | 여러 개를 동시에 혼자 굴리는 방식 |
| **Tony Dinh** | TypingMind, Xnapper | 작은 도구 여러 개로 쌓는 전형 |
| **Jason Zigelbaum** | Zigpoll | 공동창업자·투자·영업팀 없이 운영한다고 직접 밝힘 |
| **Jon Yongfook** | Bannerbear | 혼자 시작해 키운 과정을 길게 기록 |
| **Arvid Kahl** | FeedbackPanda(매각) | 부트스트랩 자체를 주제로 쓰는 쪽 |

> ⚠️ 돌아다니는 매출 숫자는 대부분 **본인 주장이거나 블로그 추정치**다. 출처마다 값이
> 크게 다르다. 참고만 하고, 숫자 자체보다 *어떻게 만들고 어떻게 알렸는가*를 보는 게 낫다.

### 매일 보는 곳 (무료, 계정만 있으면 됨)

- [Indie Hackers](https://www.indiehackers.com) — 수익 공개 글이 가장 많이 모이는 곳
- [r/SideProject](https://www.reddit.com/r/SideProject/), [r/indiehackers](https://www.reddit.com/r/indiehackers/) — 자동 수집에도 들어가 있지만 댓글은 직접 보는 게 낫다
- [Hacker News Show HN](https://news.ycombinator.com/show)

---

## 이 다이제스트로 뭘 하는가

흐름은 이렇게 생각하면 된다.

```
매일 아침 ideas/오늘.md 훑기
        ↓
괜찮아 보이는 글 하나 고르기
        ↓
Claude 에게 "이거 우리 조건으로 다시 뜯어봐" 하고 링크 던지기
        ↓
될 것 같으면 그 자리에서 만들기 (travel-ledger, sayah, power-bill 과 같은 방식)
```

자동화가 하는 일은 **읽을 거리를 줄여주는 것까지**다. 어떤 걸 만들지는 사람이 정한다.
점수가 높다고 좋은 아이디어라는 뜻이 아니라, 네 조건에 **표현상 가까운 글**이라는 뜻이다.

---

## 알아둘 점

- **첫날은 비어 있을 수 있다.** 조건이 까다로워서 40점을 넘기는 글이 하루에 한 건도 없는
  날이 있다. 그게 정상이고, 그런 날은 아래쪽 목록만 훑으면 된다.
- **영어가 기본이다.** 수집하는 곳이 영어권이라 원문은 영어다. 한국어 표현도 규칙에
  넣어 뒀지만 실제로 걸리는 일은 드물 것이다.
- **키워드 매칭이지 이해가 아니다.** `$50k MRR` 이라고 적혀 있으면 그게 사실인지는
  확인하지 않는다. 판단은 원문을 눌러 보고 해야 한다.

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

수집하는 곳은 전부 열쇠가 필요 없는 공개 API 다. 하루 110~140건쯤 들어온다.

| 소스 | 무엇이 들어오나 | 창 |
|---|---|---|
| **Show HN** | 자기가 만든 걸 들고 나오는 사람들 | 36시간 |
| **HN 댓글** | "내 앱이 월 얼마 번다" 고백 | 7일 |
| **Lobsters** | HN 보다 작지만 만드는 사람 비율이 높음 | 36시간 |
| **Product Hunt** | 그날 나온 것들 — 무엇이 먹히는가 | 36시간 |

HN 댓글만 창이 일주일인 이유: 매출을 밝히는 글은 매일 나오지 않는다. 하루로 끊으면
거의 늘 0건이라 소스 구실을 못 한다. 대신 같은 댓글이 며칠 겹쳐 보일 수 있다.

한 소스가 죽어도 나머지는 그대로 돈다. 어느 소스가 몇 건을 줬는지는 다이제스트 맨 위에
적힌다. 매일 같은 소스가 `실패` 로 찍히면 막힌 것이니, `--probe` 로 확인하면 된다.

```bash
python3 tools/idea_digest.py --probe    # 각 소스가 이 IP 에서 열리는지
```

### 레딧은 왜 빠졌나

**GitHub Actions 러너의 IP 에서 레딧이 막힌다.** `--probe` 로 세 가지를 다 확인했다.

```
❌ Reddit json       HTTP 403  Blocked
❌ Reddit rss        HTTP 404  Not Found
❌ old.reddit json   HTTP 403  Blocked
```

레딧은 데이터센터 IP 의 비로그인 접근을 막는다. 사람 브라우저로는 그대로 열리니,
r/SideProject·r/indiehackers 는 아래 '매일 보는 곳'에 넣어 두고 직접 보는 쪽으로 했다.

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

- **HN 댓글에는 노이즈가 섞인다.** 돈 얘기와 "내가 만들었다"가 140자 안에 붙어 있을
  때만 통과시키는데도, 긴 회고글처럼 우연히 둘이 가까운 글이 올라온다. 실제로
  "What Happened to Silicon Valley?" 댓글이 25점으로 올라온 적이 있다.
  **그래서 점수 옆에 근거를 항상 같이 적는다.** `수익 검증 25/25 · $10, revenue` 인데
  나머지 셋이 0점이면 눈으로 바로 걸러진다. 규칙을 더 조이는 것보다 이게 낫다고 봤다.

- **첫 사흘은 조정 기간으로 보는 게 맞다.** 어떤 표현이 실제로 유용한지는 며칠 돌려봐야
  안다. 눈에 거슬리는 글이 반복해서 올라오면 그 글에 걸린 표현을 `_MISS` 목록에 넣고,
  `--self-test` 에 그 글을 사례로 추가해 두면 다시 올라오지 않는다.

---

## 언제 올라오는가 — 매주 금요일 아침

**금요일 07:05 (한국시간)** 에 Routine 이 깨어나 이번 주 치를 정리해 올린다.
끝나면 휴대폰 알림이 간다.

수집과 판단을 나눠 둔 이유가 있다.

| | 누가 | 왜 |
|---|---|---|
| **수집** | GitHub Actions 러너 | Claude 세션이 도는 환경은 Hacker News 를 프록시에서 막는다. 러너는 안 막힌다. |
| **판단** | 금요일 Routine 세션 | 점수는 키워드 매칭이라 자주 틀린다. 링크를 열어 보는 건 사람(혹은 Claude)이 해야 한다. |

금요일 세션이 하는 일은 수집기를 Action 에서 돌리고, 결과를 읽고, 링크를 실제로 열어
확인한 뒤, 파일 맨 위에 `## 이번 주 눈여겨볼 것` 을 세 건 이내로 붙이는 것이다.
볼 게 없는 주에는 없다고 쓴다. 억지로 채우지 않는다.

### GitHub 예약 실행은 아직 잠들어 있다

워크플로에 `cron` 이 들어 있지만 **돌지 않는다.** 예약 실행은 저장소의 기본 브랜치에서만
도는데, 이 저장소의 기본 브랜치는 `claude/writer-contract-publishing-ez87xa` 이고
이 워크플로는 `claude/allowance-ledger-app-zqdewu` 에 있다.

지금은 Routine 이 그 자리를 대신하고 있어서 금요일 배달에는 문제가 없다. 다만 이
브랜치를 기본 브랜치로 병합하면 cron 이 살아나고, Routine 없이도(=Claude 사용량 없이)
무료로 돌게 된다. 저장소 주인이 정할 일이라 손대지 않았다.

### 직접 돌리고 싶을 때

```bash
python3 tools/idea_digest.py --self-test   # 채점 규칙 검사 (네트워크 불필요)
python3 tools/idea_digest.py --probe       # 어느 소스가 이 IP 에서 열리는지
python3 tools/idea_digest.py --hours 168   # 일주일 치 수집 (네트워크 열린 곳에서만)
```

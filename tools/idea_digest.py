#!/usr/bin/env python3
"""혼자 만들어 파는 사람들의 공개 글을 모아, 조한의 네 가지 조건으로 걸러낸다.

    python3 tools/idea_digest.py              # ideas/YYYY-MM-DD.md 생성
    python3 tools/idea_digest.py --dry-run    # 파일로 쓰지 않고 화면에만
    python3 tools/idea_digest.py --self-test  # 네트워크 없이 채점 로직만 검사

왜 X(트위터)가 아닌가
---------------------
X API 는 2026년 2월 6일부터 무료 티어가 없어지고 읽기 1건당 과금으로 바뀌었다.
하루 200건만 읽어도 월 30달러다. 그래서 이 수집기는 X 를 건드리지 않는다.
대신 같은 사람들이 무료로 공개하는 곳(Show HN, 인디해커 서브레딧)을 읽는다.
X 는 사람이 직접 보는 쪽이 낫고, 그 목록은 ideas/README.md 에 적어 두었다.

채점 방식
---------
네 조건에 각각 25점씩, 합계 100점. 중요한 건 점수가 아니라 **왜 그 점수인지**라,
어떤 단어가 걸렸는지를 항상 같이 적는다. 점수만 있고 근거가 없으면 믿을 수 없다.
"""

import argparse
import html
import json
import math
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(ROOT, "ideas")
UA = "JohanIdeaDigest/1.0 (personal daily reading list; +https://github.com/ChampionJohan/Johan)"
TIMEOUT = 20

# ---------------------------------------------------------------- 채점 규칙
# 조건마다 (정규식, 가중치) 목록. 가중치를 더해 25점에서 깎거나 채운다.
# 영어·한국어를 같이 보는 이유는 소스가 영어지만 한국 커뮤니티 글도 섞이기 때문.

REVENUE_HIT = [
    (r"\$\s?[\d,]+(?:\.\d+)?\s?[kK]?\s*(?:/\s*mo|per month|mrr|arr)", 25),
    (r"\b(?:mrr|arr)\b", 18),
    (r"\$\s?[\d,]+(?:\.\d+)?\s?[kK]?\b", 12),
    (r"\b(?:profitable|revenue|paying (?:customer|user)s?|first (?:sale|customer|dollar)|paid subscribers?)\b", 14),
    (r"\b(?:매출|수익|유료\s*(?:고객|사용자)|결제)\b", 14),
]
REVENUE_MISS = [
    (r"\b(?:pre-?revenue|no revenue|not monetiz\w+|free forever|looking for feedback only)\b", -20),
]

SOLO_HIT = [
    (r"\b(?:solo|single[- ]?founder|one[- ]person|by myself|built (?:it )?alone|indie hacker|bootstrapp?ed)\b", 20),
    (r"\b(?:side ?project|nights and weekends|after work|weekend project)\b", 12),
    (r"\b(?:혼자|1인|사이드\s*프로젝트)\b", 20),
    (r"\bi (?:built|made|launched|shipped)\b", 10),
]
SOLO_MISS = [
    (r"\b(?:we raised|seed round|series [a-c]\b|our team|we're hiring|we are hiring|vc[- ]backed|y combinator|ycombinator)\b", -25),
    (r"\b(?:co-?founders?|employees|headcount)\b", -12),
]

ORGANIC_HIT = [
    (r"\b(?:organic|seo|word of mouth|went viral|no (?:ads|marketing|paid)|zero marketing)\b", 20),
    (r"\b(?:launched on|posted (?:it )?(?:on|to)) (?:hn|hacker news|reddit|product hunt)\b", 12),
    (r"\b(?:입소문|자연\s*유입|광고\s*없이)\b", 20),
]
ORGANIC_MISS = [
    (r"\b(?:ad spend|paid ads?|google ads|facebook ads|cac\b|paid acquisition|influencer (?:deal|campaign))\b", -22),
]

# 조건 1(내가 직접 써보는 것)은 문장으로 판정하기 가장 어렵다. 그래서 '보통 사람이
# 일상에서 쓰는 물건인가'를 대리 지표로 삼고, 개발자·기업 전용이면 감점한다.
DOGFOOD_HIT = [
    (r"\b(?:tracker|planner|budget|expense|recipe|habit|journal|reminder|todo|note[- ]?taking|"
     r"photo|travel|fitness|sleep|language learning|flashcard|timer|calendar|shopping list|"
     r"receipt|invoice|subscription tracker|password|backup)\b", 20),
    (r"\b(?:가계부|일정|습관|여행|사진|메모|알림|운동|식단)\b", 20),
    (r"\b(?:ios|android|mobile app|chrome extension|menu ?bar app|pwa)\b", 10),
]
DOGFOOD_MISS = [
    (r"\b(?:kubernetes|devops|ci/cd|sdk|api gateway|observability|data pipeline|etl|"
     r"compliance|soc ?2|hipaa|enterprise|b2b sales|crm for teams|infrastructure)\b", -22),
]

CRITERIA = [
    ("수익 검증", REVENUE_HIT, REVENUE_MISS),
    ("혼자 운영", SOLO_HIT, SOLO_MISS),
    ("무료 유입", ORGANIC_HIT, ORGANIC_MISS),
    ("직접 쓸 것", DOGFOOD_HIT, DOGFOOD_MISS),
]
MAX_PER_CRITERION = 25
PICK_CUTOFF = 40          # 이 점수 아래는 다이제스트 본문에 올리지 않는다


def score_criterion(text, hits, misses):
    """한 조건을 0~25점으로 채점하고, 걸린 표현을 함께 돌려준다."""
    score, found = 0, []
    for pattern, weight in hits:
        m = re.search(pattern, text, re.I)
        if m:
            score += weight
            found.append(m.group(0).strip())
    for pattern, weight in misses:
        m = re.search(pattern, text, re.I)
        if m:
            score += weight
            found.append("!" + m.group(0).strip())
    return max(0, min(MAX_PER_CRITERION, score)), found


def score_item(item):
    """항목 하나를 네 조건으로 채점한다. 네트워크를 쓰지 않으므로 그대로 시험 가능."""
    text = " ".join(filter(None, [item.get("title", ""), item.get("text", "")]))
    parts, total = [], 0
    for name, hits, misses in CRITERIA:
        s, found = score_criterion(text, hits, misses)
        total += s
        parts.append({"name": name, "score": s, "evidence": found})
    return total, parts


def extract_money(text):
    """글에 적힌 가장 큰 금액을 뽑아 둔다. 수익 규모를 한눈에 보려는 용도."""
    best, label = 0, None
    for m in re.finditer(r"\$\s?([\d,]+(?:\.\d+)?)\s?([kKmM])?", text):
        try:
            v = float(m.group(1).replace(",", ""))
        except ValueError:
            continue
        unit = (m.group(2) or "").lower()
        if unit == "k":
            v *= 1_000
        elif unit == "m":
            v *= 1_000_000
        if v > best:
            best, label = v, m.group(0).strip()
    return best, label


# ------------------------------------------------------------------ 수집기
def get_json(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
        return json.loads(r.read().decode("utf-8", "replace"))


def fetch_hn(since_ts, queries):
    """Show HN 과 수익 이야기가 오가는 검색어 몇 개를 가져온다."""
    items, seen = [], set()

    def add(hit, source):
        oid = hit.get("objectID")
        if not oid or oid in seen:
            return
        seen.add(oid)
        items.append({
            "source": source,
            "title": (hit.get("title") or hit.get("story_title") or "").strip(),
            "text": re.sub(r"<[^>]+>", " ", hit.get("story_text") or hit.get("comment_text") or "")[:2000],
            "url": hit.get("url") or f"https://news.ycombinator.com/item?id={oid}",
            "discuss": f"https://news.ycombinator.com/item?id={oid}",
            "points": hit.get("points") or 0,
            "comments": hit.get("num_comments") or 0,
            "author": hit.get("author") or "",
        })

    date_base = "https://hn.algolia.com/api/v1/search_by_date"
    rank_base = "https://hn.algolia.com/api/v1/search"

    # 먼저 그 주에 **먹힌** Show HN 을 가져온다. 이쪽은 추천 수를 반영한 순위라
    # 사람들이 몰린 글이 앞에 온다. 날짜순만 받던 때는 "가장 최근 500건"이 와서,
    # 아직 아무 반응도 없는 갓 올라온 글만 쌓이고 정작 그 주에 터진 글을 놓쳤다.
    for page in range(2):
        res = get_json(f"{rank_base}?tags=show_hn&numericFilters=created_at_i>{since_ts}"
                       f"&hitsPerPage=100&page={page}")
        for hit in res.get("hits", []):
            add(hit, "Show HN")
        if page + 1 >= res.get("nbPages", 1):
            break
        time.sleep(0.4)          # 공개 API 에 대한 최소한의 예의

    # 그다음 날짜순으로 넓게 훑는다. 반응이 아직 없더라도 조건에 맞는 글이 있을 수
    # 있어서다. 한 장에 담기는 건수에 상한이 있으니 페이지를 넘겨 가며 받는다.
    for page in range(5):
        res = get_json(f"{date_base}?tags=show_hn&numericFilters=created_at_i>{since_ts}"
                       f"&hitsPerPage=100&page={page}")
        hits = res.get("hits", [])
        for hit in hits:
            add(hit, "Show HN")
        if page + 1 >= res.get("nbPages", 1) or not hits:
            break
        time.sleep(0.4)

    for q in queries:
        url = (f"{date_base}?query={urllib.parse.quote(q)}"
               f"&tags=story&numericFilters=created_at_i>{since_ts}&hitsPerPage=50")
        for hit in get_json(url).get("hits", []):
            add(hit, f"HN:{q}")
        time.sleep(0.4)
    return items


MONEY_RE = re.compile(r"\$\s?[\d,]|\b(?:mrr|arr)\b", re.I)
MAKER_RE = re.compile(
    r"\b(?:my (?:app|saas|product|side ?project|tool|site|service|startup|business)"
    r"|i (?:built|made|launched|run|charge|sell|ship|bootstrapped))\b", re.I)
NEAR = 140


def comment_is_revenue_report(body):
    """'내가 만든 것이 얼마를 번다'는 댓글만 통과시킨다.

    돈 얘기와 만든 사람 얘기를 따로 찾으면 둘 다 들어 있기만 한 글이 통과한다.
    실제로 은퇴한 창업자의 회고("I made computer products ... revenue")가 올라왔다.
    그래서 둘이 서로 {NEAR}자 안에 붙어 있을 때만 인정한다. "my app makes $900/mo"
    는 붙어 있고, 회고는 떨어져 있다.
    """
    for m in MONEY_RE.finditer(body):
        lo, hi = max(0, m.start() - NEAR), min(len(body), m.end() + NEAR)
        if MAKER_RE.search(body, lo, hi):
            return True
    return False


def fetch_hn_comments(since_ts, queries):
    """댓글에서 매출 이야기를 찾는다.

    첫 실전 수집에서 40점을 넘긴 글이 한 건도 없었다. 이유는 분명했다. Show HN 제목은
    '무엇을 만들었다'까지만 쓰고 숫자는 안 쓴다. 사람들이 '지금 월 얼마 나온다'를
    실제로 적는 자리는 **댓글**이다. 그래서 댓글을 따로 뒤진다.
    """
    # 예전에는 글 쪽이 하루 창이라 댓글만 일주일로 따로 넓혔다. 다이제스트 자체가
    # 주간이 되면서 그럴 이유가 없어졌고, 호출하는 쪽 기간을 그대로 쓴다.
    items, seen = [], set()
    for q in queries:
        # search 가 아니라 search_by_date 를 쓴다. 관련도 검색은 질의어가 본문에 없는
        # 글까지 끌어와서, 아래 숫자 필터에 전부 걸러지고 0건이 되는 일이 있었다.
        url = (f"https://hn.algolia.com/api/v1/search_by_date?query={urllib.parse.quote(q)}"
               f"&tags=comment&numericFilters=created_at_i>{since_ts}&hitsPerPage=40")
        for hit in get_json(url).get("hits", []):
            oid = hit.get("objectID")
            if not oid or oid in seen:
                continue
            seen.add(oid)
            body = re.sub(r"<[^>]+>", " ", hit.get("comment_text") or "")
            body = re.sub(r"\s+", " ", body).strip()
            if len(body) < 40:                       # 한 줄짜리 맞장구는 건진다
                continue
            # 두 가지를 모두 요구한다. 돈 얘기만 거르면 HN 댓글의 절반이 통과한다.
            # 실제로 브라우저 경쟁 기사와 애리조나 생태도시 기사 댓글이 '$100 revenue'
            # 만으로 올라왔다. 찾는 건 돈 얘기가 아니라 '내가 만든 것이 돈을 번다'는
            # 1인칭 고백이므로, 만든 사람 신호가 같이 있을 때만 남긴다.
            if not comment_is_revenue_report(body):
                continue
            items.append({
                "source": f"HN댓글:{q}",
                # 제목은 글 제목을, 채점은 댓글 본문을 보게 둔다.
                "title": (hit.get("story_title") or "(제목 없음)").strip(),
                "text": body[:2000],
                "url": f"https://news.ycombinator.com/item?id={oid}",
                "discuss": f"https://news.ycombinator.com/item?id={oid}",
                "points": 0,
                "comments": 0,
                "author": hit.get("author") or "",
            })
        time.sleep(0.4)
    return items


def fetch_lobsters():
    """Lobsters 신규 글. HN 보다 작지만 만드는 사람 비율이 높다."""
    items = []
    for row in get_json("https://lobste.rs/newest.json")[:40]:
        if not isinstance(row, dict):
            continue
        items.append({
            "source": "Lobsters",
            "title": (row.get("title") or "").strip(),
            "text": re.sub(r"<[^>]+>", " ", row.get("description") or "")[:2000],
            "url": row.get("url") or row.get("comments_url") or "",
            "discuss": row.get("comments_url") or row.get("url") or "",
            "points": row.get("score") or 0,
            "comments": row.get("comment_count") or 0,
            "author": (row.get("submitter_user") or {}).get("username")
                      if isinstance(row.get("submitter_user"), dict) else (row.get("submitter_user") or ""),
        })
    return items


def fetch_producthunt():
    """Product Hunt 피드. 그날 나온 것들이라 '수익'보다 '무엇이 먹히는가' 쪽 신호다."""
    import xml.etree.ElementTree as ET
    req = urllib.request.Request("https://www.producthunt.com/feed",
                                 headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
        root = ET.fromstring(r.read())
    ns = {"a": "http://www.w3.org/2005/Atom"}
    items = []
    for e in root.findall("a:entry", ns)[:40]:
        title = (e.findtext("a:title", "", ns) or "").strip()
        summary = re.sub(r"<[^>]+>", " ", e.findtext("a:content", "", ns) or "")
        link_el = e.find("a:link", ns)
        link = link_el.get("href") if link_el is not None else ""
        items.append({
            "source": "Product Hunt",
            "title": title,
            "text": re.sub(r"\s+", " ", summary)[:2000],
            "url": link, "discuss": link,
            "points": 0, "comments": 0, "author": "",
        })
    return items


# 레딧은 뺐다. GitHub Actions 러너의 IP 에서 r/*.json 과 .rss 가 모두 403/404 로 막힌다
# (`--probe` 로 확인). 사람 브라우저로는 열리니, 레딧은 직접 보는 쪽으로 두고
# 그 목록은 ideas/README.md 에 적어 두었다.
SOURCES = [
    ("Show HN", lambda since: fetch_hn(
        since, ["bootstrapped", "side project revenue", "indie hacker"])),
    ("HN 댓글", lambda since: fetch_hn_comments(
        since, ["MRR", "my side project makes", "revenue from my app", "bootstrapped solo"])),
    ("Lobsters", lambda since: fetch_lobsters()),
    ("Product Hunt", lambda since: fetch_producthunt()),
]


# GitHub Actions 는 데이터센터 IP 라, 사람 브라우저는 되는데 여기선 막히는 곳이 있다.
# 어느 쪽이 살아 있는지 확인하려고 둔 진단용 목록. `--probe` 로 돌린다.
PROBE_TARGETS = [
    ("HN Algolia 스토리",   "https://hn.algolia.com/api/v1/search?tags=show_hn&hitsPerPage=1"),
    ("HN Algolia 댓글",     "https://hn.algolia.com/api/v1/search?query=MRR&tags=comment&hitsPerPage=1"),
    ("HN Firebase",         "https://hacker-news.firebaseio.com/v0/maxitem.json"),
    ("Lobsters",            "https://lobste.rs/newest.json"),
    ("Reddit json",         "https://www.reddit.com/r/SideProject/top.json?t=day&limit=1"),
    ("Reddit rss",          "https://www.reddit.com/r/SideProject/.rss?limit=1"),
    ("old.reddit json",     "https://old.reddit.com/r/SideProject/top.json?t=day&limit=1"),
    ("Indie Hackers 홈",    "https://www.indiehackers.com/"),
    ("Product Hunt rss",    "https://www.producthunt.com/feed"),
]


def probe():
    """각 소스에 한 번씩 찔러 보고 살아 있는지 표로 보여준다."""
    print("소스 생존 확인 (이 러너의 IP 기준)\n")
    for name, url in PROBE_TARGETS:
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        try:
            with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
                body = r.read(400)
                print(f"  ✅ {name:<20} HTTP {r.status}  {len(body)}B+  {body[:60]!r}")
        except urllib.error.HTTPError as e:
            print(f"  ❌ {name:<20} HTTP {e.code}  {e.reason}")
        except Exception as e:                                   # noqa: BLE001
            print(f"  ❌ {name:<20} {type(e).__name__}: {e}")
        time.sleep(0.5)
    return 0


def collect(since_ts):
    """소스 하나가 죽어도 나머지는 살린다. 매일 도는 작업이라 전부 아니면 전무는 곤란하다."""
    items, notes = [], []
    for name, fn in SOURCES:
        try:
            got = fn(since_ts)
            items.extend(got)
            notes.append(f"{name}: {len(got)}건")
        except Exception as e:                                   # noqa: BLE001
            notes.append(f"{name}: 실패 ({type(e).__name__}: {e})")
    return items, notes


def dedupe(items):
    """토론 주소를 기준으로 묶는다.

    처음에는 제목으로 묶었는데, 한 글에 달린 서로 다른 댓글이 전부 같은 글 제목을
    들고 오는 탓에 한 건만 남고 나머지가 사라졌다. 주소는 항목마다 다르니 그걸 쓴다.
    """
    out, seen = [], set()
    for it in items:
        key = (it.get("discuss") or "").strip().lower()
        if not key:
            key = re.sub(r"\W+", "", (it.get("title") or "").lower())[:80]
        if not key or key in seen:
            continue
        seen.add(key)
        out.append(it)
    return out


MAX_TRACTION = 25


def traction_score(hn):
    """반응을 0~25 점으로 환산한다.

    조건 점수와 더해 쓰려고 만든 것이라 눈금을 같은 25 점으로 맞췄다. 로그를 쓰는
    이유는 ↑5 와 ↑50 의 차이가 ↑200 과 ↑250 의 차이보다 훨씬 크기 때문이다.
    댓글을 점수보다 가볍게 둔 건, 댓글은 논쟁이 붙어도 늘어나서다.
    """
    if not hn:
        return 0
    p, c = max(hn.get("points") or 0, 0), max(hn.get("n_comments") or 0, 0)
    return min(MAX_TRACTION, int(6 * math.log10(p + 1) + 4 * math.log10(c + 1)))


def hn_discussion(object_id, want=3):
    """HN 글의 최신 점수·댓글 수와 윗댓글 몇 개를 가져온다.

    다이제스트를 읽는 쪽(사람이든 Claude 든)이 링크를 열 수 없는 환경일 수 있다.
    실제로 그래서 한 주는 상위 항목을 확인하지 못한 채 넘어갈 뻔했다. 판단에 필요한
    건 대부분 댓글 첫머리에 있으니, 수집할 때 같이 담아 둔다. 수집은 러너에서 돌고
    러너는 HN 을 막지 않는다.

    검색 색인의 점수·댓글 수는 글이 올라온 직후 값이라 거의 늘 0 에 가깝다.
    여기서 받는 값이 진짜 현재 수치다.
    """
    try:
        d = get_json(f"https://hn.algolia.com/api/v1/items/{object_id}")
    except Exception as e:                                       # noqa: BLE001
        # 조용히 None 을 돌려주다가, 토론이 통째로 비어 있는데 이유를 알 수 없는
        # 일이 있었다. 다이제스트를 막을 일은 아니지만 로그에는 남겨야 한다.
        print(f"  토론 가져오기 실패 ({object_id}): {type(e).__name__}: {e}", file=sys.stderr)
        return None
    out, kids = [], d.get("children") or []
    for c in kids:
        if not isinstance(c, dict) or c.get("type") != "comment":
            continue
        # 태그를 걷어낸 뒤 &quot; &#x27; 같은 실체 참조까지 풀어야 읽을 수 있다.
        txt = html.unescape(re.sub(r"<[^>]+>", " ", c.get("text") or ""))
        txt = re.sub(r"\s+", " ", txt).strip()
        if len(txt) < 40:
            continue
        out.append({"author": c.get("author") or "", "text": txt})
        if len(out) >= want:
            break
    return {"points": d.get("points") or 0,
            "n_comments": sum(1 for c in kids if isinstance(c, dict) and c.get("type") == "comment"),
            "comments": out}


# -------------------------------------------------------------------- 출력
def render(items, notes, today, top_n, window_hours=168):
    scored = []
    for it in items:
        total, parts = score_item(it)
        money, money_label = extract_money(" ".join([it.get("title", ""), it.get("text", "")]))
        scored.append({**it, "total": total, "parts": parts, "money": money, "money_label": money_label})
    scored.sort(key=lambda x: (-x["total"], -x["points"]))
    cleared = sum(1 for s in scored if s["total"] >= PICK_CUTOFF)

    # 조건 점수만으로 줄을 세우면 아무도 안 본 글이 맨 위에 온다. 실제로 한 주는
    # 상위 세 건이 전부 ↑1~3, 댓글 0 이었고, 진짜 토론이 붙은 글은 점수에 밀려
    # 4·5위에 있었다. 조건에 가까운 것과 먹힌 것은 다른 얘기다.
    #
    # 그래서 후보를 넉넉히 잡아 실제 반응을 받아 온 뒤, 둘을 더해 다시 줄을 세운다.
    # 전부 받으면 호출이 과하니 조건 점수 상위 몇 십 건만 본다. 그 아래는 어차피
    # 반응이 좋아도 조건이 너무 안 맞는다.
    # 후보를 조건 점수로만 뽑으면 고치려던 편향이 그대로 남는다. 추천이 아무리 많아도
    # 조건 점수가 낮으면 후보에 못 들고, 후보에 못 들면 반응을 받아 오지 않으니 영영
    # 올라올 수 없다. 그래서 두 갈래로 뽑아 합친다: 조건 점수 상위, 그리고 수집 당시
    # 추천 수 상위.
    by_cond = scored[:max(top_n * 3, 36)]
    by_pop = sorted(scored, key=lambda x: -(x.get("points") or 0))[:20]
    pool, seen_ids = [], set()
    for s_ in by_cond + by_pop:
        k = s_.get("discuss") or s_.get("title")
        if k in seen_ids:
            continue
        seen_ids.add(k)
        pool.append(s_)
    for s_ in pool:
        m = re.search(r"item\?id=(\d+)", s_.get("discuss") or "")
        s_["hn"] = hn_discussion(m.group(1)) if m else None
        s_["traction"] = traction_score(s_["hn"])
        if m:
            time.sleep(0.25)
    pool.sort(key=lambda x: (-(x["total"] + x["traction"]), -x["total"]))
    top = pool[:top_n]

    L = []
    L.append(f"# 이번 주 아이디어 다이제스트 — {today}")
    L.append("")
    L.append("혼자 만들어 파는 사람들의 **최근 일주일** 글 가운데 추렸다.")
    L.append("순서는 **조건 점수(100) + 반응 점수(25)** 다. 조건에 가까워도 아무도 안 본 글은 뒤로 간다.")
    L.append("점수는 참고용이고, 판단은 **근거로 걸린 표현**과 **토론 첫머리**를 보고 하는 게 맞다.")
    L.append("")
    L.append(f"- 수집 {len(items)}건 → 중복 제거 후 {len(scored)}건 → {PICK_CUTOFF}점 이상 {cleared}건")
    L.append(f"- 기간: 최근 {window_hours}시간")
    best = max((p_ for p_ in pool if p_.get("hn")), key=lambda x: x["hn"]["points"], default=None)
    if best:
        L.append(f"- 이번 주 최고 반응: ↑{best['hn']['points']} · 댓글 {best['hn']['n_comments']} "
                 f"— {best['title'][:60]}")
    L.append(f"- 소스: {' · '.join(notes)}")
    L.append("")
    L.append("| 조건 | 배점 |")
    L.append("|---|---|")
    L.append("| 이미 재정 창출되는 것 | 25 |")
    L.append("| 혼자 관리 가능한 것 | 25 |")
    L.append("| 마케팅 비용이 들지 않는 것 | 25 |")
    L.append("| 내가 직접 써볼 것 | 25 |")
    L.append("")

    if cleared == 0:
        L.append(f"이번 주에는 {PICK_CUTOFF}점을 넘긴 글이 없다. 네 조건을 다 만족하는 글이")
        L.append("자주 나오지는 않으니 그 자체는 정상이다. 아래는 그래도 가장 가까웠던 순서다.")
        L.append("")
        L.append("특히 **수익 검증 점수가 낮은 건 당연하다.** 여기 들어오는 글은 대부분")
        L.append("갓 출시한 것들이라, 아직 버는 돈이 없거나 적어 두지 않는다. 갓 나온 것에서는")
        L.append("`관심도`(↑점수·댓글 수)가 더 쓸 만한 신호다.")
        L.append("")

    for i, s in enumerate(top, 1):
        L.append("---")
        L.append("")
        mark = "✅" if s["total"] >= PICK_CUTOFF else "—"
        L.append(f"## {mark} {i}. {s['title']}")
        L.append("")
        hn = s.get("hn")
        tr = s.get("traction", 0)
        bits = [f"**조건 {s['total']} + 반응 {tr} = {s['total'] + tr}점**", s["source"]]
        if s["money_label"]:
            bits.append(f"금액 언급 {s['money_label']}")
        if hn:
            # 색인 당시 값이 아니라 지금 값. 반응이 있었는지 없었는지가 여기서 갈린다.
            bits.append(f"↑{hn['points']} · 댓글 {hn['n_comments']}")
        elif s["points"]:
            bits.append(f"↑{s['points']} · 댓글 {s['comments']}")
        L.append(" · ".join(bits))
        L.append("")
        for p in s["parts"]:
            ev = ", ".join(f"`{e}`" for e in p["evidence"][:4]) if p["evidence"] else "—"
            L.append(f"- {p['name']} **{p['score']}/25** · {ev}")
        L.append("")
        # 댓글은 본문이 곧 내용이라 한 토막 보여 준다. 제목만으론 판단이 안 된다.
        if s["source"].startswith("HN댓글") and s.get("text"):
            L.append(f"> {s['text'][:280]}…")
            L.append("")
        # 링크를 못 여는 환경에서도 판단할 수 있도록 토론 첫머리를 함께 싣는다.
        if hn and hn["comments"]:
            L.append("<details><summary>토론 첫머리</summary>")
            L.append("")
            for c in hn["comments"]:
                L.append(f"- **{c['author']}**: {c['text'][:400]}" + ("…" if len(c["text"]) > 400 else ""))
            L.append("")
            L.append("</details>")
            L.append("")
        L.append(f"[원문]({s['url']}) · [토론]({s['discuss']})")
        L.append("")

    rest = scored[top_n:top_n + 12]
    if rest:
        L.append("---")
        L.append("")
        L.append("### 그 아래")
        L.append("")
        for s in rest:
            L.append(f"- {s['total']}점 · {s['source']} · [{s['title']}]({s['discuss']})")
        L.append("")

    L.append("---")
    L.append("")
    L.append("`!` 가 붙은 표현은 감점 사유다 (예: `!we raised` → 혼자 운영 조건에서 멀어짐).")
    L.append("")
    L.append("**반응 점수**는 HN 의 현재 추천·댓글 수를 0~25 로 환산한 값이다. 조건에만 맞고")
    L.append("아무도 안 본 글과, 조건은 좀 어긋나도 사람들이 몰린 글을 같이 보려고 넣었다.")
    L.append("")
    L.append("규칙을 고치려면 `tools/idea_digest.py` 의 `CRITERIA` 위쪽 표현 목록만 손대면 된다.")
    return "\n".join(L) + "\n"


# ---------------------------------------------------------------- 자체 시험
FIXTURES = [
    # (제목, 본문, 기대, 설명)
    ("Show HN: I built a receipt tracker, $1.2k MRR as a solo founder, all organic from Reddit",
     "", "high", "네 조건을 모두 건드리는 글"),
    ("How I got to $8k/mo with a solo iOS expense app using SEO only",
     "no ads, word of mouth", "high", "수익·혼자·무료유입·일상앱"),
    ("Indie dev here: my budget planner app crossed $600 MRR, grew purely by word of mouth",
     "", "mid", "조건은 맞지만 규모가 작아 중간대"),
    ("We raised a $4M seed round to build our Kubernetes observability platform",
     "our team is hiring", "low", "투자·팀·인프라 — 네 조건과 정반대"),
    ("Show HN: My weekend project, a habit tracker. No revenue yet, looking for feedback only",
     "", "low", "혼자·일상앱이지만 수익이 없어 탈락 — 수익이 가장 센 조건"),
    ("Our enterprise SOC 2 compliance platform hit $50k MRR with paid ads",
     "we are hiring, cofounders", "low", "수익은 크지만 나머지 셋이 전부 반대"),
]


def self_test():
    print("채점 로직 자체 시험 (네트워크 없음)\n")
    # 점수대는 실제 판정선과 같게 둔다. 임의의 구간을 시험하면 의미가 없다.
    bands = {"high": (70, 100), "mid": (PICK_CUTOFF, 69), "low": (0, PICK_CUTOFF - 1)}
    fails = 0
    for title, text, want, why in FIXTURES:
        total, parts = score_item({"title": title, "text": text})
        lo, hi = bands[want]
        ok = lo <= total <= hi
        fails += 0 if ok else 1
        print(f"{'✅' if ok else '❌'} {total:3d}점  기대 {want}({lo}~{hi})  — {why}")
        print(f"     {title[:78]}")
        for p in parts:
            ev = ", ".join(p["evidence"][:3]) if p["evidence"] else "—"
            print(f"       {p['name']} {p['score']:2d}/25  {ev}")
        print()

    # 댓글 선별 — 실제로 노이즈로 올라왔던 글을 그대로 넣어 둔다
    print()
    comment_cases = [
        ("My app makes $900/mo and I run it alone", True, "찾는 바로 그 댓글"),
        ("I built a small tool that now does $2.4k MRR", True, "만든 사람 + 금액이 붙어 있음"),
        ("I retired after four decades as a serial tech entrepreneur making computer "
         "products. The shift from value creation to value extraction, where revenue "
         "comes before users, is why I left. Back then $10 bought you something real.",
         False, "실제 노이즈: 회고 — 둘 다 있지만 멀리 떨어져 있음"),
        ("The EU fined them $280 million over browser competition and ad revenue",
         False, "실제 노이즈: 기사 댓글 — 만든 사람 얘기가 없음"),
        ("I built a side project last year, it was fun", False, "만들었지만 금액이 없음"),
    ]
    for body, want, why in comment_cases:
        got = comment_is_revenue_report(body)
        ok = got == want
        fails += 0 if ok else 1
        print(f"{'✅' if ok else '❌'} 댓글 {'통과' if got else '제외':<2}  (기대 {'통과' if want else '제외'}) — {why}")

    # 금액 추출
    print()
    cases = [("made $1.2k MRR last month", 1200.0), ("grew from $500 to $12,000 ARR", 12000.0),
             ("no money mentioned", 0)]
    for text, want in cases:
        got, _ = extract_money(text)
        ok = abs(got - want) < 0.01
        fails += 0 if ok else 1
        print(f"{'✅' if ok else '❌'} 금액 추출 {got:>10,.0f} (기대 {want:,.0f}) — {text}")

    print(f"\n{'=' * 44}\n  {'실패 ' + str(fails) + '건' if fails else '전부 통과'}\n{'=' * 44}")
    return 1 if fails else 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true", help="파일을 쓰지 않고 화면에만 출력")
    ap.add_argument("--self-test", action="store_true", help="네트워크 없이 채점 로직만 검사")
    ap.add_argument("--probe", action="store_true", help="각 소스가 이 IP 에서 열리는지 확인")
    ap.add_argument("--hours", type=int, default=168, help="몇 시간 전까지의 글을 볼지 (기본 168 = 일주일)")
    ap.add_argument("--top", type=int, default=12, help="자세히 보여줄 상위 건수")
    args = ap.parse_args()

    if args.self_test:
        return self_test()
    if args.probe:
        return probe()

    now = datetime.now(timezone.utc)
    since = int(now.timestamp()) - args.hours * 3600
    items, notes = collect(since)
    items = dedupe(items)
    today = now.strftime("%Y-%m-%d")
    out = render(items, notes, today, args.top, args.hours)

    if args.dry_run:
        print(out)
        return 0

    os.makedirs(OUT_DIR, exist_ok=True)
    path = os.path.join(OUT_DIR, f"{today}.md")
    with open(path, "w", encoding="utf-8") as f:
        f.write(out)
    print(f"{os.path.relpath(path, ROOT)} 에 {len(items)}건을 정리해 적었다.")
    print(" · ".join(notes))
    return 0


if __name__ == "__main__":
    sys.exit(main())

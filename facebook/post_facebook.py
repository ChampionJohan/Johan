#!/usr/bin/env python3
"""Kapi Adventure 페이스북 페이지 자동 게시 (표준 라이브러리만 사용).

kapi/posts 의 글을 kapi/fb_queue.txt 순서대로 하루 하나씩 페이지에 올린다.
진행 상태는 kapi/fb_state.json 에 기록한다 (Threads 쪽 kapi/state.json 과 따로).

환경 변수
    FB_PAGE_TOKEN   페이지 액세스 토큰 (GitHub Secrets: KAPI_FB_PAGE_TOKEN)
    DRY_RUN         "true" 면 게시하지 않고 내용만 출력
    POST_NAME       특정 글만 올릴 때 (예: 002). 상태는 바꾸지 않음
    FB_API_BASE     선택. 기본 https://graph.facebook.com

사용 예
    python3 facebook/post_facebook.py --list
    python3 facebook/post_facebook.py --check-token
    python3 facebook/post_facebook.py --dry-run
"""
import argparse, json, os, sys, urllib.parse, urllib.request, urllib.error
from datetime import datetime, timezone, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
POSTS = ROOT / "kapi" / "posts"
QUEUE = ROOT / "kapi" / "fb_queue.txt"
STATE = ROOT / "kapi" / "fb_state.json"
API = os.environ.get("FB_API_BASE", "https://graph.facebook.com").rstrip("/")
MIN_GAP_HOURS = 12


def http(method, path, params):
    data = urllib.parse.urlencode(params).encode()
    url = f"{API}/{path}"
    if method == "GET":
        url, data = f"{url}?{data.decode()}", None
    req = urllib.request.Request(url, data=data, method=method)
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        raise SystemExit(f"Facebook API 오류 {e.code} ({path}): {e.read().decode()[:500]}")
    except urllib.error.URLError as e:
        raise SystemExit(f"Facebook API 연결 실패 ({path}): {e.reason}")


def load_state():
    return json.loads(STATE.read_text(encoding="utf-8")) if STATE.exists() else {"posted": []}


def save_state(s):
    STATE.write_text(json.dumps(s, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def queue():
    names = [ln.strip() for ln in QUEUE.read_text(encoding="utf-8").splitlines()
             if ln.strip() and not ln.startswith("#")]
    for n in names:
        if not (POSTS / f"{n}.txt").exists():
            raise SystemExit(f"글 파일이 없습니다: kapi/posts/{n}.txt")
    return names


def loop_prefix():
    # kapi/loop_prefix.txt 에 접두어(예: "e")가 있으면, 대기열이 다 돌았을 때 그 글들을 처음부터 다시 올린다.
    f = ROOT / "kapi" / "loop_prefix.txt"
    return f.read_text(encoding="utf-8").strip() if f.exists() else ""


def pending(state):
    p = [n for n in queue() if n not in state.get("posted", [])]
    prefix = loop_prefix()
    if not p and prefix:
        # 에버그린 글을 '올린 목록'에서 빼서 다시 돌린다 (state 는 게시할 때 저장된다)
        state["posted"] = [n for n in state.get("posted", []) if not n.startswith(prefix)]
        p = [n for n in queue() if n not in state["posted"]]
    return p


def text_of(name):
    return (POSTS / f"{name}.txt").read_text(encoding="utf-8").strip()


def token():
    t = os.environ.get("FB_PAGE_TOKEN", "").strip()
    if not t:
        raise SystemExit("FB_PAGE_TOKEN 이 없습니다.")
    return t


def check_token():
    info = http("GET", "me", {"fields": "id,name", "access_token": token()})
    print(f"토큰 정상: 페이지 {info.get('name')} (id={info.get('id')})")
    return info


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--check-token", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--file")
    a = ap.parse_args()
    state = load_state()

    if a.list:
        p = pending(state)
        print(f"페이스북 대기열 {len(queue())}개 / 게시 완료 {len(state.get('posted', []))}개 / 대기 {len(p)}개")
        for n in p[:5]:
            print(f"  - {n}: {text_of(n).splitlines()[0]}")
        return 0
    if a.check_token:
        check_token()
        return 0

    name = a.file or (pending(state) or [None])[0]
    if not name:
        print("::warning::페이스북 대기열이 비어 있습니다. kapi/fb_queue.txt 에 글을 추가하세요.")
        return 0
    text = text_of(name)
    if a.dry_run:
        print(f"[DRY-RUN] {name} ({len(text)}자)\n{text}")
        return 0

    if not a.file and os.environ.get("GITHUB_EVENT_NAME") == "schedule" and state.get("last_posted_at"):
        gap = datetime.now(timezone.utc) - datetime.fromisoformat(state["last_posted_at"])
        if gap < timedelta(hours=MIN_GAP_HOURS):
            print(f"마지막 게시가 {gap.total_seconds() / 3600:.1f}시간 전이라 건너뜁니다.")
            return 0

    page = check_token()
    res = http("POST", f"{page['id']}/feed", {"message": text, "access_token": token()})
    print(f"게시 완료: {name} (id={res.get('id')})")
    if not a.file:
        state.setdefault("posted", []).append(name)
        state["last_posted_at"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
        state["last_post_id"] = res.get("id")
        save_state(state)
    return 0


if __name__ == "__main__":
    sys.exit(main())

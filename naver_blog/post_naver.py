#!/usr/bin/env python3
"""world-issues 원고를 Playwright 로 네이버 블로그에 올린다 (기본: 임시저장, --publish 일 때만 발행).

처음 한 번: python naver_blog/login.py   (브라우저에서 직접 로그인 → 로그인 상태가 naver_blog/.profile 에 저장됨)

    python naver_blog/post_naver.py --kind world --dry-run     # 오늘 세계 이슈 원고 변환 결과만 확인
    python naver_blog/post_naver.py --kind world               # 오늘 세계 이슈 → 임시저장 (발행 안 함)
    python naver_blog/post_naver.py --kind world --publish     # 오늘 세계 이슈 → 바로 발행
    python naver_blog/post_naver.py --kind policy --publish    # 오늘(금) 정책 기사 → 발행
    python naver_blog/post_naver.py --file world-issues/posts/2026-12-04.md --publish
    python naver_blog/post_naver.py --kind all --pull --publish  # git pull 후 오늘 원고 전부 발행

옵션
    --kind world|policy|all   어떤 원고를 올릴지 (world-issues/posts/날짜.md, world-issues/policy/날짜-*.md)
    --date YYYY-MM-DD         기본은 오늘(한국 시간)
    --category 이름           블로그 카테고리 (config.json 의 category 값보다 우선)
    --pull                    올리기 전에 git pull 로 최신 원고 받기
    --headless                브라우저 창을 띄우지 않음 (네이버가 막을 수 있어 기본은 창을 띄움)
    --chrome                  PC 에 설치된 Chrome 으로 실행 (로그인 차단이 덜함)
    --force                   이미 발행한 원고도 다시 올림
    --keep-open               끝난 뒤 브라우저를 닫지 않고 Enter 를 기다림 (결과 눈으로 확인)

기록: naver_blog/posted.json (발행한 글 주소), 실패 화면: naver_blog/shots/
"""
import argparse
import json
import os
import re
import subprocess
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
from naver_format import parse  # noqa: E402

WI = ROOT / "world-issues"
PROFILE = HERE / ".profile"
CONFIG = HERE / "config.json"
LOG = HERE / "posted.json"
SHOTS = HERE / "shots"
KST = timezone(timedelta(hours=9))
MOD = "Meta" if sys.platform == "darwin" else "Control"

# 네이버 스마트에디터 ONE 화면 요소. 네이버가 화면을 바꾸면 여기만 고치면 된다. (앞에 있는 것부터 시도)
SEL = {
    "popup_close": [".se-popup-button-cancel",            # "작성 중인 글이 있습니다" → 취소(새로 쓰기)
                    ".se-help-panel-close-button",        # 도움말 패널 닫기
                    "button[class*='close'][class*='help']"],
    "title": [".se-documentTitle .se-text-paragraph",
              ".se-title-text",
              "[contenteditable] >> text=제목"],
    "body": [".se-component.se-text .se-text-paragraph",
             ".se-main-container .se-text-paragraph >> nth=1"],
    "content": [".se-main-container", ".se-content"],
    "save": ["button[class*='save_btn']", "button:has-text('저장')"],
    "publish_open": ["button[class*='publish_btn']", "button:has-text('발행')"],
    "tag_input": ["#tag-input", "input[placeholder*='태그']"],
    "category_btn": ["button[class*='selectbox_button']", "[class*='option_category'] button"],
    "publish_confirm": ["button[class*='confirm_btn']",
                        "[class*='layer_btn_area'] button:has-text('발행')"],
}


def now_kst():
    return datetime.now(KST)


def load_json(path, default):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        return default


def save_json(path, data):
    Path(path).write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def find_files(kind, date):
    out = []
    if kind in ("world", "all"):
        f = WI / "posts" / f"{date}.md"
        if f.exists():
            out.append(("world", f))
        elif kind == "world":
            print(f"[안내] 오늘 세계 이슈 원고가 아직 없습니다: {f.relative_to(ROOT)}")
    if kind in ("policy", "all"):
        fs = sorted((WI / "policy").glob(f"{date}-*.md"))
        out += [("policy", f) for f in fs]
        if not fs and kind == "policy":
            print(f"[안내] 오늘 정책 기사 원고가 없습니다: world-issues/policy/{date}-*.md")
    return out


def git_pull():
    print("[git] 최신 원고 받는 중 …")
    r = subprocess.run(["git", "-C", str(ROOT), "pull", "--ff-only"], capture_output=True, text=True)
    print((r.stdout or r.stderr).strip())
    if r.returncode != 0:
        print("[경고] git pull 실패. 가지고 있는 원고로 계속합니다.")


# ── 브라우저 ─────────────────────────────────────────────

def launch(p, headless=False, chrome=False):
    """로그인 상태를 저장해 두는 브라우저 프로필(naver_blog/.profile)로 연다."""
    PROFILE.mkdir(exist_ok=True)
    kw = dict(headless=headless, locale="ko-KR", timezone_id="Asia/Seoul",
              viewport={"width": 1400, "height": 1000})
    if chrome:
        kw["channel"] = "chrome"
    elif os.environ.get("NAVER_CHROMIUM_PATH"):          # 테스트용: 브라우저 실행 파일 직접 지정
        kw["executable_path"] = os.environ["NAVER_CHROMIUM_PATH"]
    return p.chromium.launch_persistent_context(str(PROFILE), **kw)


def is_logged_in(ctx):
    return any(c["name"] == "NID_AUT" for c in ctx.cookies("https://www.naver.com"))


def first(scope, names, timeout=8000):
    """SEL[names] 후보 중 먼저 보이는 요소를 돌려준다."""
    sels = SEL[names]
    deadline = time.time() + timeout / 1000
    while time.time() < deadline:
        for s in sels:
            loc = scope.locator(s).first
            try:
                if loc.is_visible():
                    return loc
            except Exception:
                pass
        time.sleep(0.3)
    raise RuntimeError(f"화면에서 '{names}' 요소를 찾지 못했습니다 (후보: {sels}). "
                       f"네이버 화면이 바뀌었을 수 있습니다 → post_naver.py 의 SEL 을 고쳐야 합니다.")


def dismiss_popups(scope, rounds=3):
    for _ in range(rounds):
        clicked = False
        for s in SEL["popup_close"]:
            loc = scope.locator(s).first
            try:
                if loc.is_visible():
                    loc.click()
                    clicked = True
                    time.sleep(0.5)
            except Exception:
                pass
        if not clicked:
            return


def editor_scope(page):
    """글쓰기 화면은 mainFrame 안에 있을 때가 있다."""
    try:
        page.wait_for_selector("#mainFrame", timeout=5000)
        return page.frame_locator("#mainFrame")
    except Exception:
        return page


def paste_body(page, scope, post):
    """본문을 붙여넣는다: 1순위 클립보드(HTML 서식 유지), 실패하면 한 줄씩 입력."""
    probe = next((l.strip() for l in post.body.split("\n") if len(l.strip()) > 8), "")[:15]
    try:
        page.context.grant_permissions(["clipboard-read", "clipboard-write"],
                                       origin="https://blog.naver.com")
        res = page.evaluate(
            """async ([h, t]) => {
                 try {
                   await navigator.clipboard.write([new ClipboardItem({
                     'text/html': new Blob([h], {type: 'text/html'}),
                     'text/plain': new Blob([t], {type: 'text/plain'})})]);
                   return 'ok';
                 } catch (e) { return String(e); }
               }""", [post.body_html, post.body])
        if res == "ok":
            page.keyboard.press(f"{MOD}+V")
            time.sleep(2)
            if probe and probe in first(scope, "content").inner_text():
                return "클립보드 붙여넣기"
        print(f"[안내] 클립보드 붙여넣기 실패({res}) → 한 줄씩 입력합니다.")
    except Exception as e:
        print(f"[안내] 클립보드 사용 불가({e}) → 한 줄씩 입력합니다.")

    lines = post.body.split("\n")
    for i, line in enumerate(lines):
        if line:
            page.keyboard.insert_text(line)
        if i < len(lines) - 1:
            page.keyboard.press("Enter")
    return "한 줄씩 입력"


def write_post(page, blog_id, post, publish, category):
    page.goto(f"https://blog.naver.com/{blog_id}?Redirect=Write", wait_until="domcontentloaded")
    if "nidlogin" in page.url or "nid.naver.com" in page.url:
        raise RuntimeError("로그인이 풀렸습니다. python naver_blog/login.py 를 다시 실행하세요.")
    scope = editor_scope(page)
    first(scope, "title", timeout=30000)
    time.sleep(1.5)
    dismiss_popups(scope)

    # 제목
    first(scope, "title").click()
    page.keyboard.insert_text(post.title)

    # 본문
    try:
        first(scope, "body", timeout=4000).click()
    except RuntimeError:
        page.keyboard.press("Enter")                      # 제목에서 Enter → 본문으로 이동
    how = paste_body(page, scope, post)
    print(f"   본문 입력: {how}")
    time.sleep(1)

    if not publish:
        first(scope, "save").click()
        time.sleep(3)
        return "임시저장 완료 (블로그 글쓰기 → 저장글 에서 확인 후 발행)"

    # 발행 창 열기 → 카테고리 → 태그 → 발행
    first(scope, "publish_open").click()
    time.sleep(1.5)
    if category:
        try:
            first(scope, "category_btn", timeout=4000).click()
            time.sleep(0.8)
            scope.get_by_text(category, exact=True).last.click()
            time.sleep(0.5)
        except Exception as e:
            print(f"[경고] 카테고리 '{category}' 선택 실패 — 기본 카테고리로 발행합니다. ({e})")
    if post.tags:
        try:
            box = first(scope, "tag_input", timeout=4000)
            for t in post.tags:
                box.click()
                page.keyboard.insert_text(t)
                page.keyboard.press("Enter")
                time.sleep(0.15)
        except RuntimeError as e:
            print(f"[경고] 태그 입력 실패 — 태그 없이 발행합니다. ({e})")
    first(scope, "publish_confirm").click()
    try:
        page.wait_for_url(re.compile(r"(PostView|logNo=|/\d{9,})"), timeout=30000)
    except Exception:
        time.sleep(5)
    return page.url


def shot(page, name):
    SHOTS.mkdir(exist_ok=True)
    f = SHOTS / f"{now_kst():%Y%m%d-%H%M%S}-{name}.png"
    try:
        page.screenshot(path=str(f), full_page=True)
        return f
    except Exception:
        return None


# ── 실행 ────────────────────────────────────────────────

def main():
    ap = argparse.ArgumentParser(description="world-issues 원고 → 네이버 블로그")
    ap.add_argument("--kind", choices=["world", "policy", "all"], default="all")
    ap.add_argument("--date", default=None)
    ap.add_argument("--file", action="append", help="특정 원고 파일 (여러 번 가능)")
    ap.add_argument("--publish", action="store_true", help="발행 (없으면 임시저장)")
    ap.add_argument("--category", default=None)
    ap.add_argument("--blog-id", default=None)
    ap.add_argument("--pull", action="store_true")
    ap.add_argument("--headless", action="store_true")
    ap.add_argument("--chrome", action="store_true")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--keep-open", action="store_true")
    a = ap.parse_args()

    if a.pull:
        git_pull()
    cfg = load_json(CONFIG, {})
    date = a.date or now_kst().strftime("%Y-%m-%d")
    if a.file:
        items = [("policy" if "policy" in Path(f).parts else "world", Path(f).resolve()) for f in a.file]
    else:
        items = find_files(a.kind, date)
    if not items:
        print("올릴 원고가 없습니다.")
        return 0

    log = load_json(LOG, {})
    posts = []
    for kind, f in items:
        key = str(f.relative_to(ROOT)) if f.is_relative_to(ROOT) else str(f)
        if a.publish and log.get(key, {}).get("published") and not a.force:
            print(f"[건너뜀] 이미 발행함: {key} → {log[key].get('url')}")
            continue
        post = parse(f)
        cat = a.category or (cfg.get("category") or {}).get(kind)
        posts.append((key, kind, post, cat))
        print(f"• {key}\n  제목: {post.title}\n  태그 {len(post.tags)}개, 본문 {len(post.body)}자, 카테고리: {cat or '기본'}")
    if a.dry_run or not posts:
        return 0

    blog_id = a.blog_id or cfg.get("blog_id")
    if not blog_id:
        print("[오류] 블로그 아이디가 없습니다. login.py 를 먼저 실행하거나 --blog-id 를 주세요.")
        return 2

    from playwright.sync_api import sync_playwright
    failed = 0
    with sync_playwright() as p:
        ctx = launch(p, headless=a.headless, chrome=a.chrome)
        page = ctx.pages[0] if ctx.pages else ctx.new_page()
        page.goto("https://www.naver.com", wait_until="domcontentloaded")
        if not is_logged_in(ctx):
            print("[오류] 네이버에 로그인되어 있지 않습니다. python naver_blog/login.py 를 먼저 실행하세요.")
            ctx.close()
            return 2
        for i, (key, kind, post, cat) in enumerate(posts):
            print(f"\n[{i + 1}/{len(posts)}] {'발행' if a.publish else '임시저장'}: {post.title}")
            try:
                result = write_post(page, blog_id, post, a.publish, cat)
                print(f"   완료 → {result}")
                log[key] = {"title": post.title, "published": a.publish,
                            "url": result if a.publish else None,
                            "at": now_kst().isoformat(timespec="seconds")}
                save_json(LOG, log)
            except Exception as e:
                failed += 1
                f = shot(page, kind)
                print(f"   [실패] {e}")
                if f:
                    print(f"   화면 캡처: {f}")
            if i < len(posts) - 1:
                time.sleep(20)                            # 연속 게시 간격
        if a.keep_open:
            input("\n결과를 확인한 뒤 Enter 를 누르면 브라우저를 닫습니다 … ")
        ctx.close()
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""처음 한 번(또는 로그인이 풀렸을 때) 실행: 브라우저 창에서 직접 네이버에 로그인한다.

    python naver_blog/login.py            # 내장 Chromium
    python naver_blog/login.py --chrome   # PC 에 설치된 Chrome (post_naver.py 도 --chrome 으로 실행)

비밀번호는 이 프로그램이 받지 않는다. 사람이 브라우저에 직접 입력하고,
로그인 상태(쿠키)만 naver_blog/.profile 폴더에 남는다. 이 폴더는 git 에 올라가지 않는다.
블로그 아이디는 자동으로 찾아 naver_blog/config.json 에 저장한다.
"""
import re
import sys
import time

from post_naver import CONFIG, is_logged_in, launch, load_json, save_json


def main():
    chrome = "--chrome" in sys.argv
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        ctx = launch(p, headless=False, chrome=chrome)
        page = ctx.pages[0] if ctx.pages else ctx.new_page()
        page.goto("https://nid.naver.com/nidlogin.login")
        print("1) 열린 브라우저 창에서 네이버에 직접 로그인하세요. ('로그인 상태 유지' 를 켜 두세요)")
        print("2) 새 기기 인증·캡차가 나오면 그대로 진행하세요.")
        print("3) 로그인이 끝나면 이 창으로 돌아와 Enter 를 누르세요.")
        input()

        if not is_logged_in(ctx):
            print("[실패] 로그인 쿠키가 보이지 않습니다. 다시 실행해 주세요.")
            ctx.close()
            return 1

        cfg = load_json(CONFIG, {})
        page.goto("https://blog.naver.com/MyBlog.naver", wait_until="domcontentloaded")
        time.sleep(3)
        m = re.match(r"https://(?:m\.)?blog\.naver\.com/([A-Za-z0-9_-]+)", page.url)
        if m and m.group(1) not in ("MyBlog.naver", "PostList.naver"):
            cfg["blog_id"] = m.group(1)
        if not cfg.get("blog_id"):
            cfg["blog_id"] = input("블로그 아이디를 입력하세요 (blog.naver.com/아이디 의 '아이디'): ").strip()
        cfg.setdefault("category", {"world": "", "policy": ""})
        save_json(CONFIG, cfg)
        print(f"[완료] 로그인 저장됨. 블로그 아이디: {cfg['blog_id']}")
        print("       카테고리를 쓰려면 naver_blog/config.json 의 category 에 카테고리 이름을 적으세요.")
        ctx.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())

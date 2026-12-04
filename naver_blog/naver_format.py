#!/usr/bin/env python3
"""world-issues 원고(.md)를 네이버 블로그에 올릴 형태(제목·본문·태그)로 바꾼다. 외부 의존성 없음.

원고 형식 (world-issues/README.md 참고)
    [제목]
    제목 한 줄

    [3줄 요약]
    ...본문...

    [해시태그]
    #태그1 #태그2 ...

    python3 naver_blog/naver_format.py 파일.md        # 변환 결과 미리 보기
"""
import html
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

MAX_TAGS = 30                       # 네이버 블로그 태그 최대 개수
URL_RE = re.compile(r"https?://[^\s<>\"')]+")
SECTION_RE = re.compile(r"^\[(.+?)\]\s*$")


@dataclass
class Post:
    path: Path
    title: str
    body: str                       # 붙여넣기용 평문
    tags: list = field(default_factory=list)

    @property
    def body_html(self) -> str:
        return to_html(self.body)


def parse(path) -> Post:
    path = Path(path)
    lines = path.read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")

    title, body_lines, tag_lines = "", [], []
    mode = "pre"                    # pre → title → body → tags
    for line in lines:
        m = SECTION_RE.match(line.strip())
        name = m.group(1).strip() if m else None
        if name == "제목":
            mode = "title"
            continue
        if name == "해시태그":
            mode = "tags"
            continue
        if mode == "title":
            if not title and line.strip():
                title = line.strip()
                mode = "body"
            continue
        if mode == "body":
            body_lines.append(line)
        elif mode == "tags":
            tag_lines.append(line)

    if not title:
        raise ValueError(f"{path.name}: [제목] 아래에 제목이 없습니다.")
    body = "\n".join(body_lines).strip("\n")
    if not body.strip():
        raise ValueError(f"{path.name}: 본문이 비어 있습니다.")

    tags = []
    for t in re.findall(r"#([^\s#]+)", "\n".join(tag_lines)):
        if t not in tags:
            tags.append(t)
    return Post(path=path, title=title, body=body, tags=tags[:MAX_TAGS])


def _inline(text: str) -> str:
    """한 줄을 HTML 로: 특수문자 이스케이프 + 주소는 링크로."""
    out, pos = [], 0
    for m in URL_RE.finditer(text):
        out.append(html.escape(text[pos:m.start()]))
        url = m.group(0)
        out.append(f'<a href="{html.escape(url)}">{html.escape(url)}</a>')
        pos = m.end()
    out.append(html.escape(text[pos:]))
    return "".join(out)


def to_html(body: str) -> str:
    """평문 본문 → 네이버 스마트에디터에 붙여넣을 HTML. ■ 소제목과 [구역] 줄은 굵게."""
    parts = []
    for raw in body.split("\n"):
        line = raw.rstrip()
        s = line.strip()
        if not s:
            parts.append("<p><br></p>")
        elif s.startswith("■") or SECTION_RE.match(s):
            parts.append(f"<p><b>{_inline(s)}</b></p>")
        else:
            parts.append(f"<p>{_inline(line)}</p>")
    return "".join(parts)


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 1
    for p in argv[1:]:
        post = parse(p)
        print(f"파일 : {post.path}")
        print(f"제목 : {post.title}")
        print(f"태그 : {len(post.tags)}개 → {', '.join(post.tags)}")
        print(f"본문 : {len(post.body)}자 / HTML {len(post.body_html)}자")
        print("-" * 40)
        print(post.body[:300] + (" …" if len(post.body) > 300 else ""))
        print()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))

"""Reads and checks a post file written by the daily Claude task.

File format (posts/ready/YYYY-MM-DD-주제.html):
    ---
    keyword: 시트의 키워드 그대로
    title: 글 제목
    labels: 연금, 정부지원금
    ---
    <p>본문 HTML ...</p>
"""
import re
import sys
from dataclasses import dataclass

# 애드센스 심사에서 "AI가 찍어낸 글"처럼 보이게 하는 판에 박힌 표현
BOILERPLATE = ["이웃 여러분", "알아보겠습니다", "풍요로운 노후", "도움이 되셨길", "도움이 되셨으면",
               "댓글로 남겨", "총정리", "완벽 정리", "완벽정리", "당신도", "놓치면 손해", "서론", "본론"]

FORBIDDEN = re.compile(r"<\s*/?\s*(script|style|iframe|html|head|body|h1)\b[^>]*>", re.I)


class PostError(ValueError):
    pass


@dataclass
class Post:
    keyword: str
    title: str
    labels: list
    html: str


def parse(text: str) -> Post:
    m = re.match(r"\s*---\s*\n(.*?)\n---\s*\n(.*)", text, re.S)
    if not m:
        raise PostError("맨 위에 --- 로 감싼 keyword/title/labels 머리말이 없습니다.")
    meta = {}
    for line in m.group(1).splitlines():
        if ":" in line:
            k, v = line.split(":", 1)
            meta[k.strip().lower()] = v.strip()
    html = m.group(2).strip()
    return Post(meta.get("keyword", ""), meta.get("title", ""),
                [l.strip() for l in meta.get("labels", "").split(",") if l.strip()][:4], html)


def problems(p: Post) -> list[str]:
    out = []
    if not p.keyword:
        out.append("keyword가 비어 있습니다.")
    if not 10 <= len(p.title) <= 70:
        out.append(f"제목 길이가 {len(p.title)}자입니다 (10~70자).")
    text = re.sub(r"<[^>]+>", "", p.html)
    if len(text) < 2500:
        out.append(f"본문이 {len(text)}자로 너무 짧습니다 (2,500자 이상).")
    found = [w for w in BOILERPLATE if w in p.title or w in text]
    if found:
        out.append("판에 박힌 표현을 빼 주세요: " + ", ".join(found))
    if "기준 공개 자료를 바탕으로 작성" not in text:
        out.append("맨 끝 '○년 ○월 ○일 기준 공개 자료를 바탕으로 작성했습니다' 문장이 없습니다.")
    if FORBIDDEN.search(p.html):
        out.append("script/style/iframe/h1 등 쓰면 안 되는 태그가 있습니다.")
    for img in re.findall(r"<img\b[^>]*>", p.html):
        if not re.search(r'alt="[^"]{5,}"', img):
            out.append("사진(<img>)에 alt 설명이 없습니다.")
            break
    if p.html.count("<h2") < 5:
        out.append("<h2> 소제목이 5개 이상 필요합니다.")
    if "<table" not in p.html:
        out.append("정리 표(<table>)가 없습니다.")
    if "자주 묻는 질문" not in p.html:
        out.append("'자주 묻는 질문' 섹션이 없습니다.")
    if "참고" not in p.html or "href=" not in p.html:
        out.append("참고한 공식 자료 링크가 없습니다.")
    return out


def main():
    bad = 0
    for path in sys.argv[1:]:
        try:
            errs = problems(parse(open(path, encoding="utf-8").read()))
        except PostError as e:
            errs = [str(e)]
        print(("✗ " if errs else "✓ ") + path)
        for e in errs:
            print("   -", e)
        bad += bool(errs)
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()

"""글 끝에 '분류' 상자를 붙여 블로그 메뉴의 카테고리 버튼과 연결합니다 (GitHub Actions가 자동 실행).

블로거 '이메일로 게시'는 라벨을 붙일 수 없습니다. 그래서 글마다 "#연금노후" 같은 분류 낱말을 넣고,
블로그 메뉴의 카테고리 버튼은 그 낱말로 검색한 주소(/search?q=연금노후)로 연결합니다.
새 글은 자동으로 해당 카테고리에 들어갑니다.

분류는 posts/queue.csv(또는 shop_queue.csv)의 '카테고리' 칸을 키워드로 찾아 정하고,
없으면 머리말 labels 의 첫 항목으로 정합니다. 처리한 글에는 <!-- cat:v1 --> 표시가 남아 다시 하지 않습니다.

사용법:
    python -m blog_auto.category            # posts/ready + posts/shop 전부
    python -m blog_auto.category --print 파일.html
"""
import csv
import glob
import os
import re
import sys

MARK = "<!-- cat:v1 -->"

BLOGS = {
    "ready": {
        "url": "https://eowkdqn37.blogspot.com",
        "queue": "posts/queue.csv",
        "color": "#1b2a4a", "accent": "#c9a44c", "bg": "#f5f7fb",
        # 카테고리 칸/라벨 → (메뉴 이름, 분류 낱말)
        "map": {
            "연금": ("연금·노후", "연금노후"), "노후생활": ("연금·노후", "연금노후"),
            "정부지원금": ("지원금·복지", "지원금복지"), "장기요양": ("건강·의료", "건강의료"),
            "건강": ("건강·의료", "건강의료"), "보험": ("건강·의료", "건강의료"),
            "건강보험": ("건강·의료", "건강의료"), "세금": ("세금·절세", "세금절세"),
        },
    },
    "shop": {
        "url": "https://saenghwal-hyodo.blogspot.com",
        "queue": "posts/shop_queue.csv",
        "color": "#164236", "accent": "#ff9a3c", "bg": "#f1f8f4",
        "map": {
            "효도템·건강": ("효도템·건강", "효도템건강"), "생활 생필품": ("생활 생필품", "생활생필품"),
            "계절템": ("계절템", "계절템모음"),
        },
    },
}


def queue_map(path):
    out = {}
    if os.path.exists(path):
        with open(path, newline="", encoding="utf-8") as f:
            for r in csv.DictReader(f):
                out[(r.get("키워드") or "").strip()] = (r.get("카테고리") or "").strip()
    return out


def front(text):
    m = re.match(r"\s*---\s*\n(.*?)\n---\s*\n", text, re.S)
    meta = {}
    if m:
        for line in m.group(1).splitlines():
            if ":" in line:
                k, v = line.split(":", 1)
                meta[k.strip()] = v.strip()
    return meta


PRIORITY = ["세금", "연금", "건강", "보험", "건강보험", "장기요양", "정부지원금", "노후생활"]


def pick(meta, cfg, qmap):
    labels = [x.strip() for x in meta.get("labels", "").split(",") if x.strip()]
    if "세금" in labels and "세금" in cfg["map"]:
        return cfg["map"]["세금"]
    q = qmap.get(meta.get("keyword", ""), "")
    if q in cfg["map"] and q != "노후생활":
        return cfg["map"][q]
    for c in sorted(labels, key=lambda x: PRIORITY.index(x) if x in PRIORITY else 99):
        if c in cfg["map"]:
            return cfg["map"][c]
    return cfg["map"].get(q)


def box(cfg, name, token):
    link = f'{cfg["url"]}/search?q={token}'
    return (
        f'\n{MARK}\n<div style="margin:36px 0 8px;padding:14px 16px;border-radius:10px;'
        f'background:{cfg["bg"]};border-top:3px solid {cfg["accent"]};font-size:15px;line-height:1.8;">'
        f'<span style="font-weight:bold;color:{cfg["color"]};">📂 이 글의 분류</span> '
        f'<a href="{link}" style="color:{cfg["color"]};font-weight:bold;">#{token}</a><br>'
        f'<a href="{link}" style="color:{cfg["color"]};">{name} 글 모두 보기 →</a></div>\n'
    )


def process(path, kind, qmap, show=False):
    cfg = BLOGS[kind]
    text = open(path, encoding="utf-8").read()
    if MARK in text:
        return False
    meta = front(text)
    if "공지" in meta.get("labels", "") or meta.get("title", "").startswith("[공지]"):
        return False
    got = pick(meta, cfg, qmap)
    if not got:
        return False
    new = text.rstrip() + "\n" + box(cfg, *got)
    if show:
        print(new)
    else:
        open(path, "w", encoding="utf-8").write(new)
    return True


def main(argv):
    show = "--print" in argv
    files = [a for a in argv if a.endswith(".html")]
    jobs = []
    for kind, d in (("ready", "posts/ready"), ("shop", "posts/shop")):
        qmap = queue_map(BLOGS[kind]["queue"])
        for p in sorted(glob.glob(f"{d}/*.html")):
            if not files or p in files or os.path.basename(p) in files:
                jobs.append((p, kind, qmap))
    n = sum(process(p, k, q, show) for p, k, q in jobs)
    print(f"분류 상자 추가: {n}개", file=sys.stderr)


if __name__ == "__main__":
    main(sys.argv[1:])

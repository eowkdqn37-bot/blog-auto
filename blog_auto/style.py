"""쇼핑 블로그 글을 휴대폰에서 읽기 좋게 꾸밉니다 (GitHub Actions가 그림 넣기 다음에 자동 실행).

블로거 '이메일로 게시'는 <style> 을 지우므로, 모든 꾸밈을 태그 안의 style="" 로 넣습니다.
  - 첫 문단 → '한눈에 결론' 상자
  - 요약 그림 아래 → '이 글의 순서' 목차 상자
  - 소제목(h2/h3) 색·밑줄
  - 칸이 5개 이상인 표 → 휴대폰에서 한 줄씩 읽는 카드 목록 / 4개 이하 표 → 테두리·색 있는 표
  - 자주 묻는 질문 → Q/A 상자, 참고한 자료·기준일 → 작은 회색 글씨
처리한 글의 머리말에는 "styled: v1" 이 붙어 다시 처리하지 않습니다.

사용법:
    python -m blog_auto.style --shop          # posts/shop 에서 아직 안 한 글 전부
    python -m blog_auto.style 파일.html ...    # 지정한 글 (미리보기: --print)
"""
import glob
import html as htmllib
import re
import sys

VERSION = "v1"
GREEN, DARK, ORANGE, MINT, LINE, GRAY = "#1f6b50", "#164236", "#ff9a3c", "#f1f8f4", "#dfe9e3", "#6b7d74"

S = {
    "lead": f"background:{MINT};border-left:5px solid {GREEN};border-radius:8px;padding:14px 16px;margin:0 0 20px;line-height:1.8;font-size:16px;",
    "lead_t": f"display:block;font-weight:bold;color:{GREEN};margin-bottom:6px;font-size:15px;",
    "toc": f"border:1px solid {LINE};border-radius:10px;padding:14px 18px;margin:20px 0 28px;background:#fff;",
    "toc_t": f"font-weight:bold;color:{DARK};font-size:16px;margin:0 0 8px;",
    "toc_ol": "margin:0;padding-left:22px;line-height:1.9;font-size:15px;",
    "toc_a": f"color:{DARK};text-decoration:none;",
    "h2": f"font-size:21px;line-height:1.45;color:{DARK};border-bottom:3px solid {ORANGE};padding:0 0 8px;margin:40px 0 16px;",
    "h3": f"font-size:18px;line-height:1.5;color:{GREEN};margin:26px 0 10px;",
    "p": "line-height:1.85;font-size:16px;margin:0 0 14px;",
    "ul": "line-height:1.85;font-size:16px;padding-left:22px;margin:0 0 16px;",
    "li": "margin-bottom:8px;",
    "strong": f"color:{DARK};",
    "card": f"border:1px solid {LINE};border-radius:12px;padding:14px 16px;margin:0 0 12px;background:#fff;box-shadow:0 1px 3px rgba(0,0,0,.06);",
    "card_t": f"font-size:17px;font-weight:bold;color:{DARK};margin:0 0 8px;padding-bottom:8px;border-bottom:1px dashed {LINE};",
    "card_row": "font-size:15px;line-height:1.7;margin:4px 0;",
    "card_k": f"display:inline-block;min-width:76px;color:{GRAY};font-size:14px;",
    "tbl_wrap": "overflow-x:auto;margin:0 0 18px;",
    "tbl": "width:100%;border-collapse:collapse;font-size:15px;line-height:1.6;",
    "th": f"background:{DARK};color:#fff;padding:10px 8px;text-align:left;font-weight:bold;white-space:nowrap;",
    "td": f"padding:10px 8px;border-bottom:1px solid {LINE};vertical-align:top;",
    "tr_even": "background:#f7fbf9;",
    "q": f"background:{MINT};border-radius:8px;padding:10px 14px;font-size:17px;color:{DARK};margin:18px 0 8px;line-height:1.5;",
    "a": "padding:0 6px;line-height:1.85;font-size:16px;margin:0 0 12px;",
    "ref_ul": f"font-size:14px;line-height:1.8;color:{GRAY};padding-left:20px;",
    "note": f"background:#f6f6f6;border-radius:8px;padding:10px 14px;font-size:14px;color:{GRAY};line-height:1.7;",
    "disclosure": "background:#fff7ec;border:1px solid #ffd9ad;border-radius:8px;padding:10px 14px;font-size:14px;color:#8a5a1f;",
}


def strip_tags(s):
    return htmllib.unescape(re.sub(r"<[^>]+>", "", s)).strip()


def split(text):
    m = re.match(r"\s*---\s*\n(.*?)\n---\s*\n(.*)", text, re.S)
    return (m.group(1), m.group(2)) if m else (None, None)


def table_to_html(tbl):
    head = [c for c in re.findall(r"<th\b[^>]*>(.*?)</th>", tbl, re.S)]
    rows = []
    for tr in re.findall(r"<tr[^>]*>(.*?)</tr>", tbl, re.S):
        if "<td" not in tr:
            continue
        rows.append(re.findall(r"<td[^>]*>(.*?)</td>", tr, re.S))
    if not rows:
        return tbl
    ncol = max(len(head), max(len(r) for r in rows))
    if ncol >= 5:  # 휴대폰에서 넓은 표는 카드로
        out = []
        for r in rows:
            lines = "".join(
                f'<div style="{S["card_row"]}"><span style="{S["card_k"]}">{strip_tags(head[j]) if j < len(head) else ""}</span> {c}</div>'
                for j, c in enumerate(r[1:], start=1))
            out.append(f'<div style="{S["card"]}"><div style="{S["card_t"]}">{r[0]}</div>{lines}</div>')
        return '<div class="cmp-cards">\n' + "\n".join(out) + "\n</div>"
    th = "".join(f'<th style="{S["th"]}">{h}</th>' for h in head)
    trs = []
    for i, r in enumerate(rows):
        tds = "".join(f'<td style="{S["td"]}{"font-weight:bold;" if j == 0 else ""}">{c}</td>' for j, c in enumerate(r))
        trs.append(f'<tr style="{S["tr_even"] if i % 2 else ""}">{tds}</tr>')
    thead = f"<thead><tr>{th}</tr></thead>" if th else ""
    return f'<div style="{S["tbl_wrap"]}"><table style="{S["tbl"]}">{thead}<tbody>{"".join(trs)}</tbody></table></div>'


def style_body(body):
    # 표
    body = re.sub(r"<table.*?</table>", lambda m: table_to_html(m.group(0)), body, flags=re.S)

    # 첫 문단 → 한눈에 결론 (광고 안내 문구가 먼저 있으면 그다음 문단)
    def lead(m):
        return (f'<div style="{S["lead"]}"><span style="{S["lead_t"]}">✔ 한눈에 결론</span>{m.group(1)}</div>')
    disc = re.match(r"\s*<p><em>(이 포스팅은[^<]*)</em></p>\s*", body)
    pre = ""
    if disc:
        pre = f'<p style="{S["disclosure"]}">{disc.group(1)}</p>\n'
        body = body[disc.end():]
    body = re.sub(r"^\s*<p>(.*?)</p>", lead, body, count=1, flags=re.S)

    # 소제목에 번호표 id 달기 + 목차
    h2s = []

    def h2(m):
        h2s.append(strip_tags(m.group(1)))
        return f'<h2 id="s{len(h2s)}" style="{S["h2"]}">{m.group(1)}</h2>'
    body = re.sub(r"<h2>(.*?)</h2>", h2, body, flags=re.S)
    toc_items = [t for t in h2s if t not in ("참고한 자료",)]
    if len(toc_items) >= 3:
        lis = "".join(f'<li><a href="#s{h2s.index(t) + 1}" style="{S["toc_a"]}">{htmllib.escape(t)}</a></li>' for t in toc_items)
        toc = (f'<div style="{S["toc"]}"><p style="{S["toc_t"]}">📋 이 글의 순서</p>'
               f'<ol style="{S["toc_ol"]}">{lis}</ol></div>\n')
        first = body.find("<h2")
        body = body[:first] + toc + body[first:]

    # 자주 묻는 질문 구역: h3 → Q 상자, 바로 뒤 p → A
    def faq(m):
        sec = m.group(0)
        sec = re.sub(r"<h3>(.*?)</h3>\s*<p>(.*?)</p>",
                     lambda q: (f'<h3 style="{S["q"]}">Q. {q.group(1)}</h3>'
                                f'<p style="{S["a"]}"><strong style="color:{ORANGE};">A.</strong> {q.group(2)}</p>'),
                     sec, flags=re.S)
        return sec
    body = re.sub(r'(<h2[^>]*>자주 묻는 질문</h2>)(.*?)(?=<h2|\Z)', faq, body, flags=re.S)

    # 참고한 자료 목록
    body = re.sub(r'(<h2[^>]*>참고한 자료</h2>\s*)<ul>', lambda m: m.group(1) + f'<ul style="{S["ref_ul"]}">', body, flags=re.S)
    # 기준일 안내 (맨 끝 <p><em>…)
    body = re.sub(r"<p><em>(이 글은[^<]*기준[^<]*)</em></p>", lambda m: f'<p style="{S["note"]}">{m.group(1)}</p>', body)

    # 나머지 기본 태그
    body = re.sub(r"<h3>", f'<h3 style="{S["h3"]}">', body)
    body = re.sub(r"<p>", f'<p style="{S["p"]}">', body)
    body = re.sub(r"<ul>", f'<ul style="{S["ul"]}">', body)
    body = re.sub(r"<ol>", f'<ol style="{S["ul"]}">', body)
    body = re.sub(r"<li>", f'<li style="{S["li"]}">', body)
    body = re.sub(r"<strong>", f'<strong style="{S["strong"]}">', body)
    return pre + body


def process(path, show=False):
    text = open(path, encoding="utf-8").read()
    meta, body = split(text)
    if meta is None or re.search(r"^styled:", meta, re.M):
        return False
    new = f"---\n{meta.strip()}\nstyled: {VERSION}\n---\n{style_body(body)}"
    if show:
        print(new)
    else:
        open(path, "w", encoding="utf-8").write(new)
        print(f"✓ 꾸미기: {path}")
    return True


def main(argv):
    paths = [a for a in argv if not a.startswith("--")]
    if "--shop" in argv:
        paths = sorted(glob.glob("posts/shop/*.html"))
    for p in paths:
        process(p, show="--print" in argv)


if __name__ == "__main__":
    main(sys.argv[1:])

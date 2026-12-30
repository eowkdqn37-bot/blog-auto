"""글에 사진·요약 그림을 넣습니다 (GitHub Actions가 자동 실행).

글 파일 하나마다 두 장을 만듭니다.
  1. 요약 카드 (직접 그린 그림): 제목 + 첫 번째 표의 핵심 숫자 3~4줄. 저작권 걱정 없음.
     쇼핑 글은 "1장당 가격" 같은 단위 가격 표를 먼저 쓰고, 가장 싼 제품을 꼭 넣습니다.
  2. 참고 사진: 무료 사진 사이트에서 머리말의 image_query(영어)로 후보를 3장까지 찾아
     posts/images/<글 파일 이름>/candidates/ 에 저장만 합니다. 글에는 바로 넣지 않습니다.
     글쓴 담당자가 후보를 눈으로 보고 머리말에 "photo: 번호"를 적어 다시 올리면 그때 글에 들어갑니다.
     - GitHub 비밀값 PEXELS_API_KEY 가 있으면 Pexels (상업적 사용 무료, 출처 표기)
     - 없으면 Openverse의 CC0/퍼블릭 도메인/CC BY 사진 (작가·라이선스 표기)
     - 둘 다 실패하면 요약 카드만 넣습니다.

그림 파일은 posts/images/<글 파일 이름>/ 에 저장되고, 글에는 raw.githubusercontent.com 주소로
<img alt="..."> 가 들어갑니다. 처리한 글의 머리말에는 "images: card" (사진까지 넣으면 "card+photo") 가 붙습니다.

사용법:
    python -m blog_auto.images posts/ready/파일.html ...   # 지정한 글
    python -m blog_auto.images --all                     # posts/ready 에서 아직 안 한 글 전부
    python -m blog_auto.images --shop                    # posts/shop (쇼핑 블로그) 에서 아직 안 한 글 전부
"""
import glob
import html as htmllib
import io
import json
import os
import re
import shutil
import sys
import time
import urllib.parse
import urllib.request
from datetime import date, timedelta

from PIL import Image, ImageDraw, ImageFont

REPO = "eowkdqn37-bot/blog-auto"
BRANCH = "main"
IMG_DIR = "posts/images"
USED_FILE = os.path.join(IMG_DIR, "used_photos.txt")
BLOG_NAME = "About every · 5060 지원금·연금·건강"
SHOP_NAME = "생필품과 효도템 연구소"
UA = "blog-auto-image-bot/1.0"

FONT_CANDIDATES = {
    "bold": [("/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc", 1),
             ("/usr/share/fonts/noto-cjk/NotoSansCJK-Bold.ttc", 1),
             ("/usr/share/fonts/truetype/nanum/NanumGothicBold.ttf", 0),
             ("/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc", 0)],
    "regular": [("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc", 1),
                ("/usr/share/fonts/noto-cjk/NotoSansCJK-Regular.ttc", 1),
                ("/usr/share/fonts/truetype/nanum/NanumGothic.ttf", 0),
                ("/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc", 0)],
}

# 색: 짙은 남색 바탕 + 노란 강조 (중장년 독자가 읽기 쉬운 높은 대비)
BG_TOP, BG_BOTTOM = (16, 42, 84), (24, 78, 119)
ACCENT, WHITE, SOFT = (255, 196, 61), (255, 255, 255), (205, 222, 240)
# 쇼핑 블로그: 짙은 초록 바탕 + 따뜻한 주황 강조
SHOP_THEME = {"top": (22, 66, 54), "bottom": (36, 104, 80), "accent": (255, 166, 77), "soft": (214, 236, 224)}
BLUE_THEME = {"top": BG_TOP, "bottom": BG_BOTTOM, "accent": ACCENT, "soft": SOFT}


def font(kind, size):
    for path, idx in FONT_CANDIDATES[kind]:
        if os.path.exists(path):
            return ImageFont.truetype(path, size, index=idx)
    raise SystemExit("한글 글꼴이 없습니다. (sudo apt-get install fonts-noto-cjk)")


# ---------- 글 파일 읽기/쓰기 ----------

def split(text):
    m = re.match(r"\s*---\s*\n(.*?)\n---\s*\n(.*)", text, re.S)
    if not m:
        return None, None
    meta = {}
    for line in m.group(1).splitlines():
        if ":" in line:
            k, v = line.split(":", 1)
            meta[k.strip().lower()] = v.strip()
    return meta, m.group(2)


def join(meta_text, body):
    return f"---\n{meta_text.strip()}\n---\n{body}"


def strip_tags(s):
    return htmllib.unescape(re.sub(r"<[^>]+>", "", s)).strip()


def short_label(s):
    """'부부가구(두 분 모두 수급)' 처럼 긴 항목 이름은 괄호를 뺍니다."""
    return re.sub(r"\s*\(.*?\)", "", s).strip() if len(s) > 9 else s


def key_table(body):
    """첫 번째 표에서 머리줄과 짧은 줄 몇 개를 골라 (머리줄, [[칸, ...], ...]) 로 돌려줍니다."""
    m = re.search(r"<table.*?</table>", body, re.S)
    return trim_cols(*read_table(m.group(0))) if m else ([], [])


def read_table(table):
    head, rows = [], []
    for tr in re.findall(r"<tr.*?</tr>", table, re.S):
        cells = [strip_tags(c) for c in re.findall(r"<t[hd][^>]*>(.*?)</t[hd]>", tr, re.S)]
        if "<td" not in tr:
            head = head or cells
            continue
        if len(cells) >= 2 and cells[0]:
            rows.append(cells)
    return head, rows


def trim_cols(head, rows):
    """긴 항목 이름을 줄이고 앞 3칸만 남깁니다."""
    shorts = [short_label(r[0]) for r in rows]
    rows = [[sl if shorts.count(sl) == 1 else r[0]] + r[1:] for sl, r in zip(shorts, rows)]
    ncol = max((len(r) for r in rows), default=0)
    ncol = min(ncol, 3)
    rows = [r[:ncol] for r in rows]
    head = [short_label(h) for h in head[:ncol]] if len(head) >= ncol else []
    return head, rows


PRICE_HEAD = re.compile(r"낼 돈|가격|판매가|합계|배송비 포함")


def won(s):
    """'약 1만 3천 원대', '14,900원, 무료배송' 에서 첫 금액을 숫자로. 없으면 None."""
    m = re.search(r"(?:([\d,.]+)\s*만)?\s*(?:([\d,.]+)\s*천)?\s*([\d,.]+)?\s*원", s)
    if not m or not any(m.groups()):
        return None
    num = lambda g: float(g.replace(",", "").strip(".") or 0) if g else 0
    return num(m.group(1)) * 10000 + num(m.group(2)) * 1000 + num(m.group(3))


def is_unit(h):
    """'1장당', '100ml당', '1장·1개당', '한 달당' 처럼 줄끼리 견줄 수 있는 단위 가격 칸인지."""
    return bool(re.match(r"^(\d+|한)\s*\S+당$", h.strip()))


def shop_table(body):
    """쇼핑 글 요약 그림용 표: (머리줄, 줄들, 꼭 넣을 줄 번호).

    단위 가격(1장당 등) 표표가 있으면 싼 순서로 4줄을 쓰고, 없으면 첫 표에서 가장 싼 줄을 표시합니다.
    """
    tables = [read_table(t) for t in re.findall(r"<table.*?</table>", body, re.S)]
    for head, rows in tables:
        if len(rows) < 3 or len(head) < 2 or any(len(r) != len(head) for r in rows) or "제품" not in head[0]:
            continue
        # 마지막 단위 가격 칸. 모든 줄의 금액을 읽을 수 있을 때만 씁니다.
        for j in range(len(head) - 1, 0, -1):
            prices = [won(r[j]) for r in rows]
            if is_unit(head[j]) and None not in prices:
                cols = [0, j] if len(head) == 2 else [0, 1 if j != 1 else 2, j]
                order = sorted(range(len(rows)), key=lambda i: prices[i])
                h, rs = trim_cols([head[c] for c in cols], [[rows[i][c] for c in cols] for i in order[:4]])
                return h, rs, 0
    if not tables:
        return [], [], None
    head, rows = tables[0]
    must = None
    for j, h in enumerate(head[1:], 1):
        if PRICE_HEAD.search(h) and "단위" not in h:
            prices = [won(r[j]) if j < len(r) else None for r in rows]
            if rows and None not in prices:
                must = prices.index(min(prices))
            break
    return (*trim_cols(head, rows), must)


# ---------- 그림 그리기 ----------

def wrap(draw, text, fnt, width, max_lines):
    lines, cur = [], ""
    for ch in text:
        if draw.textlength(cur + ch, font=fnt) <= width:
            cur += ch
            continue
        # 가능하면 띄어쓰기에서 줄바꿈
        cut = cur.rfind(" ")
        if cut > len(cur) * 0.5:
            lines.append(cur[:cut])
            cur = cur[cut + 1:] + ch
        else:
            lines.append(cur)
            cur = ch
    if cur:
        lines.append(cur)
    if len(lines) > max_lines:
        lines = lines[:max_lines]
        while draw.textlength(lines[-1] + "…", font=fnt) > width:
            lines[-1] = lines[-1][:-1]
        lines[-1] += "…"
    return [l.strip() for l in lines]


def fit(draw, text, fnt, width):
    if draw.textlength(text, font=fnt) <= width:
        return text
    while text and draw.textlength(text + "…", font=fnt) > width:
        text = text[:-1]
    return text + "…"


def layout_rows(d, rows, f_lab, f_val, W, pad, limit=4, must=None):
    """줄마다 칸 글자를 2줄까지 접어 넣고, 잘리지 않는 줄을 우선 고릅니다 (원래 순서 유지).

    must 번째 줄(가장 싼 제품)은 꼭 넣습니다. 이때는 글자가 잘리지 않게 4줄까지 접습니다."""
    if not rows:
        return [], 0, 0, 0
    ncol = max(len(r) for r in rows)

    def widths(sample):
        lab_w = min(max(d.textlength(r[0], font=f_lab) for r in sample) + 60, 300)
        return lab_w, (W - pad * 2 - lab_w) / max(ncol - 1, 1)

    def cells(r, lab_w, col_w):
        span = ncol - len(r) + 1
        lines = 4 if must is not None else 2
        out = [wrap(d, r[0], f_lab, lab_w - 40, lines)]
        for j, c in enumerate(r[1:]):
            w = col_w * (span if j == len(r) - 2 else 1) - 24
            out.append(wrap(d, c, f_val, w, lines))
        return out

    lab_w, col_w = widths(rows)
    whole = lambda r: not any(l.endswith("…") for c in cells(r, lab_w, col_w) for l in c)
    good = [r for r in rows if whole(r)]
    pool = good if len(good) >= 2 else rows
    picked = sorted(pool, key=lambda r: sum(map(len, r)))
    if must is not None:
        picked = [rows[must]] + [r for r in picked if r is not rows[must]]
    keep = sorted(picked[:limit], key=rows.index)
    lab_w, col_w = widths(keep)
    return [cells(r, lab_w, col_w) for r in keep], keep, lab_w, col_w


def summary_card(title, head, rows, label, when, theme=BLUE_THEME, blog_name=BLOG_NAME, must=None):
    BG_TOP, BG_BOTTOM, ACCENT, SOFT = theme["top"], theme["bottom"], theme["accent"], theme["soft"]
    W, pad = 1080, 56
    probe = ImageDraw.Draw(Image.new("RGB", (W, 10)))
    f_head, f_lab = font("regular", 28), font("regular", 34)
    ncol = max((len(r) for r in rows), default=0)
    f_val = font("bold", 40 if ncol <= 2 else 36)
    f_title = font("bold", 56)
    LH_T, LH_V = 74, 52
    laid, rows, lab_w, col_w = layout_rows(probe, rows, f_lab, f_val, W, pad, must=must)
    title_lines = wrap(probe, title, f_title, W - pad * 2, 3)
    show_head = bool(head and ncol >= 3 and rows)
    row_h = [max(len(c) for c in cs) * LH_V + 22 for cs in laid]
    H = 132 + LH_T * len(title_lines) + (60 + sum(row_h) if rows else 0) + (48 if show_head else 0) + 100
    H = max(H, 460)

    img = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(img)
    for y in range(H):  # 세로 그라데이션
        t = y / H
        d.line([(0, y), (W, y)], fill=tuple(int(a + (b - a) * t) for a, b in zip(BG_TOP, BG_BOTTOM)))
    # 분류 표시
    f_chip = font("bold", 30)
    chip = f"  {label}  " if label else "  핵심 요약  "
    cw = d.textlength(chip, font=f_chip)
    d.rounded_rectangle([pad, 48, pad + cw, 98], radius=25, fill=ACCENT)
    d.text((pad, 73), chip, font=f_chip, fill=BG_TOP, anchor="lm")
    # 제목
    y = 132
    for line in title_lines:
        d.text((pad, y), line, font=f_title, fill=WHITE)
        y += LH_T
    # 핵심 표
    if rows:
        y += 18
        d.line([(pad, y), (W - pad, y)], fill=SOFT, width=2)
        y += 30
        if show_head:
            for j, h in enumerate(head[1:ncol]):
                d.text((pad + lab_w + col_w * j, y), fit(d, h, f_head, col_w - 24), font=f_head, fill=ACCENT)
            y += 48
        for cs, h in zip(laid, row_h):
            d.ellipse([pad, y + 18, pad + 16, y + 34], fill=ACCENT)
            for k, line in enumerate(cs[0]):
                d.text((pad + 30, y + 4 + k * LH_V), line, font=f_lab, fill=SOFT)
            for j, c in enumerate(cs[1:]):
                for k, line in enumerate(c):
                    d.text((pad + lab_w + col_w * j, y + k * LH_V), line, font=f_val, fill=WHITE)
            y += h
    # 바닥글
    f_foot = font("regular", 26)
    d.text((pad, H - 46), blog_name, font=f_foot, fill=SOFT, anchor="lm")
    d.text((W - pad, H - 46), f"{when} 기준", font=f_foot, fill=SOFT, anchor="rm")
    return img, rows


# ---------- 무료 사진 찾기 ----------

def _get(url, headers=None):
    req = urllib.request.Request(url, headers={"User-Agent": UA, **(headers or {})})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read()


def used_ids():
    return set(open(USED_FILE, encoding="utf-8").read().split()) if os.path.exists(USED_FILE) else set()


def pexels(query, used):
    key = os.environ.get("PEXELS_API_KEY", "").strip()
    if not key:
        return
    q = urllib.parse.urlencode({"query": query, "orientation": "landscape", "per_page": 20})
    data = json.loads(_get(f"https://api.pexels.com/v1/search?{q}", {"Authorization": key}))
    for p in data.get("photos", []):
        pid = f"pexels:{p['id']}"
        if pid in used:
            continue
        yield {"id": pid, "src": p["src"]["large2x"], "alt": p.get("alt") or "",
                "credit": f'사진: <a href="{p["photographer_url"]}" target="_blank" rel="noopener">'
                          f'{htmllib.escape(p["photographer"])}</a> / '
                          f'<a href="{p["url"]}" target="_blank" rel="noopener">Pexels</a>'}


LICENSE_NAMES = {"cc0": "CC0", "pdm": "퍼블릭 도메인", "by": "CC BY"}


def openverse(query, used):
    words = query.split()
    tries = [(query, True), (query, False)]
    if len(words) > 2:
        tries += [(" ".join(words[:2]), False), (" ".join(words[-2:]), False)]
    for q_text, strict in tries:
        params = {"q": q_text, "license": "cc0,pdm,by", "category": "photograph",
                  "mature": "false", "page_size": 20}
        if strict:
            params.update(aspect_ratio="wide", size="large")
        time.sleep(3)  # 익명 사용 한도(403) 피하기
        data = json.loads(_get("https://api.openverse.org/v1/images/?" + urllib.parse.urlencode(params)))
        for p in data.get("results", []):
            pid = f"openverse:{p['id']}"
            w, h = p.get("width") or 0, p.get("height") or 0
            if pid in used or w < 900 or (h and w / h < 1.2):
                continue
            # 관계없는 사진을 막기: 검색어 단어가 제목·태그에 2개 이상 있어야 함
            desc = " ".join([p.get("title") or ""] + [t.get("name", "") for t in p.get("tags") or []]).lower()
            if sum(wd.lower().rstrip("s") in desc for wd in words) < min(2, len(words)):
                continue
            lic = LICENSE_NAMES.get(p.get("license"), (p.get("license") or "").upper())
            lic_link = (f'<a href="{p["license_url"]}" target="_blank" rel="noopener">{lic}</a>'
                        if p.get("license_url") else lic)
            who = htmllib.escape(p.get("creator") or "작가 미상")
            src_page = p.get("foreign_landing_url") or p["url"]
            yield {"id": pid, "src": p["url"], "alt": p.get("title") or "",
                    "credit": f'사진: <a href="{src_page}" target="_blank" rel="noopener">{who}</a>, {lic_link}'}
        print(f"   Openverse '{q_text}'{' (넓은 사진)' if strict else ''}: 결과 {len(data.get('results', []))}개")


def find_photos(query, limit=3):
    """사진 후보를 limit 장까지 찾습니다. 실패해도 글 발행은 계속합니다."""
    found, seen = [], used_ids()
    for source in (pexels, openverse):
        try:
            for photo in source(query, seen):
                if photo["id"] in seen:
                    continue
                seen.add(photo["id"])
                try:
                    img = Image.open(io.BytesIO(_get(photo["src"]))).convert("RGB")
                except Exception as e:
                    print(f"   사진 받기 실패: {e}")
                    continue
                if img.width > 1200:
                    img = img.resize((1200, round(img.height * 1200 / img.width)), Image.LANCZOS)
                photo["image"] = img
                found.append(photo)
                if len(found) >= limit:
                    return found
        except Exception as e:
            print(f"   사진 찾기 실패 ({source.__name__}): {e}")
    return found


# ---------- 글에 넣기 ----------

def url_for(path):
    return f"https://raw.githubusercontent.com/{REPO}/{BRANCH}/" + urllib.parse.quote(path)


def figure(src, alt, w, h, caption=""):
    cap = f'<br /><span style="font-size:13px;color:#666;">{caption}</span>' if caption else ""
    return (f'<div style="text-align:center;margin:24px 0;">'
            f'<img src="{src}" alt="{htmllib.escape(alt, quote=True)}" width="{w}" height="{h}" '
            f'style="max-width:100%;height:auto;border-radius:8px;" loading="lazy" />{cap}</div>\n')


def insert_before_h2(body, block, n):
    """n번째(1부터) <h2> 바로 앞에 넣습니다. 없으면 맨 끝 앞에."""
    starts = [m.start() for m in re.finditer(r"<h2", body)]
    if len(starts) >= n:
        i = starts[n - 1]
        return body[:i] + block + body[i:]
    return body + block


def set_status(text, body, status):
    meta_text = re.sub(r"\nimages:.*", "", text.split("---")[1].rstrip()) + f"\nimages: {status}"
    return join(meta_text, body)


def save_candidates(meta, out):
    """사진 후보를 candidates/1.jpg, 2.jpg, ... 와 list.json 으로 저장합니다. 글에는 넣지 않습니다."""
    query = meta.get("image_query", "")
    photos = find_photos(query) if query else []
    if not photos:
        return 0
    cand = os.path.join(out, "candidates")
    os.makedirs(cand, exist_ok=True)
    info = {}
    for n, p in enumerate(photos, 1):
        p["image"].save(os.path.join(cand, f"{n}.jpg"), quality=82, optimize=True, progressive=True)
        info[str(n)] = {"id": p["id"], "alt": p["alt"], "credit": p["credit"]}
    with open(os.path.join(cand, "list.json"), "w", encoding="utf-8") as f:
        json.dump(info, f, ensure_ascii=False, indent=1)
    return len(photos)


def add_chosen_photo(meta, body, out):
    """눈으로 확인하고 고른 후보(머리말 photo: 번호)를 세 번째 소제목 앞에 넣습니다. 없으면 None."""
    choice = meta.get("photo", "")
    cand = os.path.join(out, "candidates")
    listing = os.path.join(cand, "list.json")
    if not choice.isdigit() or not os.path.exists(listing):
        return None
    info = json.load(open(listing, encoding="utf-8")).get(choice)
    if not info:
        print(f"   후보 {choice}번 사진이 없습니다")
        return None
    photo_path = os.path.join(out, "photo.jpg")
    shutil.copy(os.path.join(cand, f"{choice}.jpg"), photo_path)
    shutil.rmtree(cand)
    with open(USED_FILE, "a", encoding="utf-8") as f:
        f.write(info["id"] + "\n")
    with Image.open(photo_path) as img:
        size = img.size
    alt = meta.get("image_alt") or info["alt"] or meta.get("image_query", "")
    return insert_before_h2(body, figure(url_for(photo_path), alt, *size, caption=info["credit"]), 3)


def clean_candidates(days=2):
    """고르지 않은 채 며칠 지난 후보 사진을 지웁니다."""
    limit = (date.today() - timedelta(days=days)).isoformat()
    for cand in glob.glob(os.path.join(IMG_DIR, "*", "candidates")):
        if os.path.basename(os.path.dirname(cand))[:10] < limit:
            shutil.rmtree(cand)


def process(path):
    text = open(path, encoding="utf-8").read()
    meta, body = split(text)
    name = os.path.basename(path)
    if meta is None:
        print(f"✗ {name}: 머리말 형식 오류")
        return False
    stem = os.path.splitext(name)[0]
    out = os.path.join(IMG_DIR, stem)
    if meta.get("images") == "card":  # 담당자가 후보를 보고 photo: 번호를 적은 글만 사진을 넣음
        new = add_chosen_photo(meta, body, out)
        if new:
            open(path, "w", encoding="utf-8").write(set_status(text, new, "card+photo"))
            print(f"✓ {name}: 사진 추가")
            return True
        return False
    if meta.get("images"):
        return False
    if "notice" in name or meta.get("title", "").startswith("[공지]"):
        open(path, "w", encoding="utf-8").write(set_status(text, body, "none"))
        return False
    os.makedirs(out, exist_ok=True)
    title = meta.get("title", "")
    shop = os.path.basename(os.path.dirname(os.path.abspath(path))) == "shop"
    head, rows, must = shop_table(body) if shop else (*key_table(body), None)
    labels = [l.strip() for l in meta.get("labels", "").split(",") if l.strip()]
    m = re.search(r"(\d{4})년 (\d{1,2})월 (\d{1,2})일 기준", body)
    when = f"{m.group(1)}.{int(m.group(2)):02d}.{int(m.group(3)):02d}" if m else date.today().strftime("%Y.%m.%d")

    # 1. 요약 카드
    card, rows = summary_card(title, head, rows, labels[0] if labels else "", when,
                              SHOP_THEME if shop else BLUE_THEME, SHOP_NAME if shop else BLOG_NAME, must)
    card_path = os.path.join(out, "summary.png")
    card.save(card_path, optimize=True)
    alt = f"{title} 핵심 요약" + (": " + ", ".join(" ".join(r) for r in rows) if rows else "")
    body = insert_before_h2(body, figure(url_for(card_path), alt, *card.size), 1)

    # 2. 사진 후보 저장 (눈으로 확인하기 전에는 글에 넣지 않음)
    n = save_candidates(meta, out)
    open(path, "w", encoding="utf-8").write(set_status(text, body, "card"))
    print(f"✓ {name}: 요약 그림, 사진 후보 {n}장")
    return True


def main(argv):
    paths = [a for a in argv if not a.startswith("--")]
    if "--all" in argv:
        paths = sorted(glob.glob("posts/ready/*.html"))
    if "--shop" in argv:
        paths = sorted(glob.glob("posts/shop/*.html"))
    for p in paths:
        process(p)
    if "--shop" in argv or "--all" in argv:
        clean_candidates()


if __name__ == "__main__":
    main(sys.argv[1:])

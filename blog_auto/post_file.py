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

# 쇼핑(효도템) 블로그: 제휴 링크가 있으면 맨 위에 꼭 넣어야 하는 문구 (공정위 추천·보증 심사지침)
DISCLOSURE = "쿠팡 파트너스 활동의 일환으로, 이에 따른 일정액의 수수료를 제공받습니다"
AFFILIATE_LINK = re.compile(r"link\.coupang\.com|coupa\.ng", re.I)
# 건강용품 글에서 쓰면 안 되는 과장 표현 (의료기기법·표시광고법)
SHOP_EXAGGERATION = ["완치", "치료 효과", "치료됩니다", "100% 효과", "부작용 없", "최저가 보장", "무조건"]

# 직접 사거나 써 본 것처럼 쓰는 거짓 후기 표현 (표시광고법·애드센스 정책, 두 블로그 공통)
FAKE_REVIEW = ["제가 써보", "제가 써 보", "제가 직접", "직접 써보니", "직접 써 보니", "직접 사용해 보니",
               "직접 사용해보니", "내돈내산", "구매해 보니", "구매해보니", "사서 써보니", "사서 써 보니",
               "써 본 결과", "써본 결과", "사용해 본 결과", "사용해본 결과"]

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


def problems(p: Post, shop: bool = False) -> list[str]:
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
    fake = [w for w in FAKE_REVIEW if w in p.title or w in text]
    if fake:
        out.append("직접 사거나 써 본 것처럼 읽히는 거짓 후기 표현을 빼 주세요: " + ", ".join(fake))
    if FORBIDDEN.search(p.html):
        out.append("script/style/iframe/h1 등 쓰면 안 되는 태그가 있습니다.")
    if p.html.count("<h2") < 5:
        out.append("<h2> 소제목이 5개 이상 필요합니다.")
    if "<table" not in p.html and 'class="cmp-cards"' not in p.html:
        out.append("정리 표(<table>)가 없습니다.")
    if "자주 묻는 질문" not in p.html:
        out.append("'자주 묻는 질문' 섹션이 없습니다.")
    else:
        faq = re.split(r"<h2[^>]*>\s*자주 묻는 질문", p.html, maxsplit=1)[-1].split("<h2", 1)[0]
        if faq.count("<h3") < 4:
            out.append("'자주 묻는 질문'에 <h3> 질문이 4개 이상 필요합니다.")
    if "참고" not in p.html or "href=" not in p.html:
        out.append("참고한 공식 자료 링크가 없습니다.")
    if shop:
        bad = [w for w in SHOP_EXAGGERATION if w in p.title or w in text]
        if bad:
            out.append("건강용품 과장 표현을 빼 주세요: " + ", ".join(bad))
        if AFFILIATE_LINK.search(p.html) and DISCLOSURE not in text[:400]:
            out.append("제휴 링크가 있으면 첫 부분에 수수료 안내 문구가 있어야 합니다: " + DISCLOSURE)
        if "비교" not in text:
            out.append("쇼핑 글에는 제품 비교(표)가 있어야 합니다.")
    return out


def main():
    bad = 0
    for path in sys.argv[1:]:
        try:
            shop = "posts/shop/" in path.replace("\\", "/")
            errs = problems(parse(open(path, encoding="utf-8").read()), shop=shop)
        except PostError as e:
            errs = [str(e)]
        print(("✗ " if errs else "✓ ") + path)
        for e in errs:
            print("   -", e)
        bad += bool(errs)
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()

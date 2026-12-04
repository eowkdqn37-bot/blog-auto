"""Writes posts and keyword ideas with the Claude API (web search for current facts)."""
import datetime as dt
import html
import re

import anthropic

from . import config

WEB_SEARCH = {"type": "web_search_20260209", "name": "web_search", "max_uses": 8,
              "user_location": {"type": "approximate", "country": "KR", "timezone": "Asia/Seoul"}}

SYSTEM = f"""당신은 한국어 정보 블로그의 전문 필자입니다.
블로그 주제: {config.NICHE}
주요 독자: {config.AUDIENCE}

글을 쓸 때 지키는 원칙 (구글 애드센스 승인과 검색 노출을 위한 기준):
- 반드시 웹 검색으로 최신 공식 정보(정부24, 복지로, 보건복지부, 국민연금공단, 건강보험공단, 각 지자체 등)를 확인한 뒤 씁니다. 금액·자격·기간·신청방법은 확인된 내용만 쓰고, 확인되지 않으면 "공식 공고 확인 필요"라고 분명히 밝힙니다.
- 독자가 실제로 행동할 수 있게 씁니다: 누가 받을 수 있는지, 얼마인지, 어떻게 신청하는지, 주의할 점, 자주 묻는 질문.
- 다른 글을 베끼거나 요약만 하지 말고, 사례·비교표·체크리스트·계산 예시 등 독자에게 새로 도움이 되는 내용을 넣습니다.
- 과장, 낚시성 제목, 근거 없는 의학적 효능 주장, 특정 상품 권유를 하지 않습니다. 건강 글은 "개인 상황에 따라 의사와 상담" 안내를 넣습니다.
- 존댓말, 짧은 문단, 쉬운 단어. 50~60대가 휴대폰으로 읽기 편하게 씁니다.
"""

POST_FORMAT = """다음 형식으로만 답하세요. 태그 밖에는 아무것도 쓰지 마세요.
<title>검색 키워드를 앞쪽에 포함한 35자 안팎의 제목 (연도가 중요하면 {year}년 포함)</title>
<labels>쉼표로 구분한 라벨 2~4개 (예: 정부지원금, 연금, 건강, 보험)</labels>
<description>검색 결과에 보일 120자 이내 요약</description>
<body>
HTML 본문. 규칙:
- <h2>, <h3>, <p>, <ul>/<ol>/<li>, <table>, <strong>만 사용 (<h1>, <html>, <style>, <script> 금지)
- 첫 문단에서 이 글로 무엇을 알 수 있는지 2~3문장으로 요약
- 소제목 5~8개, 전체 2,500~4,000자
- 핵심 정보를 정리한 표 1개 이상
- 마지막에 <h2>자주 묻는 질문</h2> (질문 3~5개)
- 맨 끝에 <h2>참고한 공식 자료</h2> 목록: 실제로 확인한 기관명과 URL을 <a href="..." target="_blank" rel="noopener">로
- 맨 마지막 줄: <p><em>이 글은 {date} 기준 공개 자료를 바탕으로 작성했습니다. 실제 신청 전에는 해당 기관에 최신 내용을 꼭 확인하세요.</em></p>
</body>"""


class WriteError(RuntimeError):
    pass


def _client():
    return anthropic.Anthropic()


def _run(prompt: str, max_tokens: int = 32000, effort: str = "high") -> str:
    """Streams one request with web search, resuming on pause_turn. Returns the joined text."""
    client = _client()
    messages = [{"role": "user", "content": prompt}]
    for _ in range(5):
        with client.beta.messages.stream(
            model=config.MODEL,
            max_tokens=max_tokens,
            system=SYSTEM,
            thinking={"type": "adaptive"},
            output_config={"effort": effort},
            tools=[WEB_SEARCH],
            messages=messages,
            betas=["server-side-fallback-2026-07-01"],
            fallbacks="default",
        ) as stream:
            msg = stream.get_final_message()
        if msg.stop_reason == "pause_turn":
            messages = [messages[0], {"role": "assistant", "content": msg.content}]
            continue
        if msg.stop_reason == "refusal":
            raise WriteError("Claude가 이 주제의 작성을 거절했습니다.")
        if msg.stop_reason == "max_tokens":
            raise WriteError("글이 너무 길어 중간에 잘렸습니다.")
        return "".join(b.text for b in msg.content if getattr(b, "type", "") == "text")
    raise WriteError("웹 검색이 너무 오래 걸려 중단했습니다.")


def _tag(text: str, name: str) -> str:
    m = re.search(rf"<{name}>(.*?)</{name}>", text, re.S)
    return m.group(1).strip() if m else ""


_FORBIDDEN = re.compile(r"<\s*/?\s*(script|style|iframe|html|head|body|h1)\b[^>]*>", re.I)


def parse_post(text: str) -> dict:
    title = html.unescape(re.sub(r"<[^>]+>", "", _tag(text, "title"))).strip()
    body = _tag(text, "body")
    if not title or len(body) < 1500:
        raise WriteError(f"글 형식이 올바르지 않습니다 (제목 {len(title)}자, 본문 {len(body)}자).")
    body = _FORBIDDEN.sub("", body)
    labels = [l.strip() for l in _tag(text, "labels").split(",") if l.strip()][:4]
    desc = _tag(text, "description")
    return {"title": title, "labels": labels, "description": desc, "html": body}


def write_post(keyword: str, category: str, existing_titles: list[str]) -> dict:
    today = dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).date()
    recent = "\n".join(f"- {t}" for t in existing_titles[:60]) or "(없음)"
    prompt = (
        f"오늘 날짜: {today.isoformat()}\n"
        f"검색 키워드: {keyword}\n"
        f"분류: {category or '자유'}\n\n"
        f"블로그에 이미 있는 글 제목 (내용이 겹치지 않게, 다른 관점으로):\n{recent}\n\n"
        "먼저 웹 검색으로 이 키워드에 대한 최신 공식 정보를 확인한 뒤, 블로그 글을 작성하세요.\n\n"
        + POST_FORMAT.format(year=today.year, date=today.strftime("%Y년 %m월 %d일"))
    )
    return parse_post(_run(prompt))


def suggest_keywords(existing: list[str], n: int = 10) -> list[tuple[str, str]]:
    today = dt.date.today().isoformat()
    prompt = (
        f"오늘 날짜: {today}\n블로그 주제: {config.NICHE}\n\n"
        f"이미 쓴 글/예정 키워드:\n" + "\n".join(f"- {e}" for e in existing[:150]) + "\n\n"
        f"웹 검색으로 요즘 한국에서 검색이 많고 광고 단가가 높은 관련 주제(새 지원금 공고, 연금 제도 변경, "
        f"보험·건강검진, 계절 이슈 등)를 찾아, 위와 겹치지 않는 블로그 검색 키워드 {n}개를 제안하세요.\n"
        "각 줄을 '키워드 | 분류' 형식으로, <keywords></keywords> 태그 안에만 쓰세요. "
        "분류는 정부지원금, 연금, 보험, 건강, 노후생활 중 하나."
    )
    text = _tag(_run(prompt, max_tokens=16000, effort="medium"), "keywords")
    out = []
    for line in text.splitlines():
        line = line.strip(" -•\t")
        if "|" in line:
            k, c = [s.strip() for s in line.split("|", 1)]
            if k:
                out.append((k, c))
    return out[:n]

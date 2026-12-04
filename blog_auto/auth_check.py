"""Checks that the Google and Claude settings work, without publishing anything."""
import sys

import anthropic

from . import config, google_api


def main():
    ok = True
    try:
        google_api.access_token()
        titles = google_api.list_post_titles(20)
        print(f"✓ 블로그 연결 성공: 글 {len(titles)}개 확인 (예: {titles[0] if titles else '-'})")
    except Exception as e:
        ok = False
        print("✗ 블로그 연결 실패:", e)
    if config.SHEET_ID:
        try:
            rows = google_api.sheet_get(f"{config.SHEET_TAB}!A1:C3")
            print(f"✓ 구글 시트 연결 성공: {rows[:1]}")
        except Exception as e:
            ok = False
            print("✗ 구글 시트 연결 실패:", e)
    else:
        print("- SHEET_ID가 없어 저장소의 topics.csv를 키워드 목록으로 씁니다.")
    try:
        m = anthropic.Anthropic().messages.create(
            model=config.MODEL, max_tokens=200, output_config={"effort": "low"},
            messages=[{"role": "user", "content": "'연결 성공'이라고만 답하세요."}])
        print("✓ Claude API 연결 성공:", "".join(b.text for b in m.content if b.type == "text"))
    except Exception as e:
        ok = False
        print("✗ Claude API 연결 실패:", e)
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()

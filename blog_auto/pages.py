"""Creates the pages AdSense reviewers look for: 소개, 개인정보처리방침, 문의, 면책 안내.

Pages that already exist (same title) are skipped, so this is safe to run again.
"""
import datetime as dt
import os

from . import config, google_api

NAME = os.environ.get("BLOG_NAME", "About every(세상 모든 정보)")
EMAIL = os.environ.get("CONTACT_EMAIL", "").strip()
TODAY = dt.date.today().strftime("%Y년 %m월 %d일")

contact_line = (f'<p>이메일: <a href="mailto:{EMAIL}">{EMAIL}</a></p>' if EMAIL else
                "<p>글 아래 댓글로 남겨 주시면 확인 후 답변드립니다.</p>")

PAGES = {
    "블로그 소개": f"""
<p><strong>{NAME}</strong>는 50~60대와 그 가족이 꼭 알아야 할 <strong>정부지원금·복지제도, 연금, 보험, 건강관리</strong> 정보를 쉽게 정리하는 블로그입니다.</p>
<h2>이런 내용을 다룹니다</h2>
<ul>
<li>새로 나온 정부·지자체 지원금과 신청 방법</li>
<li>국민연금·기초연금·주택연금 등 노후 재무 정보</li>
<li>건강보험·실손보험·건강검진 제도</li>
<li>중장년 건강관리와 생활 정보</li>
</ul>
<h2>글을 쓰는 원칙</h2>
<ul>
<li>정부24, 복지로, 보건복지부, 국민연금공단, 국민건강보험공단 등 공식 자료를 확인해 작성합니다.</li>
<li>글마다 참고한 공식 자료와 작성 기준일을 밝힙니다.</li>
<li>제도는 자주 바뀌므로, 신청 전에는 꼭 해당 기관에 최신 내용을 확인해 주세요.</li>
</ul>
<h2>문의</h2>
{contact_line}
""",
    "개인정보처리방침": f"""
<p>{NAME}(이하 "블로그")는 방문자의 개인정보를 소중히 여기며, 관련 법령을 지킵니다.</p>
<h2>1. 수집하는 정보</h2>
<p>블로그는 회원가입 기능이 없으며, 방문자의 개인정보를 직접 수집하지 않습니다. 댓글을 남기실 때 Google(Blogger)이 계정 정보를 처리할 수 있습니다.</p>
<h2>2. 쿠키와 광고</h2>
<p>이 블로그는 Google이 제공하는 Blogger 서비스를 사용하며, Google 애드센스 등 제3자 광고를 게재할 수 있습니다.</p>
<ul>
<li>Google을 포함한 제3자 공급업체는 쿠키를 사용하여 사용자가 이 웹사이트나 다른 웹사이트를 이전에 방문한 기록을 바탕으로 광고를 게재합니다.</li>
<li>Google은 광고 쿠키를 사용하여 사용자가 이 사이트 및 인터넷의 다른 사이트를 방문한 기록을 바탕으로 사용자에게 맞는 광고를 게재할 수 있습니다.</li>
<li>사용자는 <a href="https://adssettings.google.com" target="_blank" rel="noopener">Google 광고 설정</a>에서 맞춤 광고를 사용 중지할 수 있으며, <a href="https://www.aboutads.info" target="_blank" rel="noopener">www.aboutads.info</a>에서 제3자 공급업체의 맞춤 광고 쿠키를 사용 중지할 수 있습니다.</li>
</ul>
<p>자세한 내용은 <a href="https://policies.google.com/technologies/ads?hl=ko" target="_blank" rel="noopener">Google 광고 정책</a>을 참고하세요.</p>
<h2>3. 방문 통계</h2>
<p>블로그 운영 개선을 위해 Blogger 및 Google Analytics의 익명 방문 통계를 이용할 수 있습니다.</p>
<h2>4. 외부 링크</h2>
<p>글에 포함된 외부 사이트의 개인정보 처리에 대해서는 해당 사이트의 방침이 적용됩니다.</p>
<h2>5. 문의</h2>
{contact_line}
<p>시행일: {TODAY}</p>
""",
    "문의하기": f"""
<p>글 내용에 대한 질문, 잘못된 정보 제보, 기타 문의는 아래로 연락해 주세요.</p>
{contact_line}
<p>제도 변경 등으로 내용이 바뀐 부분을 알려 주시면 빠르게 확인해 고치겠습니다.</p>
""",
    "면책 안내": """
<p>이 블로그의 글은 공개된 공식 자료를 바탕으로 한 일반 정보이며, 법률·세무·의료·투자 상담을 대신하지 않습니다.</p>
<ul>
<li>지원금·연금·보험 제도는 수시로 바뀌므로, 신청 전 반드시 해당 기관에서 최신 내용을 확인해 주세요.</li>
<li>건강 관련 내용은 개인 상황에 따라 다를 수 있으니 의사·약사와 상담하세요.</li>
<li>글의 정보를 이용해 생긴 결과에 대해 블로그는 법적 책임을 지지 않습니다.</li>
</ul>
""",
}


def main():
    existing = {p.get("title", "").strip() for p in google_api.list_pages()}
    for title, body in PAGES.items():
        if title in existing:
            print(f"이미 있음: {title}")
            continue
        res = google_api.insert_page(title, body.strip())
        print(f"✓ 페이지 생성: {title} {res.get('url', '')}")


if __name__ == "__main__":
    main()

# 블로그 자동 작성·발행 (blog-auto)

[About every(세상 모든 정보)](https://eowkdqn37.blogspot.com) 블로그에 **5060 지원금·연금·보험·건강** 글을 매일 자동으로 써서 올리는 프로그램입니다.

## 블로그 AI 팀

두 블로그는 역할별 AI 담당자(기획·작성·검수·최종 승인·업로드·반응 분석)와 AI 팀장이 운영합니다. 조직도와 업무 지시서는 [`team/`](team/README.md)에 있습니다.

## 어떻게 움직이나요 (추가 비용 없음, 구글 클라우드 설정 불필요)

1. 매일 오전 6시 49분, Claude 유료 구독의 **예약 작업**이 실행됩니다.
2. Claude가 `posts/queue.csv`에서 **대기** 키워드를 고르고, 웹에서 최신 공식 자료를 확인해 글을 써서 `posts/ready/`에 올립니다. 절차와 글 규칙은 [WRITING_GUIDE.md](WRITING_GUIDE.md)에 있습니다.
3. 키워드 시트에 붙은 **구글 Apps Script**([apps_script/Code.gs](apps_script/Code.gs))가 1시간마다 새 글을 확인해, Blogger의 **이메일로 게시** 주소로 보내 발행하고 [키워드 시트](https://docs.google.com/spreadsheets/d/1-xIzCW3yp3bhF30rGm5Q00tUfYuh7LQEnWKnYxR3Axc/edit)에 **완료 / 제목 / 글주소 / 발행일**을 적습니다.
4. 대기 키워드가 5개보다 적어지면 Claude가 새 키워드 10개를 추가합니다. 새로 쓰고 싶은 주제는 Claude에게 채팅으로 말해 주세요.

## 처음 한 번만 하는 설정 (휴대폰 가능)

### 1단계. Blogger "이메일로 게시" 켜기
1. https://www.blogger.com → 왼쪽 ☰ → **설정**
2. 아래로 내려 **이메일** → **이메일로 게시** 누르기
3. 가운데 빈칸에 아무 비밀 단어(예: 영어+숫자 8자리)를 넣고, **이메일 바로 게시**를 선택 → 저장
4. 완성된 주소(`...@blogger.com`)를 길게 눌러 복사
5. [키워드 시트](https://docs.google.com/spreadsheets/d/1-xIzCW3yp3bhF30rGm5Q00tUfYuh7LQEnWKnYxR3Axc/edit)의 **설정** 탭 **B1** 칸에 붙여넣기 (이 주소는 남에게 알려주지 마세요)

### 2단계. 발행 스크립트 넣기
1. [코드 문서](https://docs.google.com/document/d/1FWci924N57UgvjzqxSeFT07_E23pnP164D80T6b-F4s/edit)를 열고 전체 선택 → 복사
2. 키워드 시트에서 **확장 프로그램 → Apps Script**
3. 원래 있던 `function myFunction() {}`을 모두 지우고 붙여넣기 → 💾 저장
4. 위쪽 함수 목록에서 **setup** 선택 → **▶ 실행**
5. **권한 검토** → 계정 선택 → "Google에서 확인하지 않은 앱" → **고급** → **(안전하지 않음)으로 이동** → **허용**
6. 아래 실행 로그에 "설정 완료"가 나오면 끝

## 두 번째 블로그: 생필품과 효도템 연구소 (쿠팡 파트너스)
- 글 규칙: [SHOP_GUIDE.md](SHOP_GUIDE.md), 키워드: `posts/shop_queue.csv`, 쿠팡 링크 목록: `posts/shop_links.csv` (상품명|쿠팡링크)
- 글은 `posts/shop/`에 올리고, Apps Script가 키워드 시트 **설정 탭 B3** 칸의 쇼핑 블로그 "이메일로 게시" 주소로 보내 `쇼핑글목록` 탭에 기록합니다. B3이 비어 있으면 쇼핑 글은 보내지 않고 기다립니다.
- 제휴 링크가 있는 글은 첫 부분에 "쿠팡 파트너스 활동의 일환으로, 이에 따른 일정액의 수수료를 제공받습니다" 문구가 필수입니다 (검사 도구가 확인).

## (선택) Blogger API 방식
라벨까지 붙이고 싶거나 필수 페이지(소개·개인정보처리방침)를 자동으로 만들고 싶으면, 구글 클라우드에서 OAuth를 설정한 뒤 `.github/workflows/publish.yml`의 push 트리거를 켜고 `setup.yml`을 실행합니다 (필요한 GitHub Secrets: `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET`, `GOOGLE_REFRESH_TOKEN`, Variable `SHEET_ID`). 소개·개인정보처리방침 문구는 `blog_auto/pages.py`에 있어 Blogger **페이지 → 새 페이지**에 직접 붙여넣어도 됩니다.

## 애드센스 승인 체크리스트
- [ ] 소개·개인정보처리방침·문의 페이지 (`blog_auto/pages.py` 문구 사용)
- [ ] 같은 주제의 충실한 글 20~30개 이상 (하루 1개씩이면 약 3~4주)
- [ ] 글마다 직접 정리한 표·사례·FAQ, 출처 명시 (자동으로 포함)
- [ ] 글 몇 개는 직접 읽고 경험·의견을 한두 문단 덧붙이기 (승인에 큰 도움)
- [ ] 너무 많이 한꺼번에 올리지 않기 (하루 1~2개 권장)
- [ ] Blogger **설정 → 검색 설명** 켜기, 구글 서치 콘솔에 블로그 등록
- [ ] 준비되면 Blogger **수익** 메뉴에서 애드센스 신청

## 문제가 생기면
- 시트에 "완료"가 안 생기면: 시트 → 확장 프로그램 → Apps Script → 왼쪽 **실행** 메뉴에서 오류를 확인하세요.
- 설정 탭 B1 주소가 맞는지, Blogger에서 "이메일 바로 게시"가 선택돼 있는지 확인하세요.

## 개발자용
```
pip install -r requirements.txt pytest
python -m pytest -q
python -m blog_auto.post_file posts/ready/*.html   # 글 파일 검사
python -m blog_auto.publish_ready                    # posts/ready 발행
```

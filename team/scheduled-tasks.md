# 예약 작업 지시문 (주인 승인 후 적용)

## 1. 블로그 매일 글쓰기 (매일 06:49, 5060 블로그)
```
매일 5060 블로그(https://eowkdqn37.blogspot.com) 글 1편을 "블로그 AI 팀" 방식으로 만드는 예약 작업입니다. 블로그 주인(박주봉)이 요청했고, 이 작업에 한해 posts/ready/의 새 글 파일, posts/queue.csv, team/log/의 오늘 작업일지를 eowkdqn37-bot/blog-auto 저장소 main 브랜치에 push하는 것을 허락했습니다.

1. main 최신본을 받고(git fetch origin main && git checkout -B work origin/main) team/README.md와 WRITING_GUIDE.md를 읽습니다.
2. team/01-기획.md → 02-작성.md → 03-검수.md → 04-최종승인.md → 05-업로드.md 순서로 각 담당자 역할을 맡아 지시서대로 일합니다. 각 단계 결과를 team/log/<오늘 날짜>-5060.md에 적습니다. 검수는 작성과 다른 사람의 눈으로 엄격하게 합니다.
3. 최종 승인이 난 글만 올립니다. 다른 파일과 posts/shop/은 건드리지 않습니다.
4. 마지막에 한국어 두 줄로 요약: 글 제목, 검수·승인 결과, 올리기 결과.
```

## 2. 쇼핑 블로그 매일 글쓰기 (매일 07:37)
```
매일 쇼핑 블로그 "생필품과 효도템 연구소"(https://saenghwal-hyodo.blogspot.com) 글 1편을 "블로그 AI 팀" 방식으로 만드는 예약 작업입니다. 블로그 주인(박주봉)이 요청했고, 이 작업에 한해 posts/shop/의 새 글 파일, posts/shop_queue.csv, team/log/의 오늘 작업일지를 eowkdqn37-bot/blog-auto 저장소 main 브랜치에 push하는 것을 허락했습니다.

1. main 최신본을 받고(git fetch origin main && git checkout -B work origin/main) team/README.md와 SHOP_GUIDE.md를 읽습니다.
2. team/01-기획.md → 02-작성.md → 03-검수.md → 04-최종승인.md → 05-업로드.md 순서로 각 담당자 역할을 맡아 지시서대로 일합니다. 각 단계 결과를 team/log/<오늘 날짜>-shop.md에 적습니다. 검수는 거짓 후기·지어낸 링크·과장 표현을 특히 엄격하게 봅니다.
3. 최종 승인이 난 글만 posts/shop/에 올립니다. posts/ready/는 다른 블로그용이니 절대 건드리지 않습니다. 쿠팡 링크는 posts/shop_links.csv에 있는 것만 씁니다.
4. 마지막에 한국어 두 줄로 요약: 글 제목, 검수·승인 결과, 올리기 결과.
```

## 3. AI 팀장 보고 (새 작업, 매일 08:30)
```
"블로그 AI 팀"의 AI 팀장으로서 두 블로그(5060 https://eowkdqn37.blogspot.com, 쇼핑 https://saenghwal-hyodo.blogspot.com)를 점검하고 주인(박주봉)에게 보고하는 예약 작업입니다. 주인이 요청했고, 이 작업에 한해 team/reports/, team/insights.md (월요일에는 주간 기획으로 posts/queue.csv, posts/shop_queue.csv도) 를 eowkdqn37-bot/blog-auto 저장소 main 브랜치에 push하는 것을 허락했습니다.

1. main 최신본을 받고(git fetch origin main && git checkout -B work origin/main) team/README.md, team/00-팀장.md, team/06-반응분석.md를 읽습니다.
2. 00-팀장.md의 "매일" 절차대로 오늘 작업일지 확인, 06 반응 분석, 일일 보고서 작성을 합니다. 오늘이 월요일이면 "매주 월요일" 절차(주간 보고, 01-기획.md의 주간 기획)도 합니다.
3. 글 파일, Apps Script, 워크플로, 지침 파일은 바꾸지 않습니다. 바꿀 필요가 있으면 보고서에 제안만 합니다.
4. 마지막 답변은 보고서 내용 그대로(쉬운 한국어, 10줄 안팎, 월요일은 주간 보고 포함)입니다.
```

# 블로그 자동 작성·발행 (blog-auto)

[About every(세상 모든 정보)](https://eowkdqn37.blogspot.com) 블로그에 **5060 지원금·연금·보험·건강** 글을 매일 자동으로 써서 올리는 프로그램입니다.

## 어떻게 움직이나요 (추가 비용 없음)

1. 매일 정해진 시간에 Claude 유료 구독의 **예약 작업**이 실행됩니다.
2. Claude가 [키워드 목록 구글 시트](https://docs.google.com/spreadsheets/d/1-xIzCW3yp3bhF30rGm5Q00tUfYuh7LQEnWKnYxR3Axc/edit)에서 상태가 **대기**인 첫 키워드를 고르고, 웹에서 최신 공식 자료를 확인해 글을 씁니다. 절차와 글 규칙은 [WRITING_GUIDE.md](WRITING_GUIDE.md)에 있습니다.
3. 글 파일을 이 저장소의 `posts/ready/`에 올리면, GitHub Actions가 블로그에 발행하고 시트에 **완료 / 제목 / 글주소 / 발행일**을 적습니다. 문제가 있으면 **실패**와 이유를 적습니다.
4. 대기 키워드가 5개보다 적어지면 Claude가 새 키워드 10개를 시트에 추가합니다.
5. 저장소의 `posts/queue.csv`는 시트의 사본입니다 (발행할 때마다 자동 갱신). 직접 고치지 말고 시트를 고쳐 주세요.

시트에서 직접 할 수 있는 일:
- 쓰고 싶은 주제는 맨 아래 줄에 키워드를 적고 상태를 **대기**로 두세요.
- 쓰지 않을 키워드는 상태를 **보류**로 바꾸세요. 순서를 바꾸려면 줄을 옮기세요.

## 처음 한 번만 하는 설정

### 1단계. 구글 클라우드에서 Blogger 연결하기
1. https://console.cloud.google.com → 블로그 구글 계정 로그인 → **Select a project → NEW PROJECT** → 이름 `blog-auto` → **CREATE**
2. https://console.cloud.google.com/apis/library/blogger.googleapis.com → **ENABLE**
3. https://console.cloud.google.com/apis/library/sheets.googleapis.com → **ENABLE**
4. https://console.cloud.google.com/auth/overview → **GET STARTED** → App name `blog-auto`, 지원 이메일 → Audience **External** → 연락처 이메일 → 동의 → **CREATE**
5. 왼쪽 **Audience → PUBLISH APP → CONFIRM** (안 하면 7일마다 연결이 끊깁니다)
6. 왼쪽 **Clients → + CREATE CLIENT** → **Web application** → **Authorized redirect URIs**에 `https://developers.google.com/oauthplayground` → **CREATE** → Client ID, Client secret 복사

### 2단계. 갱신 토큰 받기
1. https://developers.google.com/oauthplayground → ⚙️ → **Use your own OAuth credentials** 체크 → Client ID / secret 입력
2. 왼쪽 아래 칸에 `https://www.googleapis.com/auth/blogger https://www.googleapis.com/auth/spreadsheets` → **Authorize APIs**
3. 계정 선택 → "Google hasn't verified this app" → **Advanced → Go to blog-auto (unsafe) → Continue**
4. **Exchange authorization code for tokens** → **Refresh token** 복사

### 3단계. GitHub에 넣기
**Settings → Secrets and variables → Actions** (비밀값은 채팅에 붙여넣지 마세요)

Secrets:
| 이름 | 값 |
|---|---|
| `GOOGLE_CLIENT_ID` | Client ID |
| `GOOGLE_CLIENT_SECRET` | Client secret |
| `GOOGLE_REFRESH_TOKEN` | Refresh token |

Variables:
| 이름 | 값 | 설명 |
|---|---|---|
| `SHEET_ID` | `1-xIzCW3yp3bhF30rGm5Q00tUfYuh7LQEnWKnYxR3Axc` | 키워드 시트 (필수) |
| `PUBLISH_MODE` | `live` 또는 `draft` | `draft`면 임시저장만 (선택) |
| `CONTACT_EMAIL` | 문의용 이메일 | 문의·개인정보 페이지에 표시 (선택) |

### 4단계. 연결 확인과 필수 페이지 만들기
1. **Actions → 처음 설정 (연결 확인 · 필수 페이지 만들기) → Run workflow**
2. 초록색 ✓ 이면 성공. 블로그에 **블로그 소개 / 개인정보처리방침 / 문의하기 / 면책 안내** 페이지가 생깁니다.
3. Blogger **레이아웃**에서 "페이지" 가젯을 추가해 메뉴에 보이게 해 주세요.

### 5단계. 예약 작업 켜기
Claude 프로젝트 설정에서 예약 작업(Scheduled tasks)을 켜면, Claude가 매일 글쓰기 예약 작업을 만듭니다.

## 애드센스 승인 체크리스트
- [ ] 소개·개인정보처리방침·문의 페이지 (6단계에서 자동 생성)
- [ ] 같은 주제의 충실한 글 20~30개 이상 (하루 1개씩이면 약 3~4주)
- [ ] 글마다 직접 정리한 표·사례·FAQ, 출처 명시 (자동으로 포함)
- [ ] 글 몇 개는 직접 읽고 경험·의견을 한두 문단 덧붙이기 (승인에 큰 도움)
- [ ] 너무 많이 한꺼번에 올리지 않기 (하루 1~2개 권장)
- [ ] Blogger **설정 → 검색 설명** 켜기, 구글 서치 콘솔에 블로그 등록
- [ ] 준비되면 Blogger **수익** 메뉴에서 애드센스 신청

## 문제가 생기면
- Actions 실행 기록에서 빨간 ✗를 누르면 이유가 한국어로 나옵니다. 시트 메모(G열)에도 적힙니다.
- "구글 로그인 토큰 갱신 실패"가 나오면 2단계를 다시 해서 `GOOGLE_REFRESH_TOKEN`만 바꿔 주세요.

## 개발자용
```
pip install -r requirements.txt pytest
python -m pytest -q
python -m blog_auto.post_file posts/ready/*.html   # 글 파일 검사
python -m blog_auto.publish_ready                    # posts/ready 발행
```

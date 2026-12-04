# 블로그 자동 작성·발행 (blog-auto)

[About every(세상 모든 정보)](https://eowkdqn37.blogspot.com) 블로그에 **5060 지원금·연금·보험·건강** 글을 매일 자동으로 써서 올리는 프로그램입니다.

## 어떻게 움직이나요

1. 매일 오전 7시(한국시간) GitHub이 자동으로 실행합니다.
2. [키워드 목록 구글 시트](https://docs.google.com/spreadsheets/d/1-xIzCW3yp3bhF30rGm5Q00tUfYuh7LQEnWKnYxR3Axc/edit)에서 상태가 **대기**인 키워드를 위에서부터 하나 가져옵니다.
3. Claude가 웹에서 최신 공식 자료(정부24, 복지로, 국민연금공단 등)를 확인하고 글을 씁니다. 표, 자주 묻는 질문, 참고 자료 링크가 들어갑니다.
4. 블로그에 발행하고, 시트에 **완료 / 제목 / 글주소 / 발행일**을 적습니다. 실패하면 **실패**와 이유를 적습니다.
5. 대기 키워드가 5개보다 적어지면, Claude가 요즘 검색이 많은 새 키워드 10개를 시트에 자동으로 추가합니다.

시트에서 직접 할 수 있는 일:
- 쓰고 싶은 주제가 있으면 맨 아래 줄에 키워드를 적고 상태를 **대기**로 두세요.
- 쓰지 않을 키워드는 상태를 **보류**로 바꾸세요.
- 순서를 바꾸려면 줄을 위로 옮기세요.

## 처음 한 번만 하는 설정

필요한 것은 4가지 비밀값입니다. **비밀값은 채팅에 붙여넣지 말고**, 아래 5단계에서 GitHub에만 넣어 주세요.

### 1단계. Claude API 키 만들기 (글 쓰는 데 사용)
1. https://console.anthropic.com 에 가입하고 로그인합니다.
2. **Billing**에서 결제 수단을 등록하고 크레딧을 충전합니다 (처음에는 $10~20 정도면 충분).
3. **API Keys → Create Key** → 이름 `blog-auto` → 만들어진 키(`sk-ant-`로 시작)를 복사해 메모장에 잠깐 둡니다.

예상 비용: 글 1개에 대략 300~700원 (웹 검색 포함, 추정치). 하루 1개면 한 달 약 1~2만 원.

### 2단계. 구글 클라우드에서 Blogger API 켜기
1. https://console.cloud.google.com 에 블로그와 같은 구글 계정으로 로그인합니다.
2. 위쪽 프로젝트 선택 → **새 프로젝트** → 이름 `blog-auto` → 만들기.
3. 검색창에 `Blogger API v3` → **사용**. 다시 검색창에 `Google Sheets API` → **사용**.

### 3단계. 로그인 화면(OAuth 동의 화면)과 클라이언트 만들기
1. 왼쪽 메뉴 **API 및 서비스 → OAuth 동의 화면** (또는 **Google 인증 플랫폼**) → 시작하기.
2. 앱 이름 `blog-auto`, 지원 이메일은 본인 이메일, 대상은 **외부**, 연락처 이메일 입력 → 만들기.
3. **대상(Audience)** 메뉴 → **앱 게시(Publish app)** → 확인. ※ 이걸 안 하면 7일마다 연결이 끊깁니다.
4. **클라이언트(Clients)** 메뉴 → **클라이언트 만들기** → 유형 **웹 애플리케이션**.
5. **승인된 리디렉션 URI**에 `https://developers.google.com/oauthplayground` 추가 → 만들기.
6. 나오는 **클라이언트 ID**와 **클라이언트 보안 비밀번호**를 메모장에 복사합니다.

### 4단계. 갱신 토큰(refresh token) 받기
1. https://developers.google.com/oauthplayground 접속.
2. 오른쪽 위 ⚙️ → **Use your own OAuth credentials** 체크 → 3단계의 클라이언트 ID와 비밀번호 입력.
3. 왼쪽 아래 입력칸에 아래 두 줄을 공백으로 구분해 넣고 **Authorize APIs**:
   `https://www.googleapis.com/auth/blogger https://www.googleapis.com/auth/spreadsheets`
4. 구글 계정 선택 → "확인되지 않은 앱" 경고가 나오면 **고급 → blog-auto(으)로 이동** → 허용.
5. **Exchange authorization code for tokens** 클릭 → **Refresh token** 값을 복사합니다.

### 5단계. GitHub에 비밀값 넣기
저장소 → **Settings → Secrets and variables → Actions**

**Secrets** 탭 → New repository secret 으로 4개:
| 이름 | 값 |
|---|---|
| `ANTHROPIC_API_KEY` | 1단계 키 |
| `GOOGLE_CLIENT_ID` | 3단계 클라이언트 ID |
| `GOOGLE_CLIENT_SECRET` | 3단계 클라이언트 보안 비밀번호 |
| `GOOGLE_REFRESH_TOKEN` | 4단계 Refresh token |

**Variables** 탭 → New repository variable:
| 이름 | 값 | 설명 |
|---|---|---|
| `SHEET_ID` | `1-xIzCW3yp3bhF30rGm5Q00tUfYuh7LQEnWKnYxR3Axc` | 키워드 시트 (필수) |
| `PUBLISH_MODE` | `live` 또는 `draft` | `draft`면 바로 발행하지 않고 임시저장 (선택) |
| `POSTS_PER_RUN` | `1` | 하루에 올릴 글 수 (선택, 1~2 권장) |
| `CONTACT_EMAIL` | 문의용 이메일 | 문의·개인정보 페이지에 표시 (선택) |

### 6단계. 연결 확인과 필수 페이지 만들기
1. 저장소 **Actions** 탭 → **처음 설정 (연결 확인 · 필수 페이지 만들기)** → **Run workflow**.
2. 초록색 ✓ 이면 성공입니다. 블로그에 **블로그 소개 / 개인정보처리방침 / 문의하기 / 면책 안내** 페이지가 생깁니다.
3. Blogger 관리 화면 → **레이아웃**에서 "페이지" 가젯을 추가해 이 페이지들이 메뉴에 보이게 해 주세요.

### 7단계. 첫 글 시험
**Actions → 블로그 자동 발행 → Run workflow**
- 먼저 **연습 모드**를 체크해서 실행하면 블로그에 올리지 않고 결과 파일(draft-posts)만 받아 볼 수 있습니다.
- 괜찮으면 체크를 빼고 실행하면 실제로 발행됩니다. 이후에는 매일 자동입니다.

## 애드센스 승인 체크리스트
- [ ] 소개·개인정보처리방침·문의 페이지 (6단계에서 자동 생성)
- [ ] 같은 주제의 충실한 글 20~30개 이상 (하루 1개씩이면 약 3~4주)
- [ ] 글마다 직접 정리한 표·사례·FAQ, 출처 명시 (자동으로 포함)
- [ ] 글 몇 개는 직접 읽고 경험·의견을 한두 문단 덧붙이기 (승인에 큰 도움)
- [ ] 너무 많이 한꺼번에 올리지 않기 (하루 1~2개 권장)
- [ ] Blogger **설정 → 검색 설명** 켜기, 구글 서치 콘솔에 블로그 등록
- [ ] 준비되면 Blogger **수익** 메뉴에서 애드센스 신청

## 문제가 생기면
- Actions 실행 기록에서 빨간 ✗를 누르면 이유가 한국어로 나옵니다.
- "구글 로그인 토큰 갱신 실패"가 나오면 4단계를 다시 해서 `GOOGLE_REFRESH_TOKEN`만 바꿔 주세요.

## 개발자용
```
pip install -r requirements.txt pytest
python -m pytest -q
python -m blog_auto.main --dry-run   # 글만 out/ 에 저장
```
코드: `blog_auto/writer.py`(글 작성), `blog_auto/google_api.py`(Blogger·시트), `blog_auto/queue.py`(키워드 목록), `blog_auto/main.py`(실행), `blog_auto/pages.py`(필수 페이지).

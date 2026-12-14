# sedaily-news-brief

서울경제 연재 **[AI프리즘] 주식 투자자 뉴스**의 최신 기사를 매일 수집하고, 정리·분석해서
매일 아침 9시에 **텔레그램**으로 받아보는 개인 공부용 프로젝트입니다.

> 개인 학습용입니다. 수집한 기사(`data/`)는 저작권 때문에 GitHub에 올리지 않습니다 (`.gitignore`).

## 어떻게 동작하나요?

```
매일 09:00 (GitHub Actions)
   │
   ├─ 1. 수집  collect.py   서울경제 연재 목록 → 기사 본문 → data/날짜.json
   ├─ 2. 정리  clean.py     섹션·문장 나누기, 종목명·종목코드 추출 → data/clean/날짜.json
   ├─ 3. 분석  analyze.py   키워드 빈도 + Claude 브리핑 작성 → data/analysis/날짜.json
   └─ 4. 전달  send.py      텔레그램 봇으로 내 휴대폰에 전송
```

텔레그램으로 오는 메시지 모양:

```
📰 AI프리즘 주식 브리핑 (2026-12-14)

📌 오늘의 한 줄 요약
📈 핵심 동향
🔍 주목할 종목
⚠️ 체크포인트

🔑 키워드: 투자, 삼성전자, 반도체, ...
🔗 원문: https://www.sedaily.com/article/...
```

## 진행 단계 (기억법: 수·정·분·전·자)

| 단계 | 내용 | 파일 | 상태 |
|---|---|---|---|
| 1. **수**집 | 목록 → 본문 → JSON 저장 | `collect.py` | ✅ 완료 |
| 2. **정**리 | 문장 정리, 종목명·종목코드 추출 | `clean.py` | ✅ 완료 |
| 3. **분**석 | 키워드 빈도, Claude API 요약·동향 분석 | `analyze.py` | ✅ 완료 |
| 4. **전**달 | 텔레그램 봇으로 메시지 보내기 | `send.py` | ✅ 완료 |
| 5. **자**동화 | GitHub Actions로 매일 9시(한국 시간) 실행 | `.github/workflows/daily-brief.yml` | ✅ 완료 |

## 폴더 구조

```
sedaily-news-brief/
├─ collect.py          1단계 수집
├─ clean.py            2단계 정리
├─ analyze.py          3단계 분석
├─ send.py             4단계 전달
├─ requirements.txt    필요한 라이브러리
├─ .env.example        비밀 정보 예시 (복사해서 .env 로 사용)
├─ .env                내 비밀 정보 (GitHub에 안 올라감)
├─ .github/workflows/
│   └─ daily-brief.yml 5단계 자동 실행 설정
└─ data/               수집·정리·분석 결과 (GitHub에 안 올라감)
    ├─ 날짜.json
    ├─ clean/날짜.json
    └─ analysis/날짜.json
```

---

## 처음 설정

### 1) 설치 (VS Code 터미널)

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows
# source .venv/bin/activate     # Mac
pip install -r requirements.txt
```

`.env.example`을 복사해서 이름을 `.env`로 바꿉니다. 아래 2)~3)에서 이 파일에 값을 채웁니다.

### 2) 텔레그램 봇 만들기

1. 텔레그램에서 **@BotFather**를 찾아 `/newbot`을 보내고, 봇 이름과 아이디를 정합니다.
   마지막에 받은 **토큰**(`123456789:ABC...` 모양)을 `.env`의 `TELEGRAM_BOT_TOKEN=` 뒤에 붙여 넣습니다.
2. 텔레그램에서 내 봇을 찾아 **시작(Start)** 을 누르거나 아무 메시지나 보냅니다.
   (봇은 먼저 말을 건 사람에게만 메시지를 보낼 수 있습니다)
3. `python send.py --chat-id`를 실행하면 `TELEGRAM_CHAT_ID=숫자`가 나옵니다. 이 줄을 `.env`에 넣습니다.
4. `python send.py`로 테스트 메시지를 보내 봅니다.

> **채널을 따로 만들 필요는 없습니다.** 내 봇과의 1:1 대화방으로 받으면 됩니다.
> 채널로 받고 싶다면 봇을 채널 **관리자**로 추가하고, 채널에 글을 하나 올린 뒤 `--chat-id`를 실행하세요.

### 3) Claude API 키 만들기

1. [Claude Console](https://platform.claude.com)에 로그인합니다. (claude.ai 구독과는 별개입니다)
2. **결제 정보 → 크레딧 구매**에서 크레딧을 충전합니다. 최소 금액이면 충분합니다.
   자동 충전(Auto-reload)은 꺼 두는 것을 추천합니다.
3. **API Keys → Create Key**로 키를 만들고, `.env`의 `ANTHROPIC_API_KEY=` 뒤에 붙여 넣습니다.
   **줄 맨 앞의 `#`을 꼭 지우세요.** `#`으로 시작하는 줄은 메모로 취급되어 읽히지 않습니다.

> 내 컴퓨터에서만 쓸 거라면 API 키 대신 `ant auth login`(브라우저 로그인)도 됩니다.
> 하지만 GitHub Actions에서는 API 키가 필요합니다.

### 4) GitHub 자동 실행 설정

1. 코드를 GitHub에 올립니다: `git push`
2. 저장소 → **Settings → Secrets and variables → Actions → Secrets 탭 → New repository secret**에서
   아래 3개를 등록합니다. 값은 `.env`에서 `=` **뒤의 내용만** 복사합니다.

   | 이름 | 값 |
   |---|---|
   | `TELEGRAM_BOT_TOKEN` | 봇 토큰 |
   | `TELEGRAM_CHAT_ID` | 채팅 ID (숫자) |
   | `ANTHROPIC_API_KEY` | Claude API 키 |

3. **Actions** 탭 → "매일 아침 뉴스 브리핑" → **Run workflow** → 초록색 **Run workflow**를 한 번 더 누릅니다.
   텔레그램에 📌 한 줄 요약이 오면 설정 완료입니다.

---

## 직접 실행하기

하루치를 한 번에 실행:

```bash
python collect.py && python clean.py && python analyze.py && python send.py
```

| 명령 | 하는 일 |
|---|---|
| `python collect.py` | 최근 1일치 기사 수집 (`python collect.py 3` → 최근 3일치) |
| `python clean.py` | 오늘 파일 정리 (`python clean.py 2026-12-14` → 특정 날짜) |
| `python analyze.py` | 키워드 분석 + Claude 브리핑 |
| `python analyze.py --no-ai` | Claude 없이 키워드 분석만 (비용 없음) |
| `python send.py` | 텔레그램으로 전송 |
| `python send.py --dry-run` | 보내지 않고 메시지 미리보기 |
| `python send.py --chat-id` | 내 채팅 ID 찾기 |

결과 파일에 들어 있는 내용:

- `data/clean/날짜.json`
  - `briefing`: `■` 주요 이슈 (주제 + 내용)
  - `news`: 번호가 붙은 기사 요약 (섹션, 제목, 요약, 문장 목록)
  - `stocks`: 종목명·종목코드와 언급 횟수 (예: `삼성전자(005930)` 8회)
- `data/analysis/날짜.json`
  - `keywords`: 키워드 상위 15개 (조사·동사·불용어 제외)
  - `stocks`: 오늘 언급된 종목 합계
  - `brief`: Claude(`claude-opus-5-5`)가 쓴 브리핑. 실패하면 `null`

## 알아 둘 점

- **새 기사가 없는 날**(주말·휴일)은 Claude 분석과 텔레그램 전송을 건너뜁니다. 고장이 아닙니다.
- **Claude 호출이 실패하면**(키 없음, 크레딧 부족 등) 브리핑 대신 뉴스 제목 목록과 언급 종목을 보냅니다.
- **동향 비교**: 지난 분석 결과(`data/analysis/`)만 GitHub Actions 캐시에 보관해서, 최근 6일치 키워드 흐름을 브리핑에 반영합니다. 기사 원문은 보관하지 않습니다.
- **실행 시각**: GitHub 서버가 바쁘면 9시보다 몇 분~수십 분 늦을 수 있습니다.
- **60일 규칙**: 공개 저장소에 60일 동안 커밋이 없으면 GitHub가 예약 실행을 멈춥니다. Actions 탭에서 다시 켤 수 있습니다.
- **비용**: 하루 한 번 약 US$0.05 (입력 약 3,700토큰 + 출력 약 1,600토큰). US$5 충전으로 2~3달 사용할 수 있습니다.
- **보안**: `.env`는 GitHub에 올라가지 않습니다. 토큰이 유출되면 BotFather에서 `/revoke`, API 키는 Console에서 삭제 후 새로 만드세요.

## 문제 해결

실행이 실패하면 GitHub가 이메일로 알려 줍니다. **Actions** 탭 → 실패한 실행 → **brief** → 실패한 단계를 펼쳐 `❌` 줄을 확인하세요.

| `❌` 문구 | 원인 | 해결 |
|---|---|---|
| `TELEGRAM_BOT_TOKEN 이 없습니다` | 시크릿이 없거나 이름이 다름 | **Secrets 탭**(Variables 아님)의 **Repository secrets**에 정확한 이름으로 등록 |
| `텔레그램 에러: Unauthorized` | 봇 토큰이 틀림 | `=` 뒤의 토큰만, 공백 없이 다시 등록 |
| `텔레그램 에러: Bad Request: chat not found` | 채팅 ID가 틀림 | `python send.py --chat-id`로 다시 확인 |
| `봇에게 온 메시지가 없습니다` | 봇에게 말을 건 적이 없음 | 텔레그램에서 봇에게 아무 메시지나 보낸 뒤 다시 실행 |
| `Claude API 인증 정보가 없습니다` | API 키가 없음 | GitHub: `ANTHROPIC_API_KEY` 시크릿 등록 / 내 PC: `.env`의 `#` 지우기 |
| `API 키가 올바르지 않습니다` | API 키가 틀림 | Console에서 키를 다시 복사해 등록 |
| `credit balance is too low` | 크레딧 잔액 없음 | Console → 결제 정보 → 크레딧 구매 |

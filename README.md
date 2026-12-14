# sedaily-news-brief

서울경제 연재 **[AI프리즘] 주식 투자자 뉴스**의 최신 기사를 매일 수집하고, 정리·분석해서
매일 아침 9시에 **텔레그램**으로 받아보는 개인 공부용 프로젝트입니다.

> 개인 학습용입니다. 수집한 기사(`data/`)는 저작권 때문에 GitHub에 올리지 않습니다 (`.gitignore`).

## 진행 단계 (기억법: 수·정·분·전·자)

| 단계 | 내용 | 파일 | 상태 |
|---|---|---|---|
| 1. **수**집 | 목록 → 본문 → JSON 저장 | `collect.py` | ✅ 완료 |
| 2. **정**리 | 문장 정리, 종목명·종목코드 추출 | `clean.py` | ✅ 완료 |
| 3. **분**석 | 키워드 빈도, Claude API 요약·동향 분석 | `analyze.py` | ✅ 완료 |
| 4. **전**달 | 텔레그램 봇으로 메시지 보내기 | `send.py` | ✅ 완료 |
| 5. **자**동화 | GitHub Actions로 매일 9시(한국 시간) 실행 | | ⬜ |

## 처음 설치 (VS Code 터미널)

```bash
python -m venv .venv
```

Windows:
```bash
.venv\Scripts\activate
```

Mac:
```bash
source .venv/bin/activate
```

```bash
pip install -r requirements.txt
```

## 실행

```bash
python collect.py
```

최근 3일치를 가져오려면 `python collect.py 3`을 실행합니다. 결과는 `data/날짜.json`에 저장됩니다.

```bash
python clean.py
```

수집한 오늘 파일을 정리합니다. 다른 날짜는 `python clean.py 2026-12-14`처럼 날짜를 붙입니다.
결과는 `data/clean/날짜.json`에 저장되며, 기사마다 아래 내용이 들어 있습니다.

- `briefing`: `■` 주요 이슈 (주제 + 내용)
- `news`: 번호가 붙은 기사 요약 (섹션, 제목, 요약, 문장 목록)
- `stocks`: 본문에 나온 종목명·종목코드와 언급 횟수 (예: `삼성전자(005930)` 8회)

```bash
python analyze.py
```

정리한 오늘 파일을 분석합니다. 결과는 `data/analysis/날짜.json`에 저장됩니다.

- `keywords`: 키워드 상위 15개와 등장 횟수 (조사·동사·불용어 제외, API 없이 계산)
- `stocks`: 오늘 언급된 종목을 합친 목록
- `brief`: Claude(`claude-opus-5-5`)가 쓴 텔레그램용 브리핑 (한 줄 요약, 핵심 동향, 주목할 종목, 체크포인트)

지난 분석 파일이 있으면 최근 6일치 키워드 흐름도 함께 보내서 동향을 비교하게 합니다.
다른 날짜는 `python analyze.py 2026-12-14`, Claude 없이 키워드만 보려면 `python analyze.py --no-ai`를 씁니다.

### Claude API 인증 (처음 한 번)

둘 중 하나를 하면 됩니다.

1. **브라우저 로그인 (추천)**: [Anthropic CLI](https://platform.claude.com/docs)를 설치하고 `ant auth login`을 실행합니다. API 키를 따로 만들 필요가 없습니다.
2. **API 키**: [Claude Console](https://platform.claude.com)에서 키를 만들고 환경변수로 설정합니다.
   ```powershell
   $env:ANTHROPIC_API_KEY="sk-ant-..."   # Windows PowerShell (현재 터미널에서만 유효)
   ```

> 인증 정보가 없거나 잘못되면 안내 문구를 출력하고, 키워드 분석 결과만 저장합니다.
> API 키는 코드나 GitHub에 절대 올리지 마세요. (5단계에서는 GitHub Secrets에 넣습니다)
> 하루 한 번 요청 기준(입력 약 4천 자) 비용은 100원 안팎입니다.

```bash
python send.py
```

분석 결과를 텔레그램 메시지로 만들어 보냅니다.

- Claude 브리핑이 있으면 브리핑을, 없으면 뉴스 제목 목록과 언급 종목을 보냅니다.
- 끝에 키워드 상위 10개와 원문 링크가 붙습니다.
- 4,000자가 넘으면 여러 메시지로 나눠 보냅니다.

보내지 않고 내용만 보려면 `python send.py --dry-run`을 씁니다.

### 텔레그램 봇 설정 (처음 한 번)

1. 텔레그램에서 **@BotFather**를 찾아 `/newbot`을 보내고, 봇 이름과 아이디를 정합니다.
   마지막에 받은 **토큰**(`123456789:ABC...` 모양)을 복사합니다.
2. `.env.example` 파일을 복사해서 이름을 `.env`로 바꾸고, `TELEGRAM_BOT_TOKEN=` 뒤에 토큰을 붙여 넣습니다.
3. 텔레그램에서 방금 만든 내 봇을 찾아 **아무 메시지나 보냅니다**. (봇은 먼저 말을 건 사람에게만 보낼 수 있습니다)
4. `python send.py --chat-id`를 실행하면 `TELEGRAM_CHAT_ID=숫자`가 출력됩니다. 이 줄을 `.env`에 붙여 넣습니다.
5. `python send.py`로 테스트 메시지를 보내 봅니다.

> `.env`는 `.gitignore`에 있어서 GitHub에 올라가지 않습니다. 토큰이 유출되면 BotFather에서 `/revoke`로 바로 바꾸세요.

## 하루 실행 순서

```bash
python collect.py && python clean.py && python analyze.py && python send.py
```

# sedaily-news-brief

서울경제 연재 **[AI프리즘] 주식 투자자 뉴스**의 최신 기사를 매일 수집하고, 정리·분석해서
매일 아침 9시에 **텔레그램**으로 받아보는 개인 공부용 프로젝트입니다.

> 개인 학습용입니다. 수집한 기사(`data/`)는 저작권 때문에 GitHub에 올리지 않습니다 (`.gitignore`).

## 진행 단계 (기억법: 수·정·분·전·자)

| 단계 | 내용 | 파일 | 상태 |
|---|---|---|---|
| 1. **수**집 | 목록 → 본문 → JSON 저장 | `collect.py` | ✅ 완료 |
| 2. **정**리 | 문장 정리, 종목명·종목코드 추출 | | ⬜ |
| 3. **분**석 | 키워드 빈도, Claude API 요약·동향 분석 | | ⬜ |
| 4. **전**달 | 텔레그램 봇으로 메시지 보내기 | | ⬜ |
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

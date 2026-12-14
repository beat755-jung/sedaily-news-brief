"""
2단계: 정리 (Clean)
1단계에서 저장한 data/날짜.json 을 읽어서 문장을 정리하고, 종목명·종목코드를 뽑아냅니다.

실행 방법 (VS Code 터미널):
    python clean.py               # 오늘 날짜 파일 정리
    python clean.py 2026-12-14    # 특정 날짜 파일 정리

흐름 (기억법: "읽기 → 다듬기 → 나누기 → 종목 → 저장")
    1) data/날짜.json 을 읽는다
    2) 본문의 띄어쓰기·따옴표를 다듬는다
    3) 본문을 섹션(브리핑 / 관심 뉴스 / 참고 뉴스)과 문장으로 나눈다
    4) "삼성전자(005930)" 같은 패턴에서 종목명·종목코드를 뽑고, 몇 번 나오는지 센다
    5) data/clean/날짜.json 으로 저장한다
"""

import json
import re
import sys
from datetime import datetime
from pathlib import Path

# ──────────────────────────────────────────────
# 설정값
# ──────────────────────────────────────────────
DATA_DIR = Path("data")            # 1단계 결과가 있는 폴더
CLEAN_DIR = DATA_DIR / "clean"     # 2단계 결과를 저장할 폴더

# 정규표현식(regex): 글자 패턴을 찾는 도구입니다
#   종목 패턴 예: "삼성전자(005930)", "SK하이닉스(000660)"
#   [가-힣A-Za-z0-9&]+  → 한글·영문·숫자·& 로 된 이름
#   \((\d{6})\)          → 괄호 안의 숫자 6자리 = 종목코드
STOCK_PATTERN = re.compile(r"([가-힣A-Za-z][가-힣A-Za-z0-9&]*)\((\d{6})\)")
SECTION_PATTERN = re.compile(r"^\[(.+)\]$")             # 예: [주요 이슈 브리핑]
BRIEFING_PATTERN = re.compile(r"^■\s*(.+?):\s*(.+)$")   # 예: ■ 주제: 내용
HEADLINE_PATTERN = re.compile(r"^(\d+)\.\s*(.+)$")      # 예: 1. 기사 제목
SUMMARY_PREFIX = "핵심 요약:"


def tidy_text(text):
    """[2단계-1] 띄어쓰기와 따옴표를 깔끔하게 다듬습니다."""
    # 굽은 따옴표(‘ ’ “ ”)를 곧은 따옴표로 통일합니다
    text = text.replace("‘", "'").replace("’", "'")
    text = text.replace("“", '"').replace("”", '"')
    # 쉼표·마침표 앞의 쓸데없는 공백 제거: "삼성전자(005930) , AI" → "삼성전자(005930), AI"
    text = re.sub(r"\s+([,.])", r"\1", text)
    # 조사 앞의 공백 제거: "SK하이닉스(000660) 와의" → "SK하이닉스(000660)와의"
    #   (긴 조사를 앞에 둬야 "와의"가 "와"로 잘못 잘리지 않습니다)
    particles = "와의|과의|에서|에게|으로|와|과|의|은|는|이|가|을|를|에|도|로"
    text = re.sub(rf"\)\s+({particles})(?=\s|$)", r")\1", text)
    # 여러 칸 공백 → 한 칸
    text = re.sub(r"[ \t]+", " ", text)
    return text.strip()


def split_sentences(text):
    """[2단계-2] 문단을 문장 단위로 자릅니다.

    마침표/물음표/느낌표 뒤에 공백이 오면 문장이 끝난 것으로 봅니다.
    "2.971%" 처럼 숫자 사이의 점은 뒤에 공백이 없으므로 자르지 않습니다.
    """
    sentences = re.split(r"(?<=[.!?])\s+", text)
    return [s.strip() for s in sentences if s.strip()]


def parse_body(body):
    """[2단계-2] 본문을 섹션별로 나눕니다.

    서울경제 AI프리즘 본문은 이런 모양입니다:
        [주요 이슈 브리핑]
        ■ 주제: 내용
        [주식투자자 관심 뉴스]
        1. 기사 제목
        핵심 요약: 내용
    """
    briefing = []   # ■ 로 시작하는 주요 이슈
    news = []       # 1. 2. 3. ... 번호가 붙은 기사 요약
    section = ""    # 지금 읽고 있는 섹션 이름

    for line in body.split("\n"):
        line = tidy_text(line)
        if not line:
            continue

        if m := SECTION_PATTERN.match(line):
            section = m.group(1)
        elif m := BRIEFING_PATTERN.match(line):
            briefing.append({"topic": m.group(1), "text": m.group(2)})
        elif line.startswith(SUMMARY_PREFIX) and news:
            news[-1]["summary"] = line.removeprefix(SUMMARY_PREFIX).strip()
        elif m := HEADLINE_PATTERN.match(line):
            news.append({
                "no": int(m.group(1)),
                "section": section,
                "headline": m.group(2),
                "summary": "",
            })
        elif news:
            # 형식에 안 맞는 줄은 바로 앞 기사 요약에 이어 붙입니다
            news[-1]["summary"] = (news[-1]["summary"] + " " + line).strip()

    # 요약문을 문장 단위로도 나눠 둡니다 (3단계 분석에서 쓰기 좋게)
    for item in news:
        item["sentences"] = split_sentences(item["summary"])
    return briefing, news


def extract_stocks(text):
    """[2단계-3] 종목명·종목코드를 뽑고, 본문에 몇 번 나오는지 셉니다.

    코드가 붙어 나온 이름(예: "삼성전자(005930)")을 먼저 찾은 뒤,
    코드 없이 이름만 나온 경우(예: "삼성전자가")까지 포함해 등장 횟수를 셉니다.
    """
    stocks = {}  # {"삼성전자": "005930", ...}
    for name, code in STOCK_PATTERN.findall(text):
        stocks[name] = code

    result = [
        {"name": name, "code": code, "mentions": text.count(name)}
        for name, code in stocks.items()
    ]
    # 많이 언급된 순서로 정렬합니다
    result.sort(key=lambda s: s["mentions"], reverse=True)
    return result


def clean_article(article):
    """기사 하나를 정리된 형태로 바꿉니다."""
    body = tidy_text(article["body"])  # 종목 횟수를 셀 때 쓸 다듬은 본문
    briefing, news = parse_body(article["body"])

    return {
        "title": tidy_text(article["title"]),
        "url": article["url"],
        "published": article["published"],
        "writer": article["writer"],
        "briefing": briefing,
        "news": news,
        "stocks": extract_stocks(body),
    }


def main():
    # 명령줄에서 날짜를 주면 그 날짜, 아니면 오늘 날짜 파일을 정리합니다
    day = sys.argv[1] if len(sys.argv) > 1 else f"{datetime.now():%Y-%m-%d}"
    src = DATA_DIR / f"{day}.json"
    if not src.exists():
        print(f"❌ {src} 파일이 없습니다. 먼저 python collect.py 를 실행하세요.")
        sys.exit(1)

    with open(src, encoding="utf-8") as f:
        articles = json.load(f)
    print(f"📂 {src} 읽기 완료 (기사 {len(articles)}개)")

    results = []
    for article in articles:
        cleaned = clean_article(article)
        results.append(cleaned)
        print(f"🧹 {cleaned['title']}")
        print(f"   브리핑 {len(cleaned['briefing'])}개, 뉴스 {len(cleaned['news'])}개")
        for s in cleaned["stocks"]:
            print(f"   📈 {s['name']}({s['code']}) - {s['mentions']}회 언급")

    CLEAN_DIR.mkdir(parents=True, exist_ok=True)
    dst = CLEAN_DIR / f"{day}.json"
    with open(dst, "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
    print(f"✅ 저장 완료: {dst}")


# 이 파일을 직접 실행했을 때만 main()을 실행합니다
if __name__ == "__main__":
    main()

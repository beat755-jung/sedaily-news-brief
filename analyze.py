"""
3단계: 분석 (Analyze)
2단계에서 정리한 data/clean/날짜.json 을 읽어서
  (1) 키워드가 몇 번 나왔는지 세고 (API 없이 파이썬만으로)
  (2) Claude API에게 오늘의 요약과 동향 분석을 부탁합니다.

실행 방법 (VS Code 터미널):
    python analyze.py                  # 오늘 날짜 파일 분석
    python analyze.py 2026-12-14       # 특정 날짜 파일 분석
    python analyze.py --no-ai          # Claude 호출 없이 키워드 분석만

Claude API 인증 (둘 중 하나):
    ant auth login                     # 브라우저 로그인 (API 키를 만들 필요 없음)
    또는 환경변수 ANTHROPIC_API_KEY 설정

흐름 (기억법: "읽기 → 세기 → 묻기 → 저장")
    1) data/clean/날짜.json 을 읽는다
    2) 키워드와 종목 언급 횟수를 센다
    3) Claude에게 요약·동향 분석을 부탁한다
    4) data/analysis/날짜.json 으로 저장한다
"""

import json
import re
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

import anthropic
from dotenv import load_dotenv

# .env 파일에 ANTHROPIC_API_KEY 가 있으면 불러옵니다 (없으면 그냥 넘어갑니다)
load_dotenv()

# ──────────────────────────────────────────────
# 설정값
# ──────────────────────────────────────────────
CLEAN_DIR = Path("data") / "clean"         # 2단계 결과가 있는 폴더
ANALYSIS_DIR = Path("data") / "analysis"   # 3단계 결과를 저장할 폴더
MODEL = "claude-opus-5-5"                  # 사용할 Claude 모델
TOP_N = 15                                 # 키워드 상위 몇 개를 볼지
HISTORY_DAYS = 6                           # 동향 비교용으로 볼 지난 분석 파일 수

# 단어 끝에 붙는 조사: 떼어내야 "삼성전자가"와 "삼성전자의"를 같은 단어로 셀 수 있습니다
# (긴 조사를 앞에 둬야 "에서"가 "서"보다 먼저 잘립니다)
PARTICLES = ("으로", "에서", "에게", "까지", "부터", "보다", "와의", "과의",
             "의", "가", "이", "은", "는", "을", "를", "에", "와", "과", "도", "로")

# 동사·형용사처럼 끝나는 말은 키워드가 아니므로 버립니다 (예: "검토하고", "좁혔다")
VERB_ENDINGS = ("다", "며", "고", "면", "지만", "는데", "하는", "되는", "해", "한", "할", "된")

# 너무 흔해서 의미 없는 단어 (불용어)
STOPWORDS = {
    "핵심", "요약", "전망", "시점", "대비", "규모", "수준", "기준", "관련", "가능성",
    "경우", "이후", "지난", "올해", "내년", "이번", "통해", "위해", "따라", "대한",
    "기업", "투자자", "주식투자자", "뉴스", "이슈", "브리핑", "참고", "관심", "주요",
    "모두", "역시", "물론", "한층", "더욱", "본격화", "이어", "가운데",
    # 숫자 뒤에 붙는 단위 (예: "5조 원으로", "9%포인트")
    "원으로", "원에서", "달러", "포인트", "분기", "개국",
}

# Claude에게 줄 지시문 (시스템 프롬프트)
SYSTEM_PROMPT = """당신은 한국 주식 시장 뉴스를 개인 투자 공부용으로 정리해 주는 애널리스트입니다.
서울경제 [AI프리즘] 주식 투자자 뉴스를 정리한 데이터를 받아, 텔레그램으로 아침에 읽을 브리핑을 씁니다.

아래 형식을 지켜 한국어로 쓰세요. 마크다운 표나 제목 기호(#)는 쓰지 말고, 전체 1,500자 이내로 씁니다.

📌 오늘의 한 줄 요약
(한 문장)

📈 핵심 동향
1. (동향과 그 근거가 된 뉴스, 2문장 이내)
2. ...
3. ...

🔍 주목할 종목
- 종목명(종목코드): 언급된 이유 한 문장 (코드를 모르면 종목명만)

⚠️ 체크포인트
- 오늘 시장에서 확인해 볼 지표나 위험 요인 1~3개

규칙:
- 데이터에 있는 사실만 쓰고, 없는 수치나 종목을 지어내지 마세요.
- "최근 키워드 흐름"이 주어지면, 오늘 새로 떠오른 주제나 계속 이어지는 주제를 동향에 반영하세요.
- 매수·매도 추천은 하지 마세요. 공부용 요약입니다."""


# ──────────────────────────────────────────────
# (1) 키워드 분석: API 없이 파이썬만으로
# ──────────────────────────────────────────────
def strip_particle(word):
    """단어 끝의 조사를 하나 떼어냅니다. 남는 글자가 2글자 미만이면 떼지 않습니다 (예: "주가")."""
    for p in PARTICLES:
        if word.endswith(p):
            # 가장 긴 조사 하나만 봅니다: "원으로"에서 "로"만 떼서 "원으"가 되는 일을 막습니다
            return word[: -len(p)] if len(word) - len(p) >= 2 else word
    return word


def count_keywords(articles):
    """[3단계-1] 제목·브리핑·요약에서 키워드를 뽑아 많이 나온 순으로 셉니다."""
    texts = []
    for article in articles:
        for b in article["briefing"]:
            texts += [b["topic"], b["text"]]
        for n in article["news"]:
            texts += [n["headline"], n["summary"]]

    counter = Counter()
    for text in texts:
        text = re.sub(r"\(\d{6}\)", "", text)  # 종목코드 "(005930)"는 지웁니다
        for word in re.findall(r"[가-힣A-Za-z][가-힣A-Za-z0-9]+", text):
            if word.endswith(VERB_ENDINGS):
                continue
            if word in PARTICLES:
                continue  # "21%에서" 처럼 숫자 뒤의 조사만 잡힌 경우
            word = strip_particle(word)
            if len(word) >= 2 and word not in STOPWORDS:
                counter[word] += 1

    return [{"word": w, "count": c} for w, c in counter.most_common(TOP_N)]


def merge_stocks(articles):
    """[3단계-1] 기사마다 따로 있는 종목 목록을 하나로 합칩니다."""
    total = {}
    for article in articles:
        for s in article["stocks"]:
            if s["name"] not in total:
                total[s["name"]] = {"name": s["name"], "code": s["code"], "mentions": 0}
            total[s["name"]]["mentions"] += s["mentions"]
    return sorted(total.values(), key=lambda s: s["mentions"], reverse=True)


def load_recent_keywords(day):
    """지난 분석 파일들에서 키워드 상위 목록을 가져옵니다 (동향 비교용)."""
    history = []
    for path in sorted(ANALYSIS_DIR.glob("*.json"), reverse=True):
        if path.stem >= day:
            continue  # 오늘과 미래 날짜는 건너뜁니다
        with open(path, encoding="utf-8") as f:
            past = json.load(f)
        words = [k["word"] for k in past["keywords"][:10]]
        history.append({"date": path.stem, "keywords": words})
        if len(history) >= HISTORY_DAYS:
            break
    return history


# ──────────────────────────────────────────────
# (2) Claude API 분석
# ──────────────────────────────────────────────
def build_prompt(day, articles, keywords, stocks, history):
    """Claude에게 보낼 질문(데이터)을 만듭니다."""
    data = {
        "날짜": day,
        "기사": [
            {
                "제목": a["title"],
                "주요 이슈 브리핑": a["briefing"],
                "뉴스": [
                    {"섹션": n["section"], "제목": n["headline"], "요약": n["summary"]}
                    for n in a["news"]
                ],
            }
            for a in articles
        ],
        "오늘 키워드 빈도": keywords,
        "종목 언급": stocks,
        "최근 키워드 흐름": history,
    }
    return (
        "아래는 오늘 수집·정리한 뉴스 데이터입니다. 형식에 맞춰 브리핑을 써 주세요.\n\n"
        + json.dumps(data, ensure_ascii=False, indent=2)
    )


def ask_claude(prompt):
    """[3단계-2] Claude API에 요약·동향 분석을 요청하고, 답변 글을 돌려줍니다.

    실패하면 None 을 돌려줘서, 키워드 분석 결과는 그대로 저장되게 합니다.
    """
    client = anthropic.Anthropic()  # 인증 정보는 환경변수나 `ant auth login`에서 자동으로 찾습니다

    try:
        response = client.beta.messages.create(
            model=MODEL,
            max_tokens=16000,
            system=SYSTEM_PROMPT,
            messages=[{"role": "user", "content": prompt}],
            # effort: 생각을 얼마나 깊게 할지. 요약 작업이라 medium이면 충분합니다
            output_config={"effort": "medium"},
            # 안전 필터로 답변이 거절되면, 다른 모델이 이어서 답하도록 하는 설정
            betas=["server-side-fallback-2026-07-01"],
            fallbacks="default",
        )
    except TypeError:
        # 인증 정보가 하나도 없을 때 SDK가 내는 에러입니다
        print("❌ Claude API 인증 정보가 없습니다.")
        print("   터미널에서 `ant auth login` 을 실행하거나, ANTHROPIC_API_KEY 환경변수를 설정하세요.")
        return None
    except anthropic.AuthenticationError:
        print("❌ API 키가 올바르지 않습니다. 키를 다시 확인하세요.")
        return None
    except anthropic.RateLimitError:
        print("❌ 요청이 너무 많습니다. 잠시 후 다시 실행하세요.")
        return None
    except anthropic.APIStatusError as e:
        print(f"❌ API 에러 ({e.status_code}): {e.message}")
        return None
    except anthropic.APIConnectionError:
        print("❌ 네트워크 연결에 실패했습니다. 인터넷 연결을 확인하세요.")
        return None

    if response.stop_reason == "refusal":
        print("❌ Claude가 이 요청에 답하지 않았습니다 (안전 필터).")
        return None

    # 답변(content)에는 여러 종류의 블록이 있으므로, 글(text) 블록만 모읍니다
    text = "".join(block.text for block in response.content if block.type == "text")
    usage = response.usage
    print(f"   토큰 사용량: 입력 {usage.input_tokens:,} / 출력 {usage.output_tokens:,}")
    return text.strip()


def main():
    # 명령줄 옵션 읽기: 날짜(선택), --no-ai(선택)
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    use_ai = "--no-ai" not in sys.argv
    day = args[0] if args else f"{datetime.now():%Y-%m-%d}"

    src = CLEAN_DIR / f"{day}.json"
    if not src.exists():
        print(f"❌ {src} 파일이 없습니다. 먼저 python clean.py 를 실행하세요.")
        sys.exit(1)

    with open(src, encoding="utf-8") as f:
        articles = json.load(f)
    print(f"📂 {src} 읽기 완료 (기사 {len(articles)}개)")

    keywords = count_keywords(articles)
    stocks = merge_stocks(articles)
    print("🔑 키워드 상위:", ", ".join(f"{k['word']}({k['count']})" for k in keywords[:10]))
    for s in stocks:
        print(f"📈 {s['name']}({s['code']}) - {s['mentions']}회 언급")

    brief = None
    has_news = any(a["news"] for a in articles)
    if not has_news:
        print("📭 오늘은 새 기사가 없어서 Claude 분석을 건너뜁니다.")
    elif use_ai:
        print(f"🤖 Claude({MODEL})에게 분석을 요청하는 중...")
        history = load_recent_keywords(day)
        brief = ask_claude(build_prompt(day, articles, keywords, stocks, history))
        if brief:
            print("\n" + brief + "\n")
    else:
        print("⏭️  --no-ai 옵션: Claude 분석은 건너뜁니다.")

    ANALYSIS_DIR.mkdir(parents=True, exist_ok=True)
    dst = ANALYSIS_DIR / f"{day}.json"
    result = {
        "date": day,
        "keywords": keywords,
        "stocks": stocks,
        "brief": brief,                    # Claude 분석 결과 (실패하면 null)
        "model": MODEL if brief else None,
    }
    with open(dst, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    print(f"✅ 저장 완료: {dst}")


# 이 파일을 직접 실행했을 때만 main()을 실행합니다
if __name__ == "__main__":
    main()

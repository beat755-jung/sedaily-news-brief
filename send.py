"""
4단계: 전달 (Send)
3단계 분석 결과(data/analysis/날짜.json)를 텔레그램 메시지로 만들어 내 휴대폰으로 보냅니다.

실행 방법 (VS Code 터미널):
    python send.py                  # 오늘 브리핑 보내기
    python send.py 2026-12-14       # 특정 날짜 브리핑 보내기
    python send.py --dry-run        # 보내지 않고 메시지 내용만 화면에 출력
    python send.py --chat-id        # 내 채팅 ID 찾기 (처음 설정할 때 한 번)

필요한 비밀 정보 (.env 파일 또는 환경변수):
    TELEGRAM_BOT_TOKEN   BotFather가 알려준 봇 토큰
    TELEGRAM_CHAT_ID     메시지를 받을 내 채팅 ID

흐름 (기억법: "읽기 → 만들기 → 자르기 → 보내기")
    1) 분석 결과와 정리된 기사 파일을 읽는다
    2) 텔레그램 메시지 글을 만든다
    3) 텔레그램 글자 수 제한(4096자)에 맞게 자른다
    4) 텔레그램 봇 API로 보낸다
"""

import json
import os
import sys
from datetime import datetime
from pathlib import Path

import requests
from dotenv import load_dotenv

# ──────────────────────────────────────────────
# 설정값
# ──────────────────────────────────────────────
CLEAN_DIR = Path("data") / "clean"         # 2단계 결과 (기사 제목·주소)
ANALYSIS_DIR = Path("data") / "analysis"   # 3단계 결과 (키워드·브리핑)
TELEGRAM_API = "https://api.telegram.org/bot{token}/{method}"
MAX_LENGTH = 4000  # 텔레그램 한 메시지 최대 4096자. 여유를 두고 4000자로 자릅니다

# .env 파일의 값을 환경변수로 불러옵니다 (파일이 없으면 그냥 넘어갑니다)
load_dotenv()


def call_telegram(method, payload=None):
    """텔레그램 봇 API를 호출하고 결과를 돌려줍니다."""
    token = os.environ.get("TELEGRAM_BOT_TOKEN")
    if not token:
        print("❌ TELEGRAM_BOT_TOKEN 이 없습니다. .env 파일이나 환경변수에 설정하세요.")
        sys.exit(1)

    url = TELEGRAM_API.format(token=token, method=method)
    response = requests.post(url, json=payload or {}, timeout=20)
    result = response.json()
    if not result.get("ok"):
        # 예: "Unauthorized"(토큰 틀림), "Bad Request: chat not found"(채팅 ID 틀림)
        print(f"❌ 텔레그램 에러: {result.get('description')}")
        sys.exit(1)
    return result["result"]


def find_chat_id():
    """[처음 설정] 봇에게 온 메시지에서 내 채팅 ID를 찾아 보여줍니다."""
    updates = call_telegram("getUpdates")
    chats = {}
    for update in updates:
        message = update.get("message") or update.get("channel_post")
        if message:
            chat = message["chat"]
            chats[chat["id"]] = chat.get("first_name") or chat.get("title") or ""

    if not chats:
        print("⚠️  봇에게 온 메시지가 없습니다. 텔레그램에서 내 봇에게 아무 말이나 보낸 뒤 다시 실행하세요.")
        return
    for chat_id, name in chats.items():
        print(f"💬 {name}: TELEGRAM_CHAT_ID={chat_id}")


def load_json(path):
    """JSON 파일을 읽습니다. 파일이 없으면 None 을 돌려줍니다."""
    if not path.exists():
        return None
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def build_message(day, analysis, articles):
    """[4단계-1] 텔레그램으로 보낼 메시지 글을 만듭니다.

    Claude 브리핑이 있으면 그것을 쓰고, 없으면(3단계에서 실패했거나 --no-ai)
    뉴스 제목 목록으로 대신 만듭니다.
    """
    lines = [f"📰 AI프리즘 주식 브리핑 ({day})", ""]

    if analysis.get("brief"):
        lines.append(analysis["brief"])
    else:
        lines.append("📋 오늘의 뉴스")
        for article in articles or []:
            for n in article["news"]:
                lines.append(f"{n['no']}. {n['headline']}")
        if analysis["stocks"]:
            lines.append("")
            lines.append("📈 언급 종목")
            for s in analysis["stocks"]:
                lines.append(f"- {s['name']}({s['code']}) {s['mentions']}회")

    lines.append("")
    keywords = ", ".join(k["word"] for k in analysis["keywords"][:10])
    lines.append(f"🔑 키워드: {keywords}")

    for article in articles or []:
        lines.append(f"🔗 원문: {article['url']}")

    return "\n".join(lines)


def split_message(text):
    """[4단계-2] 긴 글을 텔레그램 글자 수 제한에 맞게 줄 단위로 나눕니다."""
    chunks, current = [], ""
    for line in text.split("\n"):
        if len(current) + len(line) + 1 > MAX_LENGTH and current:
            chunks.append(current)
            current = ""
        current += line + "\n"
    if current.strip():
        chunks.append(current)
    return chunks


def send_message(text):
    """[4단계-3] 메시지를 텔레그램으로 보냅니다."""
    chat_id = os.environ.get("TELEGRAM_CHAT_ID")
    if not os.environ.get("TELEGRAM_BOT_TOKEN"):
        print("❌ TELEGRAM_BOT_TOKEN 이 없습니다. .env 파일이나 환경변수에 설정하세요.")
        sys.exit(1)
    if not chat_id:
        print("❌ TELEGRAM_CHAT_ID 가 없습니다. python send.py --chat-id 로 찾아서 설정하세요.")
        sys.exit(1)

    for chunk in split_message(text):
        call_telegram("sendMessage", {
            "chat_id": chat_id,
            "text": chunk,
            # 원문 링크 미리보기(큰 카드)가 메시지를 가리지 않도록 끕니다
            "link_preview_options": {"is_disabled": True},
        })


def main():
    if "--chat-id" in sys.argv:
        find_chat_id()
        return

    # 명령줄 옵션 읽기: 날짜(선택), --dry-run(선택)
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    dry_run = "--dry-run" in sys.argv
    day = args[0] if args else f"{datetime.now():%Y-%m-%d}"

    analysis = load_json(ANALYSIS_DIR / f"{day}.json")
    if analysis is None:
        print(f"❌ {ANALYSIS_DIR / f'{day}.json'} 파일이 없습니다. 먼저 python analyze.py 를 실행하세요.")
        sys.exit(1)
    articles = load_json(CLEAN_DIR / f"{day}.json")
    if not articles:
        # 주말·휴일처럼 새 기사가 없는 날은 빈 메시지를 보내지 않습니다
        print("📭 오늘은 새 기사가 없어서 텔레그램을 보내지 않습니다.")
        return

    message = build_message(day, analysis, articles)
    print(message)
    print(f"\n({len(message)}자, 메시지 {len(split_message(message))}개)")

    if dry_run:
        print("⏭️  --dry-run 옵션: 텔레그램으로 보내지 않았습니다.")
        return

    send_message(message)
    print("✅ 텔레그램 전송 완료")


# 이 파일을 직접 실행했을 때만 main()을 실행합니다
if __name__ == "__main__":
    main()

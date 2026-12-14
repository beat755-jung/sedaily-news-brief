"""
1단계: 수집 (Collect)
서울경제 [AI프리즘] 주식 투자자 뉴스 연재에서 최근 기사를 가져와 JSON 파일로 저장합니다.

실행 방법 (VS Code 터미널):
    python collect.py           # 최근 1일치 기사
    python collect.py 3         # 최근 3일치 기사

흐름 (기억법: "목록 → 본문 → 저장")
    1) 목록 페이지에서 기사 주소(URL)들을 모은다
    2) 기사마다 들어가서 제목, 날짜, 본문을 꺼낸다
    3) data/날짜.json 파일로 저장한다
"""

import json
import sys
import time
from datetime import datetime, timedelta
from pathlib import Path

import requests
from bs4 import BeautifulSoup

# ──────────────────────────────────────────────
# 설정값: 바뀔 수 있는 값은 맨 위에 모아 두면 고치기 쉽습니다
# ──────────────────────────────────────────────
BASE_URL = "https://www.sedaily.com"
SERIES_URL = BASE_URL + "/subscription/series/S010100371"
HEADERS = {"User-Agent": "Mozilla/5.0 (personal news reader)"}
DATA_DIR = Path("data")  # 결과를 저장할 폴더


def get_html(url):
    """주소(url)의 웹페이지를 가져와서 BeautifulSoup 객체로 돌려줍니다."""
    response = requests.get(url, headers=HEADERS, timeout=20)
    response.raise_for_status()  # 200(성공)이 아니면 여기서 에러를 냅니다
    return BeautifulSoup(response.text, "html.parser")


def get_article_list():
    """[1단계-1] 연재 목록 페이지에서 기사 목록을 가져옵니다."""
    soup = get_html(SERIES_URL)
    articles = []

    # 목록의 기사 하나하나는 <li data-li> 태그 안에 있습니다
    for li in soup.select("#list_area li[data-li]"):
        link = li.select_one("h2.headline a")
        date = li.select_one("span.date")
        if link is None or date is None:
            continue  # 형식이 다른 항목은 건너뜁니다

        # "영상" 같은 배지(badge)는 제목이 아니므로 지웁니다
        for badge in link.select("strong.badge"):
            badge.decompose()

        articles.append({
            "title": link.get_text(strip=True),
            "url": BASE_URL + link["href"],             # /article/123 → 전체 주소
            "date": date["data-svcdaytime"],            # 예: "2026-12-14 10:36"
        })
    return articles


def clean_body(body):
    """[1단계-2] 본문에서 광고, 사진, 영상, 편집자 주 같은 불필요한 부분을 지웁니다."""
    junk_selectors = [
        "script", "style", "iframe",      # 코드, 광고, 영상
        "figure", ".article-photo-wrap",  # 사진
        ".article-video",                 # 영상
        ".text-box",                      # 'AI 프리즘 소개' 편집자 주
        "[data-svcad]",                   # 광고 영역
    ]
    for selector in junk_selectors:
        for tag in body.select(selector):
            tag.decompose()  # decompose = 태그를 통째로 삭제

    # 문단(<p>)마다 글자만 꺼내서 줄바꿈으로 이어 붙입니다
    lines = [p.get_text(" ", strip=True) for p in body.find_all("p")]
    lines = [line for line in lines if line]  # 빈 줄 제거
    return "\n".join(lines)


def get_article(url):
    """[1단계-2] 기사 페이지에 들어가서 제목, 날짜, 기자, 본문을 꺼냅니다."""
    soup = get_html(url)

    title = soup.select_one('meta[property="og:title"]')["content"]
    published = soup.select_one('meta[property="article:published_time"]')["content"]
    writer = soup.select_one("p.writer")
    body = soup.select_one("#article-body")

    return {
        "title": title,
        "url": url,
        "published": published,  # 예: "2026-12-14T10:36:28+09:00"
        "writer": writer.get_text(" ", strip=True) if writer else "",
        "body": clean_body(body) if body else "",
    }


def save_json(articles):
    """[1단계-3] 결과를 data/YYYY-MM-DD.json 파일로 저장합니다."""
    DATA_DIR.mkdir(exist_ok=True)  # 폴더가 없으면 만듭니다
    path = DATA_DIR / f"{datetime.now():%Y-%m-%d}.json"
    with open(path, "w", encoding="utf-8") as f:
        # ensure_ascii=False: 한글이 깨지지 않게 그대로 저장
        json.dump(articles, f, ensure_ascii=False, indent=2)
    return path


def main():
    # 명령줄에서 숫자를 주면 그만큼의 날짜를 가져옵니다 (기본 1일)
    days = int(sys.argv[1]) if len(sys.argv) > 1 else 1
    since = datetime.now() - timedelta(days=days)

    print(f"📋 목록 가져오는 중... (최근 {days}일)")
    article_list = get_article_list()

    # 날짜 글자("2026-12-14 10:36")를 datetime으로 바꿔서 비교합니다
    recent = [
        a for a in article_list
        if datetime.strptime(a["date"], "%Y-%m-%d %H:%M") >= since
    ]
    print(f"   전체 {len(article_list)}개 중 최근 기사 {len(recent)}개")

    results = []
    for i, item in enumerate(recent, start=1):
        print(f"📰 [{i}/{len(recent)}] {item['title']}")
        results.append(get_article(item["url"]))
        time.sleep(1)  # 사이트에 부담을 주지 않도록 1초 쉬기 (예의!)

    path = save_json(results)
    print(f"✅ 저장 완료: {path}")


# 이 파일을 직접 실행했을 때만 main()을 실행합니다
if __name__ == "__main__":
    main()

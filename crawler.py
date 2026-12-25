import re
from urllib.parse import parse_qs, urljoin, urlparse

import requests
from bs4 import BeautifulSoup


HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/145.0.0.0 Safari/537.36"
    )
}

# 일반 행: "214 제목 2026-12-11" / 상시공지 행: "[상시공지] 제목"
NUMBERED_ROW = re.compile(r"^\d+\s+(.+?)\s+(\d{4}-\d{2}-\d{2})$")
TITLE_SUFFIX = re.compile(r"(\s*(NEW|\*?파일 첨부\*?))+$")


def fetch_posts(site: dict, page: int = 1) -> list:
    """한 페이지의 글을 화면 순서(일반 글 최신순, 상시공지만 있는 글은 뒤)로 반환한다."""
    url = site["url"]
    link_pattern = site.get("link_pattern")

    if not link_pattern:
        raise ValueError("site link_pattern is required")

    if page > 1:
        url = f"{url}&pageIndex={page}"

    response = requests.get(url, headers=HEADERS, timeout=15)
    response.raise_for_status()

    soup = BeautifulSoup(response.text, "html.parser")
    numbered, others = {}, {}

    for a in soup.find_all("a", href=True):
        href = a.get("href", "").strip()
        text = " ".join(a.get_text(" ", strip=True).split())

        if not text or link_pattern not in href:
            continue

        link = urljoin(url, href)
        query = parse_qs(urlparse(link).query)
        post_id = query.get("bbscttNo", [""])[0]
        if not post_id:
            continue

        menu_id = query.get("menuId", [""])[0]
        match = NUMBERED_ROW.match(text)
        title, date = match.groups() if match else (text, "")

        post = {
            "id": post_id,
            "title": TITLE_SUFFIX.sub("", title).strip(),
            "date": date,
            "link": f"{link.split('?')[0]}?menuId={menu_id}&bbscttNo={post_id}",
        }
        (numbered if match else others).setdefault(post_id, post)

    # 일반 글이 하나도 없으면 화면 구조가 바뀐 것으로 보고 실패시킨다.
    if not numbered:
        raise ValueError("일반 공지를 찾지 못했습니다.")

    extra = [post for post_id, post in others.items() if post_id not in numbered]
    return list(numbered.values()) + extra

from crawler import fetch_posts
from db import get_legacy_post_id, get_seen_ids, mark_seen
from notifier import send_discord_message


def make_message(site_name: str, post: dict) -> str:
    lines = [f"📢 **{site_name} 새 공지 발견!**", f"- 제목: {post['title']}"]
    if post["date"]:
        lines.append(f"- 날짜: {post['date']}")
    lines.append(f"- 링크: {post['link']}")
    return "\n".join(lines)


def start_baseline(site: dict) -> set:
    """처음 실행할 때 '이미 본 글'을 저장한다.

    글이 삭제되면 다음 쪽의 옛 글이 올라오므로 2쪽까지 저장한다.
    이전 버전의 기록이 있으면 그 글보다 위에 있는 글은 새 글로 남긴다.
    """
    site_name = site["name"]
    posts = fetch_posts(site) + fetch_posts(site, page=2)
    ids = list(dict.fromkeys(post["id"] for post in posts))

    last_id = get_legacy_post_id(site_name)
    if last_id in ids:
        dated = {post["id"] for post in posts if post["date"]}
        newer = {i for i in ids[: ids.index(last_id)] if i in dated}
        ids = [i for i in ids if i not in newer]

    mark_seen(site_name, ids)
    return set(ids)


def process_site(site: dict) -> dict:
    """새 글을 오래된 것부터 보내고, 전송에 성공한 글만 '본 글'로 저장한다."""
    site_name = site["name"]
    seen = get_seen_ids(site_name)
    first_run = not seen
    if first_run:
        seen = start_baseline(site)

    new_posts = [post for post in fetch_posts(site) if post["id"] not in seen]

    for post in reversed(new_posts):
        send_discord_message(make_message(site_name, post))
        mark_seen(site_name, [post["id"]])

    if new_posts:
        status = "notified"
    else:
        status = "initialized" if first_run else "unchanged"

    return {"status": status, "site": site_name, "new_count": len(new_posts)}

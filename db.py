import sqlite3
from contextlib import closing
from urllib.parse import parse_qs, urlparse

from config import DB_PATH


def get_connection():
    return sqlite3.connect(DB_PATH)


def init_db():
    with closing(get_connection()) as conn, conn:
        conn.execute("""
        CREATE TABLE IF NOT EXISTS seen_posts (
            site_name TEXT NOT NULL,
            post_id TEXT NOT NULL,
            PRIMARY KEY (site_name, post_id)
        )
        """)


def get_seen_ids(site_name: str) -> set:
    with closing(get_connection()) as conn:
        rows = conn.execute(
            "SELECT post_id FROM seen_posts WHERE site_name = ?", (site_name,)
        ).fetchall()
    return {row[0] for row in rows}


def mark_seen(site_name: str, post_ids: list):
    with closing(get_connection()) as conn, conn:
        conn.executemany(
            "INSERT OR IGNORE INTO seen_posts (site_name, post_id) VALUES (?, ?)",
            [(site_name, post_id) for post_id in post_ids],
        )


def get_legacy_post_id(site_name: str):
    """이전 버전(site_state 테이블)이 마지막으로 처리한 글 ID. 없으면 None."""
    with closing(get_connection()) as conn:
        try:
            row = conn.execute(
                "SELECT last_link FROM site_state WHERE site_name = ?", (site_name,)
            ).fetchone()
        except sqlite3.OperationalError:
            return None
    if not row or not row[0]:
        return None
    return parse_qs(urlparse(row[0]).query).get("bbscttNo", [None])[0]

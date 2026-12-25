import sqlite3

import pytest

import db
import workflow


SITE = {"name": "WorldJob Notice"}


def post(post_id):
    return {"id": post_id, "title": f"글 {post_id}", "date": "2026-12-01", "link": f"https://e.test/{post_id}"}


@pytest.fixture
def board(monkeypatch, tmp_path):
    """실제 SQLite(임시 파일)를 쓰고, 게시판과 Discord만 가짜로 바꾼다."""
    monkeypatch.setattr(db, "DB_PATH", str(tmp_path / "notifier.db"))
    db.init_db()
    pages = {1: [post("3"), post("2")], 2: [post("1")]}
    sent = []
    monkeypatch.setattr(workflow, "fetch_posts", lambda site, page=1: list(pages[page]))
    monkeypatch.setattr(workflow, "send_discord_message", sent.append)
    return pages, sent


def test_first_run_saves_two_pages_without_alert(board):
    pages, sent = board
    assert workflow.process_site(SITE)["status"] == "initialized"
    assert db.get_seen_ids(SITE["name"]) == {"1", "2", "3"}
    assert sent == []


def test_sends_every_new_post_oldest_first(board):
    pages, sent = board
    workflow.process_site(SITE)
    pages[1] = [post("5"), post("4"), post("3")]

    assert workflow.process_site(SITE)["new_count"] == 2
    assert ["글 4" in sent[0], "글 5" in sent[1]] == [True, True]


def test_deleted_post_does_not_cause_old_alert_or_hide_new_one(board):
    pages, sent = board
    workflow.process_site(SITE)

    pages[1] = [post("2"), post("1")]  # 3번 삭제, 옛 글이 올라옴
    assert workflow.process_site(SITE)["status"] == "unchanged"

    pages[1] = [post("4"), post("2")]  # 새 글
    assert workflow.process_site(SITE)["new_count"] == 1


def test_failed_send_is_retried_without_resending_delivered(board, monkeypatch):
    pages, sent = board
    workflow.process_site(SITE)
    pages[1] = [post("5"), post("4")]

    def fail_on_second(message):
        if sent:
            raise RuntimeError("Discord down")
        sent.append(message)

    monkeypatch.setattr(workflow, "send_discord_message", fail_on_second)
    with pytest.raises(RuntimeError):
        workflow.process_site(SITE)

    monkeypatch.setattr(workflow, "send_discord_message", sent.append)
    assert workflow.process_site(SITE)["new_count"] == 1
    assert len(sent) == 2


@pytest.mark.parametrize("last_id, expected", [("3", 0), ("2", 1), ("999", 0)])
def test_upgrade_from_old_database(board, last_id, expected):
    pages, sent = board
    conn = sqlite3.connect(db.DB_PATH)
    conn.execute("CREATE TABLE site_state (site_name TEXT PRIMARY KEY, last_number INTEGER, last_title TEXT, last_link TEXT)")
    conn.execute(
        "INSERT INTO site_state VALUES (?, 214, 't', ?)",
        (SITE["name"], f"https://e.test/view.do?menuId=1&bbscttNo={last_id}&pageIndex=1"),
    )
    conn.commit()
    conn.close()

    assert workflow.process_site(SITE)["new_count"] == expected
    assert len(sent) == expected

import pytest

import crawler


SITE = {
    "name": "Example",
    "url": "https://example.test/notice/list.do?menuId=1",
    "link_pattern": "/notice/view.do",
}


def row(post_id, text):
    return f'<a href="/notice/view.do?menuId=1&bbscttNo={post_id}&pageIndex=1">{text}</a>'


def serve(monkeypatch, html):
    calls = []

    class FakeResponse:
        text = html

        def raise_for_status(self):
            return None

    monkeypatch.setattr(
        crawler.requests, "get", lambda url, **kwargs: calls.append((url, kwargs)) or FakeResponse()
    )
    return calls


def test_parses_ids_dedupes_pinned_and_cleans_titles(monkeypatch):
    calls = serve(monkeypatch, "".join([
        row(10, "[상시공지] 모집공고 *파일 첨부*"),
        row(9, "[상시공지] 상시 전용"),
        row(10, "214 모집공고 NEW 파일 첨부 2026-12-11"),
        row(8, "213 안내 2026-12-10"),
        '<a href="/other/view.do?bbscttNo=1">1 other 2026-01-01</a>',
    ]))

    posts = crawler.fetch_posts(SITE)

    assert [p["id"] for p in posts] == ["10", "8", "9"]
    assert posts[0]["title"] == "모집공고"
    assert posts[0]["link"] == "https://example.test/notice/view.do?menuId=1&bbscttNo=10"
    assert calls[0][1]["timeout"] == 15


def test_second_page_adds_page_index(monkeypatch):
    calls = serve(monkeypatch, row(1, "1 글 2026-01-01"))
    crawler.fetch_posts(SITE, page=2)
    assert calls[0][0].endswith("&pageIndex=2")


@pytest.mark.parametrize("html", ["<p>점검 중</p>", row(9, "[상시공지] 상시 전용")])
def test_fails_when_no_numbered_rows(monkeypatch, html):
    serve(monkeypatch, html)
    with pytest.raises(ValueError, match="일반 공지"):
        crawler.fetch_posts(SITE)


def test_requires_link_pattern():
    with pytest.raises(ValueError, match="link_pattern"):
        crawler.fetch_posts({"name": "x", "url": "https://example.test"})


def real_row(post_id, inner, fixed=""):
    return (
        f'<a href="/notice/view.do?menuId=1&amp;bbscttNo={post_id}&amp;pageIndex=1" '
        f'class="bbs-list-item arrow-right{fixed}"> <div class="bbs-list-imp">{inner}</a>'
    )


CLIP = '<i class="fa fa-paperclip"><span class="screen-out">파일 첨부</span></i>'


def test_parses_markup_copied_from_worldjob_board(monkeypatch):
    """2026-12-25에 확인한 실제 게시판의 마크업 구조."""
    serve(monkeypatch, real_row(
        240362,
        '<span class="screen-out">[상시공지]</span> <!-- <span class="bbs-list--count">상시공지</span> --> '
        f'<h2 class="bbs-list--tit ellipsis">모집공고</h2> {CLIP} </div>',
        " item-fixed",
    ) + real_row(
        240362,
        '<span class="bbs-list--count">214</span> <span class="bbs-list--typelabel">[사업공고]</span> '
        f'<h2 class="bbs-list--tit ellipsis">모집공고</h2> {CLIP} </div> '
        '<span class="bbs-list--date">2026-12-11</span>',
    ) + real_row(
        239433,
        '<span class="bbs-list--count">205</span> <span class="bbs-list--typelabel">[행사·모집]</span> '
        '<h2 class="bbs-list--tit ellipsis">멘토링 멘티 모집 ⭐미국, 독일⭐</h2> </div> '
        '<span class="bbs-list--date">2026-11-09</span>',
    ))

    posts = crawler.fetch_posts(SITE)

    assert [(p["id"], p["title"], p["date"]) for p in posts] == [
        ("240362", "[사업공고] 모집공고", "2026-12-11"),
        ("239433", "[행사·모집] 멘토링 멘티 모집 ⭐미국, 독일⭐", "2026-11-09"),
    ]

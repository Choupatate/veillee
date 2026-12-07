"""FEATURES.md F72: the year, bound.

`timeline.year_photos` and friends are pure and tested directly; the page,
its EPUB and the ways in are tested through the app, including that a year
is bound from the pages the viewer may see and no others.
"""

import io
import zipfile
from datetime import date, datetime, timedelta

import pytest

from app import storage, timeline


def _story(d, cover=None, body="", milestone=None, **kw):
    return storage.Story(id=f"{d.isoformat()}-x", title="t", date=d, created=datetime(2020, 1, 1),
                         updated=datetime(2020, 1, 1), cover=cover, body=body, milestone=milestone, **kw)


# --- pure ----------------------------------------------------------------------

def test_story_photos_cover_first_then_the_text_once_each():
    s = _story(date(2025, 1, 1), "photo-001.jpg",
               "![](photo-002.jpg)\n\n![a](photo-001.jpg) ![](photo-003.png)")
    assert timeline.story_photos(s) == ["photo-001.jpg", "photo-002.jpg", "photo-003.png"]


def test_story_photos_ignores_memos_paths_and_links():
    s = _story(date(2025, 1, 1), None,
               "![](memo-001.webm) ![](../../etc/x.jpg) ![](https://x.test/a.jpg) [link](photo-009.jpg)")
    assert timeline.story_photos(s) == []


def test_a_busy_month_cannot_crowd_out_the_year():
    holiday = [_story(date(2025, 8, d), f"photo-{d:03d}.jpg") for d in range(1, 29)]
    march = _story(date(2025, 3, 2), "photo-001.jpg")
    december = _story(date(2025, 12, 24), "photo-001.jpg")
    picked = timeline.year_photos([march] + holiday + [december], limit=6)
    months = [s.date.month for s, _ in picked]
    assert months.count(3) == 1 and months.count(12) == 1
    assert len(picked) == 6
    assert [s.date for s, _ in picked] == sorted(s.date for s, _ in picked)


def test_year_photos_takes_everything_when_there_is_room():
    stories = [_story(date(2025, 1, 1), "photo-001.jpg", "![](photo-002.jpg)")]
    assert [n for _, n in timeline.year_photos(stories)] == ["photo-001.jpg", "photo-002.jpg"]
    assert timeline.year_photos([]) == []


def test_years_with_pages_skips_drafts_sealed_and_archived():
    future = date.today() + timedelta(days=30)
    stories = [
        _story(date(2021, 5, 1)),
        _story(date(2022, 5, 1), draft=True),
        _story(date(2023, 5, 1), unlock=future),
        _story(date(2024, 5, 1), archived=True),
    ]
    assert timeline.years_with_pages(stories) == [2021]


# --- the page ------------------------------------------------------------------

@pytest.fixture
def a_year(stories_dir, jpeg_bytes):
    """Three pages of 2025 (one a first, one with photos) and one of 2024."""
    ids = {}
    ids["old"] = storage.create_story(stories_dir, "Last year", date(2024, 6, 1), "Before.")
    ids["walk"] = storage.create_story(stories_dir, "First steps", date(2025, 3, 2), "Off he went.",
                                       milestone="First steps")
    ids["sea"] = storage.create_story(stories_dir, "The sea", date(2025, 8, 1), "")
    for color in ("blue", "red"):
        storage.save_image_to(stories_dir / ids["sea"], _upload(jpeg_bytes(color=color)))
    sea = storage.get_story(stories_dir, ids["sea"])
    storage.save_story(stories_dir, ids["sea"], sea.title, sea.date, "Waves.\n\n![](photo-002.jpg)",
                       cover="photo-001.jpg")
    ids["snow"] = storage.create_story(stories_dir, "Snow", date(2025, 12, 20), "Cold.")
    ids["draft"] = storage.create_story(stories_dir, "Not yet", date(2025, 9, 9), "", draft=True)
    return ids


def _upload(buf):
    from werkzeug.datastructures import FileStorage
    return FileStorage(stream=buf, filename="p.jpg", content_type="image/jpeg")


def test_the_year_page_has_its_cover_photos_firsts_and_pages(auth_client, a_year):
    html = auth_client.get("/year/2025").data.decode()
    assert "year-cover__year" in html and ">2025<" in html
    assert "3 pages written" in html and "2 photos kept" in html
    assert "The year in photos" in html
    assert f"/story/{a_year['sea']}/media/photo-001.jpg" in html
    assert f"/story/{a_year['sea']}/media/photo-002.jpg" in html
    assert "This year&#39;s firsts" in html and "First steps" in html
    for title in ("The sea", "Snow"):
        assert title in html
    assert "Not yet" not in html and "Last year" not in html
    # Reading order: March, then August, then December.
    assert html.index("Off he went.") < html.index("Waves.") < html.index("Cold.")
    assert 'href="/year/2024"' in html
    assert 'href="/year/2025.epub"' in html


def test_a_year_with_no_pages_is_a_404(auth_client, a_year):
    assert auth_client.get("/year/2019").status_code == 404
    assert auth_client.get("/year/2019.epub").status_code == 404


def test_it_needs_a_login(client, a_year):
    resp = client.get("/year/2025")
    assert resp.status_code in (302, 303) and "/login" in resp.headers["Location"]


def test_the_cover_says_how_old_when_the_book_knows(app_factory, stories_dir, a_year):
    app = app_factory(BIRTHDATE=date(2024, 11, 1))
    client = app.test_client()
    client.post("/login", data={"password": "test-password"})
    html = client.get("/year/2025").data.decode()
    assert "From 4 months old to 1 year old" in html


def test_the_year_epub_holds_that_year_only(auth_client, a_year):
    resp = auth_client.get("/year/2025.epub")
    assert resp.status_code == 200
    assert resp.mimetype == "application/epub+zip"
    assert "2025" in resp.headers["Content-Disposition"]
    with zipfile.ZipFile(io.BytesIO(resp.data)) as zf:
        text = "".join(zf.read(n).decode("utf-8", "replace") for n in zf.namelist()
                       if n.endswith((".xhtml", ".opf")))
        assert "— 2025" in text
        assert "Waves." in text and "Cold." in text
        assert "Before." not in text
        assert any(n.endswith("photo-002.jpg") for n in zf.namelist())


def test_the_whole_book_epub_still_works(auth_client, a_year):
    resp = auth_client.get("/book.epub")
    with zipfile.ZipFile(io.BytesIO(resp.data)) as zf:
        text = "".join(zf.read(n).decode("utf-8", "replace") for n in zf.namelist() if n.endswith(".xhtml"))
    assert "Before." in text and "Cold." in text


def test_the_timeline_and_the_book_link_each_year(auth_client, a_year):
    timeline_html = auth_client.get("/").data.decode()
    assert 'href="/year/2025"' in timeline_html and 'href="/year/2024"' in timeline_html
    book_html = auth_client.get("/book").data.decode()
    assert 'href="/year/2025"' in book_html


def test_a_year_of_only_sealed_letters_is_not_linked(auth_client, stories_dir):
    later = date.today() + timedelta(days=400)
    storage.create_story(stories_dir, "For later", date(2023, 2, 2), "", unlock=later)
    storage.create_story(stories_dir, "Now", date(2022, 2, 2), "")
    html = auth_client.get("/").data.decode()
    assert 'href="/year/2022"' in html
    assert 'href="/year/2023"' not in html


@pytest.mark.parametrize("today,offered", [
    (date(2025, 12, 7), "2025 is nearly a whole chapter"),
    (date(2026, 1, 10), "2025 is a whole chapter now"),
    (date(2025, 6, 7), None),
])
def test_the_turn_of_the_year_offers_it(auth_client, a_year, monkeypatch, today, offered):
    import app.routes_pages as rp

    class FakeDate(date):
        @classmethod
        def today(cls):
            return today

    monkeypatch.setattr(rp, "date", FakeDate)
    html = auth_client.get("/").data.decode()
    if offered:
        assert offered in html
        assert "read it bound, or print it." in html
    else:
        assert "read it bound" not in html


def test_a_year_is_bound_from_what_the_viewer_may_see(scoped_app, outsider, insider):
    """F40: a page kept to a group is not in an outsider's year, nor among
    its firsts; and a year made only of such pages is not theirs to open."""
    stories_dir = scoped_app.config["STORIES_DIR"]
    storage.create_story(stories_dir, "Hidden year", date(2019, 4, 4), "hidden body",
                         audience=["just-us"])
    out = outsider.get("/year/2026").data.decode()
    assert "public body" in out
    assert "scoped body" not in out and "First word" not in out
    inside = insider.get("/year/2026").data.decode()
    assert "scoped body" in inside and "First word" in inside
    assert outsider.get("/year/2019").status_code == 404
    assert outsider.get("/year/2019.epub").status_code == 404
    assert insider.get("/year/2019").status_code == 200


def test_it_is_in_french_too(auth_client, a_year):
    auth_client.set_cookie("storybook-lang", "fr")
    html = auth_client.get("/year/2025").data.decode()
    assert "L'année en photos" in html or "L&#39;année en photos" in html
    assert "3 pages écrites" in html

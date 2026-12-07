"""Tests for FEATURES.md F64: an evening, reading the book together.

Three layers. The programme first — which stories make tonight's pages, in
what order, and that the same evening comes back for the same date and
seed — as pure functions over in-memory stories with explicit dates. Then
the pages themselves: the opening card, one story to a page, the goodnight,
the empty book and the stale link. Last, the part that must never slip: an
evening is read to a room, so a story kept to a group is in nobody's
evening — not even its members' — on any page, with any seed.
"""

from datetime import date, timedelta

import pytest

from app import accounts, groups, people, storage
from app.timeline import (
    EVENING_LETTER_DAYS,
    EVENING_PAGES,
    evening_day,
    evening_programme,
    evening_reason,
    recently_unsealed,
)
from tests.conftest import _login

TODAY = date(2026, 6, 18)


def _ids(stories):
    return [s.id for s in stories]


@pytest.fixture
def book(make_story):
    """Twelve ordinary stories spread over three years, none of them from
    this day — enough that an evening has to choose."""
    return [
        make_story(f"s{i:02d}", date(2024, 1, 1) + timedelta(days=61 * i))
        for i in range(12)
    ]


# ---------------------------------------------------------------------------
# The programme — pure, no Flask


def test_an_evening_holds_five_pages_at_most(book):
    assert EVENING_PAGES == 5
    assert len(evening_programme(book, TODAY, 0)) == 5


def test_this_day_comes_first_newest_first(book, make_story):
    older = make_story("otd-2023", date(2023, 6, 18))
    newer = make_story("otd-2025", date(2025, 6, 18))
    programme = evening_programme(book + [older, newer], TODAY, 0)
    assert _ids(programme)[:2] == ["otd-2025", "otd-2023"]


def test_no_more_than_three_pages_come_from_this_day(make_story):
    """Three is what on_this_day gives (F5); the other two places are the
    evening's own. A fourth one from this day may still be drawn for one
    of them — it just isn't promised a place."""
    otd = [make_story(f"otd-{y}", date(y, 6, 18)) for y in range(2019, 2026)]
    for seed in range(6):
        programme = evening_programme(otd, TODAY, seed)
        assert _ids(programme)[:3] == ["otd-2025", "otd-2024", "otd-2023"]
        assert len(programme) == EVENING_PAGES
        # The last two were drawn, not promised: drawn pages are read in
        # date order, where a fourth and fifth "this day" would be newest
        # first.
        assert programme[3].date < programme[4].date, seed


def test_a_letter_opened_lately_comes_next(book, make_story):
    otd = make_story("otd", date(2024, 6, 18))
    letter = make_story("letter", date(2020, 3, 3), unlock=TODAY - timedelta(days=12))
    programme = evening_programme(book + [letter, otd], TODAY, 0)
    assert _ids(programme)[:2] == ["otd", "letter"]


def test_letters_opened_lately_are_most_recent_first(make_story):
    earlier = make_story("earlier", date(2020, 1, 1), unlock=TODAY - timedelta(days=20))
    later = make_story("later", date(2021, 1, 1), unlock=TODAY - timedelta(days=2))
    assert _ids(recently_unsealed([earlier, later], TODAY)) == ["later", "earlier"]


def test_lately_means_the_last_thirty_days_both_ends_included(make_story):
    assert EVENING_LETTER_DAYS == 30
    opened_today = make_story("today", date(2020, 1, 1), unlock=TODAY)
    edge = make_story("edge", date(2020, 1, 1), unlock=TODAY - timedelta(days=30))
    stale = make_story("stale", date(2020, 1, 1), unlock=TODAY - timedelta(days=31))
    sealed = make_story("sealed", date(2020, 1, 1), unlock=TODAY + timedelta(days=1))
    plain = make_story("plain", date(2020, 1, 1))
    found = _ids(recently_unsealed([opened_today, edge, stale, sealed, plain], TODAY))
    assert found == ["today", "edge"]


def test_what_is_not_a_readable_story_never_makes_an_evening(book, make_story):
    """Whatever the seed: not a letter still sealed, not a draft, not an
    archived story, not an instant — even one from this very day."""
    excluded = [
        make_story("sealed", date(2024, 6, 18), unlock=TODAY + timedelta(days=1)),
        make_story("draft", date(2024, 6, 18), draft=True),
        make_story("archived", date(2024, 6, 18), archived=True),
        make_story("instant", date(2024, 6, 18), kind="instant"),
    ]
    stories = book + excluded
    for seed in range(40):
        ids = _ids(evening_programme(stories, TODAY, seed))
        for story in excluded:
            assert story.id not in ids, (seed, story.id)


def test_no_story_is_read_twice_in_one_evening(book, make_story):
    """A letter opened lately that is also from this day qualifies twice
    and is read once."""
    both = make_story("both", date(2024, 6, 18), unlock=TODAY - timedelta(days=3))
    stories = book + [both]
    for seed in range(40):
        ids = _ids(evening_programme(stories, TODAY, seed))
        assert len(ids) == len(set(ids)) == EVENING_PAGES, seed
    assert _ids(evening_programme(stories, TODAY, 0)).count("both") == 1


def test_a_small_book_is_read_whole(make_story):
    two = [make_story("a", date(2025, 1, 1)), make_story("b", date(2025, 2, 1))]
    assert sorted(_ids(evening_programme(two, TODAY, 0))) == ["a", "b"]
    assert evening_programme([], TODAY, 0) == []


def test_the_same_date_and_seed_give_the_same_evening(book):
    first = _ids(evening_programme(book, TODAY, 3))
    assert _ids(evening_programme(book, TODAY, 3)) == first
    # ...whatever order the stories arrive in.
    assert _ids(evening_programme(list(reversed(book)), TODAY, 3)) == first


def test_another_seed_is_another_evening_when_there_is_a_choice(book):
    assert _ids(evening_programme(book, TODAY, 0)) != _ids(evening_programme(book, TODAY, 1))


def test_another_seed_changes_nothing_when_there_is_no_choice(make_story):
    four = [make_story(f"s{i}", date(2025, i + 1, 1)) for i in range(4)]
    evenings = {tuple(_ids(evening_programme(four, TODAY, seed))) for seed in range(10)}
    assert len(evenings) == 1


def test_another_evening_reads_stories_not_yet_read_tonight(make_story):
    """Ten stories and nothing from this day: the first two evenings read
    all ten between them, none twice."""
    ten = [make_story(f"s{i}", date(2025, 1, 1) + timedelta(days=7 * i)) for i in range(10)]
    first = set(_ids(evening_programme(ten, TODAY, 0)))
    second = set(_ids(evening_programme(ten, TODAY, 1)))
    assert not first & second
    assert first | second == {s.id for s in ten}


def test_another_day_is_another_evening(book):
    assert _ids(evening_programme(book, TODAY, 0)) != _ids(
        evening_programme(book, TODAY + timedelta(days=1), 0)
    )


def test_pages_drawn_at_random_are_read_in_date_order(book):
    programme = evening_programme(book, TODAY, 2)
    dates = [s.date for s in programme]
    assert dates == sorted(dates)


def test_why_a_story_is_in_tonight(make_story):
    otd = make_story("otd", date(2018, 6, 18))
    letter = make_story("letter", date(2019, 5, 5), unlock=TODAY - timedelta(days=4))
    old_letter = make_story("old", date(2019, 5, 5), unlock=TODAY - timedelta(days=90))
    plain = make_story("plain", date(2025, 2, 2))
    this_year = make_story("now", date(2026, 6, 18))
    assert evening_reason(otd, TODAY) == ("on-this-day", 8)
    assert evening_reason(letter, TODAY) == ("letter", TODAY - timedelta(days=4))
    assert evening_reason(old_letter, TODAY) == (None, None)
    assert evening_reason(plain, TODAY) == (None, None)
    assert evening_reason(this_year, TODAY) == (None, None)


def test_a_leap_day_story_is_read_on_the_first_of_march(make_story):
    leap = make_story("leap", date(2024, 2, 29))
    march_first = date(2025, 3, 1)
    assert evening_reason(leap, march_first) == ("on-this-day", 1)
    assert _ids(evening_programme([leap], march_first, 0)) == ["leap"]


def test_the_day_an_evening_is_read_on():
    """Today or yesterday, as asked — an evening begun before midnight
    carries on after it — and never a day still to come, which would open
    a letter early."""
    assert evening_day(None, TODAY) == TODAY
    assert evening_day(TODAY, TODAY) == TODAY
    assert evening_day(TODAY - timedelta(days=1), TODAY) == TODAY - timedelta(days=1)
    assert evening_day(TODAY - timedelta(days=2), TODAY) == TODAY
    assert evening_day(TODAY + timedelta(days=1), TODAY) == TODAY


# ---------------------------------------------------------------------------
# The pages


def _years_ago(n):
    """Today's date `n` years back. Four years keeps a Feb 29 a Feb 29."""
    today = date.today()
    return today.replace(year=today.year - n)


def _another_day(days=400):
    """A past date that is never this day of the year, so a story dated on
    it is drawn at random rather than read first as "this day" — whatever
    day the suite happens to run on."""
    return date.today() - timedelta(days=days)


def _write(stories_dir, title, story_date, body="", **kwargs):
    return storage.create_story(stories_dir, title, story_date, body, **kwargs)


def test_both_evening_routes_need_a_login(client):
    for url in ("/evening", "/evening/1", "/evening/2?seed=3"):
        resp = client.get(url)
        assert resp.status_code == 302, url
        assert "/login" in resp.headers["Location"], url


def test_the_opening_card_lists_tonights_pages(auth_client, stories_dir):
    _write(stories_dir, "The first snow", _another_day(), "It snowed.")
    _write(stories_dir, "Mamie Rose's garden", _another_day(500), "Tomatoes.")
    html = auth_client.get("/evening").data.decode()
    assert "Tonight, by the fire" in html
    assert "2 pages for tonight." in html
    assert "The first snow" in html
    assert "Mamie Rose&#39;s garden" in html
    day = date.today().isoformat()
    assert f'href="/evening/1?seed=0&amp;day={day}"' in html
    assert "Open the book" in html
    assert 'data-evening-kind="opening"' in html


def test_a_page_reads_the_whole_story(auth_client, stories_dir):
    _write(
        stories_dir, "The first snow", _another_day(),
        "Milo put his hands out and laughed.", author="Papa",
    )
    html = auth_client.get("/evening/1").data.decode()
    assert '<h1 class="story__title">The first snow</h1>' in html
    assert "Milo put his hands out and laughed." in html
    assert "Page 1 of 1" in html
    assert 'data-evening-kind="page"' in html
    assert "Close the book" in html
    assert "Tonight&#39;s pages" in html


def test_a_page_shows_the_childs_age_when_the_book_knows_the_birth_date(
    auth_client_factory, stories_dir
):
    client = auth_client_factory(BIRTHDATE=date(2023, 6, 18))
    _write(stories_dir, "Two candles", date(2025, 6, 20), "Cake.")
    html = client.get("/evening/1").data.decode()
    assert '<span class="story__age">2 years old</span>' in html


def test_a_voice_memo_is_a_plain_player_that_waits_to_be_pressed(auth_client, stories_dir):
    story_id = _write(stories_dir, "Bedtime song", _another_day(), "Listen.")
    (stories_dir / story_id / "memo-001.webm").write_bytes(b"\x1aE\xdf\xa3")
    html = auth_client.get("/evening/1").data.decode()
    assert f'<audio controls preload="none" src="/story/{story_id}/media/memo-001.webm">' in html
    assert "autoplay" not in html


def test_the_page_after_the_last_is_goodnight(auth_client, stories_dir):
    _write(stories_dir, "The first snow", _another_day(), "It snowed.")
    _write(stories_dir, "The garden", _another_day(500), "Tomatoes.")
    html = auth_client.get("/evening/3").data.decode()
    assert "Goodnight" in html
    assert 'data-evening-kind="goodnight"' in html
    assert 'href="/"' in html  # back to the timeline
    assert 'href="/evening/2?' in html  # and back to the last page


def test_a_page_out_of_range_goes_back_to_the_opening_card(auth_client, stories_dir):
    _write(stories_dir, "The first snow", _another_day(), "It snowed.")
    day = date.today().isoformat()
    for n in (0, 3, 99):
        resp = auth_client.get(f"/evening/{n}?seed=4")
        assert resp.status_code == 302, n
        assert resp.headers["Location"] == f"/evening?seed=4&day={day}", n


def test_an_empty_book_has_a_kind_word_instead_of_an_evening(auth_client, stories_dir):
    html = auth_client.get("/evening").data.decode()
    assert "Nothing to read together yet" in html
    assert 'data-evening-kind="empty"' in html
    assert "Open the book" not in html
    assert auth_client.get("/evening/1").status_code == 302


def test_drafts_and_sealed_letters_alone_make_no_evening(auth_client, stories_dir):
    _write(stories_dir, "Not finished", _another_day(), "draft", draft=True)
    _write(
        stories_dir, "For your eighteenth", _another_day(), "later",
        unlock=date.today() + timedelta(days=400),
    )
    html = auth_client.get("/evening").data.decode()
    assert "Nothing to read together yet" in html
    assert "For your eighteenth" not in html


def test_the_seed_travels_on_every_link(auth_client, stories_dir):
    for i in range(8):
        _write(stories_dir, f"Story {i}", _another_day(400 + 9 * i), "x")
    day = date.today().isoformat()
    html = auth_client.get("/evening/2?seed=7").data.decode()
    assert f'href="/evening/1?seed=7&amp;day={day}"' in html
    assert f'href="/evening/3?seed=7&amp;day={day}"' in html


def test_another_evening_is_offered_only_when_it_would_differ(auth_client, stories_dir):
    for i in range(3):
        _write(stories_dir, f"Story {i}", _another_day(400 + 9 * i), "x")
    assert "Another evening" not in auth_client.get("/evening").data.decode()
    for i in range(3, 12):
        _write(stories_dir, f"Story {i}", _another_day(400 + 9 * i), "x")
    html = auth_client.get("/evening?seed=2").data.decode()
    day = date.today().isoformat()
    assert f'href="/evening?seed=3&amp;day={day}"' in html
    assert "Another evening" in html


def test_a_nonsense_seed_is_no_seed(auth_client, stories_dir):
    _write(stories_dir, "The first snow", _another_day(), "It snowed.")
    day = date.today().isoformat()
    for seed in ("-3", "abc", "99999999999"):
        html = auth_client.get(f"/evening?seed={seed}").data.decode()
        assert f'href="/evening/1?seed=0&amp;day={day}"' in html, seed


def test_an_evening_begun_yesterday_carries_on_past_midnight(auth_client, stories_dir):
    _write(stories_dir, "The first snow", _another_day(), "It snowed.")
    yesterday = (date.today() - timedelta(days=1)).isoformat()
    html = auth_client.get(f"/evening/1?seed=0&day={yesterday}").data.decode()
    assert f'href="/evening/2?seed=0&amp;day={yesterday}"' in html


def test_a_day_still_to_come_opens_no_letter(auth_client, stories_dir):
    """`day` is a URL parameter anyone can edit. A letter that opens
    tomorrow must stay shut whatever it says."""
    _write(stories_dir, "The first snow", _another_day(), "It snowed.")
    tomorrow = date.today() + timedelta(days=1)
    _write(stories_dir, "For tomorrow", _another_day(800), "Not yet.", unlock=tomorrow)
    for url in (f"/evening?day={tomorrow}", f"/evening/1?day={tomorrow}",
                f"/evening/2?day={tomorrow}"):
        html = auth_client.get(url).data.decode()
        assert "For tomorrow" not in html, url
        assert "Not yet." not in html, url


def test_this_day_and_a_new_letter_are_named_as_such(auth_client, stories_dir):
    _write(stories_dir, "Four years ago", _years_ago(4), "Then.")
    _write(
        stories_dir, "A letter for you", _another_day(), "Dear Milo.",
        unlock=date.today() - timedelta(days=1),
    )
    html = auth_client.get("/evening").data.decode()
    assert "4 years ago today" in html
    assert "A sealed letter, opened on" in html
    assert html.index("Four years ago") < html.index("A letter for you")


def test_the_evening_is_in_french_for_a_french_reader(auth_client, stories_dir):
    _write(stories_dir, "La première neige", _another_day(), "Il a neigé.")
    auth_client.post("/language/fr", data={"next": "/"})
    assert "Ce soir, au coin du feu" in auth_client.get("/evening").data.decode()
    page = auth_client.get("/evening/1").data.decode()
    assert "Page 1 sur 1" in page
    assert "Refermer le livre" in page
    assert "Bonne nuit" in auth_client.get("/evening/2").data.decode()


def test_the_pages_load_their_scripts_and_nothing_inline(auth_client, stories_dir):
    _write(stories_dir, "The first snow", _another_day(), "It snowed.")
    html = auth_client.get("/evening/1").data.decode()
    for script in ("wake-lock.js", "evening-logic.js", "evening.js"):
        assert f"/static/js/{script}" in html
    assert "<script>" not in html
    assert "--author-color" not in html


def test_the_timeline_invites_you_to_read_together(auth_client, stories_dir):
    _write(stories_dir, "The first snow", _another_day(), "It snowed.")
    html = auth_client.get("/").data.decode()
    assert '<a href="/evening">Read together tonight</a>' in html
    # Beside the day's memories only when there are some to read.
    assert "timeline__onthisday-evening" not in html
    _write(stories_dir, "Four years ago", _years_ago(4), "Then.")
    html = auth_client.get("/").data.decode()
    assert "timeline__onthisday-evening" in html


def test_the_timeline_does_not_invite_you_for_an_instant_alone(auth_client, stories_dir):
    _write(stories_dir, "A photo", _years_ago(4), "", kind="instant")
    assert "timeline__onthisday-evening" not in auth_client.get("/").data.decode()


# ---------------------------------------------------------------------------
# The audience gate (F40)


@pytest.fixture
def scoped_book(app_factory):
    """Accounts on; Papa (an admin outside the group) and Maman (inside
    it); one public story and one kept to "just us" — from this very day,
    so that if the gate slipped the evening would put it first."""
    app = app_factory(ACCOUNTS_ENABLED=True)
    stories_dir = app.config["STORIES_DIR"]
    people_dir = storage.people_dir(stories_dir)
    people_dir.mkdir(parents=True, exist_ok=True)
    papa = people.create_person(people_dir, "Papa")
    maman = people.create_person(people_dir, "Maman")
    accounts.create_account(people_dir, papa, "papa", "hunter22", "admin")
    accounts.create_account(people_dir, maman, "maman", "hunter22", "family")
    groups.create_group(stories_dir, "Just us", members=[maman])
    storage.create_story(
        stories_dir, "A day out", _another_day(), "public body", author="Papa"
    )
    storage.create_story(
        stories_dir, "The secret", _years_ago(4), "scoped body",
        author="Maman", audience=["just-us"],
    )
    return app


def _walk_evening(client, seed):
    """Every page of one evening, opening card to goodnight, as HTML."""
    pages = [client.get(f"/evening?seed={seed}").data.decode()]
    for n in range(1, EVENING_PAGES + 2):
        resp = client.get(f"/evening/{n}?seed={seed}")
        if resp.status_code != 200:
            break
        pages.append(resp.data.decode())
    return pages


def test_a_story_kept_to_a_group_is_in_nobody_elses_evening(scoped_book):
    outsider = scoped_book.test_client()
    _login(outsider, "papa", "hunter22")
    for seed in range(5):
        for html in _walk_evening(outsider, seed):
            assert "The secret" not in html, seed
            assert "scoped body" not in html, seed
    assert "A day out" in outsider.get("/evening").data.decode()


def test_a_story_kept_to_a_group_stays_out_of_its_members_evenings_too(scoped_book):
    # An evening is read to whoever is in the room, not just to the reader
    # holding the book: a member's evening leaves the story out as well...
    insider = scoped_book.test_client()
    _login(insider, "maman", "hunter22")
    for seed in range(5):
        for html in _walk_evening(insider, seed):
            assert "The secret" not in html, seed
            assert "scoped body" not in html, seed
    assert "A day out" in insider.get("/evening").data.decode()
    # ...while the story itself is exactly as readable as before, on its page.
    timeline = insider.get("/").data.decode()
    assert "The secret" in timeline

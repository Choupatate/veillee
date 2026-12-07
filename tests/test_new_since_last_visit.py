"""FEATURES.md F67: what is new since a reader's last visit.

The server's half is small on purpose — a `published` moment on each story,
`timeline.arrived` built on it, and a page that says what time it is — and
the reader's half (what they have seen) lives in their own browser and is
tested under Node in tests/js/visit_logic_test.mjs. What is pinned here is
the server half, and the promise that it stores nothing about readers.
"""

import json
import re
from datetime import date, datetime, timedelta

from app import storage, timeline


def _story(stories_dir, story_id):
    return storage.get_story(stories_dir, story_id)


# --- published ---------------------------------------------------------------


def test_a_story_created_published_is_published_when_created(stories_dir):
    story_id = storage.create_story(stories_dir, "Out", date(2024, 1, 1), "")
    story = _story(stories_dir, story_id)
    assert story.published == story.created


def test_a_draft_is_not_published(stories_dir):
    story_id = storage.create_story(stories_dir, "Draft", date(2024, 1, 1), "", draft=True)
    assert _story(stories_dir, story_id).published is None
    assert "published" not in (stories_dir / story_id / "index.md").read_text()


def test_publishing_a_draft_publishes_it_now(stories_dir):
    story_id = storage.create_story(stories_dir, "Draft", date(2024, 1, 1), "", draft=True)
    before = datetime.now()
    storage.save_story(stories_dir, story_id, "Draft", date(2024, 1, 1), "done", draft=False)
    story = _story(stories_dir, story_id)
    assert story.published >= before
    assert story.published > story.created


def test_editing_a_published_story_does_not_make_it_new_again(stories_dir):
    story_id = storage.create_story(stories_dir, "Out", date(2024, 1, 1), "")
    first = _story(stories_dir, story_id).published
    storage.save_story(stories_dir, story_id, "Out", date(2024, 1, 1), "typo fixed")
    assert _story(stories_dir, story_id).published == first


def test_a_story_from_before_f67_is_published_when_it_was_created(stories_dir):
    story_id = storage.create_story(stories_dir, "Old", date(2020, 1, 1), "")
    index = stories_dir / story_id / "index.md"
    index.write_text(re.sub(r"^published: .*\n", "", index.read_text(), flags=re.M))
    story = _story(stories_dir, story_id)
    assert story.published is None
    assert timeline.arrived(story) == story.created
    storage.save_story(stories_dir, story_id, "Old", date(2020, 1, 1), "edited")
    assert _story(stories_dir, story_id).published == story.created


def test_a_hand_edited_published_value_is_ignored_not_raised(stories_dir):
    story_id = storage.create_story(stories_dir, "Odd", date(2020, 1, 1), "")
    index = stories_dir / story_id / "index.md"
    index.write_text(re.sub(r"^published: .*$", "published: next tuesday",
                            index.read_text(), flags=re.M))
    assert _story(stories_dir, story_id).published is None


# --- arrived -------------------------------------------------------------------


def _mem(**kw):
    base = dict(id="x", title="x", date=date(2024, 1, 1),
                created=datetime(2024, 1, 1, 9), updated=datetime(2024, 1, 1, 9))
    base.update(kw)
    return storage.Story(**base)


def test_arrived_is_when_published():
    assert timeline.arrived(_mem(published=datetime(2024, 5, 1, 8))) == datetime(2024, 5, 1, 8)


def test_a_draft_has_not_arrived():
    assert timeline.arrived(_mem(draft=True)) is None


def test_a_sealed_letter_arrives_the_morning_it_opens():
    letter = _mem(published=datetime(2024, 5, 1, 8), unlock=date(2040, 3, 1))
    assert timeline.arrived(letter) == datetime(2040, 3, 1)


def test_a_letter_already_open_when_written_arrives_when_written():
    letter = _mem(published=datetime(2024, 5, 1, 8), unlock=date(2024, 4, 1))
    assert timeline.arrived(letter) == datetime(2024, 5, 1, 8)


# --- the pages -----------------------------------------------------------------


def _visit_blob(html):
    m = re.search(r'<script type="application/json" id="storybook-visit">(.*?)</script>', html)
    assert m, "no visit data on the page"
    return json.loads(m.group(1))


def test_the_timeline_says_when_each_page_arrived(auth_client, stories_dir):
    story_id = storage.create_story(stories_dir, "Lake day", date(2023, 6, 18), "")
    html = auth_client.get("/").data.decode()
    story = _story(stories_dir, story_id)
    assert f'data-story-id="{story_id}"' in html
    assert f'data-arrived="{int(story.published.timestamp())}"' in html
    assert 'data-title="Lake day"' in html
    assert "js/visit.js" in html
    assert 'id="timeline-since"' in html


def test_the_page_says_what_time_it_is_on_the_servers_clock(auth_client, stories_dir):
    storage.create_story(stories_dir, "A", date(2023, 6, 18), "")
    before = int(datetime.now().timestamp())
    blob = _visit_blob(auth_client.get("/").data.decode())
    assert before - 1 <= blob["now"] <= int(datetime.now().timestamp()) + 1
    assert blob["reader"] == ""


def test_a_sealed_letter_gives_nothing_away(auth_client, stories_dir):
    letter_id = storage.create_story(stories_dir, "For your eighteenth", date(2024, 1, 1), "",
                                     unlock=date.today() + timedelta(days=400))
    html = auth_client.get("/").data.decode()
    entry = re.search(rf'<li class="timeline__entry"[^>]*data-story-id="{letter_id}"[^>]*>', html)
    assert entry
    assert "data-arrived" not in entry.group(0)
    assert "For your eighteenth" not in html


def test_the_story_page_carries_the_visit(auth_client, stories_dir):
    story_id = storage.create_story(stories_dir, "A", date(2023, 6, 18), "")
    html = auth_client.get(f"/story/{story_id}").data.decode()
    assert f'data-story-id="{story_id}"' in html
    assert _visit_blob(html)["now"] > 0
    assert html.index("js/visit-logic.js") < html.index("js/visit.js")


def test_an_empty_book_loads_none_of_it(auth_client):
    assert "js/visit.js" not in auth_client.get("/").data.decode()


def test_with_accounts_each_reader_is_their_own(app_factory, stories_dir):
    from tests.conftest import _bootstrap_admin, _login

    client = app_factory(ACCOUNTS_ENABLED=True).test_client()
    _bootstrap_admin(client, username="papa", password="hunter22")
    _login(client, "papa", "hunter22")
    storage.create_story(stories_dir, "A", date(2023, 6, 18), "")
    blob = _visit_blob(client.get("/").data.decode())
    assert blob["reader"] == "papa"


def test_nothing_about_a_visit_is_written_to_the_book(auth_client, stories_dir):
    """The book keeps no log of its readers (F64): reading leaves the
    stories folder exactly as it was."""
    story_id = storage.create_story(stories_dir, "A", date(2023, 6, 18), "")

    def snapshot():
        return sorted(
            (str(p.relative_to(stories_dir)), p.stat().st_mtime_ns)
            for p in stories_dir.rglob("*") if p.is_file()
        )

    before = snapshot()
    auth_client.get("/")
    auth_client.get(f"/story/{story_id}")
    assert snapshot() == before

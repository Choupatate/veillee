"""FEATURES.md F69: answering a page with a page.

An answer is an ordinary story with one extra frontmatter key, `answers`,
naming the page it is another memory of. The interesting tests are the
F40 ones: an answer links back to a page, so it must never become a way
to learn that page's title — or let its words travel further than the
page itself was allowed to.
"""

import re
from datetime import date, timedelta

import pytest

from app import storage


# --- storage -------------------------------------------------------------------


def test_an_answer_remembers_what_it_answers(stories_dir):
    original = storage.create_story(stories_dir, "First bike ride", date(2023, 6, 18), "")
    answer = storage.create_story(stories_dir, "From the bench", date(2023, 6, 18), "",
                                  answers=original)
    assert storage.get_story(stories_dir, answer).answers == original
    assert f"answers: {original}" in (stories_dir / answer / "index.md").read_text()


def test_it_is_carried_over_by_every_save(stories_dir):
    original = storage.create_story(stories_dir, "First bike ride", date(2023, 6, 18), "")
    answer = storage.create_story(stories_dir, "From the bench", date(2023, 6, 18), "",
                                  answers=original)
    storage.save_story(stories_dir, answer, "From the bench", date(2023, 6, 18), "edited")
    assert storage.get_story(stories_dir, answer).answers == original


def test_an_ordinary_story_answers_nothing(stories_dir):
    story_id = storage.create_story(stories_dir, "Alone", date(2023, 6, 18), "")
    assert storage.get_story(stories_dir, story_id).answers is None
    assert "answers" not in (stories_dir / story_id / "index.md").read_text()


@pytest.mark.parametrize("value", ["../etc", "", 42, ["x"], "Not An Id"])
def test_a_hand_edited_answers_value_is_ignored(stories_dir, value):
    story_id = storage.create_story(stories_dir, "Odd", date(2023, 6, 18), "",
                                    answers="2023-01-01-x")
    index = stories_dir / story_id / "index.md"
    text = re.sub(r"^answers: .*$", f"answers: {value!r}", index.read_text(), flags=re.M)
    index.write_text(text)
    assert storage.get_story(stories_dir, story_id).answers is None


def test_a_story_cannot_answer_itself(stories_dir):
    story_id = storage.create_story(stories_dir, "Self", date(2023, 6, 18), "")
    index = stories_dir / story_id / "index.md"
    index.write_text(index.read_text().replace("title:", f"answers: {story_id}\ntitle:", 1))
    assert storage.get_story(stories_dir, story_id).answers is None


# --- the API -----------------------------------------------------------------------


def _create(client, **extra):
    payload = {"title": "From the bench", "date": "2023-06-18", "markdown": "I watched."}
    payload.update(extra)
    return client.post("/api/stories", json=payload)


def test_answering_a_page_through_the_api(auth_client, stories_dir):
    original = storage.create_story(stories_dir, "First bike ride", date(2023, 6, 18), "")
    resp = _create(auth_client, answers=original)
    assert resp.status_code == 200
    assert storage.get_story(stories_dir, resp.get_json()["id"]).answers == original


def test_an_update_cannot_change_what_it_answers(auth_client, stories_dir):
    first = storage.create_story(stories_dir, "First", date(2023, 6, 18), "")
    other = storage.create_story(stories_dir, "Other", date(2023, 6, 19), "")
    answer_id = _create(auth_client, answers=first).get_json()["id"]
    resp = auth_client.put(f"/api/stories/{answer_id}", json={
        "title": "From the bench", "date": "2023-06-18", "markdown": "x", "answers": other,
    })
    assert resp.status_code == 200
    assert storage.get_story(stories_dir, answer_id).answers == first


@pytest.mark.parametrize("kind", ["missing", "draft", "sealed", "archived", "junk"])
def test_only_a_page_of_the_book_can_be_answered(auth_client, stories_dir, kind):
    if kind == "missing":
        target = "2020-01-01-nobody"
    elif kind == "junk":
        target = "../../etc"
    else:
        target = storage.create_story(
            stories_dir, kind, date(2023, 6, 18), "",
            draft=kind == "draft", archived=kind == "archived",
            unlock=date.today() + timedelta(days=30) if kind == "sealed" else None,
        )
    resp = _create(auth_client, answers=target)
    assert resp.status_code == 400
    assert len(storage.list_stories(stories_dir)) == (0 if kind in ("missing", "junk") else 1)


def test_answers_must_be_a_string(auth_client):
    assert _create(auth_client, answers=["a"]).status_code == 400


# --- the pages ---------------------------------------------------------------------


def test_the_page_lists_its_answers_and_the_answer_links_back(auth_client, stories_dir):
    original = storage.create_story(stories_dir, "First bike ride", date(2023, 6, 18), "",
                                    author="Papa")
    answer = storage.create_story(stories_dir, "From the bench", date(2023, 6, 18), "",
                                  author="Mamie", answers=original)
    html = auth_client.get(f"/story/{original}").data.decode()
    assert "Remembered too" in html
    assert f'href="/story/{answer}"' in html
    html = auth_client.get(f"/story/{answer}").data.decode()
    assert "In answer to" in html
    assert f'href="/story/{original}"' in html


def test_a_draft_answer_is_not_listed(auth_client, stories_dir):
    original = storage.create_story(stories_dir, "First bike ride", date(2023, 6, 18), "")
    storage.create_story(stories_dir, "Not finished", date(2023, 6, 18), "",
                         answers=original, draft=True)
    assert "Not finished" not in auth_client.get(f"/story/{original}").data.decode()


def test_every_page_offers_a_way_to_answer_it(auth_client, stories_dir):
    original = storage.create_story(stories_dir, "First bike ride", date(2023, 6, 18), "")
    html = auth_client.get(f"/story/{original}").data.decode()
    assert f'href="/new?answers={original}"' in html
    assert "Add your memory of this" in html


def test_a_draft_cannot_be_answered_from_its_page(auth_client, stories_dir):
    draft = storage.create_story(stories_dir, "Not yet", date(2023, 6, 18), "", draft=True)
    assert "Add your memory of this" not in auth_client.get(f"/story/{draft}").data.decode()


def test_the_editor_starts_an_answer_on_the_pages_own_day(auth_client, stories_dir):
    original = storage.create_story(stories_dir, "First bike ride", date(2023, 6, 18), "",
                                    author="Papa")
    html = auth_client.get(f"/new?answers={original}").data.decode()
    assert f'data-answers="{original}"' in html
    assert 'value="2023-06-18"' in html
    assert "Your memory of" in html and "First bike ride" in html


@pytest.mark.parametrize("value", ["nonsense", "../x", "2020-01-01-nobody"])
def test_a_bad_answers_parameter_starts_a_plain_story(auth_client, value):
    html = auth_client.get(f"/new?answers={value}").data.decode()
    assert "data-answers" not in html
    assert "Your memory of" not in html
    assert f'value="{date.today().isoformat()}"' in html


def test_the_book_view_carries_the_link_back(auth_client, stories_dir):
    original = storage.create_story(stories_dir, "First bike ride", date(2023, 6, 18), "")
    storage.create_story(stories_dir, "From the bench", date(2023, 6, 18), "", answers=original)
    assert "In answer to" in auth_client.get("/book").data.decode()


def test_french(auth_client, stories_dir):
    original = storage.create_story(stories_dir, "First bike ride", date(2023, 6, 18), "")
    storage.create_story(stories_dir, "From the bench", date(2023, 6, 18), "", answers=original)
    auth_client.set_cookie("storybook-lang", "fr")
    html = auth_client.get(f"/story/{original}").data.decode()
    assert "D&#39;autres s&#39;en souviennent" in html or "D'autres s'en souviennent" in html
    assert "Ajouter votre souvenir" in html


# --- F40: an answer never carries a scoped page further ------------------------------


def test_an_outsider_cannot_answer_a_scoped_page(outsider, scoped_app):
    resp = _create(outsider, answers=scoped_app.config["SCOPED_ID"])
    assert resp.status_code == 400


def test_an_outsider_starting_an_answer_learns_nothing(outsider, scoped_app):
    html = outsider.get(f"/new?answers={scoped_app.config['SCOPED_ID']}").data.decode()
    assert "The secret" not in html
    assert "data-answers" not in html


def test_an_insiders_answer_starts_kept_to_the_same_group(insider, scoped_app):
    html = insider.get(f"/new?answers={scoped_app.config['SCOPED_ID']}").data.decode()
    chip = re.search(r'<button[^>]*data-group-slug="just-us"[^>]*>', html)
    assert chip and 'aria-pressed="true"' in chip.group(0)


def test_a_public_answer_to_a_scoped_page_does_not_name_it(outsider, insider, scoped_app):
    """An insider may still choose to make their answer public. Then the
    outsider sees the answer — it is theirs to share — but not the title of
    the page it answers, nor a link to it."""
    stories_dir = scoped_app.config["STORIES_DIR"]
    scoped = scoped_app.config["SCOPED_ID"]
    answer = storage.create_story(stories_dir, "My side of it", date(2026, 2, 1), "",
                                  author="Maman", answers=scoped)
    html = outsider.get(f"/story/{answer}").data.decode()
    assert "My side of it" in html
    assert "The secret" not in html
    assert "In answer to" not in html
    assert scoped not in html
    # And the insider sees both ends.
    assert "In answer to" in insider.get(f"/story/{answer}").data.decode()
    assert "My side of it" in insider.get(f"/story/{scoped}").data.decode()

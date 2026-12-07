"""FEATURES.md F70: asking the family a question.

Three parties and three sets of rules: the asker (logged in), the person
asked (holding a link, nothing else), and everyone else in the book. The
tests that matter most are the ones about the link — it works once, says
nothing when it doesn't, and what it writes is a draft — and the F40 ones:
a question about a page never shows that page to someone who could not
already see it.
"""

import json
import re
from datetime import date, datetime, timedelta

import pytest

from app import questions, storage
from tests.conftest import _bootstrap_admin, _login


def _ask(client, **form):
    data = {"text": "What was I like at three?", "to": "Mamie"}
    data.update(form)
    return client.post("/questions", data=data)


def _token_from(html):
    m = re.search(r'<code id="new-question-url">[^<]*/q/([^<]+)</code>', html)
    assert m, "the new link is shown once, on the asking page"
    return m.group(1)


# --- questions.py ------------------------------------------------------------------


def test_asking_stores_the_hash_and_never_the_token(stories_dir):
    question, token = questions.ask(stories_dir, "What was I like?", "Mamie", asked_by="Papa")
    raw = (stories_dir / questions.QUESTIONS_FILENAME).read_text()
    assert token not in raw
    assert question.token_hash in raw
    assert questions.find_open(stories_dir, token).id == question.id


@pytest.mark.parametrize("text, to, reason", [
    ("", "Mamie", "no-question"),
    ("   ", "Mamie", "no-question"),
    ("What?", "", "no-name"),
])
def test_a_question_needs_words_and_someone_to_ask(stories_dir, text, to, reason):
    with pytest.raises(questions.QuestionError) as caught:
        questions.ask(stories_dir, text, to)
    assert caught.value.reason == reason
    assert questions.list_questions(stories_dir) == []


def test_long_input_is_capped_and_whitespace_folded(stories_dir):
    question, _ = questions.ask(stories_dir, "a\n\n b " * 200, "M" * 200)
    assert len(question.text) == questions.MAX_QUESTION_LENGTH
    assert "\n" not in question.text
    assert len(question.to) == questions.MAX_NAME_LENGTH


def test_an_answer_becomes_a_draft_by_the_person_asked(stories_dir):
    _, token = questions.ask(stories_dir, "What was I like at three?", "Mamie", asked_by="Papa")
    story_id = questions.answer(stories_dir, token, "You never stopped singing.",
                                story_date=date(2019, 5, 1))
    story = storage.get_story(stories_dir, story_id)
    assert story.draft
    assert story.author == "Mamie"
    assert story.date == date(2019, 5, 1)
    assert story.title == "What was I like at three?"
    # The question stands above the answer, in the asker's words.
    assert story.body.startswith("> *Papa:* What was I like at three?")
    assert "You never stopped singing." in story.body


def test_the_link_works_once(stories_dir):
    _, token = questions.ask(stories_dir, "Q?", "Mamie")
    questions.answer(stories_dir, token, "first")
    assert questions.find_open(stories_dir, token) is None
    with pytest.raises(questions.QuestionError) as caught:
        questions.answer(stories_dir, token, "second")
    assert caught.value.reason == "closed"
    assert len(storage.list_stories(stories_dir)) == 1


def test_a_withdrawn_or_expired_question_cannot_be_answered(stories_dir):
    withdrawn, t1 = questions.ask(stories_dir, "Q1?", "Mamie")
    questions.withdraw(stories_dir, withdrawn.id)
    assert questions.find_open(stories_dir, t1) is None

    _, t2 = questions.ask(stories_dir, "Q2?", "Papi")
    path = stories_dir / questions.QUESTIONS_FILENAME
    data = json.loads(path.read_text())
    for entry in data:
        entry["expires_at"] = (datetime.now() - timedelta(seconds=1)).isoformat()
    path.write_text(json.dumps(data))
    assert questions.find_open(stories_dir, t2) is None
    assert {q.status for q in questions.list_questions(stories_dir)} == {"withdrawn", "expired"}


def test_an_answer_cannot_smuggle_html(stories_dir):
    _, token = questions.ask(stories_dir, "Q?", "<b>Mamie</b>")
    story_id = questions.answer(stories_dir, token, "<script>alert(1)</script>")
    body = storage.get_story(stories_dir, story_id).body
    assert "<script>" not in body
    assert "&lt;script&gt;" in body


def test_an_empty_answer_is_refused_and_the_question_stays_open(stories_dir):
    _, token = questions.ask(stories_dir, "Q?", "Mamie")
    with pytest.raises(questions.QuestionError):
        questions.answer(stories_dir, token, "   ")
    assert questions.find_open(stories_dir, token) is not None


def test_a_question_about_a_page_is_answered_beside_it(stories_dir):
    page = storage.create_story(stories_dir, "First bike ride", date(2023, 6, 18), "")
    _, token = questions.ask(stories_dir, "What do you remember?", "Mamie", about=page)
    story_id = questions.answer(stories_dir, token, "The bench.", story_date=date(2001, 1, 1))
    story = storage.get_story(stories_dir, story_id)
    assert story.answers == page
    assert story.date == date(2023, 6, 18)


def test_a_malformed_file_is_no_questions_not_a_crash(stories_dir):
    (stories_dir / questions.QUESTIONS_FILENAME).write_text("{not json")
    assert questions.list_questions(stories_dir) == []
    (stories_dir / questions.QUESTIONS_FILENAME).write_text(json.dumps([{"id": 1}, "x", None]))
    assert questions.list_questions(stories_dir) == []


def test_waiting_drafts_are_answers_nobody_has_published(stories_dir):
    _, t1 = questions.ask(stories_dir, "Q1?", "Mamie")
    _, t2 = questions.ask(stories_dir, "Q2?", "Papi")
    s1 = questions.answer(stories_dir, t1, "one")
    questions.answer(stories_dir, t2, "two")
    storage.save_story(stories_dir, s1, "Q1?", date.today(), "one", draft=False)
    assert [q.to for q in questions.waiting_drafts(stories_dir)] == ["Papi"]


# --- the asking page -------------------------------------------------------------------


def test_asking_from_the_page_shows_the_link_once(auth_client, stories_dir):
    html = _ask(auth_client, asked_by="Papa").data.decode()
    token = _token_from(html)
    assert questions.find_open(stories_dir, token) is not None
    assert _token_from(html) not in auth_client.get("/questions").data.decode()
    listed = auth_client.get("/questions").data.decode()
    assert "What was I like at three?" in listed
    assert "To Mamie" in listed


def test_a_bad_question_is_refused_with_a_reason(auth_client, stories_dir):
    html = _ask(auth_client, text="").data.decode()
    assert "Write the question you want to ask." in html
    assert questions.list_questions(stories_dir) == []


def test_asking_about_a_page_from_its_story_page(auth_client, stories_dir):
    page = storage.create_story(stories_dir, "First bike ride", date(2023, 6, 18), "")
    assert f'href="/questions?about={page}"' in auth_client.get(f"/story/{page}").data.decode()
    html = auth_client.get(f"/questions?about={page}").data.decode()
    assert f'name="about" value="{page}"' in html
    _ask(auth_client, about=page)
    assert questions.list_questions(stories_dir)[0].about == page


def test_a_draft_cannot_be_asked_about(auth_client, stories_dir):
    draft = storage.create_story(stories_dir, "Not yet", date(2023, 6, 18), "", draft=True)
    resp = _ask(auth_client, about=draft)
    assert resp.status_code == 302
    assert questions.list_questions(stories_dir) == []


def test_withdrawing(auth_client, stories_dir):
    question, _ = questions.ask(stories_dir, "Q?", "Mamie")
    assert auth_client.post(f"/questions/{question.id}/withdraw").status_code == 302
    assert questions.get(stories_dir, question.id).withdrawn


def test_withdrawing_nothing_is_a_404(auth_client):
    assert auth_client.post("/questions/0123456789abcdef/withdraw").status_code == 404


def test_the_timeline_offers_it(auth_client, stories_dir):
    storage.create_story(stories_dir, "A", date(2023, 6, 18), "")
    assert 'href="/questions"' in auth_client.get("/").data.decode()


# --- the link -----------------------------------------------------------------------------


def test_the_link_needs_no_login(client, stories_dir):
    _, token = questions.ask(stories_dir, "What was I like at three?", "Mamie", asked_by="Papa")
    html = client.get(f"/q/{token}").data.decode()
    assert "What was I like at three?" in html
    assert "Papa asks you" in html
    # Nothing here leads into the book.
    assert 'href="/"' not in html.split("<main", 1)[-1]


def test_answering_through_the_link(client, stories_dir):
    _, token = questions.ask(stories_dir, "What was I like at three?", "Mamie", asked_by="Papa")
    resp = client.post(f"/q/{token}", data={
        "answer": "You sang all day.", "title": "The singing year", "date": "2019-05-01",
    })
    assert resp.status_code == 200
    assert "Thank you" in resp.data.decode()
    [story] = storage.list_stories(stories_dir)
    assert story.draft and story.title == "The singing year" and story.date == date(2019, 5, 1)
    # And the link is spent.
    assert client.get(f"/q/{token}").status_code == 404


def test_a_bad_date_from_the_link_falls_back_to_today(client, stories_dir):
    _, token = questions.ask(stories_dir, "Q?", "Mamie")
    client.post(f"/q/{token}", data={"answer": "x", "date": "yesterday-ish"})
    assert storage.list_stories(stories_dir)[0].date == date.today()


@pytest.mark.parametrize("token", ["not-a-real-token", "x" * 500, ""])
def test_a_wrong_token_says_nothing(client, stories_dir, token):
    questions.ask(stories_dir, "Q?", "Mamie")
    resp = client.get(f"/q/{token}") if token else client.get("/q/")
    assert resp.status_code == 404
    assert "Q?" not in resp.data.decode()


def test_a_spent_link_looks_like_a_wrong_one(client, stories_dir):
    _, token = questions.ask(stories_dir, "Q?", "Mamie")
    questions.answer(stories_dir, token, "done")
    spent = client.get(f"/q/{token}").data.decode().replace(token, "TOKEN")
    wrong = client.get("/q/not-a-real-token").data.decode().replace("not-a-real-token", "TOKEN")
    assert spent == wrong


def test_the_link_page_in_french(client, stories_dir):
    _, token = questions.ask(stories_dir, "Q?", "Mamie", asked_by="Papa")
    client.set_cookie("storybook-lang", "fr")
    assert "Papa vous demande" in client.get(f"/q/{token}").data.decode()


# --- the asker is told -------------------------------------------------------------------


def test_the_timeline_says_an_answer_is_waiting(auth_client, stories_dir):
    storage.create_story(stories_dir, "A", date(2023, 6, 18), "")
    _, token = questions.ask(stories_dir, "What was I like at three?", "Mamie")
    story_id = questions.answer(stories_dir, token, "You sang.")
    html = auth_client.get("/").data.decode()
    assert "Mamie answered" in html
    assert f'href="/edit/{story_id}"' in html
    storage.save_story(stories_dir, story_id, "Q", date.today(), "You sang.", draft=False)
    assert "Mamie answered" not in auth_client.get("/").data.decode()


def test_with_accounts_only_the_asker_is_told(app_factory, stories_dir):
    app = app_factory(ACCOUNTS_ENABLED=True)
    papa = app.test_client()
    _bootstrap_admin(papa, username="papa", password="hunter22")
    _login(papa, "papa", "hunter22")
    storage.create_story(stories_dir, "A", date(2023, 6, 18), "")
    _ask(papa)
    question = questions.list_questions(stories_dir)[0]
    assert question.asker == "papa"
    assert question.asked_by == "Papa"
    token = _token_from(_ask(papa, text="Another?").data.decode())
    questions.answer(stories_dir, token, "x")
    assert "Mamie answered" in papa.get("/").data.decode()


# --- F40: a question about a page stays with the page's readers -------------------------


def test_an_outsider_cannot_ask_about_a_scoped_page(outsider, scoped_app):
    stories_dir = scoped_app.config["STORIES_DIR"]
    html = outsider.get(f"/questions?about={scoped_app.config['SCOPED_ID']}").data.decode()
    assert "The secret" not in html
    _ask(outsider, about=scoped_app.config["SCOPED_ID"])
    assert questions.list_questions(stories_dir) == []


def test_an_outsider_never_sees_a_question_about_a_scoped_page(outsider, insider, scoped_app):
    stories_dir = scoped_app.config["STORIES_DIR"]
    _ask(insider, text="What do you remember about the secret?",
         about=scoped_app.config["SCOPED_ID"])
    assert "remember about the secret" in insider.get("/questions").data.decode()
    assert "remember about the secret" not in outsider.get("/questions").data.decode()
    question = questions.list_questions(stories_dir)[0]
    assert outsider.post(f"/questions/{question.id}/withdraw").status_code == 404


def test_an_answer_about_a_scoped_page_is_kept_to_its_group(insider, scoped_app, client):
    stories_dir = scoped_app.config["STORIES_DIR"]
    token = _token_from(_ask(insider, about=scoped_app.config["SCOPED_ID"]).data.decode())
    anonymous = scoped_app.test_client()
    anonymous.post(f"/q/{token}", data={"answer": "I remember."})
    answer = [s for s in storage.list_stories(stories_dir) if s.answers][0]
    assert answer.audience == ["just-us"]
    assert answer.draft


def test_only_the_asker_or_an_admin_may_withdraw(scoped_app):
    stories_dir = scoped_app.config["STORIES_DIR"]
    papa = scoped_app.test_client()
    _login(papa, "papa", "hunter22")
    maman = scoped_app.test_client()
    _login(maman, "maman", "hunter22")
    _ask(papa, text="Papa's question")
    question = questions.list_questions(stories_dir)[0]
    assert maman.post(f"/questions/{question.id}/withdraw").status_code == 404
    _ask(maman, text="Maman's question")
    mine = questions.list_questions(stories_dir)[0]
    assert papa.post(f"/questions/{mine.id}/withdraw").status_code == 302  # admin


# --- the backup ---------------------------------------------------------------------------


def test_questions_never_travel_in_a_family_members_backup(insider, scoped_app):
    import io
    import zipfile

    _ask(insider)
    names = zipfile.ZipFile(io.BytesIO(insider.get("/export").data)).namelist()
    assert questions.QUESTIONS_FILENAME not in names

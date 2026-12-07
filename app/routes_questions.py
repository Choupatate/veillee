"""Asking the family a question (FEATURES.md F70): the pages.

`/questions` is where a reader asks and sees what they have asked;
`/q/<token>` is the one page the person asked ever sees. The rules live in
`questions.py`; this file decides who may do what, which is the part
worth reading:

- **Asking** is for anyone logged in to the book, accounts or not. A
  question about a page can only be asked by someone who can read that
  page, and its answer is kept to that page's audience (F40).
- **Withdrawing** is for the person who asked, or an admin. With accounts
  off there is one identity, so anyone.
- **Answering** is for whoever holds the link, and nothing else: no
  session, no account, no way from that page into the rest of the book.
  The answer is a draft, so the worst a forwarded link can do is leave a
  page for the asker to read and decline.

Registered on the `pages` blueprint like every page route file, and
imported by `create_app` for that side effect only.
"""

from datetime import date

from flask import (
    abort,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    session,
    url_for,
)

from . import people, questions, settings, storage
from .auth import login_required
from .i18n import _
from .timeline import readable_stories
from .views import bp, current_people_dir, visible_stories

#: What a QuestionError's reason says to the person who caused it.
ERRORS = {
    "no-question": "Write the question you want to ask.",
    "no-name": "Say who you are asking.",
    "bad-story": "That page can't be asked about.",
    "no-answer": "Write your answer before sending it.",
    "closed": "This question has already been answered, or was withdrawn.",
}


def _stories_dir():
    return current_app.config["STORIES_DIR"]


def _readable_page(story_id):
    """The page `story_id` names, if it is a page of the book the viewer may
    read, else None."""
    if not story_id or not storage.is_valid_story_id(story_id):
        return None
    return next((s for s in readable_stories(visible_stories()) if s.id == story_id), None)


def _own_name():
    """The asker's name as the person asked will see it: the account's
    person with accounts on, else whatever the form says."""
    if current_app.config["ACCOUNTS_ENABLED"] and session.get("person_slug"):
        person = people.get_person(current_people_dir(), session["person_slug"])
        if person:
            return person.name
    return None


def _may_withdraw(question):
    if not current_app.config["ACCOUNTS_ENABLED"]:
        return True
    return session.get("role") == "admin" or (
        question.asker is not None and question.asker == session.get("person_slug")
    )


@bp.route("/questions", methods=["GET", "POST"])
@login_required
def questions_page():
    stories_dir = _stories_dir()
    about = _readable_page(request.values.get("about", ""))
    new_link = None
    asked = None

    if request.method == "POST":
        if request.form.get("about") and about is None:
            # Asked about a page this reader cannot read (or that is no
            # longer a page): say nothing about it, ask nothing.
            flash(_(ERRORS["bad-story"]), "error")
            return redirect(url_for("pages.questions_page"))
        asked_by = _own_name() or request.form.get("asked_by", "")
        try:
            asked, token = questions.ask(
                stories_dir,
                request.form.get("text", ""),
                request.form.get("to", ""),
                asked_by=asked_by,
                about=about.id if about else None,
                asker=session.get("person_slug") if current_app.config["ACCOUNTS_ENABLED"] else None,
            )
        except questions.QuestionError as error:
            flash(_(ERRORS.get(error.reason, ERRORS["no-question"])), "error")
        else:
            new_link = url_for("pages.answer_question", token=token, _external=True)
            about = None

    readable = {s.id: s for s in readable_stories(visible_stories())}
    rows = []
    for q in questions.list_questions(stories_dir):
        page = readable.get(q.about) if q.about else None
        if q.about and page is None:
            # A question about a page this reader cannot see is not theirs
            # to see either: its wording is about that page.
            continue
        rows.append({
            "question": q,
            "status": q.status,
            "about": page,
            "may_withdraw": _may_withdraw(q),
            "answered_story": readable.get(q.story_id) if q.story_id else None,
            "answered_draft": bool(q.story_id) and q.story_id not in readable,
        })
    return render_template(
        "questions.html", rows=rows, about=about, new_link=new_link, asked=asked,
        own_name=_own_name(), authors=settings.book("AUTHORS") or [],
        open_days=questions.OPEN_DAYS,
    )


@bp.route("/questions/<question_id>/withdraw", methods=["POST"])
@login_required
def withdraw_question(question_id):
    question = questions.get(_stories_dir(), question_id)
    if question is None or not _may_withdraw(question):
        abort(404)
    if question.about and _readable_page(question.about) is None:
        abort(404)
    questions.withdraw(_stories_dir(), question_id)
    return redirect(url_for("pages.questions_page"))


@bp.route("/q/<token>", methods=["GET", "POST"])
def answer_question(token):
    """The page the person asked sees. Public on purpose — the token is the
    credential, as a write link's is — and the same "closed" page for a
    token that matches nothing as for a question answered, withdrawn or
    expired, so a link that worked once says nothing more once it doesn't."""
    stories_dir = _stories_dir()
    question = questions.find_open(stories_dir, token)
    if question is None:
        return render_template("question_closed.html"), 404
    about = storage.get_story(stories_dir, question.about) if question.about else None
    if about is not None and (about.draft or about.archived):
        about = None

    if request.method == "POST":
        story_date = None
        raw = (request.form.get("date") or "").strip()
        if raw and about is None:
            try:
                story_date = date.fromisoformat(raw)
            except ValueError:
                story_date = None
        try:
            questions.answer(
                stories_dir, token, request.form.get("answer", ""),
                title=request.form.get("title", ""), story_date=story_date,
                audience=about.audience if about is not None else None,
            )
        except questions.QuestionError as error:
            if error.reason == "closed":
                return render_template("question_closed.html"), 404
            flash(_(ERRORS.get(error.reason, ERRORS["no-answer"])), "error")
        else:
            return render_template("question_thanks.html", question=question)

    return render_template(
        "question_answer.html", question=question, about=about, token=token,
        today=date.today(),
    )

"""Asking the family a question (FEATURES.md F70).

A question is one person in the book asking one person outside it — a
grandparent, an aunt, an old friend — for a memory: *"What was I like at
three?"*, or *"What do you remember about this page?"*. The answer comes
back as a page of the book, written in that person's own words.

The person asked needs no account and no password, and the book does not
need accounts switched on: the question travels as a link (`/q/<token>`)
that opens a page showing the question and a place to write, and works
exactly once. The answer arrives as a **draft**, the same choice F57 made
for the share sheet and for the same reason — a link can be forwarded, and
a book with no way to delete stories must never have a page written into
it by whoever ended up holding one. The asker reads it, and publishes it.

Stored in `<stories>/questions.json`, written through `jsonstore`. The
token is kept only as a SHA-256 hash, as write links keep theirs (see
`write_links.py` on why a fast hash is the right one for a 256-bit random
token); the link itself is shown once, when the question is asked. Lost,
it is withdrawn and asked again. Because the file holds those hashes it is
one of `backup.CREDENTIAL_FILENAMES`: it leaves in an admin's backup only
and is never restored — an open question is live state, and an answered
one already lives on as its page.

Pure functions taking the stories directory explicitly, like the rest of
the data layer.
"""

import hashlib
import json
import logging
import secrets
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional

from . import jsonstore, storage

logger = logging.getLogger(__name__)

QUESTIONS_FILENAME = "questions.json"
TOKEN_BYTES = 32

#: How long a question stays open. Long enough for a letter-writer who
#: gets round to things; short enough that a link forwarded into a family
#: group chat does not stay a way into the book for good.
OPEN_DAYS = 90

MAX_QUESTION_LENGTH = 300
MAX_NAME_LENGTH = 60
MAX_TITLE_LENGTH = 120
MAX_ANSWER_LENGTH = 20000


class QuestionError(ValueError):
    """A question or an answer that cannot be accepted. `reason` is a key,
    not prose, so the route can translate it."""

    def __init__(self, reason: str):
        self.reason = reason
        super().__init__(reason)


@dataclass
class Question:
    id: str  # non-secret: used in the asker's own URLs, never the token
    token_hash: str
    text: str
    to: str  # the name of the person asked, as the asker wrote it
    asked_by: Optional[str]  # the asker's name, shown on the link's page
    asker: Optional[str]  # the asker's person slug with accounts on, else None
    about: Optional[str]  # a story id the question is about (F69), or None
    created_at: datetime
    expires_at: datetime
    answered_at: Optional[datetime] = None
    story_id: Optional[str] = None  # the draft the answer became
    withdrawn: bool = False

    @property
    def status(self) -> str:
        """`answered`, `withdrawn`, `expired` or `open` — in that order of
        precedence, so an answered question stays answered after it would
        have expired."""
        if self.answered_at:
            return "answered"
        if self.withdrawn:
            return "withdrawn"
        if datetime.now() > self.expires_at:
            return "expired"
        return "open"


def _path(stories_dir) -> Path:
    return Path(stories_dir) / QUESTIONS_FILENAME


def _hash(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def _dt(value) -> Optional[datetime]:
    if isinstance(value, str):
        try:
            return datetime.fromisoformat(value)
        except ValueError:
            return None
    return None


def _from_dict(data) -> Optional[Question]:
    if not isinstance(data, dict):
        return None
    created = _dt(data.get("created_at"))
    expires = _dt(data.get("expires_at"))
    text = data.get("text")
    to = data.get("to")
    if not (isinstance(data.get("id"), str) and isinstance(data.get("token_hash"), str)
            and isinstance(text, str) and isinstance(to, str) and created and expires):
        return None
    about = data.get("about")
    story_id = data.get("story_id")
    return Question(
        id=data["id"],
        token_hash=data["token_hash"],
        text=text,
        to=to,
        asked_by=data.get("asked_by") if isinstance(data.get("asked_by"), str) else None,
        asker=data.get("asker") if isinstance(data.get("asker"), str) else None,
        about=about if isinstance(about, str) and storage.is_valid_story_id(about) else None,
        created_at=created,
        expires_at=expires,
        answered_at=_dt(data.get("answered_at")),
        story_id=story_id if isinstance(story_id, str) and storage.is_valid_story_id(story_id)
        else None,
        withdrawn=data.get("withdrawn") is True,
    )


def list_questions(stories_dir) -> list[Question]:
    """Every question ever asked in this book, newest first. Tolerant of a
    missing or malformed file, and of malformed entries in it."""
    path = _path(stories_dir)
    if not path.is_file():
        return []
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        logger.warning("Failed to load %s", QUESTIONS_FILENAME, exc_info=True)
        return []
    if not isinstance(raw, list):
        return []
    found = [q for q in (_from_dict(d) for d in raw) if q]
    found.sort(key=lambda q: q.created_at, reverse=True)
    return found


def _save(stories_dir, found: list[Question]) -> None:
    jsonstore.write_json(_path(stories_dir), [
        {
            "id": q.id,
            "token_hash": q.token_hash,
            "text": q.text,
            "to": q.to,
            "asked_by": q.asked_by,
            "asker": q.asker,
            "about": q.about,
            "created_at": q.created_at.isoformat(),
            "expires_at": q.expires_at.isoformat(),
            "answered_at": q.answered_at.isoformat() if q.answered_at else None,
            "story_id": q.story_id,
            "withdrawn": q.withdrawn,
        }
        for q in found
    ])


def _clean(value, limit: int) -> str:
    return " ".join(str(value or "").split())[:limit]


def ask(stories_dir, text: str, to: str, asked_by: Optional[str] = None,
        about: Optional[str] = None, asker: Optional[str] = None) -> tuple[Question, str]:
    """Ask a question. Returns (question, raw_token) — the token exists only
    here, at creation; only its hash is stored."""
    text = _clean(text, MAX_QUESTION_LENGTH)
    to = _clean(to, MAX_NAME_LENGTH)
    if not text:
        raise QuestionError("no-question")
    if not to:
        raise QuestionError("no-name")
    if about is not None and not storage.is_valid_story_id(about):
        raise QuestionError("bad-story")
    token = secrets.token_urlsafe(TOKEN_BYTES)
    now = datetime.now()
    question = Question(
        id=secrets.token_hex(8),
        token_hash=_hash(token),
        text=text,
        to=to,
        asked_by=_clean(asked_by, MAX_NAME_LENGTH) or None,
        asker=asker or None,
        about=about,
        created_at=now,
        expires_at=now + timedelta(days=OPEN_DAYS),
    )
    found = list_questions(stories_dir)
    found.append(question)
    _save(stories_dir, found)
    return question, token


def find_open(stories_dir, token: str) -> Optional[Question]:
    """The open question a link's token belongs to, or None — for a token
    that matches nothing, or a question answered, withdrawn or expired.
    The four are not told apart to whoever holds the link."""
    if not token or len(token) > 200:
        return None
    wanted = _hash(token)
    for q in list_questions(stories_dir):
        if secrets.compare_digest(q.token_hash, wanted):
            return q if q.status == "open" else None
    return None


def get(stories_dir, question_id: str) -> Optional[Question]:
    for q in list_questions(stories_dir):
        if q.id == question_id:
            return q
    return None


def withdraw(stories_dir, question_id: str) -> None:
    found = list_questions(stories_dir)
    match = next((q for q in found if q.id == question_id), None)
    if match is None:
        raise FileNotFoundError(question_id)
    if match.answered_at is None:
        match.withdrawn = True
        _save(stories_dir, found)


def answer(stories_dir, token: str, body: str, title: str = "",
           story_date=None, audience: Optional[list] = None) -> str:
    """Turn an answer into a draft page and close the question. Returns the
    new story's id.

    The answer is written by someone who is not an account holder, so it is
    treated the way a write link's story is: raw `<`/`>` neutralized (the
    markdown renderer passes HTML through), and the length capped. Dated
    the day the page it is about is dated, when it is about one — the
    memory is of that day — else `story_date`, else today. Kept to
    `audience`, which the route sets to the page's own when there is one.
    """
    question = find_open(stories_dir, token)
    if question is None:
        raise QuestionError("closed")
    body = str(body or "").strip()[:MAX_ANSWER_LENGTH]
    if not body:
        raise QuestionError("no-answer")
    body = body.replace("<", "&lt;").replace(">", "&gt;")
    # The title is escaped wherever it is rendered, like every title; only
    # the body goes through the markdown renderer and needs neutralizing.
    title = _clean(title, MAX_TITLE_LENGTH) or _clean(question.text, MAX_TITLE_LENGTH)

    about = None
    if question.about:
        about = storage.get_story(stories_dir, question.about)
    if about is not None:
        story_date = about.date
    if story_date is None:
        story_date = datetime.now().date()

    # Above the answer, the question it answers, in the asker's words —
    # read years later, an answer without its question is half a page.
    asked = f"*{question.asked_by}:* " if question.asked_by else ""
    quoted = question.text.replace("<", "&lt;").replace(">", "&gt;")
    markdown = f"> {asked}{quoted}\n\n{body}"

    story_id = storage.create_story(
        stories_dir, title, story_date, markdown, author=question.to, draft=True,
        audience=audience or None, answers=about.id if about is not None else None,
    )
    found = list_questions(stories_dir)
    for q in found:
        if q.id == question.id:
            q.answered_at = datetime.now()
            q.story_id = story_id
    _save(stories_dir, found)
    return story_id


def waiting_drafts(stories_dir) -> list[Question]:
    """Answered questions whose page is still a draft — what the asker has
    to read and publish. Newest answer first."""
    result = []
    for q in list_questions(stories_dir):
        if not q.story_id:
            continue
        story = storage.get_story(stories_dir, q.story_id)
        if story is not None and story.draft and not story.archived:
            result.append(q)
    result.sort(key=lambda q: q.answered_at or q.created_at, reverse=True)
    return result

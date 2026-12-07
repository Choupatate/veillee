"""All filesystem read/write for stories lives here.

Every function takes the stories root directory as its first argument (no
hidden global state), which keeps this module pure and easy to test against a
tmp directory.

Five jobs, banner-separated below: validating the strings that become
paths, reading a folder into a `Story`, writing one back, the `.versions/`
snapshots, and media. Two things that used to be here are not any more —
the backup format is `backup.py`, and the pure date maths over a list of
stories (`on_this_day`, `growth_photos`, `readable_stories`) is
`timeline.py`. Both left because they needed to know about settings,
themes or nothing-at-all, and neither is filesystem read/write for
stories. **If something new here does not read or write a story folder, it
probably belongs beside them rather than in this file** — it is the module
with the highest fan-in in the app, and everything added to it is added to
everyone's mental load.
"""

import logging
import os
import re
import shutil
import unicodedata
from dataclasses import dataclass
from datetime import date as date_cls
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional

import frontmatter
from PIL import Image, ImageOps
from pillow_heif import register_heif_opener

register_heif_opener()

logger = logging.getLogger(__name__)

STORY_ID_RE = re.compile(r"^[a-z0-9-]+$")
FILENAME_RE = re.compile(r"^[a-z0-9._-]+$")
VERSION_ID_RE = re.compile(r"^\d{8}T\d{6}\d{6}$")
MEMO_RE = re.compile(r"^memo-(\d{3})\.(webm|m4a|mp3|ogg)$")
# F74: what a phone or camera may hand over. Whatever it is, the book keeps
# an MP4 of it (video.py converts it); this list only says what is worth
# trying to convert.
VIDEO_ALLOWED_EXTENSIONS = ("mp4", "mov", "m4v", "webm", "mkv", "3gp", "avi")
VIDEO_RE = re.compile(r"^video-(\d{3})\.mp4$")
# Where an uploaded video waits, as uploaded, until its MP4 exists. Inside
# the story folder on purpose: it travels in a backup, and a server that
# restarts mid-conversion finds it again (video.resume_pending).
VIDEO_INCOMING_DIR = ".incoming"
_INCOMING_RE = re.compile(r"^video-(\d{3})\.([a-z0-9]+)(\.failed)?$")

MAX_IMAGE_EDGE = 2000
THUMB_MAX_EDGE = 320
JPEG_QUALITY = 85
VERSIONS_DIRNAME = ".versions"
PEOPLE_DIRNAME = "people"
MAX_VERSIONS = 20
MEMO_ALLOWED_EXTENSIONS = ("webm", "m4a", "mp3", "ogg")

class InvalidStoryId(ValueError):
    pass


class InvalidVersionId(ValueError):
    pass


@dataclass
class Memo:
    filename: str
    transcript: Optional[str] = None


@dataclass
class Story:
    id: str
    title: str
    date: date_cls
    created: datetime
    updated: datetime
    cover: Optional[str] = None
    author: Optional[str] = None
    draft: bool = False
    unlock: Optional[date_cls] = None
    archived: bool = False
    kind: str = "story"
    body: Optional[str] = None
    people: list = None
    tags: list = None
    sources: list = None
    milestone: Optional[str] = None
    audience: list = None  # group slugs; empty means everyone (F40)
    # When the story stopped being a draft (F67) — what "new since your last
    # visit" measures, since `created` is when a draft was started and
    # `date` is the day the memory is about. None on a draft, and on a
    # story written before F67 existed (callers fall back to `created`).
    published: Optional[datetime] = None
    # The story this one answers (F69): another voice's memory of the same
    # thing. Set once at creation and carried over, like `kind`.
    answers: Optional[str] = None

    def __post_init__(self):
        if self.people is None:
            self.people = []
        if self.tags is None:
            self.tags = []
        if self.sources is None:
            self.sources = []
        if self.audience is None:
            self.audience = []


# --- names and paths: what may become a filename ------------------------------


def is_valid_story_id(story_id: str) -> bool:
    return bool(story_id) and ".." not in story_id and bool(STORY_ID_RE.match(story_id))


def is_valid_filename(filename: str) -> bool:
    return bool(filename) and ".." not in filename and bool(FILENAME_RE.match(filename))


def thumb_filename(filename: str) -> str:
    """The small-thumbnail sibling of an image filename, e.g.
    "photo-003.jpg" -> "photo-003.thumb.jpg" (see `save_image_to`)."""
    name, ext = filename.rsplit(".", 1)
    return f"{name}.thumb.{ext}"


def original_filename_from_thumb(filename: str) -> Optional[str]:
    """Inverse of `thumb_filename`, for the `_serve_media` fallback that
    serves the full-size photo when a thumbnail hasn't been generated for it
    (photos uploaded before thumbnails existed). None if `filename` isn't a
    thumb-shaped name."""
    if ".thumb." not in filename:
        return None
    return filename.replace(".thumb.", ".", 1)


def is_valid_version_id(version_id: str) -> bool:
    return bool(version_id) and bool(VERSION_ID_RE.match(version_id))


def slugify(title: str, max_len: int = 60) -> str:
    normalized = unicodedata.normalize("NFKD", title)
    ascii_only = normalized.encode("ascii", "ignore").decode("ascii")
    slug = re.sub(r"[^a-z0-9]+", "-", ascii_only.lower()).strip("-")
    slug = re.sub(r"-{2,}", "-", slug)
    return (slug or "untitled")[:max_len].strip("-") or "untitled"


def _story_dir(stories_dir: Path, story_id: str) -> Path:
    if not is_valid_story_id(story_id):
        raise InvalidStoryId(story_id)
    return Path(stories_dir) / story_id


def people_dir(stories_dir) -> Path:
    """The "cast of the book" (FEATURES.md F14) lives in a fixed
    subdirectory of the stories root, same as every other story folder."""
    return Path(stories_dir) / PEOPLE_DIRNAME


# --- reading: frontmatter in, Story out ---------------------------------------


def _parse_post(story_id: str, post: frontmatter.Post, include_body: bool) -> Story:
    metadata = post.metadata
    title = metadata["title"]
    story_date = metadata["date"]
    if isinstance(story_date, str):
        story_date = date_cls.fromisoformat(story_date)
    elif isinstance(story_date, datetime):
        story_date = story_date.date()
    created = metadata.get("created")
    if isinstance(created, str):
        created = datetime.fromisoformat(created)
    updated = metadata.get("updated")
    if isinstance(updated, str):
        updated = datetime.fromisoformat(updated)
    published = _parse_datetime(metadata.get("published"))
    return Story(
        id=story_id,
        title=title,
        date=story_date,
        created=created,
        updated=updated,
        cover=metadata.get("cover"),
        author=metadata.get("author"),
        draft=metadata.get("draft") is True,
        unlock=_parse_unlock(metadata.get("unlock")),
        archived=metadata.get("archived") is True,
        kind="instant" if metadata.get("kind") == "instant" else "story",
        body=post.content if include_body else None,
        people=parse_string_list(metadata.get("people")),
        tags=parse_string_list(metadata.get("tags"), max_items=MAX_TAGS, max_length=MAX_TAG_LENGTH),
        sources=_parse_sources(metadata.get("sources")),
        milestone=_parse_milestone(metadata.get("milestone")),
        audience=parse_string_list(metadata.get("audience")),
        published=None if metadata.get("draft") is True else published,
        answers=_parse_answers(metadata.get("answers"), story_id),
    )


def _parse_answers(value, own_id: str) -> Optional[str]:
    """Tolerant parsing of `answers` (F69): a story id, or None. A value
    that is not a valid id — or names the story itself — is dropped rather
    than raised (files outlive edits)."""
    if not isinstance(value, str):
        return None
    value = value.strip()
    if not is_valid_story_id(value) or value == own_id:
        return None
    return value


def _parse_datetime(value) -> Optional[datetime]:
    """Tolerant parsing of an optional timestamp field: a hand-edited or
    malformed value is treated as absent rather than raised."""
    if isinstance(value, datetime):
        return value
    if isinstance(value, str):
        try:
            return datetime.fromisoformat(value)
        except ValueError:
            return None
    return None


MAX_TAGS = 20
MAX_TAG_LENGTH = 40
MAX_MILESTONE_LENGTH = 80


def _parse_milestone(value) -> Optional[str]:
    """Tolerant parsing of the optional `milestone` frontmatter field
    (FEATURES.md F28) — a short free-text label like "First steps".
    Anything that isn't a non-empty string is dropped rather than raised
    (files outlive edits)."""
    if not isinstance(value, str):
        return None
    value = value.strip()[:MAX_MILESTONE_LENGTH]
    return value or None


def parse_string_list(value, max_items=None, max_length=None) -> list:
    """Tolerant parsing of a list-of-strings field (`people`, `tags`,
    `audience` in frontmatter; a group's `members` in groups.json):
    anything that isn't a list of non-empty strings is dropped rather than
    raised (files outlive edits), duplicates are removed. Public because
    `groups.py` parses the same shape out of its own file."""
    if not isinstance(value, list):
        return []
    result = []
    for v in value:
        if not isinstance(v, str):
            continue
        v = v.strip()
        if not v:
            continue
        if max_length:
            v = v[:max_length]
        if v not in result:
            result.append(v)
    if max_items:
        result = result[:max_items]
    return result


def _parse_sources(value) -> list:
    """Tolerant parsing of a frontmatter `sources` field: a list of
    `{"url": ..., "note": ...}` dicts. Malformed entries (missing/blank
    url) are dropped rather than raised (files outlive edits)."""
    if not isinstance(value, list):
        return []
    result = []
    for v in value:
        if not isinstance(v, dict):
            continue
        url = v.get("url")
        if not isinstance(url, str) or not url.strip():
            continue
        note = v.get("note")
        result.append({
            "url": url.strip(),
            "note": note.strip() if isinstance(note, str) else "",
        })
    return result


def _parse_unlock(value) -> Optional[date_cls]:
    """Tolerantly parse the optional `unlock` frontmatter field. Bad values
    are treated as absent rather than crashing the story (same philosophy as
    unknown authors: files outlive config/typos)."""
    if isinstance(value, date_cls) and not isinstance(value, datetime):
        return value
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, str):
        try:
            return date_cls.fromisoformat(value)
        except ValueError:
            return None
    return None


def list_stories(stories_dir) -> list[Story]:
    """All stories, frontmatter only (bodies not parsed), sorted by date ascending.

    Malformed story folders are skipped with a logged warning rather than
    crashing the whole timeline.
    """
    stories_dir = Path(stories_dir)
    stories = []
    if not stories_dir.is_dir():
        return stories

    for entry in stories_dir.iterdir():
        if not entry.is_dir():
            continue
        if entry.name == PEOPLE_DIRNAME:
            # FEATURES.md F14: people live in their own subtree, sorted
            # separately via app/people.py — silently not a story.
            continue
        if not is_valid_story_id(entry.name):
            continue
        index_path = entry / "index.md"
        if not index_path.is_file():
            continue
        try:
            post = frontmatter.load(index_path)
            story = _parse_post(entry.name, post, include_body=False)
        except Exception:
            logger.warning("Skipping malformed story folder: %s", entry.name, exc_info=True)
            continue
        stories.append(story)

    stories.sort(key=lambda s: (s.date, s.created or datetime.min))
    return stories


def get_story(stories_dir, story_id: str) -> Optional[Story]:
    """Full story including raw markdown body. None if missing/invalid/malformed."""
    if not is_valid_story_id(story_id):
        return None
    index_path = Path(stories_dir) / story_id / "index.md"
    if not index_path.is_file():
        return None
    try:
        post = frontmatter.load(index_path)
        return _parse_post(story_id, post, include_body=True)
    except Exception:
        logger.warning("Failed to load story: %s", story_id, exc_info=True)
        return None


# --- writing: Story out, frontmatter in ---------------------------------------


def _write_index(stories_dir, story_id: str, title: str, story_date: date_cls,
                  created: datetime, updated: datetime, cover: Optional[str], body: str,
                  author: Optional[str] = None, draft: bool = False,
                  unlock: Optional[date_cls] = None, archived: bool = False,
                  kind: str = "story", people: Optional[list] = None,
                  tags: Optional[list] = None, sources: Optional[list] = None,
                  milestone: Optional[str] = None, audience: Optional[list] = None,
                  published: Optional[datetime] = None,
                  answers: Optional[str] = None) -> None:
    post = frontmatter.Post(body)
    post["title"] = title
    post["date"] = story_date.isoformat()
    post["created"] = created.isoformat()
    post["updated"] = updated.isoformat()
    if published and not draft:
        post["published"] = published.isoformat()
    if cover:
        post["cover"] = cover
    if author:
        post["author"] = author
    if draft:
        post["draft"] = True
    if unlock:
        post["unlock"] = unlock.isoformat()
    if archived:
        post["archived"] = True
    if kind == "instant":
        post["kind"] = "instant"
    if people:
        post["people"] = people
    if tags:
        post["tags"] = tags
    if sources:
        post["sources"] = sources
    if milestone:
        post["milestone"] = milestone
    if audience:
        post["audience"] = audience
    if answers:
        post["answers"] = answers
    index_path = Path(stories_dir) / story_id / "index.md"
    tmp_path = index_path.with_suffix(".md.tmp")
    tmp_path.write_text(frontmatter.dumps(post) + "\n", encoding="utf-8")
    os.replace(tmp_path, index_path)


def create_story(stories_dir, title: str, story_date: date_cls, body: str = "",
                  author: Optional[str] = None, draft: bool = False,
                  unlock: Optional[date_cls] = None, archived: bool = False,
                  kind: str = "story", people: Optional[list] = None,
                  tags: Optional[list] = None, sources: Optional[list] = None,
                  milestone: Optional[str] = None, audience: Optional[list] = None,
                  answers: Optional[str] = None) -> str:
    """Create a new story folder, returning its story_id (the folder name).

    On slug collision, append -2, -3, ... to the slug. `kind` and `answers`
    are set once here and never change afterwards (see save_story).
    """
    stories_dir = Path(stories_dir)
    slug = slugify(title)
    base_id = f"{story_date.isoformat()}-{slug}"
    story_id = base_id
    suffix = 1
    while (stories_dir / story_id).exists():
        suffix += 1
        story_id = f"{base_id}-{suffix}"

    story_path = stories_dir / story_id
    story_path.mkdir(parents=True)
    now = datetime.now()
    _write_index(stories_dir, story_id, title, story_date, now, now, None, body, author=author,
                 draft=draft, unlock=unlock, archived=archived, kind=kind,
                 people=people, tags=tags, sources=sources, milestone=milestone,
                 audience=audience, published=None if draft else now, answers=answers)
    return story_id


def save_story(stories_dir, story_id: str, title: str, story_date: date_cls,
               body: str, cover: Optional[str] = None, author: Optional[str] = None,
               draft: bool = False, unlock: Optional[date_cls] = None,
               archived: bool = False, people: Optional[list] = None,
               tags: Optional[list] = None, sources: Optional[list] = None,
               milestone: Optional[str] = None, audience: Optional[list] = None) -> None:
    """Update an existing story's content in place. The story_id never changes.

    `cover`/`author`/`people`/`tags`/`sources`/`milestone`/`audience` of
    None means "leave unchanged"; an empty value clears the field
    (frontmatter key is omitted for falsy values). `audience` in
    particular must be carried over rather than defaulted, or any caller
    that forgets it silently un-scopes a story (FEATURES.md F40). `draft`/`unlock`/`archived` are always set
    wholesale from the given value (their editor controls are always
    present on the form, so there is nothing to "leave unchanged"). `kind`
    is not a parameter here at all — it is set once at creation and always
    carried over from the existing story. The content about to be
    overwritten is snapshotted into `.versions/` first (see
    `list_versions`/`restore_version`), so an accidental bad edit or
    overwrite is never unrecoverable.
    """
    if not is_valid_story_id(story_id):
        raise InvalidStoryId(story_id)
    existing = get_story(stories_dir, story_id)
    if existing is None:
        raise FileNotFoundError(story_id)
    _snapshot_version(stories_dir, story_id)
    now = datetime.now()
    created = existing.created or now
    # F67: a story is published the moment it stops being a draft, and keeps
    # that moment through every later edit — fixing a typo does not make a
    # page new again. A story from before F67 is taken to have been
    # published when it was created.
    if draft:
        published = None
    elif existing.draft:
        published = now
    else:
        published = existing.published or created
    if cover is None:
        cover = existing.cover
    if author is None:
        author = existing.author
    if people is None:
        people = existing.people
    if tags is None:
        tags = existing.tags
    if sources is None:
        sources = existing.sources
    if milestone is None:
        milestone = existing.milestone
    if audience is None:
        audience = existing.audience
    _write_index(stories_dir, story_id, title, story_date, created, now, cover, body,
                 author=author, draft=draft, unlock=unlock, archived=archived,
                 kind=existing.kind, people=people, tags=tags, sources=sources,
                 milestone=milestone, audience=audience, published=published,
                 answers=existing.answers)


# --- .versions/: every save keeps the one before it ---------------------------


def _versions_dir(stories_dir, story_id: str) -> Path:
    return _story_dir(stories_dir, story_id) / VERSIONS_DIRNAME


def _snapshot_version(stories_dir, story_id: str) -> None:
    """Copy the current index.md into `.versions/` before a save overwrites
    it. Silently does nothing if there's no index.md yet (first save)."""
    story_path = _story_dir(stories_dir, story_id)
    index_path = story_path / "index.md"
    if not index_path.is_file():
        return
    versions_dir = story_path / VERSIONS_DIRNAME
    versions_dir.mkdir(exist_ok=True)
    version_id = datetime.now().strftime("%Y%m%dT%H%M%S%f")
    dest = versions_dir / f"{version_id}.md"
    if dest.exists():
        return
    shutil.copyfile(index_path, dest)
    _prune_versions(versions_dir)


def _prune_versions(versions_dir: Path) -> None:
    files = sorted(versions_dir.glob("*.md"))
    for f in files[: max(0, len(files) - MAX_VERSIONS)]:
        f.unlink()


def list_versions(stories_dir, story_id: str) -> list[dict]:
    """Metadata for a story's saved-over versions, newest first."""
    versions_dir = _versions_dir(stories_dir, story_id)
    if not versions_dir.is_dir():
        return []
    result = []
    for f in versions_dir.glob("*.md"):
        version_id = f.stem
        if not is_valid_version_id(version_id):
            continue
        try:
            post = frontmatter.load(f)
            title = post.metadata.get("title") or "Untitled"
        except Exception:
            title = "Untitled"
        result.append({
            "id": version_id,
            "title": title,
            "saved_at": datetime.strptime(version_id, "%Y%m%dT%H%M%S%f"),
        })
    result.sort(key=lambda v: v["id"], reverse=True)
    return result


def restore_version(stories_dir, story_id: str, version_id: str) -> None:
    """Overwrite the current story with an earlier saved-over version.

    Goes through `save_story` so the current (about-to-be-replaced) content
    is itself snapshotted first — restoring never discards anything.

    Every field is rebuilt explicitly from the snapshot — except
    `audience` (FEATURES.md F40), which is deliberately left alone and
    therefore carried over from the story as it stands now.

    That asymmetry is the point: restoring is about getting old *words*
    back, while a story's audience is a standing decision about who may
    read it today. Restoring faithfully would mean pulling up a version
    from before a story was scoped quietly republishes it to the whole
    family — a leak nobody performed and nobody would see. Widening a
    story's audience stays something you do on purpose, in the editor.
    `tests/test_groups.py` pins this.
    """
    if not is_valid_version_id(version_id):
        raise InvalidVersionId(version_id)
    version_path = _versions_dir(stories_dir, story_id) / f"{version_id}.md"
    if not version_path.is_file():
        raise FileNotFoundError(version_id)
    post = frontmatter.load(version_path)
    old = _parse_post(story_id, post, include_body=True)
    save_story(
        stories_dir, story_id, old.title, old.date, old.body or "",
        cover=old.cover or "", author=old.author or "",
        draft=old.draft, unlock=old.unlock, archived=old.archived,
        people=old.people or [], tags=old.tags or [], sources=old.sources or [],
        milestone=old.milestone or "",
        # audience deliberately omitted -> save_story carries the current
        # one over. See the docstring above.
    )


# --- media: photos re-encoded through Pillow, memos by extension --------------


def _next_photo_number(dir_path: Path) -> int:
    max_n = 0
    for f in dir_path.glob("photo-*"):
        m = re.match(r"photo-(\d+)\.", f.name)
        if m:
            max_n = max(max_n, int(m.group(1)))
    return max_n + 1


def save_image_to(dir_path: Path, file_storage) -> str:
    """Re-encode an uploaded image with Pillow and store it in `dir_path`,
    alongside a small `.thumb.` sibling (see `thumb_filename`) for the
    avatar-sized contexts (timeline, family lists) that don't need the
    full-size photo.

    Returns the new filename (photo-NNN.<ext>). Never deletes existing
    images. Shared by stories and people (FEATURES.md F14) so resize/EXIF/
    naming behavior is identical either way.
    """
    image = Image.open(file_storage.stream)
    is_png = (image.format or "").upper() == "PNG"
    image = ImageOps.exif_transpose(image)
    number = _next_photo_number(dir_path)
    image.thumbnail((MAX_IMAGE_EDGE, MAX_IMAGE_EDGE))

    thumb = image.copy()
    thumb.thumbnail((THUMB_MAX_EDGE, THUMB_MAX_EDGE))

    if is_png:
        filename = f"photo-{number:03d}.png"
        image.save(dir_path / filename, format="PNG")
        thumb.save(dir_path / thumb_filename(filename), format="PNG")
    else:
        filename = f"photo-{number:03d}.jpg"
        image.convert("RGB").save(dir_path / filename, format="JPEG", quality=JPEG_QUALITY)
        thumb.convert("RGB").save(
            dir_path / thumb_filename(filename), format="JPEG", quality=JPEG_QUALITY
        )

    return filename


#: EXIF tags for when a photo was taken (F66), most trustworthy first. Not
#: 0x0132 DateTime: that one is when the file was last written, which an
#: editing app or a messaging app's re-save will happily make "today".
_EXIF_IFD = 0x8769
_EXIF_TAKEN_TAGS = (0x9003, 0x9004)  # DateTimeOriginal, DateTimeDigitized
#: A camera whose clock was never set says 1970 or 1980; nothing happened
#: on those days as far as the book is concerned.
_DEAD_CLOCK_YEARS = {1970, 1980}


def parse_exif_date(text, today: date_cls | None = None) -> date_cls | None:
    """`"2023:06:18 14:02:11"` → `date(2023, 6, 18)`, or None for anything a
    family should not see a story dated by: not a date, before 1900, a dead
    clock's default, or later than tomorrow (a day's grace for a camera a
    time zone ahead). The same rules as `photo-date.js`'s `parseExifDate`."""
    m = re.match(r"^(\d{4})[:\-](\d{2})[:\-](\d{2})", str(text or "").strip())
    if not m:
        return None
    try:
        taken = date_cls(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    except ValueError:
        return None
    if taken.year < 1900 or taken.year in _DEAD_CLOCK_YEARS:
        return None
    limit = (today or date_cls.today()) + timedelta(days=1)
    if taken > limit:
        return None
    return taken


def photo_taken_on(file_storage, today: date_cls | None = None) -> date_cls | None:
    """The day an uploaded photo was taken, from its EXIF, or None (F66).

    Reads the upload's stream and rewinds it, so the same `file_storage`
    can be handed to `save_image` afterwards. Never raises: a photo whose
    date cannot be read is still a photo. The browser does the same
    reading in `photo-date.js` for uploads it makes itself; this is for
    the ones that arrive without the editor in between (the share sheet).
    """
    stream = file_storage.stream
    try:
        start = stream.tell()
    except (AttributeError, OSError):
        start = 0
    try:
        with Image.open(stream) as image:
            exif = image.getexif()
            sub = exif.get_ifd(_EXIF_IFD)
            for tag in _EXIF_TAKEN_TAGS:
                taken = parse_exif_date(sub.get(tag), today)
                if taken:
                    return taken
    except Exception:
        return None
    finally:
        try:
            stream.seek(start)
        except (AttributeError, OSError):
            pass
    return None


def save_image(stories_dir, story_id: str, file_storage) -> str:
    """Re-encode an uploaded image and store it in a story's folder."""
    story_path = _story_dir(stories_dir, story_id)
    if not story_path.is_dir():
        raise FileNotFoundError(story_id)
    return save_image_to(story_path, file_storage)


def _next_memo_number(story_path: Path) -> int:
    max_n = 0
    for f in story_path.glob("memo-*"):
        m = MEMO_RE.match(f.name)
        if m:
            max_n = max(max_n, int(m.group(1)))
    return max_n + 1


def list_memos(story_dir) -> list["Memo"]:
    """Voice memos in a story folder, sorted by filename (FEATURES.md F12).

    No frontmatter involved — memos are discovered purely from filenames
    matching `memo-NNN.<ext>`. An optional same-stem `.txt` sidecar is read
    as the transcript; the app only ever reads sidecars, never writes them.
    """
    story_dir = Path(story_dir)
    memos = []
    if not story_dir.is_dir():
        return memos
    for f in sorted(story_dir.iterdir()):
        if not f.is_file() or not MEMO_RE.match(f.name):
            continue
        sidecar = f.with_suffix(".txt")
        transcript = None
        if sidecar.is_file():
            try:
                transcript = sidecar.read_text(encoding="utf-8").strip() or None
            except OSError:
                transcript = None
        memos.append(Memo(filename=f.name, transcript=transcript))
    return memos


def save_memo(stories_dir, story_id: str, file_storage) -> str:
    """Store an uploaded voice memo as the next memo-NNN.<ext> in the story
    folder. The extension is taken from the uploaded filename (the recorder
    names its blob after its own mimetype) and must be one of
    MEMO_ALLOWED_EXTENSIONS, else ValueError.
    """
    story_path = _story_dir(stories_dir, story_id)
    if not story_path.is_dir():
        raise FileNotFoundError(story_id)

    original = file_storage.filename or ""
    ext = original.rsplit(".", 1)[-1].lower() if "." in original else ""
    if ext not in MEMO_ALLOWED_EXTENSIONS:
        raise ValueError("Unsupported audio format.")

    number = _next_memo_number(story_path)
    filename = f"memo-{number:03d}.{ext}"
    file_storage.save(story_path / filename)
    return filename


def _video_numbers(story_path: Path) -> set:
    numbers = set()
    for path in story_path.glob("video-*"):
        m = re.match(r"^video-(\d{3})\.", path.name)
        if m:
            numbers.add(int(m.group(1)))
    incoming = story_path / VIDEO_INCOMING_DIR
    if incoming.is_dir():
        for path in incoming.iterdir():
            m = _INCOMING_RE.match(path.name)
            if m:
                numbers.add(int(m.group(1)))
    return numbers


def save_video_upload(stories_dir, story_id: str, file_storage) -> tuple[str, str]:
    """Keep an uploaded video, as uploaded, in the story's `.incoming/`
    folder until it is converted (FEATURES.md F74). Returns (the MP4
    filename the story will refer to, the incoming filename to convert).

    The number is reserved with O_EXCL, so two uploads at once cannot both
    become video-001, and a number once used — converted, waiting or failed
    — is never handed out again, which is what lets the MP4 be cached.
    """
    story_path = _story_dir(stories_dir, story_id)
    if not story_path.is_dir():
        raise FileNotFoundError(story_id)
    original = file_storage.filename or ""
    ext = original.rsplit(".", 1)[-1].lower() if "." in original else ""
    if ext not in VIDEO_ALLOWED_EXTENSIONS:
        raise ValueError("Unsupported video format.")
    incoming = story_path / VIDEO_INCOMING_DIR
    incoming.mkdir(exist_ok=True)
    number = max(_video_numbers(story_path), default=0) + 1
    while True:
        if number > 999:
            raise ValueError("This story has no room for another video.")
        name = f"video-{number:03d}.{ext}"
        try:
            fd = os.open(incoming / name, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o644)
        except FileExistsError:
            number += 1
            continue
        os.close(fd)
        break
    try:
        file_storage.save(incoming / name)
    except Exception:
        (incoming / name).unlink(missing_ok=True)
        raise
    return f"video-{number:03d}.mp4", name


def video_status(stories_dir, story_id: str, filename: str):
    """"ready", "converting", "failed" or None for a story's video-NNN.mp4."""
    if not VIDEO_RE.match(filename or ""):
        return None
    story_path = _story_dir(stories_dir, story_id)
    if (story_path / filename).is_file():
        return "ready"
    stem = filename[:-len(".mp4")]
    incoming = story_path / VIDEO_INCOMING_DIR
    if incoming.is_dir():
        for path in incoming.iterdir():
            m = _INCOMING_RE.match(path.name)
            if m and path.name.startswith(stem + "."):
                return "failed" if m.group(3) else "converting"
    return None


def pending_videos(stories_dir) -> list[tuple[str, str]]:
    """Every (story_id, incoming filename) still waiting to be converted —
    what a restarted server picks back up."""
    found = []
    for incoming in sorted(Path(stories_dir).glob(f"*/{VIDEO_INCOMING_DIR}")):
        story_id = incoming.parent.name
        if not is_valid_story_id(story_id):
            continue
        for path in sorted(incoming.iterdir()):
            m = _INCOMING_RE.match(path.name)
            if m and not m.group(3):
                found.append((story_id, path.name))
    return found


def finish_video(stories_dir, story_id: str, incoming_name: str, transcode) -> bool:
    """Convert one waiting video with `transcode(src, mp4_path, poster_path)`
    and file the result as video-NNN.mp4 plus its video-NNN.jpg poster.

    The original is deleted only once the MP4 is in place. If conversion
    fails it is kept, renamed `.failed`, so a video the server could not
    read is never lost — it is still in the folder, and in every backup.
    """
    m = _INCOMING_RE.match(incoming_name or "")
    if not m or m.group(3) or not is_valid_story_id(story_id):
        return False
    story_path = _story_dir(stories_dir, story_id)
    src = story_path / VIDEO_INCOMING_DIR / incoming_name
    if not src.is_file():
        return False
    stem = f"video-{m.group(1)}"
    try:
        transcode(src, story_path / f"{stem}.mp4", story_path / f"{stem}.jpg")
    except Exception:
        src.rename(src.with_name(src.name + ".failed"))
        return False
    src.unlink()
    return True


def delete_memo(stories_dir, story_id: str, filename: str) -> bool:
    """Remove a voice memo and its transcript sidecar if present.

    Returns False (caller should 404) when the filename doesn't match the
    memo pattern or doesn't exist on disk. This is the one deletion the app
    supports, and it stays memo-scoped.
    """
    story_path = _story_dir(stories_dir, story_id)
    if not MEMO_RE.match(filename):
        return False
    memo_path = story_path / filename
    if not memo_path.is_file():
        return False
    memo_path.unlink()
    sidecar = memo_path.with_suffix(".txt")
    if sidecar.is_file():
        sidecar.unlink()
    return True

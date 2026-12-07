"""Reading a list of stories as a timeline (F5, F28, F29, F30, F58, F64, F67, F72).

Pure functions over `list[storage.Story]` and a date — no filesystem, no
Flask, nothing to set up to test. They lived in `storage.py`, whose own
docstring says it is "all filesystem read/write for stories" and whose
CLAUDE.md entry had to add "also home to several small pure date-math
helpers": a hedge is usually a file boundary asking to be drawn.

What these decide is *which pages of the book you are shown*:
`readable_stories` is the canonical set (published, unsealed, unarchived,
date-ascending) that reading order, the book view and everything below is
built on. It is not an access-control gate — audience scoping is
`groups.can_see`, reached through `views.visible_stories`, and these
functions are always given a list that has already been through it.
"""

import hashlib
import re
from datetime import date, datetime, timedelta
from typing import Optional

from . import dates, storage


def stories_with_milestones(stories: list[storage.Story]) -> list[storage.Story]:
    """Readable stories with a `milestone` set, date-ascending (FEATURES.md
    F28) — the register of firsts, in the order they actually happened."""
    return [s for s in readable_stories(stories) if s.milestone]


def growth_photos(stories: list[storage.Story], birthdate: date,
                   today: Optional[date] = None) -> list[dict]:
    """For every birthday from birth to today (FEATURES.md F29), the
    readable story with a cover photo whose date lands closest to that
    birthday — "watch them grow" in one glance. Empty if no readable story
    has a cover yet. Each entry is `{"age", "birthday", "story"}`."""
    if today is None:
        today = date.today()
    candidates = [s for s in readable_stories(stories, today) if s.cover]
    if not candidates:
        return []

    result = []
    age = 0
    while True:
        try:
            birthday = birthdate.replace(year=birthdate.year + age)
        except ValueError:
            # Feb 29 birthdate, non-leap year. The same makeup rule
            # `dates.same_day_of_year` applies, arrived at from the other
            # direction: there is no Feb 29 to land on, so it is Mar 1.
            birthday = date(birthdate.year + age, 3, 1)
        if birthday > today:
            break
        nearest = min(candidates, key=lambda s: abs((s.date - birthday).days))
        result.append({"age": age, "birthday": birthday, "story": nearest})
        age += 1
    return result


QUIET_SPELL_MONTHS = 3


def months_since_last_story(stories: list[storage.Story], today: Optional[date] = None) -> Optional[int]:
    """Whole months since the most recently *written* story, by `created`
    rather than the story's own `date` (FEATURES.md F30) — writing about
    an old memory today shouldn't itself count as "nothing new since
    then." None when there are no stories yet at all — a brand-new book
    isn't nagged before it's even begun. Includes drafts/instants: any of
    them is genuine writing activity worth recognizing."""
    if today is None:
        today = date.today()
    created_dates = [s.created for s in stories if s.created]
    if not created_dates:
        return None
    latest = max(created_dates).date()
    return dates.whole_months_between(latest, today)


#: A backup older than this many months, with writing done since, is worth
#: a word on the timeline (FEATURES.md F58). Longer than QUIET_SPELL_MONTHS
#: because the two nudges say different things: three quiet months is an
#: invitation to write, and half a year of unsaved writing is a risk.
BACKUP_NUDGE_MONTHS = 6


def months_at_risk(stories: list[storage.Story], last_backup: Optional[date] = None,
                   today: Optional[date] = None) -> Optional[int]:
    """How old the oldest *un-backed-up* story is, in whole months, or None
    when nothing is at risk (FEATURES.md F58).

    Deliberately not "months since the last backup". That question nags a
    book nobody has written in — the one book where the backup on the shelf
    is already complete and there is nothing whatsoever to lose. It also
    stays quiet about a book backed up last week and written in every day
    since, which is the same mistake facing the other way.

    The question worth asking is how much unsaved work has piled up, so
    this measures from the oldest story `created` after `last_backup`
    rather than from the backup itself. By `created` and not the story's
    own `date`, exactly as `months_since_last_story` is: writing today
    about a memory from 2019 puts today's work at risk, not 2019's.

    `last_backup` of None means this book has never been backed up, and
    every story counts. Drafts and instants count too — an unfinished
    story is still an evening of someone's writing.
    """
    if today is None:
        today = date.today()
    at_risk = [
        s.created.date() for s in stories
        if s.created and (last_backup is None or s.created.date() > last_backup)
    ]
    if not at_risk:
        return None
    return dates.whole_months_between(min(at_risk), today)


def is_sealed(story: storage.Story, today: Optional[date] = None) -> bool:
    """True while a story's unlock date is still in the future."""
    if today is None:
        today = date.today()
    return story.unlock is not None and story.unlock > today


def readable_stories(stories: list[storage.Story], today: Optional[date] = None) -> list[storage.Story]:
    """Published, unsealed, unarchived stories, date-ascending — the
    canonical "pages of the book" used by reading order, on-this-day, and
    the book view."""
    if today is None:
        today = date.today()
    result = [s for s in stories if not s.draft and not s.archived and not is_sealed(s, today)]
    result.sort(key=lambda s: (s.date, s.created or datetime.min))
    return result


def on_this_day(stories: list[storage.Story], today: Optional[date] = None) -> list[storage.Story]:
    """Readable stories from a previous year whose month/day matches `today`
    (FEATURES.md F5), newest first, capped at 3. A Feb 29 story surfaces on
    Mar 1 in non-leap years, since Feb 29 doesn't occur that year."""
    if today is None:
        today = date.today()
    matches = []
    for s in readable_stories(stories, today):
        if s.date.year >= today.year:
            continue
        if dates.same_day_of_year(s.date, today):
            matches.append(s)
    matches.sort(key=lambda s: s.date.year, reverse=True)
    return matches[:3]


# --- an evening: reading the book together (F64) ------------------------------

#: How many stories one evening holds: enough to be an occasion, few
#: enough to end before the youngest listener does.
EVENING_PAGES = 5

#: A sealed letter opened at most this many days ago is still news, and
#: earns its place in an evening ahead of the pages chosen at random.
EVENING_LETTER_DAYS = 30


def recently_unsealed(stories: list[storage.Story], today: Optional[date] = None,
                      days: int = EVENING_LETTER_DAYS) -> list[storage.Story]:
    """Readable stories whose seal lifted in the last `days` days, today
    and the day `days` ago both included, most recently opened first
    (FEATURES.md F64). A letter still sealed is not readable and never
    appears; neither does an ordinary story, which has no `unlock`."""
    if today is None:
        today = date.today()
    letters = [
        s for s in readable_stories(stories, today)
        if s.unlock is not None and (today - s.unlock).days <= days
    ]
    letters.sort(key=lambda s: s.unlock, reverse=True)
    return letters


def evening_day(asked: Optional[date], today: date) -> date:
    """The date an evening is read on: `asked` — the `day` an evening's own
    links carry — when it is today or yesterday, otherwise `today`
    (FEATURES.md F64).

    Carried at all so that an evening begun at a quarter to midnight keeps
    its programme when page three is opened at ten past: without it the
    date changes under the family's feet, and with it every page after the
    stroke would be drawn from a different evening.

    **Never later than `today`.** This date is also the one
    `readable_stories` unseals letters by, so believing a future one would
    open a sealed letter early for anyone willing to edit a URL. An earlier
    date only ever keeps more of them shut."""
    if asked is not None and today - timedelta(days=1) <= asked <= today:
        return asked
    return today


def _evening_order(stories: list[storage.Story], today: date) -> list[storage.Story]:
    """`stories` shuffled by a hash of the date and each story's id.

    Not `random.shuffle`: Python promises the sequence of `random()` for a
    seed, not the algorithm `shuffle` builds on it, and an evening's
    programme must not change because the interpreter did. Hashing per
    story has a second virtue — writing a new story slots it into the
    order without reshuffling everyone else's."""
    salt = today.isoformat()
    return sorted(stories, key=lambda s: hashlib.sha256(f"{salt}/{s.id}".encode()).digest())


def evening_programme(stories: list[storage.Story], today: Optional[date] = None,
                      seed: int = 0) -> list[storage.Story]:
    """Tonight's pages, in the order they are read (FEATURES.md F64).

    Up to `EVENING_PAGES` readable stories — instants never, since turning
    pages is for stories (F13), and nothing a draft, an archive or a seal
    keeps out of `readable_stories` either:

    1. what happened on this day in an earlier year, newest first, as many
       as `on_this_day` gives (three at most);
    2. sealed letters opened in the last `EVENING_LETTER_DAYS` days, most
       recently opened first;
    3. the rest of the evening drawn from everything else, then put in
       date order so the evening ends nearer now than it began.

    Deterministic for `(today, seed)`, which is what lets every page of an
    evening be its own URL. Only the third part depends on `seed`: the
    remaining stories are shuffled by date alone, and each seed takes the
    next window of that shuffle. So "another evening" (`seed + 1`) is a
    different evening whenever there is anything left to choose between,
    and keeps offering stories not seen yet tonight until it has been all
    the way round the book.

    `stories` must already have been through the audience gate
    (`views.visible_stories`); this decides what is read tonight, not who
    may read it.
    """
    if today is None:
        today = date.today()
    pool = [s for s in readable_stories(stories, today) if s.kind == "story"]

    chosen, taken = [], set()
    for s in on_this_day(pool, today) + recently_unsealed(pool, today):
        if s.id not in taken and len(chosen) < EVENING_PAGES:
            chosen.append(s)
            taken.add(s.id)

    room = EVENING_PAGES - len(chosen)
    rest = [s for s in _evening_order(pool, today) if s.id not in taken]
    if room <= 0 or not rest:
        return chosen
    if len(rest) <= room:
        fill = rest
    else:
        start = (seed * room) % len(rest)
        fill = [rest[(start + i) % len(rest)] for i in range(room)]
    fill.sort(key=lambda s: (s.date, s.created or datetime.min))
    return chosen + fill


def evening_reason(story: storage.Story, today: Optional[date] = None):
    """Why `story` is in tonight's programme, as `(kind, value)`: a page
    from this day `("on-this-day", years ago)`, a letter opened lately
    `("letter", the day it opened)`, or `(None, None)` for one drawn at
    random (FEATURES.md F64). Read off the story rather than remembered
    from the programme, so it can never claim a reason that isn't true."""
    if today is None:
        today = date.today()
    if story.date.year < today.year and dates.same_day_of_year(story.date, today):
        return "on-this-day", today.year - story.date.year
    if story.unlock is not None and 0 <= (today - story.unlock).days <= EVENING_LETTER_DAYS:
        return "letter", story.unlock
    return None, None


def arrived(story: storage.Story) -> Optional[datetime]:
    """When a story arrived in the book for its readers (FEATURES.md F67):
    the moment it was published, or — for a sealed letter — the morning it
    opens, if that is later. A letter written in 2026 for 2040 has nothing
    to show anyone until 2040, and then it is the newest thing in the book.

    None for a draft. Stories from before F67 have no `published` and are
    taken to have arrived when they were created.
    """
    if story.draft:
        return None
    moment = story.published or story.created
    if story.unlock:
        opens = datetime.combine(story.unlock, datetime.min.time())
        if moment is None or opens > moment:
            moment = opens
    return moment



# --- the year, bound (F72) ---------------------------------------------------

# A photo in a story's text, as story markdown stores it: a bare filename
# (media-links.js rewrites anything else on save). Only photos — a voice
# memo is linked, not embedded, so it never matches.
_PHOTO_REF = re.compile(r"!\[[^\]]*\]\(([^)\s]+)\)")
_PHOTO_EXTENSIONS = (".jpg", ".jpeg", ".png")

# What fits on a printed page as a contact sheet, and still says "a year"
# rather than "the camera roll".
YEAR_PHOTO_LIMIT = 12


def years_with_pages(stories: list[storage.Story], today: Optional[date] = None) -> list[int]:
    """The years that have at least one readable page, ascending — the
    years that can be bound."""
    return sorted({s.date.year for s in readable_stories(stories, today)})


def year_of(stories: list[storage.Story], year: int, today: Optional[date] = None) -> list[storage.Story]:
    """The readable pages of one calendar year, in reading order."""
    return [s for s in readable_stories(stories, today) if s.date.year == year]


def story_photos(story: storage.Story) -> list[str]:
    """A story's photos, cover first then each one in its text, once each.
    Needs the story's body; a story listed without one offers its cover."""
    found = []
    candidates = [story.cover] if story.cover else []
    candidates += _PHOTO_REF.findall(story.body or "")
    for name in candidates:
        if (name not in found and storage.is_valid_filename(name)
                and name.lower().endswith(_PHOTO_EXTENSIONS)):
            found.append(name)
    return found


def year_photos(stories: list[storage.Story], limit: int = YEAR_PHOTO_LIMIT) -> list[tuple[storage.Story, str]]:
    """The photos that stand for a year (FEATURES.md F72): up to `limit`,
    spread across its months, returned in date order.

    Picked a month at a time — each month's first photo, then each month's
    second, and so on — so a fortnight's holiday with sixty photos cannot
    crowd out the rest of the year. Within a month a story offers its cover
    before the photos in its text, so the picture someone chose to stand
    for a page is the one that stands for it here too.
    """
    by_month: dict[int, list[tuple[storage.Story, str]]] = {}
    order: list[tuple[storage.Story, str]] = []
    for story in stories:
        for name in story_photos(story):
            item = (story, name)
            by_month.setdefault(story.date.month, []).append(item)
            order.append(item)
    queues = [by_month[m] for m in sorted(by_month)]
    chosen = set()
    depth = 0
    while len(chosen) < limit and any(depth < len(q) for q in queues):
        for queue in queues:
            if depth < len(queue) and len(chosen) < limit:
                chosen.add(id(queue[depth]))
        depth += 1
    picked = [item for item in order if id(item) in chosen]
    return sorted(picked, key=lambda item: item[0].date)

"""The core story pages: timeline, story, editor, drafts/archived, the
book view, help, random, an evening, the manifest, and backup
export/import.

Registers onto the `pages` blueprint `views.py` defines, alongside
`routes_people.py`, `routes_accounts.py`, `routes_groups.py`,
`routes_settings.py` and `routes_themes.py` — so `url_for("pages.xxx")`
keeps working in Python and in templates regardless of which of the six
files a route's code sits in. `create_app` imports all six for that
registration side effect.

The shared view helpers this file used to own — `visible_stories`,
`get_story_or_404`, `current_people_dir`, `serve_media`, `person_ref` and
the rest — now live in `views.py`, because five of its siblings import
them and one file cannot both define a blueprint and be imported by
everything that registers onto it.

The export helpers below are the exception, and stay: they are the
`/export` route's own scoping rules, and nothing else calls them.
"""

import random
from datetime import date, datetime
from pathlib import Path

from flask import (
    abort,
    current_app,
    jsonify,
    redirect,
    render_template,
    request,
    send_file,
    session,
    url_for,
)

from . import (
    backup, epub, groups, i18n, life_events, people, prompts, questions, settings, storage,
)

# By name rather than `from . import timeline`: the timeline *page* route
# below is `def timeline()`, and its endpoint is `pages.timeline` in a
# dozen templates. The module import would shadow it.
from .timeline import (
    BACKUP_NUDGE_MONTHS,
    QUIET_SPELL_MONTHS,
    evening_day,
    evening_programme,
    evening_reason,
    growth_photos,
    is_sealed,
    months_at_risk,
    months_since_last_story,
    on_this_day,
    readable_stories,
    stories_with_milestones,
    story_photos,
    year_of,
    year_photos,
    years_with_pages,
)
from .auth import admin_required_in_accounts_mode, login_required
from .rendering import render_markdown
from .views import (
    color_for_author,
    authors_and_colors,
    available_groups,
    bp,
    current_people_dir,
    get_story_or_404,
    other_people_refs,
    serve_media,
    viewer_scope,
    visible_page_stories,
    visible_stories,
)


@bp.route("/")
@login_required
def timeline():
    # F51: a book nobody has set up yet sends whoever can set it up to the
    # wizard, once. Here rather than in a before_request so there is no way
    # to loop, and so a family member who *can't* configure anything simply
    # sees the timeline they came for.
    if not settings.is_configured(current_app.config["STORIES_DIR"]) and (
        not current_app.config["ACCOUNTS_ENABLED"] or session.get("role") == "admin"
    ):
        return redirect(url_for("pages.setup_page"))
    all_stories = visible_stories()
    stories = [s for s in all_stories if not s.draft and not s.archived]
    draft_count = sum(1 for s in all_stories if s.draft and not s.archived)
    archived_count = sum(1 for s in all_stories if s.archived)
    today = date.today()
    years = {}
    for story in stories:
        years.setdefault(story.date.year, []).append(story)
    authors, author_colors = authors_and_colors()
    all_people = people.list_people(current_people_dir())
    people_by_slug = {p.slug: p for p in all_people}
    birthdate = settings.book("BIRTHDATE")
    quiet_months = months_since_last_story(all_stories, today)
    if quiet_months is None or quiet_months < QUIET_SPELL_MONTHS:
        quiet_months = None
    # F58: the backup nudge is addressed to whoever can act on it. A
    # grandmother reading on the sofa cannot take the book's backup and
    # should not be told the book is at risk; `all_stories` is her scoped
    # list anyway, so the count would be wrong for her as well as useless.
    backup_months = None
    if _viewer_is_the_keeper():
        backup_months = months_at_risk(
            all_stories, backup.last_backup(current_app.config["STORIES_DIR"]), today
        )
        if backup_months is None or backup_months < BACKUP_NUDGE_MONTHS:
            backup_months = None
    # F70: answers waiting for their asker to read them. With accounts on,
    # shown to the person who asked (and to nobody else, who did not ask);
    # always only when the reader may see the draft itself.
    visible_ids = {s.id for s in all_stories}
    waiting_answers = [
        q for q in questions.waiting_drafts(current_app.config["STORIES_DIR"])
        if q.story_id in visible_ids and (
            not current_app.config["ACCOUNTS_ENABLED"]
            or q.asker is None or q.asker == session.get("person_slug")
        )
    ]
    # F72: a year that has pages can be bound; in December the year now
    # ending is offered, and in January the one just ended.
    bound_years = set(years_with_pages(all_stories, today))
    year_to_bind = None
    if today.month == 12 and today.year in bound_years:
        year_to_bind = today.year
    elif today.month == 1 and today.year - 1 in bound_years:
        year_to_bind = today.year - 1
    return render_template(
        "timeline.html",
        bound_years=bound_years,
        year_to_bind=year_to_bind,
        waiting_answers=waiting_answers,
        years=sorted(years.items()),
        stories=stories,
        authors=authors,
        author_colors=author_colors,
        draft_count=draft_count,
        archived_count=archived_count,
        today=today,
        birthdate=birthdate,
        on_this_day=on_this_day(all_stories, today),
        birthdays_today=life_events.birthdays_today(all_people, today),
        union_anniversaries_today=life_events.union_anniversaries_today(all_people, today),
        people_by_slug=people_by_slug,
        has_firsts=bool(stories_with_milestones(all_stories)),
        has_growth=bool(birthdate and growth_photos(all_stories, birthdate, today)),
        quiet_months=quiet_months,
        backup_months=backup_months,
    )


@bp.route("/growth")
@login_required
def growth():
    all_stories = visible_stories()
    birthdate = settings.book("BIRTHDATE")
    photos = growth_photos(all_stories, birthdate) if birthdate else []
    return render_template("growth.html", photos=photos, birthdate=birthdate)


@bp.route("/firsts")
@login_required
def firsts():
    all_stories = visible_stories()
    return render_template("firsts.html", firsts=stories_with_milestones(all_stories))


# The three third-party bundles under `app/static/vendor/` are served to
# every visitor's browser, and serving them is redistribution — so their
# copyright and permission notices have to travel with them (F53).
# `path` points at the upstream licence text vendored beside each bundle,
# and the page renders *that file*, never a copy pasted into a template, so
# the notice on screen cannot drift from the notice in the repository.
# `tests/test_vendored_licences.py` is what keeps those files present.
VENDORED_LICENCES = (
    {
        "name": "Toast UI Editor",
        "version": "3.2.2",
        "purpose": "the editor you write stories in",
        "url": "https://github.com/nhn/tui.editor",
        "path": "vendor/toastui/LICENSE",
    },
    {
        "name": "family-chart",
        "version": "0.9.0",
        "purpose": "draws the family tree",
        "url": "https://github.com/donatso/family-chart",
        "path": "vendor/familychart/LICENSE",
    },
    {
        "name": "D3",
        "version": "7.9.0",
        "purpose": "the graphics library the family tree is built on",
        "url": "https://d3js.org",
        "path": "vendor/d3/LICENSE",
    },
)

# Installed from PyPI and run on the server only — never sent to a browser,
# so no notice obligation attaches to them. Listed for transparency, not
# for compliance. Kept in step with `requirements.txt` by
# `tests/test_licences.py`, which fails when a pinned package is missing
# from here.
SERVER_LICENCES = (
    ("Flask, Werkzeug, Jinja2, Click, itsdangerous", "BSD-3-Clause"),
    ("Flask-WTF, WTForms", "BSD-3-Clause"),
    ("Python-Markdown", "BSD-3-Clause"),
    ("PyMdown Extensions", "MIT"),
    ("python-frontmatter, PyYAML", "MIT"),
    ("Pillow", "MIT-CMU"),
    ("pillow-heif", "BSD-3-Clause (its bundled codecs are LGPLv3/GPLv2)"),
    ("Waitress", "ZPL 2.1"),
    ("MCP Python SDK", "MIT"),
    ("faster-whisper (optional, transcription only)", "MIT"),
)


def _vendored_licences():
    """Each vendored bundle's licence text, read off disk once per process.

    Cached on the app rather than with `functools.lru_cache`, so a test app
    pointed at a different static folder cannot inherit another app's text.
    """
    cached = current_app.extensions.get("vendored_licences")
    if cached is not None:
        return cached
    static_dir = Path(current_app.static_folder)
    entries = []
    for library in VENDORED_LICENCES:
        try:
            text = (static_dir / library["path"]).read_text(encoding="utf-8").strip()
        except OSError:
            # A missing licence file is a packaging bug worth surfacing, and
            # `tests/test_vendored_licences.py` fails on it — but it is not
            # worth 500-ing a page whose whole job is to be readable.
            text = ""
        entries.append({**library, "text": text})
    current_app.extensions["vendored_licences"] = entries
    return entries


@bp.route("/licences")
@login_required
def licences_page():
    """Third-party notices for everything this book is built on (F53).

    The vendored JS and CSS is served to browsers, so its licences are
    reproduced here in full; the server-side packages are listed for
    transparency only. Behind `login_required` like every other page — the
    obligation is discharged by the notices shipping with the code and by
    being readable to whoever receives the app, not by being on the open
    internet.
    """
    return render_template(
        "licences.html",
        vendored=_vendored_licences(),
        server_licences=SERVER_LICENCES,
    )


@bp.route("/help")
@login_required
def help_page():
    """A plain-language guide to the app's features, for the family actually
    using it rather than a developer (FEATURES.md F33) — everything else
    documenting these features (README.md, FEATURES.md) is written for the
    latter."""
    return render_template("help.html")


@bp.route("/random")
@login_required
def random_page():
    """Open a random readable story (FEATURES.md F15). Drafts, sealed
    letters, and instants (page-turning is for stories) are never chosen;
    `?not=<id>` excludes one story id (e.g. the one you're already on)."""
    candidates = visible_page_stories()
    exclude_id = request.args.get("not")
    if exclude_id:
        candidates = [s for s in candidates if s.id != exclude_id]
    if not candidates:
        return redirect(url_for("pages.timeline"))
    choice = random.choice(candidates)
    return redirect(url_for("pages.story", story_id=choice.id))


# --- F64: an evening, reading the book together -------------------------------

#: `?seed=` is a small counter ("another evening" adds one), not a secret;
#: anything outside this range is treated as no seed at all.
EVENING_SEED_LIMIT = 1_000_000


def _evening():
    """`(programme, day, seed, stories, link_args)` for the evening this
    request belongs to, read from the `day` and `seed` its own links carry.

    Every page recomputes the programme rather than remembering it: an
    evening is a pure function of the visible stories, the date and the
    seed (`timeline.evening_programme`), so nothing has to be stored and a
    page reloaded halfway through is the same page. The stories come
    through `visible_stories`, and then lose every story kept to a group,
    the reader's own groups included: an evening is read *to* a room, and
    the person holding the book may be in a group the listeners are not.
    A scoped story is still read the ordinary way, on its own page."""
    seed = request.args.get("seed", 0, type=int)
    if not 0 <= seed < EVENING_SEED_LIMIT:
        seed = 0
    try:
        asked = date.fromisoformat(request.args.get("day", ""))
    except ValueError:
        asked = None
    day = evening_day(asked, date.today())
    stories = [s for s in visible_stories() if not s.audience]
    programme = evening_programme(stories, day, seed)
    return programme, day, seed, stories, {"seed": seed, "day": day.isoformat()}


@bp.route("/evening")
@login_required
def evening():
    """The opening card of an evening (FEATURES.md F64): tonight's pages,
    listed, and the way in. "Another evening" is offered only when it
    would actually be a different one."""
    programme, day, seed, stories, link_args = _evening()
    another = None
    if programme:
        other_seed = (seed + 1) % EVENING_SEED_LIMIT
        other = evening_programme(stories, day, other_seed)
        if [s.id for s in other] != [s.id for s in programme]:
            another = {**link_args, "seed": other_seed}
    pages = [
        {"n": i, "story": s, "reason": evening_reason(s, day)}
        for i, s in enumerate(programme, start=1)
    ]
    return render_template(
        "evening.html", pages=pages, day=day, link_args=link_args, another=another,
    )


@bp.route("/evening/<int:n>")
@login_required
def evening_page(n):
    """Page `n` of an evening, 1-based, one story to a page; the page after
    the last is the closing card. Anything else goes back to the opening
    card rather than 404ing — a stale link from yesterday's evening should
    land somewhere kind."""
    programme, day, _seed, _stories, link_args = _evening()
    total = len(programme)
    if not programme or not 1 <= n <= total + 1:
        return redirect(url_for("pages.evening", **link_args))
    if n == total + 1:
        return render_template("evening_goodnight.html", total=total, link_args=link_args)
    stories_dir = current_app.config["STORIES_DIR"]
    # The list carries frontmatter only; the page needs the body, and the
    # single-story gate is the sanctioned way to read one.
    s = get_story_or_404(stories_dir, programme[n - 1].id)
    authors, _author_colors = authors_and_colors()
    return render_template(
        "evening_page.html", n=n, total=total, story=s, link_args=link_args,
        reason=evening_reason(s, day), authors=authors,
        body_html=render_markdown(s.body, f"/story/{s.id}/media"),
        memos=storage.list_memos(stories_dir / s.id),
        birthdate=settings.book("BIRTHDATE"),
        people_by_slug={p.slug: p for p in people.list_people(current_people_dir())},
    )


@bp.route("/manifest.webmanifest")
def manifest():
    """Web app manifest for home-screen install (FEATURES.md F9). No login
    required — the manifest and icons must be fetchable before install."""
    title = settings.book("TITLE") or i18n._("Veillée")
    data = {
        "name": title,
        "short_name": title,
        "start_url": "/",
        "display": "standalone",
        # F57: what makes the installed app appear in the phone's share
        # sheet. `method` has to be POST for files to come through at all,
        # and the POST lands on /share as an ordinary form submission —
        # there is no service worker here to intercept it, and this app
        # does not want one.
        "share_target": {
            "action": url_for("pages.share_target"),
            "method": "POST",
            "enctype": "multipart/form-data",
            "params": {
                "title": "title",
                "text": "text",
                "url": "url",
                "files": [{"name": SHARE_FILES_FIELD, "accept": ["image/*"]}],
            },
        },
        "background_color": "#141210",
        "theme_color": "#141210",
        "icons": [
            {
                "src": url_for("static", filename="icons/icon-192.png"),
                "sizes": "192x192",
                "type": "image/png",
            },
            {
                "src": url_for("static", filename="icons/icon-512.png"),
                "sizes": "512x512",
                "type": "image/png",
            },
        ],
    }
    response = jsonify(data)
    response.mimetype = "application/manifest+json"
    return response


def _book_entries(readable, chapters=True):
    """What /book and /year/<year> print, one dict per page: the full story,
    its rendered text, its author's colour, and — with `chapters` — the
    year-chapter title (F31) before the first page of each year."""
    stories_dir = current_app.config["STORIES_DIR"]
    authors, author_colors = authors_and_colors()
    birthdate = settings.book("BIRTHDATE")
    entries = []
    prev_year = None
    for s in readable:
        full = storage.get_story(stories_dir, s.id)
        body_html = render_markdown(full.body, f"/story/{full.id}/media")
        author_color = color_for_author(authors, author_colors, full.author)
        year = full.date.year
        new_year = chapters and year != prev_year
        entries.append({
            "story": full, "body_html": body_html, "author_color": author_color,
            "chapter_year": year if new_year else None,
            "chapter_age": (i18n.age_label(birthdate, full.date, i18n.current_language())
                            if birthdate and new_year else None),
        })
        prev_year = year
    return entries


def _epub_response(title, readable, filename_stem):
    """`readable` as a downloadable EPUB — the whole book or one year."""
    stories_dir = current_app.config["STORIES_DIR"]
    entries = [{"story": e["story"], "body_html": e["body_html"]}
               for e in _book_entries(readable, chapters=False)]

    def image_loader(story_id, filename):
        if not storage.is_valid_story_id(story_id) or not storage.is_valid_filename(filename):
            return None
        path = stories_dir / story_id / filename
        return path.read_bytes() if path.is_file() else None

    buf = epub.build_epub(
        title,
        readable[0].date.year if readable else None,
        readable[-1].date.year if readable else None,
        settings.book("AUTHORS") or [],
        entries,
        image_loader,
    )
    filename = f"{storage.slugify(filename_stem)}.epub"
    return send_file(buf, mimetype=epub.MIMETYPE, as_attachment=True, download_name=filename)


@bp.route("/book")
@login_required
def book():
    """The whole book on one page, for reading and printing (FEATURES.md F10).
    A year-chapter title page (FEATURES.md F31) precedes the first entry of
    each calendar year, one per year rather than one per story."""
    readable = readable_stories(visible_stories())
    authors, _ = authors_and_colors()
    people_by_slug = {p.slug: p for p in people.list_people(current_people_dir())}
    return render_template(
        "book.html",
        entries=_book_entries(readable),
        authors=authors,
        birthdate=settings.book("BIRTHDATE"),
        min_year=readable[0].date.year if readable else None,
        max_year=readable[-1].date.year if readable else None,
        people_by_slug=people_by_slug,
    )


@bp.route("/book.epub")
@login_required
def book_epub():
    """The whole book as a downloadable EPUB (readable in any e-reader app,
    unlike the browser-print PDF flow at /book)."""
    readable = readable_stories(visible_stories())
    title = settings.book("TITLE") or i18n._("Veillée")
    return _epub_response(title, readable, title)


def _year_or_404(year):
    """The readable pages of `year` the viewer may see, or a 404 — a year
    with nothing in it has nothing to bind."""
    all_stories = visible_stories()
    pages = year_of(all_stories, year)
    if not pages:
        abort(404)
    return all_stories, pages


@bp.route("/year/<int:year>")
@login_required
def year_bound(year):
    """One year of the book, bound (FEATURES.md F72): a cover, the photos
    that stand for the year, its firsts, then every page — to read through,
    print, or carry away as an EPUB."""
    all_stories, pages = _year_or_404(year)
    entries = _book_entries(pages, chapters=False)
    full = [e["story"] for e in entries]
    authors, _ = authors_and_colors()
    birthdate = settings.book("BIRTHDATE")
    lang = i18n.current_language()
    age_from = age_to = None
    if birthdate and pages[0].date >= birthdate:
        age_from = i18n.age_label(birthdate, pages[0].date, lang)
        age_to = i18n.age_label(birthdate, pages[-1].date, lang)
    voices = sorted({s.author for s in full if s.author})
    years = years_with_pages(all_stories)
    index = years.index(year)
    people_by_slug = {p.slug: p for p in people.list_people(current_people_dir())}
    return render_template(
        "year.html",
        year=year,
        entries=entries,
        photos=year_photos(full),
        photo_count=sum(len(story_photos(s)) for s in full),
        page_count=len(full),
        voices=[a for a in authors if a["name"] in voices] if authors else [],
        firsts=[s for s in full if s.milestone],
        age_from=age_from,
        age_to=age_to,
        prev_year=years[index - 1] if index > 0 else None,
        next_year=years[index + 1] if index + 1 < len(years) else None,
        authors=authors,
        birthdate=birthdate,
        people_by_slug=people_by_slug,
    )


@bp.route("/year/<int:year>.epub")
@login_required
def year_epub(year):
    """One year as an EPUB, titled with the book's title and the year."""
    _, pages = _year_or_404(year)
    title = settings.book("TITLE") or i18n._("Veillée")
    return _epub_response(f"{title} — {year}", pages, f"{title} {year}")


def _export_is_scoped():
    """Whether this viewer's backup would leave stories out — what the
    import/export page needs to warn them about, since a partial backup
    someone believes is complete is the one real cost of scoping exports."""
    allowed_ids = _exportable_story_ids()
    if allowed_ids is None:
        return False
    return len(storage.list_stories(current_app.config["STORIES_DIR"])) > len(allowed_ids)


def _exportable_story_ids():
    """Which story folders the current viewer's backup zip may contain, or
    None for "all of them" (FEATURES.md F40).

    A backup is scoped to what you can see. The alternative — a complete
    zip for whoever clicks it — would make `/export` the way around every
    group, since the zip carries `.versions/` and photos too. The cost of
    this choice is that a backup taken by someone who can't see every story
    is partial, which the import/export page says in as many words rather
    than leaving it to be discovered.
    """
    viewer_groups, author_name = viewer_scope()
    if viewer_groups is None:
        return None
    return {s.id for s in groups.visible_stories(
        storage.list_stories(current_app.config["STORIES_DIR"]), viewer_groups, author_name
    )}


def _viewer_is_the_keeper():
    """Whether this viewer is the person who keeps the book: an admin, or
    the single identity everyone shares when accounts are off.

    Two things ask this, and they are the same question. Only a keeper's
    export is a complete backup worth recording (F58), and only a keeper's
    zip may carry account files (F43). One body rather than two identical
    ones, so a change to who counts as a keeper cannot reach one and miss
    the other.
    """
    if not current_app.config["ACCOUNTS_ENABLED"]:
        return True
    return session.get("role") == "admin"


def _viewer_may_export_credentials():
    """Whether this viewer's zip may contain account files.

    Admins only, and everyone outside accounts mode — there, one shared
    password is one identity, exactly as `viewer_scope` treats it.

    The hashes are scrypt, so this is not a password handed over. It is an
    *offline* guessing target, which is the part that matters: the login
    throttle (F36) cannot see an attacker working on a zip at home, and the
    file names the role beside the hash, so it says which account is worth
    the effort. An admin's password recovered that way reaches every group,
    since an admin can add themselves to one — the escalation F40 and F41
    deliberately made visible would become invisible again.
    """
    return _viewer_is_the_keeper()


@bp.route("/export")
@login_required
def export():
    """Stream a zip of the stories directory (FEATURES.md F8), minus any
    story the viewer isn't in the audience for (F40) and, unless they are an
    admin, minus every account file (F43).

    The two `_`-prefixed calls are the whole of the access control, and
    they stay here rather than in `backup.py` on purpose: reading the
    session is what makes them policy, and a rule about who may see what
    is easier to audit beside the route it guards.
    """
    tmp = backup.write_backup(
        current_app.config["STORIES_DIR"],
        allowed_ids=_exportable_story_ids(),
        with_credentials=_viewer_may_export_credentials(),
    )
    # F58: only a keeper's zip is the book's copy of record, so only a
    # keeper's download quiets the nudge. A family member's export is a
    # real backup of what they can see and no substitute for the whole
    # book — recording it would tell everyone else the book was safe.
    if _viewer_is_the_keeper():
        backup.record_backup(current_app.config["STORIES_DIR"])
    filename = f"storybook-backup-{date.today().isoformat()}.zip"
    return send_file(tmp, mimetype="application/zip", as_attachment=True, download_name=filename)


@bp.route("/import")
@admin_required_in_accounts_mode
def import_page():
    return render_template("import.html", export_is_scoped=_export_is_scoped())


@bp.route("/drafts")
@login_required
def drafts():
    all_stories = visible_stories()
    draft_stories = [s for s in all_stories if s.draft and not s.archived]
    draft_stories.sort(key=lambda s: s.updated or datetime.min, reverse=True)
    authors, author_colors = authors_and_colors()
    return render_template(
        "drafts.html", stories=draft_stories, authors=authors, author_colors=author_colors
    )


@bp.route("/archived")
@login_required
def archived():
    all_stories = visible_stories()
    archived_stories = [s for s in all_stories if s.archived]
    archived_stories.sort(key=lambda s: s.updated or datetime.min, reverse=True)
    authors, author_colors = authors_and_colors()
    return render_template(
        "archived.html", stories=archived_stories, authors=authors, author_colors=author_colors
    )


@bp.route("/story/<story_id>")
@login_required
def story(story_id):
    s = get_story_or_404(current_app.config["STORIES_DIR"], story_id)
    authors, author_colors = authors_and_colors()
    author_color = color_for_author(authors, author_colors, s.author)
    if is_sealed(s):
        return render_template("sealed.html", story=s, author_color=author_color)
    body_html = render_markdown(s.body, f"/story/{story_id}/media")
    prev_story, next_story = _reading_order_neighbors(current_app.config["STORIES_DIR"], s)
    memos = storage.list_memos(current_app.config["STORIES_DIR"] / story_id)
    people_by_slug = {p.slug: p for p in people.list_people(current_people_dir())}
    return render_template(
        "story.html", story=s, body_html=body_html, authors=authors, author_color=author_color,
        prev_story=prev_story, next_story=next_story, memos=memos,
        birthdate=settings.book("BIRTHDATE"), people_by_slug=people_by_slug,
    )


def _reading_order_neighbors(stories_dir, current):
    """Previous/next readable story either side of `current` (F2). None/None
    when `current` isn't itself readable (e.g. a draft, archived, or an
    instant) or at either end. Instants are also skipped as candidate
    neighbors for a real story (FEATURES.md F13: page-turning is for
    stories)."""
    if current.draft or current.archived or current.kind != "story":
        return None, None
    readable = visible_page_stories()
    for i, r in enumerate(readable):
        if r.id == current.id:
            prev_story = readable[i - 1] if i > 0 else None
            next_story = readable[i + 1] if i < len(readable) - 1 else None
            return prev_story, next_story
    return None, None


@bp.route("/story/<story_id>/history")
@login_required
def story_history(story_id):
    s = get_story_or_404(current_app.config["STORIES_DIR"], story_id)
    versions = storage.list_versions(current_app.config["STORIES_DIR"], story_id)
    return render_template("history.html", story=s, versions=versions)


@bp.route("/story/<story_id>/media/<filename>")
@login_required
def story_media(story_id, filename):
    # Gated on the story, not just the filename: without this the page
    # 404s for a non-member but every photo in it stays fetchable by
    # direct URL, which is most of what a scoped story is protecting.
    get_story_or_404(current_app.config["STORIES_DIR"], story_id)
    return serve_media(current_app.config["STORIES_DIR"], story_id, filename)


# --- F57: photos arriving from the phone's share sheet -----------------------

#: The manifest's `share_target.params.files[].name`, and so the multipart
#: field Android posts the pictures in.
SHARE_FILES_FIELD = "photos"

#: How much of a shared caption is allowed to become the story's title
#: before the rest is left in the body. Long enough for a real sentence,
#: short enough that a pasted paragraph doesn't become a folder name.
SHARE_TITLE_MAX = 80


def _share_is_a_browser_navigation() -> bool:
    """Whether this POST looks like the browser's own share sheet rather
    than a form on somebody else's site.

    `/share` cannot carry a CSRF token — Android builds the request, not
    us — so it is the one route exempted from `CSRFProtect`, and this
    stands in its place. A share-sheet POST is a browser-initiated
    navigation and arrives with `Sec-Fetch-Site: none`; a form submitted
    from evil.com arrives with `cross-site`, which is refused.

    A *missing* header is allowed on purpose. Every browser that implements
    Web Share Target sends Fetch Metadata, so absence means a browser too
    old for either — and one that was never protected by this check anyway,
    since the header is set by the browser and cannot be forged by a page.
    """
    site = request.headers.get("Sec-Fetch-Site")
    return site is None or site in ("none", "same-origin")


@bp.route("/share", methods=["POST"])
@login_required
def share_target():
    """Receive a photo shared from the phone and open it in the editor
    (FEATURES.md F57).

    The story is created as a **draft**: it is a picture somebody flicked
    at the app from another screen, not a page of the book, and it stays
    out of `readable_stories` until a parent writes something and saves.
    That is also what keeps the CSRF exemption above proportionate — the
    worst a forged share can do is leave an unpublished draft on the
    /drafts page.
    """
    if not _share_is_a_browser_navigation():
        abort(403)

    stories_dir = current_app.config["STORIES_DIR"]
    shared_title = (request.form.get("title") or "").strip()
    shared_text = (request.form.get("text") or "").strip()
    shared_url = (request.form.get("url") or "").strip()

    # Android sends a photo with no title and often no text at all, so most
    # of the time this lands on "Untitled" — the same placeholder the
    # editor uses when it creates a story to hang the first upload on.
    title, leftover = _share_title(shared_title, shared_text)

    # `draft=True` twice, here and on the save below, and not by accident:
    # the folder exists on disk from this line onward, so if saving the
    # body fails the story left behind is still a draft rather than a blank
    # published page. The save is what the draft test actually pins.
    # F66: dated the day the photo was taken, not the day it was shared —
    # and decided before the folder is made, because the folder's name is
    # the date and never changes. The earliest of several, so a share of a
    # weekend lands on its Saturday.
    shared_files = [
        f for f in request.files.getlist(SHARE_FILES_FIELD) if f and f.filename
    ]
    taken = [d for d in (storage.photo_taken_on(f) for f in shared_files) if d]
    story_date = min(taken) if taken else date.today()

    story_id = storage.create_story(stories_dir, title, story_date, "", draft=True)

    body = []
    for file_storage in shared_files:
        try:
            filename = storage.save_image(stories_dir, story_id, file_storage)
        except Exception:
            # Whatever was shared, Pillow could not read it as an image.
            # Losing one picture is better than losing the whole share.
            continue
        # Bare filename, the way story markdown always stores an image —
        # see media-links.js on why the folder stays portable.
        body.append(f"![]({filename})")

    for extra in (leftover, shared_url):
        if extra:
            body.append(extra)

    storage.save_story(
        stories_dir, story_id, title, story_date, "\n\n".join(body), draft=True,
    )
    return redirect(url_for("pages.edit_story", story_id=story_id))


def _share_title(shared_title: str, shared_text: str):
    """(title, whatever text is left for the body).

    A share carries a title, a text, both or neither. When there is no
    title, a short first line of the text makes a better one than
    "Untitled" does — but only the first line, and only if it is short:
    a shared paragraph is a body, not a name.
    """
    if shared_title:
        return shared_title, shared_text
    if not shared_text:
        return "Untitled", ""
    first, _, rest = shared_text.partition("\n")
    first = first.strip()
    if first and len(first) <= SHARE_TITLE_MAX:
        return first, rest.strip()
    return "Untitled", shared_text


@bp.route("/new")
@login_required
def new_story():
    authors = settings.book("AUTHORS") or []
    prompt_list = prompts.load_prompts(current_app.config["STORIES_DIR"])
    initial_prompt = random.choice(prompt_list) if prompt_list else None
    # F69: `?answers=<id>` starts another voice's memory of that page — dated
    # the same day so it sits beside it, and kept to the same people, so an
    # answer cannot carry a scoped page's story further than the page went.
    # Anything that is not a page this reader can read starts a plain story.
    answering = None
    answers_id = request.args.get("answers", "")
    if answers_id and storage.is_valid_story_id(answers_id):
        answering = next(
            (s for s in readable_stories(visible_stories()) if s.id == answers_id),
            None,
        )
    return render_template(
        "editor.html", story=None, today=answering.date if answering else date.today(),
        authors=authors, prompts=prompt_list, initial_prompt=initial_prompt, memos=[],
        all_people=other_people_refs(), all_groups=available_groups(),
        answering=answering,
    )


@bp.route("/new-instant")
@login_required
def new_instant():
    authors = settings.book("AUTHORS") or []
    return render_template(
        "instant.html", today=date.today(), authors=authors,
        all_groups=available_groups(),
    )


@bp.route("/catch-up")
@login_required
def catch_up():
    """F71: many photos at once, one draft instant per day they were taken.
    The page only draws the form; catchup.js does the work through the same
    API the instant form uses, so there is nothing new on the server to
    trust or to keep in step."""
    authors = settings.book("AUTHORS") or []
    return render_template("catchup.html", today=date.today(), authors=authors)


@bp.route("/edit/<story_id>")
@login_required
def edit_story(story_id):
    s = get_story_or_404(current_app.config["STORIES_DIR"], story_id)
    authors = settings.book("AUTHORS") or []
    memos = storage.list_memos(current_app.config["STORIES_DIR"] / story_id)
    return render_template(
        "editor.html", story=s, today=date.today(), authors=authors, memos=memos,
        all_people=other_people_refs(), all_groups=available_groups(s),
    )

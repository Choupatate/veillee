"""FEATURES.md F68: pages a reader keeps.

What is kept lives in the reader's browser (keep-logic.js, tested under
Node in tests/js/keep_logic_test.mjs), so the server's part is the markup
keep.js works with — and the promise that nothing about it reaches the
book. Both are pinned here.
"""

from datetime import date, timedelta

from app import storage


def test_the_story_page_offers_to_keep_it(auth_client, stories_dir):
    story_id = storage.create_story(stories_dir, "Lake day", date(2023, 6, 18), "")
    html = auth_client.get(f"/story/{story_id}").data.decode()
    assert 'id="story-keep"' in html
    # Hidden until keep.js, which is what remembers it, has run.
    button = html[html.index('id="story-keep"'):]
    assert button[:button.index(">")].rstrip().endswith("hidden")
    assert 'aria-pressed="false"' in button[:button.index(">")]
    assert html.index("js/keep-logic.js") < html.index("js/keep.js")


def test_a_draft_has_nothing_to_keep(auth_client, stories_dir):
    story_id = storage.create_story(stories_dir, "Not yet", date(2023, 6, 18), "", draft=True)
    html = auth_client.get(f"/story/{story_id}").data.decode()
    assert "js/keep.js" not in html


def test_a_sealed_letter_has_nothing_to_keep(auth_client, stories_dir):
    story_id = storage.create_story(stories_dir, "Later", date(2023, 6, 18), "",
                                    unlock=date.today() + timedelta(days=30))
    html = auth_client.get(f"/story/{story_id}").data.decode()
    assert 'id="story-keep"' not in html


def test_the_timeline_carries_the_filter_and_says_where_it_is_kept(auth_client, stories_dir):
    storage.create_story(stories_dir, "Lake day", date(2023, 6, 18), "")
    html = auth_client.get("/").data.decode()
    assert 'id="timeline-kept-filter"' in html
    assert 'id="timeline-kept-ribbon"' in html
    assert "kept on this device, and nobody else sees them" in html
    assert "js/keep.js" in html


def test_it_is_in_french_too(auth_client, stories_dir):
    story_id = storage.create_story(stories_dir, "Lake day", date(2023, 6, 18), "")
    auth_client.set_cookie("storybook-lang", "fr")
    assert "Mes pages gardées" in auth_client.get("/").data.decode()
    assert "Garder cette page" in auth_client.get(f"/story/{story_id}").data.decode()


def test_there_is_no_server_side_to_it(app):
    """No route reads or writes a reader's kept pages. If one is ever added,
    this is the place to decide on purpose that the book should know."""
    rules = [r.rule for r in app.url_map.iter_rules()]
    assert not [r for r in rules if "keep" in r or "kept" in r or "bookmark" in r]

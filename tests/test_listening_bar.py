"""FEATURES.md F73: the listening bar.

The bar's rules are pure (player-logic.js, tested under Node in
tests/js/player_logic_test.mjs) and the frame is browser behaviour, so what
is pinned here is the server's half: the bar is on every logged-in page and
on no other, a memo hands the bar what it needs, and the book may frame
itself while every other site still may not.
"""

from datetime import date

from app import storage


def _story_with_memo(stories_dir):
    story_id = storage.create_story(stories_dir, "Snow day", date(2025, 1, 20), "Cold.")
    (stories_dir / story_id / "memo-001.webm").write_bytes(b"\x1aE\xdf\xa3 fake webm")
    return story_id


def test_every_logged_in_page_carries_the_bar(auth_client, stories_dir):
    story_id = _story_with_memo(stories_dir)
    for url in ("/", f"/story/{story_id}", "/people", "/book"):
        html = auth_client.get(url).data.decode()
        assert 'id="player"' in html, url
        assert 'id="player-audio"' in html, url
        assert html.index("js/player-logic.js") < html.index("js/player.js"), url


def test_the_bar_waits_hidden_until_something_plays(auth_client):
    html = auth_client.get("/").data.decode()
    tag = html[html.index('id="player"'):]
    assert " hidden" in tag[:tag.index(">")]


def test_no_bar_for_someone_not_logged_in(client):
    """The login page clears whatever was playing (player.js reads the
    missing bar as "nobody is here to listen")."""
    html = client.get("/login").data.decode()
    assert 'id="player"' not in html
    assert "js/player.js" in html


def test_a_memo_hands_the_bar_its_title_book_and_artwork(auth_client, stories_dir):
    story_id = _story_with_memo(stories_dir)
    html = auth_client.get(f"/story/{story_id}").data.decode()
    audio = html[html.index("<audio controls"):]
    audio = audio[:audio.index("</audio>")]
    assert f'/story/{story_id}/media/memo-001.webm' in audio
    assert "data-player " in audio or "data-player\n" in audio
    assert 'data-player-title="Snow day"' in audio
    assert "data-player-artwork=" in audio
    # The native control stays in the markup: without JavaScript it is the
    # player, and the bar is only ever an improvement on it.
    assert "controls" in audio


def test_the_book_may_frame_itself_and_nobody_else_may(client):
    resp = client.get("/login")
    assert resp.headers["X-Frame-Options"] == "SAMEORIGIN"
    csp = resp.headers["Content-Security-Policy"]
    assert "frame-ancestors 'self'" in csp
    assert "frame-ancestors 'none'" not in csp
    assert "frame-src" not in csp or "frame-src 'self'" in csp


def test_it_is_in_french_too(auth_client):
    auth_client.set_cookie("storybook-lang", "fr")
    html = auth_client.get("/").data.decode()
    assert "Arrêter l&#39;écoute" in html or "Arrêter l'écoute" in html
    assert 'data-play="Lecture"' in html

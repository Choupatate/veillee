"""FEATURES.md F71: catching up from a pile of photos.

The grouping and each day's draft are pure (catchup-logic.js, tested under
Node in tests/js/catchup_logic_test.mjs) and the page talks to the API the
instant form already uses, so what is pinned here is the page itself, the
ways in, and that the three calls catchup.js makes per day really do leave
a draft instant with its cover behind.
"""

from datetime import date, datetime

import frontmatter

from app import storage


def test_the_page_loads_its_scripts_in_order(auth_client):
    html = auth_client.get("/catch-up").data.decode()
    assert 'id="catchup"' in html
    assert 'id="catchup-files"' in html and "multiple" in html
    assert 'id="catchup-day"' in html
    assert html.index("js/photo-date.js") < html.index("js/catchup.js")
    assert html.index("js/catchup-logic.js") < html.index("js/catchup.js")
    assert f'data-today="{date.today().isoformat()}"' in html


def test_it_needs_a_login(client):
    resp = client.get("/catch-up")
    assert resp.status_code in (302, 303)
    assert "/login" in resp.headers["Location"]


def test_the_instant_form_points_to_it(auth_client):
    html = auth_client.get("/new-instant").data.decode()
    assert "/catch-up" in html
    assert "Many photos? Catch up in one go" in html


def test_a_quiet_spell_suggests_it(auth_client, stories_dir):
    story_id = storage.create_story(stories_dir, "Old one", date(2025, 1, 1), "")
    path = stories_dir / story_id / "index.md"
    post = frontmatter.load(path)
    post["created"] = datetime(2025, 1, 1).isoformat()
    post["published"] = datetime(2025, 1, 1).isoformat()
    path.write_text(frontmatter.dumps(post) + "\n", encoding="utf-8")
    html = auth_client.get("/").data.decode()
    assert "Nothing new in" in html
    assert "catch up from your photos." in html


def test_it_is_in_french_too(auth_client):
    auth_client.set_cookie("storybook-lang", "fr")
    html = auth_client.get("/catch-up").data.decode()
    assert "Rattraper avec vos photos" in html
    assert "Catch up from your photos" not in html


def test_one_day_round_trip_leaves_a_draft_instant_with_its_cover(auth_client, stories_dir, jpeg_bytes):
    """What catchup.js does for one day: create, upload each photo, then set
    the cover and the text — mirrored here call for call."""
    created = auth_client.post("/api/stories", json={
        "title": "Arrival at the sea", "date": "2025-08-01",
        "markdown": "Arrival at the sea", "kind": "instant", "draft": True,
    })
    assert created.status_code in (200, 201)
    story_id = created.get_json()["id"]

    names = []
    for color in ("blue", "red"):
        resp = auth_client.post(
            f"/api/stories/{story_id}/images",
            data={"file": (jpeg_bytes(color=color), "p.jpg")},
            content_type="multipart/form-data",
        )
        assert resp.status_code == 200
        names.append(resp.get_json()["filename"])

    resp = auth_client.put(f"/api/stories/{story_id}", json={
        "title": "Arrival at the sea", "date": "2025-08-01",
        "markdown": f"Arrival at the sea\n\n![]({names[1]})",
        "draft": True, "cover": names[0],
    })
    assert resp.status_code == 200

    story = storage.get_story(stories_dir, story_id)
    assert story.draft and story.kind == "instant"
    assert story.cover == names[0]
    assert story.date == date(2025, 8, 1)
    assert f"![]({names[1]})" in story.body
    # A draft: nothing reaches the timeline until it is published.
    assert "Arrival at the sea" not in auth_client.get("/").data.decode()

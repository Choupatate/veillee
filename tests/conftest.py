from datetime import date
from io import BytesIO

import pytest
from PIL import Image

from app import accounts, create_app, groups, people, settings, storage

BASE_TEST_CONFIG = {
    "TESTING": True,
    "PASSWORD": "test-password",
    "SECRET_KEY": "test-secret-key",
    "WTF_CSRF_ENABLED": False,
}


@pytest.fixture
def stories_dir(tmp_path):
    d = tmp_path / "stories"
    d.mkdir()
    # F51: a book that has already been through the setup wizard, which is
    # what every test here is about. The wizard's own tests use a stories
    # directory with no settings file, which is what "not set up" means.
    settings.save(d, {})
    return d


@pytest.fixture
def people_dir(stories_dir):
    return stories_dir / "people"


@pytest.fixture
def app_factory(stories_dir):
    """A configured app sharing this test's stories_dir, for tests that need
    a non-default config key (AUTHORS, BIRTHDATE, CHILD_SLUG, ...) without
    repeating the whole base test_config block to get it."""
    def _make(**extra_config):
        return create_app(
            test_config={"STORIES_DIR": stories_dir, **BASE_TEST_CONFIG, **extra_config}
        )
    return _make


@pytest.fixture
def app(app_factory):
    return app_factory()


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def auth_client(client):
    client.post("/login", data={"password": "test-password"})
    return client


@pytest.fixture
def auth_client_factory(app_factory):
    """A logged-in client for an app_factory(**extra_config) variant, built
    and logged in in one call."""
    def _make(**extra_config):
        c = app_factory(**extra_config).test_client()
        c.post("/login", data={"password": "test-password"})
        return c
    return _make


@pytest.fixture
def jpeg_bytes():
    """An in-memory JPEG, sized/colored per call — the "just need a valid
    uploadable image" case used throughout the upload/photo tests."""
    def _make(color="red", size=(50, 50)):
        buf = BytesIO()
        Image.new("RGB", size, color=color).save(buf, format="JPEG")
        buf.seek(0)
        return buf
    return _make


@pytest.fixture
def heic_bytes():
    """Same idea as jpeg_bytes, but HEIC — for exercising the pillow-heif
    conversion path (FEATURES.md F11)."""
    def _make(color="green", size=(100, 100)):
        buf = BytesIO()
        Image.new("RGB", size, color=color).save(buf, format="HEIF", quality=80)
        buf.seek(0)
        return buf
    return _make


def _people_dir(app):
    """The people/ dir for an app built by app_factory/auth_client_factory
    — the accounts-flow test files' equivalent of the people_dir fixture
    above, keyed off an app instance rather than the stories_dir fixture
    directly (most of those tests build their own accounts_app fixture)."""
    return app.config["STORIES_DIR"] / "people"


def _request_account(client, username="papa", password="hunter22", display_name="Papa",
                      invite_code="test-password", note=""):
    """POST to /request-account with sensible defaults for the common
    case, every field overridable for tests exercising a specific
    rejection (bad invite code, duplicate username, ...)."""
    return client.post(
        "/request-account",
        data={
            "display_name": display_name, "username": username, "password": password,
            "invite_code": invite_code, "note": note,
        },
    )


def _bootstrap_admin(client, username="papa", password="hunter22"):
    """Submit the very first request, which auto-approves as admin, leaving
    the client logged out (the request flow never logs anyone in) — caller
    logs in afterward if needed."""
    return _request_account(client, username=username, password=password, display_name="Papa")


def _login(client, username, password):
    return client.post("/login", data={"username": username, "password": password})


@pytest.fixture
def make_story():
    """A storage.Story with created/updated defaulted to None — the shape
    every purely in-memory (no filesystem) storage-function test needs."""
    def _make(id_, date_, title=None, **kwargs):
        return storage.Story(
            id=id_, title=title if title is not None else id_, date=date_,
            created=None, updated=None, **kwargs,
        )
    return _make


# --- F40: a book with a story kept to a group -----------------------------------


@pytest.fixture
def scoped_app(app_factory):
    """A book with one public story, one scoped to "just us", an admin who
    is NOT in that group, and a family member who is."""
    app = app_factory(ACCOUNTS_ENABLED=True)
    stories_dir = app.config["STORIES_DIR"]
    people_dir = storage.people_dir(stories_dir)
    people_dir.mkdir(parents=True, exist_ok=True)

    admin_slug = people.create_person(people_dir, "Papa")
    member_slug = people.create_person(people_dir, "Maman")
    accounts.create_account(people_dir, admin_slug, "papa", "hunter22", "admin")
    accounts.create_account(people_dir, member_slug, "maman", "hunter22", "family")

    groups.create_group(stories_dir, "Just us", members=[member_slug])

    app.config["PUBLIC_ID"] = storage.create_story(
        stories_dir, "A day out", date(2026, 1, 1), "public body", author="Papa"
    )
    app.config["SCOPED_ID"] = storage.create_story(
        stories_dir, "The secret", date(2026, 2, 1), "scoped body",
        author="Maman", audience=["just-us"], milestone="First word",
    )
    return app


@pytest.fixture
def outsider(scoped_app):
    """The admin, who is deliberately not in the group — F40's values call
    is that managing groups grants no reading privilege."""
    client = scoped_app.test_client()
    _login(client, "papa", "hunter22")
    return client


@pytest.fixture
def insider(scoped_app):
    client = scoped_app.test_client()
    _login(client, "maman", "hunter22")
    return client

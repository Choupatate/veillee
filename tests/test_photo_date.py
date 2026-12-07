"""FEATURES.md F66: a story dated the day its photo was taken.

Two readers of the same thing, so two halves here: `storage.photo_taken_on`
(Pillow, for the share sheet, where no browser stands between the phone and
the server) and `photo-date.js` (the browser, for everything the editor and
the instant page upload). The second is unit-tested on hand-built TIFF
blocks under Node; this file runs it on **real** JPEG and HEIC files written
by Pillow, the way a phone writes them, so a hand-built fixture that
happens to agree with a hand-written parser cannot be the whole story.
"""

import io
import json
import shutil
import subprocess
from datetime import date
from pathlib import Path

import pytest
from PIL import Image
from werkzeug.datastructures import FileStorage

from app import storage
from app.routes_pages import SHARE_FILES_FIELD

REPO_ROOT = Path(__file__).resolve().parent.parent
NODE = shutil.which("node")


def _photo_bytes(taken=None, fmt="JPEG", digitized=None):
    image = Image.new("RGB", (64, 48), (200, 120, 60))
    exif = Image.Exif()
    exif[0x010F] = "Test camera"
    sub = exif.get_ifd(0x8769)
    if taken:
        sub[0x9003] = taken
    if digitized:
        sub[0x9004] = digitized
    buf = io.BytesIO()
    image.save(buf, format=fmt, exif=exif.tobytes())
    return buf.getvalue()


def _upload(data, name="IMG_0001.jpg"):
    return FileStorage(stream=io.BytesIO(data), filename=name)


# --- storage.photo_taken_on --------------------------------------------------


def test_reads_the_day_a_jpeg_was_taken():
    upload = _upload(_photo_bytes("2023:06:18 14:02:11"))
    assert storage.photo_taken_on(upload) == date(2023, 6, 18)


def test_reads_the_day_a_heic_was_taken():
    upload = _upload(_photo_bytes("2021:02:03 09:00:00", fmt="HEIF"), "IMG_0001.HEIC")
    assert storage.photo_taken_on(upload) == date(2021, 2, 3)


def test_falls_back_to_digitized():
    upload = _upload(_photo_bytes(digitized="2020:01:02 00:00:00"))
    assert storage.photo_taken_on(upload) == date(2020, 1, 2)


def test_rewinds_the_stream_so_the_photo_can_still_be_saved(tmp_path):
    upload = _upload(_photo_bytes("2023:06:18 14:02:11"))
    storage.photo_taken_on(upload)
    filename = storage.save_image_to(tmp_path, upload)
    assert (tmp_path / filename).is_file()


def test_the_saved_copy_keeps_no_exif(tmp_path):
    """Re-encoding drops the metadata, as it always has: the date is read
    and used, the camera serial number and the GPS are not kept."""
    upload = _upload(_photo_bytes("2023:06:18 14:02:11"))
    filename = storage.save_image_to(tmp_path, upload)
    with Image.open(tmp_path / filename) as saved:
        assert not saved.getexif().get_ifd(0x8769)


@pytest.mark.parametrize("data", [
    b"not an image at all",
    b"",
])
def test_unreadable_files_are_just_undated(data):
    assert storage.photo_taken_on(_upload(data)) is None


def test_a_photo_with_no_date_is_undated():
    assert storage.photo_taken_on(_upload(_photo_bytes())) is None


@pytest.mark.parametrize("text, expected", [
    ("2023:06:18 14:02:11", date(2023, 6, 18)),
    ("2024:02:29 00:00:00", date(2024, 2, 29)),
    ("1925:07:14 00:00:00", date(1925, 7, 14)),
    ("2023:02:29 00:00:00", None),
    ("0000:00:00 00:00:00", None),
    ("1970:01:01 00:00:00", None),
    ("1980:01:01 00:00:00", None),
    ("1899:12:31 00:00:00", None),
    ("    :  :     :  :  ", None),
    ("2026:12:08 23:59:59", date(2026, 12, 8)),
    ("2026:12:09 00:00:00", None),
    (None, None),
])
def test_parse_exif_date(text, expected):
    assert storage.parse_exif_date(text, today=date(2026, 12, 7)) == expected


# --- the share sheet ---------------------------------------------------------


def _share(client, *files):
    headers = {"Sec-Fetch-Site": "none", "Sec-Fetch-Mode": "navigate"}
    data = {SHARE_FILES_FIELD: [(io.BytesIO(b), f"IMG_{i}.jpg") for i, b in enumerate(files)]}
    return client.post("/share", data=data, content_type="multipart/form-data",
                       headers=headers)


def _only_story(stories_dir):
    stories = storage.list_stories(stories_dir)
    assert len(stories) == 1
    return storage.get_story(stories_dir, stories[0].id)


def test_a_shared_old_photo_is_dated_when_it_was_taken(auth_client, stories_dir):
    resp = _share(auth_client, _photo_bytes("2023:06:18 14:02:11"))
    assert resp.status_code == 302
    story = _only_story(stories_dir)
    assert story.date == date(2023, 6, 18)
    # The folder is named for that day too, and it never gets renamed.
    assert story.id.startswith("2023-06-18-")
    assert story.draft


def test_several_shared_photos_take_the_earliest_day(auth_client, stories_dir):
    _share(auth_client,
           _photo_bytes("2023:06:18 14:02:11"),
           _photo_bytes("2023:06:17 09:00:00"),
           _photo_bytes())
    story = _only_story(stories_dir)
    assert story.date == date(2023, 6, 17)
    assert story.body.count("![](") == 3


def test_a_shared_photo_with_no_date_is_dated_today(auth_client, stories_dir):
    _share(auth_client, _photo_bytes())
    assert _only_story(stories_dir).date == date.today()


# --- the pages carry the browser half ----------------------------------------


@pytest.mark.parametrize("url", ["/new", "/new-instant"])
def test_the_writing_pages_load_the_reader_and_its_note(auth_client, url):
    html = auth_client.get(url).data.decode()
    assert "js/photo-date.js" in html
    assert 'id="date-from-photo"' in html
    assert "Use that date" in html


def test_the_note_is_translated(auth_client):
    auth_client.set_cookie("storybook-lang", "fr")
    html = auth_client.get("/new-instant").data.decode()
    assert "Prendre cette date" in html
    from app import i18n
    strings = i18n.js_strings("fr")
    assert strings["Dated {date}, from the photo."] == "Daté du {date}, d'après la photo."
    assert strings["This photo was taken on {date}."] == "Cette photo a été prise le {date}."


# --- the browser half, on real files -----------------------------------------


@pytest.mark.skipif(NODE is None, reason="node not available on PATH")
@pytest.mark.parametrize("fmt, taken, expected", [
    ("JPEG", "2023:06:18 14:02:11", "2023-06-18"),
    ("HEIF", "2021:02:03 09:00:00", "2021-02-03"),
    ("PNG", "2022:10:11 08:00:00", None),  # decided below, from Pillow
    ("JPEG", None, None),
])
def test_photo_date_js_reads_real_files(tmp_path, fmt, taken, expected):
    path = tmp_path / f"photo.{fmt.lower()}"
    path.write_bytes(_photo_bytes(taken, fmt=fmt))
    script = (
        "const P = require(process.argv[1]);"
        "const bytes = new Uint8Array(require('fs').readFileSync(process.argv[2]));"
        "console.log(JSON.stringify(P.takenDate(bytes, '2026-12-07')));"
    )
    result = subprocess.run(
        [NODE, "-e", script, str(REPO_ROOT / "app/static/js/photo-date.js"), str(path)],
        capture_output=True, text=True, timeout=30,
    )
    assert result.returncode == 0, result.stderr
    got = json.loads(result.stdout)
    if fmt == "PNG":
        # A PNG's eXIf chunk is a bare TIFF block. Whatever the scanner
        # makes of it, it must agree with what Pillow reads.
        expected = storage.photo_taken_on(_upload(path.read_bytes()))
        expected = expected.isoformat() if expected else None
    assert got == expected

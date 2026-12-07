"""FEATURES.md F74: videos.

Storage, rendering, the EPUB and the API are tested with a stand-in for
ffmpeg; one test at the end runs the real conversion end to end and is
skipped where ffmpeg is not installed.
"""

import io
import shutil
import subprocess
from datetime import date

import pytest
from werkzeug.datastructures import FileStorage

from app import epub, storage, video
from app.rendering import render_markdown


def _upload(name="clip.mov", data=b"not really a video"):
    return FileStorage(stream=io.BytesIO(data), filename=name, content_type="video/quicktime")


def _fake_transcode(src, mp4, poster):
    mp4.write_bytes(b"mp4 of " + src.read_bytes())
    poster.write_bytes(b"jpeg")


def _broken_transcode(src, mp4, poster):
    raise RuntimeError("ffmpeg could not read it")


@pytest.fixture
def story_id(stories_dir):
    return storage.create_story(stories_dir, "School play", date(2025, 6, 20), "")


# --- storage --------------------------------------------------------------------

def test_an_upload_waits_as_uploaded_under_the_next_number(stories_dir, story_id):
    name, incoming = storage.save_video_upload(stories_dir, story_id, _upload())
    assert (name, incoming) == ("video-001.mp4", "video-001.mov")
    assert (stories_dir / story_id / ".incoming" / "video-001.mov").read_bytes() == b"not really a video"
    assert storage.video_status(stories_dir, story_id, name) == "converting"
    name2, _ = storage.save_video_upload(stories_dir, story_id, _upload("b.MP4"))
    assert name2 == "video-002.mp4"


def test_only_video_formats_are_taken(stories_dir, story_id):
    for bad in ("x.exe", "x.jpg", "noextension", "x.mp3"):
        with pytest.raises(ValueError):
            storage.save_video_upload(stories_dir, story_id, _upload(bad))


def test_a_missing_story_is_not_found(stories_dir):
    with pytest.raises(FileNotFoundError):
        storage.save_video_upload(stories_dir, "2025-01-01-nope", _upload())


def test_converting_files_the_mp4_and_poster_and_drops_the_original(stories_dir, story_id):
    name, incoming = storage.save_video_upload(stories_dir, story_id, _upload())
    assert storage.finish_video(stories_dir, story_id, incoming, _fake_transcode)
    folder = stories_dir / story_id
    assert (folder / "video-001.mp4").read_bytes() == b"mp4 of not really a video"
    assert (folder / "video-001.jpg").is_file()
    assert not list((folder / ".incoming").iterdir())
    assert storage.video_status(stories_dir, story_id, name) == "ready"
    assert storage.pending_videos(stories_dir) == []


def test_a_failed_conversion_keeps_the_original(stories_dir, story_id):
    name, incoming = storage.save_video_upload(stories_dir, story_id, _upload())
    assert not storage.finish_video(stories_dir, story_id, incoming, _broken_transcode)
    kept = stories_dir / story_id / ".incoming" / "video-001.mov.failed"
    assert kept.read_bytes() == b"not really a video"
    assert storage.video_status(stories_dir, story_id, name) == "failed"
    # Not retried on every restart, and its number is never handed out again.
    assert storage.pending_videos(stories_dir) == []
    assert storage.save_video_upload(stories_dir, story_id, _upload())[0] == "video-002.mp4"


def test_a_restart_finds_what_was_waiting(stories_dir, story_id):
    storage.save_video_upload(stories_dir, story_id, _upload())
    assert storage.pending_videos(stories_dir) == [(story_id, "video-001.mov")]


def test_status_refuses_anything_but_a_video_name(stories_dir, story_id):
    for name in ("../x.mp4", "photo-001.jpg", "video-1.mp4", ""):
        assert storage.video_status(stories_dir, story_id, name) is None


def test_finish_refuses_names_it_did_not_make(stories_dir, story_id):
    assert not storage.finish_video(stories_dir, story_id, "../../etc/passwd", _fake_transcode)
    assert not storage.finish_video(stories_dir, "../x", "video-001.mov", _fake_transcode)


# --- rendering and the EPUB -------------------------------------------------------

def test_a_video_reference_renders_as_a_player_with_its_poster():
    html = render_markdown("![The play](video-001.mp4)", "/story/s/media")
    assert '<video class="story__video"' in html
    assert 'src="/story/s/media/video-001.mp4"' in html
    assert 'poster="/story/s/media/video-001.jpg"' in html
    assert 'preload="none"' in html and "controls" in html
    assert "<figcaption>The play</figcaption>" in html
    assert "<img" not in html


def test_photos_and_outside_links_are_not_videos():
    html = render_markdown("![](photo-001.jpg) ![](https://x.test/video-001.mp4) ![](clip.mp4)", "/m")
    assert "<video" not in html


def test_the_epub_carries_the_still_not_the_video():
    html = render_markdown("Before\n\n![](video-001.mp4)", "/story/2025-06-20-play/media")
    out = epub._videos_as_stills(html)
    assert "<video" not in out
    assert '<img src="/story/2025-06-20-play/media/video-001.jpg"' in out


# --- the API --------------------------------------------------------------------

@pytest.fixture
def queued(monkeypatch):
    jobs = []
    monkeypatch.setattr(video, "available", lambda: True)
    monkeypatch.setattr(video, "enqueue", lambda *job: jobs.append(job))
    return jobs


def test_upload_answers_at_once_and_queues_the_conversion(auth_client, stories_dir, story_id, queued):
    resp = auth_client.post(f"/api/stories/{story_id}/videos",
                            data={"file": (io.BytesIO(b"vid"), "IMG_0001.MOV")},
                            content_type="multipart/form-data")
    assert resp.status_code == 202
    assert resp.get_json() == {"filename": "video-001.mp4", "status": "converting"}
    assert queued == [(stories_dir, story_id, "video-001.mov")]
    status = auth_client.get(f"/api/stories/{story_id}/videos/video-001.mp4").get_json()
    assert status["status"] == "converting"
    storage.finish_video(stories_dir, story_id, "video-001.mov", _fake_transcode)
    assert auth_client.get(f"/api/stories/{story_id}/videos/video-001.mp4").get_json()["status"] == "ready"
    media = auth_client.get(f"/story/{story_id}/media/video-001.mp4", headers={"Range": "bytes=0-2"})
    assert media.status_code == 206


def test_a_video_may_be_bigger_than_any_other_upload(app_factory, stories_dir, story_id, queued):
    """The app-wide cap still applies to everything else; only the video
    route is let past it — and before CSRF reads the form."""
    import re
    app = app_factory(MAX_CONTENT_LENGTH=1024, WTF_CSRF_ENABLED=True)
    client = app.test_client()
    page = client.get("/login").data.decode()
    token = re.search(r'name="csrf_token"[^>]*value="([^"]+)"', page).group(1)
    client.post("/login", data={"password": "test-password", "csrf_token": token})
    # Logging in starts a new session, so the page's token is fetched after.
    page = client.get("/").data.decode()
    token = re.search(r'name="csrf-token" content="([^"]+)"', page).group(1)
    big = b"x" * 4096
    photo = client.post(f"/api/stories/{story_id}/images", headers={"X-CSRFToken": token},
                        data={"file": (io.BytesIO(big), "p.jpg")}, content_type="multipart/form-data")
    assert photo.status_code == 413
    clip = client.post(f"/api/stories/{story_id}/videos", headers={"X-CSRFToken": token},
                       data={"file": (io.BytesIO(big), "c.mp4")}, content_type="multipart/form-data")
    assert clip.status_code == 202


def test_no_ffmpeg_means_no_video_and_says_why(auth_client, story_id, monkeypatch):
    monkeypatch.setattr(video, "available", lambda: False)
    resp = auth_client.post(f"/api/stories/{story_id}/videos",
                            data={"file": (io.BytesIO(b"v"), "a.mp4")}, content_type="multipart/form-data")
    assert resp.status_code == 503
    assert "ffmpeg" in resp.get_json()["error"]
    assert 'id="editor-video"' not in auth_client.get(f"/edit/{story_id}").data.decode()


def test_the_editor_offers_a_video_when_it_can(auth_client, story_id, queued):
    html = auth_client.get(f"/edit/{story_id}").data.decode()
    assert 'id="editor-video"' in html and 'accept="video/*"' in html
    assert f'data-max-bytes="{video.MAX_UPLOAD_BYTES}"' in html


def test_a_bad_format_and_a_stranger_are_refused(auth_client, app, story_id, queued):
    resp = auth_client.post(f"/api/stories/{story_id}/videos",
                            data={"file": (io.BytesIO(b"v"), "a.exe")}, content_type="multipart/form-data")
    assert resp.status_code == 400
    anon = app.test_client().post(f"/api/stories/{story_id}/videos",
                       data={"file": (io.BytesIO(b"v"), "a.mp4")}, content_type="multipart/form-data")
    assert anon.status_code in (302, 401)
    assert queued == []


def test_the_story_page_loads_the_watcher_only_with_a_video(auth_client, stories_dir, story_id):
    assert "js/video.js" not in auth_client.get(f"/story/{story_id}").data.decode()
    story = storage.get_story(stories_dir, story_id)
    storage.save_story(stories_dir, story_id, story.title, story.date, "![](video-001.mp4)")
    html = auth_client.get(f"/story/{story_id}").data.decode()
    assert "js/video.js" in html and 'id="video-strings"' in html


def test_it_is_in_french_too(auth_client, story_id, queued):
    auth_client.set_cookie("storybook-lang", "fr")
    assert "Ajouter une vidéo" in auth_client.get(f"/edit/{story_id}").data.decode()


# --- the real thing ---------------------------------------------------------------

@pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="ffmpeg not installed")
def test_a_phone_video_comes_out_as_an_mp4_without_its_location(auth_client, stories_dir, story_id, tmp_path):
    source = tmp_path / "IMG_0001.mov"
    subprocess.run([
        "ffmpeg", "-loglevel", "error", "-y",
        "-f", "lavfi", "-i", "testsrc=size=320x240:rate=15:duration=2",
        "-f", "lavfi", "-i", "sine=duration=2",
        "-c:v", "mpeg4", "-c:a", "aac", "-shortest",
        "-metadata", "location=+48.8584+002.2945/", str(source),
    ], check=True)
    resp = auth_client.post(f"/api/stories/{story_id}/videos",
                            data={"file": (io.BytesIO(source.read_bytes()), "IMG_0001.MOV")},
                            content_type="multipart/form-data")
    assert resp.status_code == 202
    video.wait_for_queue()
    status = auth_client.get(f"/api/stories/{story_id}/videos/video-001.mp4").get_json()
    assert status["status"] == "ready"
    mp4 = stories_dir / story_id / "video-001.mp4"
    probe = subprocess.run(["ffprobe", "-v", "error", "-show_entries",
                            "stream=codec_name:format_tags", "-of", "default=nw=1", str(mp4)],
                           capture_output=True, text=True, check=True).stdout
    assert "codec_name=h264" in probe and "codec_name=aac" in probe
    assert "48.8584" not in probe and "location" not in probe
    assert (stories_dir / story_id / "video-001.jpg").stat().st_size > 0

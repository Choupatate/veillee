"""Videos (FEATURES.md F74): turning whatever a phone recorded into one MP4
that every browser plays.

An iPhone records HEVC in a .mov that Android and Windows browsers often
cannot play, and every phone writes the place it was filmed into the file.
So the book never keeps a video as uploaded: `ffmpeg` converts it to H.264
and AAC in an MP4 (at most 1920 pixels on its long side, metadata dropped)
and takes a still from it for the poster.

A conversion can take minutes on a small NAS, so it never happens inside a
request. `enqueue` hands it to one background thread — one, so a family
uploading a holiday does not put every core of the box to work at once —
and the page asks how it is going (`storage.video_status`). The files
themselves are all `storage.py`'s business (`save_video_upload`,
`finish_video`); this module only runs ffmpeg and the queue.

ffmpeg is a system program, not a Python package: the Docker image
installs it, and a checkout without it simply has no video button
(`available()` is false and the upload route says why).
"""

import logging
import os
import queue
import shutil
import subprocess
import threading
from pathlib import Path

from . import storage

log = logging.getLogger(__name__)

# What one upload may weigh (the family's choice when F74 was designed:
# room for a school play, at the cost of a large backup).
MAX_UPLOAD_BYTES = 1024 * 1024 * 1024

# Long enough for an hour of 4K on a slow NAS; short enough that a stuck
# ffmpeg does not hold the queue forever.
TIMEOUT_SECONDS = 3 * 60 * 60

_queue: "queue.Queue[tuple[Path, str, str]]" = queue.Queue()
_worker = None
_worker_lock = threading.Lock()


def available() -> bool:
    return shutil.which("ffmpeg") is not None


def _run(args):
    subprocess.run(
        ["ffmpeg", "-nostdin", "-hide_banner", "-loglevel", "error", "-y", *args],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
        timeout=TIMEOUT_SECONDS,
    )


def transcode(src: Path, mp4_path: Path, poster_path: Path) -> None:
    """Write `src` as a web-playable MP4 at `mp4_path` and a JPEG still at
    `poster_path`, each through a temporary file renamed into place, so a
    half-written video is never served."""
    part = mp4_path.with_name(mp4_path.name + ".part")
    try:
        _run([
            "-i", str(src),
            "-map", "0:v:0", "-map", "0:a:0?",
            "-map_metadata", "-1", "-map_chapters", "-1",
            "-vf", "scale='min(1920,iw)':'min(1920,ih)':force_original_aspect_ratio=decrease"
                   ":force_divisible_by=2,format=yuv420p",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "23", "-threads", "2",
            "-c:a", "aac", "-b:a", "128k", "-ac", "2",
            "-movflags", "+faststart",
            "-f", "mp4", str(part),
        ])
        os.replace(part, mp4_path)
    finally:
        part.unlink(missing_ok=True)

    poster_part = poster_path.with_name(poster_path.name + ".part")
    try:
        # A second in, past the black first frame most phones record; a
        # clip shorter than that gets its very first frame.
        for at in ("1", "0"):
            _run(["-ss", at, "-i", str(mp4_path), "-frames:v", "1", "-q:v", "3",
                  "-f", "image2", "-c:v", "mjpeg", str(poster_part)])
            if poster_part.is_file() and poster_part.stat().st_size:
                os.replace(poster_part, poster_path)
                break
    except subprocess.SubprocessError:
        log.warning("No poster for %s", mp4_path)  # the video itself is fine
    finally:
        poster_part.unlink(missing_ok=True)


def _work():
    while True:
        stories_dir, story_id, incoming_name = _queue.get()
        try:
            ok = storage.finish_video(stories_dir, story_id, incoming_name, transcode)
            if not ok:
                log.warning("Could not convert %s/%s", story_id, incoming_name)
        except Exception:
            log.exception("Converting %s/%s failed", story_id, incoming_name)
        finally:
            _queue.task_done()


def enqueue(stories_dir, story_id: str, incoming_name: str) -> None:
    global _worker
    with _worker_lock:
        if _worker is None or not _worker.is_alive():
            _worker = threading.Thread(target=_work, name="video-convert", daemon=True)
            _worker.start()
    _queue.put((Path(stories_dir), story_id, incoming_name))


def resume_pending(stories_dir) -> int:
    """Queue every video a stopped server left waiting. Returns how many."""
    if not available():
        return 0
    pending = storage.pending_videos(stories_dir)
    for story_id, name in pending:
        enqueue(stories_dir, story_id, name)
    return len(pending)


def wait_for_queue() -> None:
    """Block until every queued conversion is done — for tests."""
    _queue.join()

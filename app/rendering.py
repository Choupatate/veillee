"""Markdown -> HTML rendering for story bodies."""

import re
import threading
import xml.etree.ElementTree as etree

import markdown
from markdown.extensions import Extension
from markdown.treeprocessors import Treeprocessor

EXTENSIONS = [
    "pymdownx.caret",
    "pymdownx.tilde",
    "pymdownx.mark",
    "smarty",
    "tables",
    "sane_lists",
]

_VIDEO_SRC_RE = re.compile(r"^video-\d{3}\.mp4$")
_ABSOLUTE_SRC_RE = re.compile(r"^([a-z]+:)?//|^/")


class _StoryImageTreeprocessor(Treeprocessor):
    """Rewrites bare image srcs to a media URL and wraps images in <figure>,
    turning non-empty alt text into a <figcaption>. `media_base` is a path
    prefix like "/story/<id>/media" or "/people/<slug>/media" (FEATURES.md
    F14 generalized this from a hardcoded story path so person pages can
    share the same rendering).

    A paragraph holding nothing but images becomes one <figure> per image
    (FEATURES.md F35). Editors insert an image at the cursor, so two photos
    added in a row land in the same paragraph — as bare inline <img> they'd
    escape the figure styling entirely and render at full pixel width. An
    image genuinely mixed in with text is left inline, since that's what
    the author wrote; CSS keeps it inside the column."""

    def __init__(self, md, media_base):
        super().__init__(md)
        self.media_base = media_base

    def run(self, root):
        self._process(root)
        return root

    def _is_images_only_paragraph(self, el):
        if el.tag != "p" or len(el) == 0:
            return False
        if (el.text or "").strip():
            return False
        return all(
            child.tag == "img" and not (child.tail or "").strip() for child in el
        )

    def _process(self, parent):
        rebuilt = []
        changed = False
        for child in parent:
            if self._is_images_only_paragraph(child):
                figures = []
                for img in child:
                    self._rewrite_src(img)
                    figures.append(self._build_figure(img))
                figures[-1].tail = child.tail
                rebuilt.extend(figures)
                changed = True
            else:
                if child.tag == "img":
                    self._rewrite_src(child)
                    if child.get("data-video"):
                        self._as_video(child)
                self._process(child)
                rebuilt.append(child)
        if changed:
            parent[:] = rebuilt

    def _rewrite_src(self, img):
        src = img.get("src", "")
        if src and not _ABSOLUTE_SRC_RE.match(src):
            if _VIDEO_SRC_RE.match(src):
                img.set("data-video", "1")
            img.set("src", f"{self.media_base}/{src}")

    @staticmethod
    def _as_video(el):
        """F74: a story refers to its video the way it refers to a photo,
        `![caption](video-001.mp4)`, so the markdown stays readable in any
        editor. Here that becomes a player, with the still taken from it
        on conversion as its poster. preload="none": a page of three
        videos must not start downloading three of them."""
        src = el.attrib.pop("src", "")
        el.attrib.pop("alt", None)
        el.attrib.pop("data-video", None)
        el.tag = "video"
        el.set("controls", "controls")
        el.set("preload", "none")
        el.set("playsinline", "playsinline")
        el.set("class", "story__video")
        el.set("src", src)
        el.set("poster", src[: -len(".mp4")] + ".jpg")
        el.text = ""

    def _build_figure(self, img):
        figure = etree.Element("figure")
        img_copy = etree.SubElement(figure, "img")
        img_copy.set("src", img.get("src", ""))
        alt = img.get("alt", "")
        img_copy.set("alt", alt)
        if img.get("data-video"):
            self._as_video(img_copy)
        if alt:
            figcaption = etree.SubElement(figure, "figcaption")
            figcaption.text = alt
        return figure


class _StoryImageExtension(Extension):
    def __init__(self, media_base, **kwargs):
        self.media_base = media_base
        super().__init__(**kwargs)

    def extendMarkdown(self, md):
        md.treeprocessors.register(
            _StoryImageTreeprocessor(md, self.media_base), "story_images", 5
        )


_local = threading.local()


def _get_markdown() -> markdown.Markdown:
    """One `markdown.Markdown` instance per thread, reused across calls
    (`.reset()` between conversions) instead of rebuilding the extension
    chain on every story/book render. Thread-local rather than a single
    module-global so concurrent requests handled by different threads never
    share (and race on) the same parser state."""
    md = getattr(_local, "md", None)
    if md is None:
        md = markdown.Markdown(extensions=EXTENSIONS + [_StoryImageExtension(media_base="")])
        _local.md = md
    return md


def render_markdown(body: str, media_base: str) -> str:
    """Render markdown to HTML, rewriting bare image srcs to
    `<media_base>/<filename>` and wrapping them in <figure>. `media_base` is
    a path prefix with no trailing slash, e.g. "/story/<id>/media"."""
    md = _get_markdown()
    md.treeprocessors["story_images"].media_base = media_base
    md.reset()
    return md.convert(body or "")

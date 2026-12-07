// Plain-Node tests for app/static/js/player-logic.js — no framework, no
// npm dependency. Wired into the pytest suite by test_tree_logic_js.py.
import assert from "node:assert/strict";
import { createRequire } from "node:module";

const require = createRequire(import.meta.url);
const { formatTime, opensInFrame, cleanState, STALE_MS } = require("../../app/static/js/player-logic.js");

let passed = 0;
function check(name, fn) { fn(); passed++; console.log("ok -", name); }

const PAGE = "https://book.test/story/2025-08-01-sea";
const click = (href, extra = {}) => ({ href, pageHref: PAGE, button: 0, modified: false, download: false, target: "", ...extra });

check("times read as m:ss, and h:mm:ss past the hour", () => {
  assert.equal(formatTime(0), "0:00");
  assert.equal(formatTime(9.7), "0:09");
  assert.equal(formatTime(75), "1:15");
  assert.equal(formatTime(3725), "1:02:05");
  assert.equal(formatTime(NaN), "0:00");
  assert.equal(formatTime(-4), "0:00");
});

check("an ordinary link to another page of the book opens in the frame", () => {
  assert.equal(opensInFrame(click("https://book.test/")), true);
  assert.equal(opensInFrame(click("https://book.test/people/grandma")), true);
  assert.equal(opensInFrame(click("https://book.test/story/2025-08-01-sea?x=1")), true);
});

check("a jump within the page is not a navigation", () => {
  assert.equal(opensInFrame(click(PAGE + "#memo")), false);
  assert.equal(opensInFrame(click("https://book.test/#year-2024")), true);
});

check("new tabs, modifier keys, other buttons and downloads are left alone", () => {
  assert.equal(opensInFrame(click("https://book.test/", { target: "_blank" })), false);
  assert.equal(opensInFrame(click("https://book.test/", { modified: true })), false);
  assert.equal(opensInFrame(click("https://book.test/", { button: 1 })), false);
  assert.equal(opensInFrame(click("https://book.test/", { download: true })), false);
  assert.equal(opensInFrame(click("https://book.test/", { target: "_self" })), true);
});

check("other sites, logging out, exports and media files are left alone", () => {
  assert.equal(opensInFrame(click("https://elsewhere.test/")), false);
  assert.equal(opensInFrame(click("mailto:a@b.test")), false);
  assert.equal(opensInFrame(click("https://book.test/logout")), false);
  assert.equal(opensInFrame(click("https://book.test/export")), false);
  assert.equal(opensInFrame(click("https://book.test/book.epub")), false);
  assert.equal(opensInFrame(click("https://book.test/year/2025.epub")), false);
  assert.equal(opensInFrame(click("https://book.test/story/a/media/memo-001.webm")), false);
  assert.equal(opensInFrame(click("https://book.test/static/js/x.js")), false);
});

check("junk is never a frame navigation", () => {
  assert.equal(opensInFrame(null), false);
  assert.equal(opensInFrame({}), false);
  assert.equal(opensInFrame(click("not a url", { pageHref: "also not" })), false);
});

const NOW = 1_800_000_000_000;
const good = { src: "/story/2025-08-01-sea/media/memo-001.webm", title: "The sea", book: "Veillée",
  artwork: "/static/icons/icon-512.png", href: "/story/2025-08-01-sea",
  time: 42.5, playing: true, savedAt: NOW - 1000 };

check("a recent saved position comes back as saved", () => {
  assert.deepEqual(cleanState(good, NOW), good);
});

check("anything but a memo of this book is refused", () => {
  for (const src of ["https://evil.test/a.mp3", "/static/x.mp3", "//evil.test/story/a/media/b", "/story/../media/x", "javascript:alert(1)", 5]) {
    assert.equal(cleanState({ ...good, src }, NOW), null, String(src));
  }
});

check("a stale or future-dated position is dropped", () => {
  assert.equal(cleanState({ ...good, savedAt: NOW - STALE_MS - 1 }, NOW), null);
  assert.equal(cleanState({ ...good, savedAt: NOW + 5000 }, NOW), null);
  assert.equal(cleanState({ ...good, savedAt: "x" }, NOW), null);
});

check("loose fields are tidied rather than trusted", () => {
  const out = cleanState({ ...good, href: "//evil.test/", time: -3, playing: "yes", title: 7,
    artwork: "https://evil.test/a.png" }, NOW);
  assert.equal(out.artwork, "");
  assert.equal(out.href, null);
  assert.equal(out.time, 0);
  assert.equal(out.playing, false);
  assert.equal(out.title, "");
  assert.equal(cleanState(null, NOW), null);
});

console.log(`\n${passed} checks passed`);

// Plain-Node tests for app/static/js/catchup-logic.js — no framework, no
// npm dependency, run via `node tests/js/catchup_logic_test.mjs`. Wired
// into the pytest suite by test_tree_logic_js.py, which skips gracefully if
// node isn't on PATH.
import assert from "node:assert/strict";
import { createRequire } from "node:module";

const require = createRequire(import.meta.url);
const C = require("../../app/static/js/catchup-logic.js");
const { groupByDay, take, draftFor, MAX_PHOTOS } = C;

let passed = 0;

function check(name, fn) {
  fn();
  passed++;
  console.log("ok -", name);
}

const TODAY = "2026-12-07";

check("photos group by day, oldest day first, in the order picked", () => {
  const days = groupByDay([
    { index: 0, date: "2026-08-03" },
    { index: 1, date: "2026-08-01" },
    { index: 2, date: "2026-08-03" },
    { index: 3, date: "2026-08-01" },
  ], TODAY);
  assert.deepEqual(days, [
    { date: "2026-08-01", indexes: [1, 3], undated: false },
    { date: "2026-08-03", indexes: [0, 2], undated: false },
  ]);
});

check("an undated photo joins today's day, and the day says so", () => {
  const days = groupByDay([
    { index: 0, date: null },
    { index: 1, date: "2026-08-01" },
    { index: 2, date: "garbage" },
  ], TODAY);
  assert.deepEqual(days, [
    { date: "2026-08-01", indexes: [1], undated: false },
    { date: TODAY, indexes: [0, 2], undated: true },
  ]);
});

check("a dated photo taken today shares the undated photos' day", () => {
  const days = groupByDay([{ index: 0, date: TODAY }, { index: 1, date: null }], TODAY);
  assert.deepEqual(days, [{ date: TODAY, indexes: [0, 1], undated: true }]);
});

check("junk items are skipped, nothing is an empty list", () => {
  assert.deepEqual(groupByDay(null, TODAY), []);
  assert.deepEqual(groupByDay([null, {}, { index: "1", date: TODAY }], TODAY), []);
  assert.deepEqual(groupByDay([{ index: 0, date: null }], ""), []);
});

check("one go takes at most MAX_PHOTOS and says how many are left", () => {
  assert.deepEqual(take(3), { taken: 3, left: 0 });
  assert.deepEqual(take(MAX_PHOTOS), { taken: MAX_PHOTOS, left: 0 });
  assert.deepEqual(take(MAX_PHOTOS + 7), { taken: MAX_PHOTOS, left: 7 });
  assert.deepEqual(take(-1), { taken: 0, left: 0 });
  assert.deepEqual(take("x"), { taken: 0, left: 0 });
});

check("a day's draft: first photo the cover, the line, then the rest", () => {
  assert.deepEqual(draftFor(" At the lake ", ["photo-001.jpg", "photo-002.jpg", "photo-003.png"]), {
    cover: "photo-001.jpg",
    markdown: "At the lake\n\n![](photo-002.jpg)\n\n![](photo-003.png)",
    title: "At the lake",
  });
});

check("no line: the photos alone, and no title (the server names it)", () => {
  assert.deepEqual(draftFor("", ["photo-001.jpg", "photo-002.jpg"]), {
    cover: "photo-001.jpg", markdown: "![](photo-002.jpg)", title: "",
  });
  assert.deepEqual(draftFor(null, ["photo-001.jpg"]), {
    cover: "photo-001.jpg", markdown: "", title: "",
  });
});

check("a long line is the whole text but a short title", () => {
  const line = "x".repeat(150);
  const out = draftFor(line, ["photo-001.jpg"]);
  assert.equal(out.markdown, line);
  assert.equal(out.title.length, 60);
});

check("no photos uploaded: no cover", () => {
  assert.deepEqual(draftFor("Just words", []), { cover: null, markdown: "Just words", title: "Just words" });
  assert.deepEqual(draftFor("x", [null, ""]), { cover: null, markdown: "x", title: "x" });
});

console.log(`\n${passed} checks passed`);

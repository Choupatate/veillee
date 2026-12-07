// Plain-Node tests for app/static/js/visit-logic.js — no framework, no npm
// dependency, run via `node tests/js/visit_logic_test.mjs`. Wired into the
// pytest suite by test_tree_logic_js.py, which skips gracefully if node
// isn't on PATH.
import assert from "node:assert/strict";
import { createRequire } from "node:module";

const require = createRequire(import.meta.url);
const V = require("../../app/static/js/visit-logic.js");
const { visit, markRead, newEntries, summary, storageKey, AWAY_SECONDS, MAX_READ, LISTED } = V;

let passed = 0;

function check(name, fn) {
  fn();
  passed++;
  console.log("ok -", name);
}

const T = 1_800_000_000; // some server second
const HOUR = 3600;

check("a first visit starts the clock and marks nothing new", () => {
  const s = visit(null, T);
  assert.deepEqual(s, { baseline: T, lastSeen: T, read: [] });
  assert.deepEqual(newEntries([{ id: "a", arrived: T - 10 }], s, T), []);
});

check("unreadable state is a first visit, not a crash", () => {
  for (const junk of [undefined, 42, "x", {}, { baseline: "x", lastSeen: T }, { baseline: T }]) {
    assert.deepEqual(visit(junk, T), { baseline: T, lastSeen: T, read: [] });
  }
});

check("coming back after being away: what arrived since is new", () => {
  let s = visit(null, T);
  s = visit(s, T + 2 * 24 * HOUR);
  assert.equal(s.baseline, T);
  const entries = [
    { id: "old", arrived: T - 100 },
    { id: "new1", arrived: T + 10 },
    { id: "new2", arrived: T + 5000 },
  ];
  assert.deepEqual(newEntries(entries, s, T + 2 * 24 * HOUR).map((e) => e.id), ["new2", "new1"]);
});

check("pages within the same visit keep the same baseline", () => {
  let s = visit(null, T);
  s = visit(s, T + 2 * HOUR); // a new visit: baseline T
  s = visit(s, T + 2 * HOUR + 600);
  s = visit(s, T + 2 * HOUR + 600 + (AWAY_SECONDS - 1));
  assert.equal(s.baseline, T);
});

check("the away limit is inclusive", () => {
  let s = visit(null, T);
  assert.equal(visit(s, T + AWAY_SECONDS - 1).baseline, T);
  assert.equal(visit(s, T + AWAY_SECONDS).baseline, T);
  s = visit(s, T + 10);
  assert.equal(visit(s, T + 10 + AWAY_SECONDS).baseline, T + 10);
});

check("a new visit forgets what was opened in the last one", () => {
  let s = visit(null, T);
  s = visit(s, T + 2 * HOUR);
  s = markRead(s, "new1");
  assert.deepEqual(s.read, ["new1"]);
  s = visit(s, T + 5 * HOUR);
  assert.deepEqual(s.read, []);
});

check("an opened page stops being new", () => {
  let s = visit(visit(null, T), T + 2 * HOUR);
  const entries = [{ id: "a", arrived: T + 10 }, { id: "b", arrived: T + 20 }];
  s = markRead(s, "b");
  assert.deepEqual(newEntries(entries, s, T + 2 * HOUR).map((e) => e.id), ["a"]);
  assert.deepEqual(markRead(s, "b").read, ["b"], "no duplicates");
});

check("a clock that went backwards never moves lastSeen back", () => {
  let s = visit(null, T);
  s = visit(s, T - 500);
  assert.equal(s.lastSeen, T);
});

check("nothing from the future: a letter not open yet is not new", () => {
  const s = visit(visit(null, T), T + 2 * HOUR);
  const entries = [{ id: "letter", arrived: T + 10 * 365 * 24 * HOUR }];
  assert.deepEqual(newEntries(entries, s, T + 2 * HOUR), []);
});

check("entries without a time are never new", () => {
  const s = visit(visit(null, T), T + 2 * HOUR);
  const entries = [{ id: "x" }, { id: "y", arrived: 0 }, { id: "z", arrived: "soon" }, null];
  assert.deepEqual(newEntries(entries, s, T + 2 * HOUR), []);
});

check("the read list is bounded", () => {
  let s = visit(null, T);
  for (let i = 0; i < MAX_READ + 20; i++) s = markRead(s, "s" + i);
  assert.equal(s.read.length, MAX_READ);
  assert.equal(s.read[s.read.length - 1], "s" + (MAX_READ + 19));
});

check("summary lists a few by name and counts the rest", () => {
  const found = Array.from({ length: LISTED + 3 }, (_, i) => ({ id: "s" + i, arrived: T + i }));
  const out = summary(found);
  assert.equal(out.listed.length, LISTED);
  assert.equal(out.more, 3);
  assert.deepEqual(summary(found.slice(0, 2)), { listed: found.slice(0, 2), more: 0 });
  assert.deepEqual(summary(null), { listed: [], more: 0 });
});

check("one key per reader, and a shared one with no accounts", () => {
  assert.equal(storageKey("grandma"), "storybook-visit:grandma");
  assert.equal(storageKey(""), "storybook-visit:book");
  assert.equal(storageKey(null), "storybook-visit:book");
});

console.log(`\n${passed} checks passed`);

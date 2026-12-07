// Plain-Node tests for app/static/js/keep-logic.js — no framework, no npm
// dependency, run via `node tests/js/keep_logic_test.mjs`. Wired into the
// pytest suite by test_tree_logic_js.py, which skips gracefully if node
// isn't on PATH.
import assert from "node:assert/strict";
import { createRequire } from "node:module";

const require = createRequire(import.meta.url);
const K = require("../../app/static/js/keep-logic.js");
const { clean, has, toggle, countPresent, storageKey, MAX_KEPT } = K;

let passed = 0;

function check(name, fn) {
  fn();
  passed++;
  console.log("ok -", name);
}

check("keeping a page puts it first, keeping it again lets it go", () => {
  let l = toggle([], "2023-06-18-lake-day");
  l = toggle(l, "2024-01-01-snow");
  assert.deepEqual(l, ["2024-01-01-snow", "2023-06-18-lake-day"]);
  assert.equal(has(l, "2023-06-18-lake-day"), true);
  l = toggle(l, "2023-06-18-lake-day");
  assert.deepEqual(l, ["2024-01-01-snow"]);
  assert.equal(has(l, "2023-06-18-lake-day"), false);
});

check("the stored list is cleaned: junk, duplicates and odd ids go", () => {
  assert.deepEqual(clean(["a-1", "a-1", 3, null, "", "../etc", "B-UPPER", "b-2"]), ["a-1", "b-2"]);
  assert.deepEqual(clean("a-1"), []);
  assert.deepEqual(clean(undefined), []);
  assert.deepEqual(clean({ 0: "a-1" }), []);
});

check("an id that is not a story id is never kept", () => {
  assert.deepEqual(toggle([], "<script>"), []);
  assert.deepEqual(toggle(["a-1"], ""), ["a-1"]);
  assert.deepEqual(toggle(["a-1"], null), ["a-1"]);
});

check("the list is bounded, dropping the oldest-kept", () => {
  let l = [];
  for (let i = 0; i < MAX_KEPT + 5; i++) l = toggle(l, "s-" + i);
  assert.equal(l.length, MAX_KEPT);
  assert.equal(l[0], "s-" + (MAX_KEPT + 4));
  assert.equal(has(l, "s-0"), false);
});

check("only pages on screen are counted", () => {
  const l = ["a-1", "b-2", "gone-3"];
  assert.equal(countPresent(l, ["a-1", "b-2", "c-4"]), 2);
  assert.equal(countPresent(l, []), 0);
  assert.equal(countPresent(l, null), 0);
});

check("one key per reader, and a shared one with no accounts", () => {
  assert.equal(storageKey("grandma"), "storybook-kept:grandma");
  assert.equal(storageKey(""), "storybook-kept:book");
  assert.equal(storageKey(undefined), "storybook-kept:book");
});

console.log(`\n${passed} checks passed`);

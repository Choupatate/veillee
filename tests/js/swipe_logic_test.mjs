// Plain-Node tests for app/static/js/swipe-logic.js — no framework, no npm
// dependency, run via `node tests/js/swipe_logic_test.mjs`. Wired into the
// pytest suite by test_tree_logic_js.py, which skips gracefully if node
// isn't on PATH.
import assert from "node:assert/strict";
import { createRequire } from "node:module";

const require = createRequire(import.meta.url);
const SwipeLogic = require("../../app/static/js/swipe-logic.js");
const { swipeAction, MAX_DURATION_MS, EDGE_GUTTER } = SwipeLogic;

let passed = 0;

function check(name, fn) {
  fn();
  passed++;
  console.log("ok -", name);
}

// A 390px phone; a clean leftward flick across the middle of the screen.
function swipe(extra) {
  return Object.assign(
    {
      pointerType: "touch",
      startX: 300, startY: 400, endX: 120, endY: 410,
      duration: 250, width: 390,
    },
    extra || {},
  );
}

check("a leftward flick goes on, a rightward one goes back", () => {
  assert.equal(swipeAction(swipe()), "next");
  assert.equal(swipeAction(swipe({ startX: 100, endX: 300 })), "prev");
});

check("only a finger turns the page", () => {
  assert.equal(swipeAction(swipe({ pointerType: "mouse" })), null);
  assert.equal(swipeAction(swipe({ pointerType: "pen" })), null);
  assert.equal(swipeAction(swipe({ pointerType: undefined })), null);
});

check("too short a distance is a thumb settling, not a swipe", () => {
  // A quarter of 390 is 97.5px.
  assert.equal(swipeAction(swipe({ endX: 205 })), null);
  assert.equal(swipeAction(swipe({ endX: 200 })), "next");
});

check("never less than the 60px floor, even on a tiny screen", () => {
  assert.equal(swipeAction(swipe({ width: 160, startX: 120, endX: 70, endY: 400 })), null);
  assert.equal(swipeAction(swipe({ width: 160, startX: 130, endX: 65, endY: 400 })), "next");
});

check("a scroll that wandered sideways stays a scroll", () => {
  assert.equal(swipeAction(swipe({ endY: 400 + 100 })), null);
  assert.equal(swipeAction(swipe({ endY: 400 - 100 })), null);
  // Exactly twice as wide as tall still counts.
  assert.equal(swipeAction(swipe({ endX: 100, endY: 500 })), "next");
});

check("a slow drag is someone looking, not turning", () => {
  assert.equal(swipeAction(swipe({ duration: MAX_DURATION_MS + 1 })), null);
  assert.equal(swipeAction(swipe({ duration: MAX_DURATION_MS })), "next");
  assert.equal(swipeAction(swipe({ duration: -5 })), null);
});

check("the screen's edges belong to the phone's own Back gesture", () => {
  assert.equal(swipeAction(swipe({ startX: EDGE_GUTTER - 1, endX: 300 })), null);
  assert.equal(swipeAction(swipe({ startX: 390 - EDGE_GUTTER + 1, endX: 100 })), null);
  assert.equal(swipeAction(swipe({ startX: EDGE_GUTTER, endX: 300 })), "prev");
});

check("controls, sideways scrollers, selections and the lightbox keep it", () => {
  for (const flag of ["onControl", "inScroller", "hasSelection", "blocked"]) {
    assert.equal(swipeAction(swipe({ [flag]: true })), null, flag);
  }
});

check("garbage in, nothing out", () => {
  assert.equal(swipeAction(), null);
  assert.equal(swipeAction({}), null);
  assert.equal(swipeAction(swipe({ width: 0 })), null);
  assert.equal(swipeAction(swipe({ endX: NaN })), null);
  assert.equal(swipeAction(swipe({ duration: "soon" })), null);
});

console.log(`\n${passed} checks passed`);

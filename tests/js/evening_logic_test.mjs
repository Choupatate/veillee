// Plain-Node tests for app/static/js/evening-logic.js — no framework, no npm
// dependency, run via `node tests/js/evening_logic_test.mjs`. Wired into the
// pytest suite by test_tree_logic_js.py, which skips gracefully if node
// isn't on PATH.
import assert from "node:assert/strict";
import { createRequire } from "node:module";

const require = createRequire(import.meta.url);
const EveningLogic = require("../../app/static/js/evening-logic.js");
const { keyAction, tapAction, scrollEdges, keepAwake, IDLE_LIMIT_MS } = EveningLogic;

const MIDDLE = { atTop: false, atBottom: false };
const TOP = { atTop: true, atBottom: false };
const BOTTOM = { atTop: false, atBottom: true };
const SHORT = { atTop: true, atBottom: true };

let passed = 0;

function check(name, fn) {
  fn();
  passed++;
  console.log("ok -", name);
}

function key(k, extra) {
  return Object.assign({ key: k, target: "page" }, extra || {});
}

check("keyAction: the arrows turn the page wherever it is scrolled", () => {
  for (const edges of [MIDDLE, TOP, BOTTOM, SHORT]) {
    assert.equal(keyAction(key("ArrowRight"), edges), "next");
    assert.equal(keyAction(key("ArrowLeft"), edges), "prev");
  }
});

check("keyAction: up and down are left to scroll", () => {
  assert.equal(keyAction(key("ArrowDown"), BOTTOM), null);
  assert.equal(keyAction(key("ArrowUp"), TOP), null);
});

check("keyAction: space scrolls a long story first and turns at its end", () => {
  assert.equal(keyAction(key(" "), TOP), null);
  assert.equal(keyAction(key(" "), MIDDLE), null);
  assert.equal(keyAction(key(" "), BOTTOM), "next");
});

check("keyAction: shift+space goes back only from the top", () => {
  assert.equal(keyAction(key(" ", { shiftKey: true }), BOTTOM), null);
  assert.equal(keyAction(key(" ", { shiftKey: true }), MIDDLE), null);
  assert.equal(keyAction(key(" ", { shiftKey: true }), TOP), "prev");
});

check("keyAction: on a story that fits the screen, the first press turns", () => {
  assert.equal(keyAction(key(" "), SHORT), "next");
  assert.equal(keyAction(key("PageDown"), SHORT), "next");
  assert.equal(keyAction(key("PageUp"), SHORT), "prev");
});

check("keyAction: Page Down and Page Up wait for the edge too", () => {
  assert.equal(keyAction(key("PageDown"), MIDDLE), null);
  assert.equal(keyAction(key("PageDown"), BOTTOM), "next");
  assert.equal(keyAction(key("PageUp"), MIDDLE), null);
  assert.equal(keyAction(key("PageUp"), TOP), "prev");
});

check("keyAction: the old 'Spacebar' key name still counts as space", () => {
  assert.equal(keyAction(key("Spacebar"), SHORT), "next");
});

check("keyAction: Alt+Left is the browser's back and is never taken", () => {
  assert.equal(keyAction(key("ArrowLeft", { altKey: true }), SHORT), null);
  assert.equal(keyAction(key("ArrowRight", { altKey: true }), SHORT), null);
  assert.equal(keyAction(key("ArrowLeft", { metaKey: true }), SHORT), null);
  assert.equal(keyAction(key("ArrowRight", { ctrlKey: true }), SHORT), null);
  assert.equal(keyAction(key(" ", { ctrlKey: true }), SHORT), null);
});

check("keyAction: shift+arrow selects text and is left alone", () => {
  assert.equal(keyAction(key("ArrowRight", { shiftKey: true }), SHORT), null);
  assert.equal(keyAction(key("ArrowLeft", { shiftKey: true }), SHORT), null);
});

check("keyAction: a key held down turns one page, not the whole evening", () => {
  assert.equal(keyAction(key("ArrowRight", { repeat: true }), SHORT), null);
  assert.equal(keyAction(key(" ", { repeat: true }), SHORT), null);
});

check("keyAction: typing in a field is never a page turn", () => {
  for (const k of ["ArrowRight", "ArrowLeft", " ", "PageDown", "PageUp"]) {
    assert.equal(keyAction(key(k, { target: "field" }), SHORT), null, k);
  }
});

check("keyAction: a focused voice memo keeps its arrows and its space bar", () => {
  for (const k of ["ArrowRight", "ArrowLeft", " "]) {
    assert.equal(keyAction(key(k, { target: "media" }), SHORT), null, k);
  }
});

check("keyAction: space presses a focused button; the arrows still turn", () => {
  assert.equal(keyAction(key(" ", { target: "control" }), SHORT), null);
  assert.equal(keyAction(key("ArrowRight", { target: "control" }), MIDDLE), "next");
  assert.equal(keyAction(key("ArrowLeft", { target: "control" }), MIDDLE), "prev");
});

check("keyAction: other keys and missing input do nothing", () => {
  assert.equal(keyAction(key("Enter"), SHORT), null);
  assert.equal(keyAction(key("a"), SHORT), null);
  assert.equal(keyAction(undefined, undefined), null);
  assert.equal(keyAction(key(" "), undefined), null);
});

function tap(x, extra) {
  return Object.assign({ x, width: 900, pointerType: "touch" }, extra || {});
}

check("tapAction: the left third goes back, the right third goes on", () => {
  assert.equal(tapAction(tap(10)), "prev");
  assert.equal(tapAction(tap(299)), "prev");
  assert.equal(tapAction(tap(601)), "next");
  assert.equal(tapAction(tap(890)), "next");
});

check("tapAction: the middle third is for reading", () => {
  assert.equal(tapAction(tap(300)), null);
  assert.equal(tapAction(tap(450)), null);
  assert.equal(tapAction(tap(600)), null);
});

check("tapAction: a pen counts as a finger; a mouse does not", () => {
  assert.equal(tapAction(tap(890, { pointerType: "pen" })), "next");
  assert.equal(tapAction(tap(890, { pointerType: "mouse" })), null);
  assert.equal(tapAction(tap(890, { pointerType: "" })), null);
  assert.equal(tapAction(tap(890, { pointerType: undefined })), null);
});

check("tapAction: a tap on a control belongs to the control", () => {
  assert.equal(tapAction(tap(890, { onControl: true })), null);
  assert.equal(tapAction(tap(10, { onControl: true })), null);
});

check("tapAction: a tap that ends a text selection does not turn", () => {
  assert.equal(tapAction(tap(890, { hasSelection: true })), null);
});

check("tapAction: nonsense geometry turns nothing", () => {
  assert.equal(tapAction(tap(10, { width: 0 })), null);
  assert.equal(tapAction(tap(undefined)), null);
  assert.equal(tapAction(tap(Number.NaN)), null);
  assert.equal(tapAction(undefined), null);
});

check("scrollEdges: a page shorter than the window is at both edges", () => {
  assert.deepEqual(scrollEdges(0, 800, 600), { atTop: true, atBottom: true });
});

check("scrollEdges: the top and the bottom of a long page", () => {
  assert.deepEqual(scrollEdges(0, 800, 3000), { atTop: true, atBottom: false });
  assert.deepEqual(scrollEdges(1000, 800, 3000), { atTop: false, atBottom: false });
  assert.deepEqual(scrollEdges(2200, 800, 3000), { atTop: false, atBottom: true });
});

check("scrollEdges: a pixel or so short of an edge still counts", () => {
  assert.equal(scrollEdges(2198.5, 800, 3000).atBottom, true);
  assert.equal(scrollEdges(1.5, 800, 3000).atTop, true);
  assert.equal(scrollEdges(2190, 800, 3000).atBottom, false);
});

check("scrollEdges: an iPhone's bounce above the top is the top", () => {
  assert.equal(scrollEdges(-40, 800, 3000).atTop, true);
});

check("keepAwake: only a story page, and only while someone is reading", () => {
  assert.equal(keepAwake("page", 0), true);
  assert.equal(keepAwake("page", IDLE_LIMIT_MS - 1), true);
  assert.equal(keepAwake("page", IDLE_LIMIT_MS), false);
  assert.equal(keepAwake("page", IDLE_LIMIT_MS * 4), false);
  for (const kind of ["opening", "goodnight", "empty", null, undefined]) {
    assert.equal(keepAwake(kind, 0), false, String(kind));
  }
});

check("keepAwake: a clock that went backwards is not a reason to let go", () => {
  assert.equal(keepAwake("page", -5000), true);
  assert.equal(keepAwake("page", Number.NaN), true);
});

console.log(`\n${passed} passed`);

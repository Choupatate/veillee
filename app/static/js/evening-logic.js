// Pure, DOM-free decisions behind an evening's page turns (FEATURES.md
// F64): which key or tap turns the page which way, and whether the screen
// should be kept awake. Kept out of evening.js so the rules that are easy
// to get subtly wrong — Alt+Left is the browser's own "back", a space bar
// on a long story should scroll before it turns, a tap on a photo is not a
// tap on a link — can be unit-tested under plain Node
// (tests/js/evening_logic_test.mjs).
(function (root, factory) {
  if (typeof module === "object" && module.exports) {
    module.exports = factory();
  } else {
    root.EveningLogic = factory();
  }
})(typeof self !== "undefined" ? self : this, function () {
  "use strict";

  // How close to the top or the bottom of the page counts as being there.
  // Scroll positions are fractional on a zoomed or high-density screen and
  // can stop a pixel short of the end.
  var EDGE_TOLERANCE = 2;

  // How long the screen stays awake with nobody touching anything: long
  // enough for a slow reading of a long story or a while spent over a
  // photo, short enough that a tablet forgotten on the arm of the sofa
  // still goes dark on its own.
  var IDLE_LIMIT_MS = 15 * 60 * 1000;

  // Whether the page is scrolled to its top and to its bottom. A page
  // shorter than the window is at both at once.
  function scrollEdges(scrollY, viewportHeight, documentHeight) {
    var y = Math.max(0, Number(scrollY) || 0);
    var view = Number(viewportHeight) || 0;
    var height = Number(documentHeight) || 0;
    return {
      atTop: y <= EDGE_TOLERANCE,
      atBottom: y + view >= height - EDGE_TOLERANCE,
    };
  }

  // What a key press means: "next", "prev", or null to leave it to the
  // browser.
  //
  // `key` is the event's own fields; `target` says where the focus is:
  //   "field"    typing somewhere (input, textarea, select, contenteditable)
  //              — every key belongs to the typing;
  //   "media"    an <audio> or <video> — arrows seek and space plays there;
  //   "control"  a link, a button, a summary — space presses it, but the
  //              arrows mean nothing to it and still turn the page;
  //   "page"     anywhere else.
  // `edges` is scrollEdges' answer. The arrows always turn: they scroll
  // nothing on a page that never scrolls sideways. Space and Page Up/Down
  // scroll first, as they do everywhere, and turn only once there is
  // nothing left to scroll that way — so a reader holding the space bar
  // through a long story reaches its end before the next one starts, and
  // on a story that fits the screen they turn at the first press.
  function keyAction(key, edges) {
    var k = key || {};
    var at = edges || {};
    if (k.altKey || k.ctrlKey || k.metaKey) return null;
    if (k.repeat) return null;
    if (k.target === "field" || k.target === "media") return null;
    switch (k.key) {
      case "ArrowRight":
        return k.shiftKey ? null : "next";
      case "ArrowLeft":
        return k.shiftKey ? null : "prev";
      case " ":
      case "Spacebar":
        if (k.target === "control") return null;
        if (k.shiftKey) return at.atTop ? "prev" : null;
        return at.atBottom ? "next" : null;
      case "PageDown":
        return at.atBottom ? "next" : null;
      case "PageUp":
        return at.atTop ? "prev" : null;
      default:
        return null;
    }
  }

  // What a tap means: "next", "prev" or null. The left third of the screen
  // goes back, the right third goes on, the middle is for reading.
  //
  // Only a finger or a pen turns the page this way. A mouse click in the
  // margin is someone aiming at something, and has the keyboard and the
  // buttons. A tap on anything that is itself a control (`onControl`)
  // belongs to that control, and a tap that ends a text selection was a
  // reader marking a passage, not turning the page.
  function tapAction(tap) {
    var t = tap || {};
    if (t.pointerType !== "touch" && t.pointerType !== "pen") return null;
    if (t.onControl || t.hasSelection) return null;
    var width = Number(t.width);
    var x = Number(t.x);
    if (!(width > 0) || !isFinite(x)) return null;
    if (x < width / 3) return "prev";
    if (x > (width * 2) / 3) return "next";
    return null;
  }

  // Whether to hold the screen awake: only on a page with a story on it —
  // not the opening card, which is a list, nor the goodnight, which is the
  // end — and only while somebody is still reading.
  function keepAwake(kind, idleMs) {
    if (kind !== "page") return false;
    var idle = Number(idleMs) || 0;
    return idle < IDLE_LIMIT_MS;
  }

  return {
    EDGE_TOLERANCE: EDGE_TOLERANCE,
    IDLE_LIMIT_MS: IDLE_LIMIT_MS,
    scrollEdges: scrollEdges,
    keyAction: keyAction,
    tapAction: tapAction,
    keepAwake: keepAwake,
  };
});

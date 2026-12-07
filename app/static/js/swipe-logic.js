// Pure, DOM-free decision behind turning a story page with a swipe
// (FEATURES.md F65): given where a finger went down and where it came up,
// is that a page turn, and which way? Kept out of story.js so the rules
// that are easy to get subtly wrong — a vertical scroll that drifted
// sideways, a swipe that starts at the screen's edge and belongs to the
// phone's own Back gesture, a finger panning a wide table — can be
// unit-tested under plain Node (tests/js/swipe_logic_test.mjs).
(function (root, factory) {
  if (typeof module === "object" && module.exports) {
    module.exports = factory();
  } else {
    root.SwipeLogic = factory();
  }
})(typeof self !== "undefined" ? self : this, function () {
  "use strict";

  // How far a finger has to travel sideways to mean it: a quarter of a
  // phone's width, and never less than 60px, so a thumb settling on the
  // glass does not turn the page.
  var MIN_DISTANCE = 60;
  var MIN_FRACTION = 0.25;

  // How much more sideways than up-or-down it has to be. Reading a story
  // is scrolling it, and a scroll that wanders sideways must stay a scroll.
  var DOMINANCE = 2;

  // A swipe is a flick, not a slow drag: a finger resting on a photo for a
  // second and then sliding off it is someone looking, not turning.
  var MAX_DURATION_MS = 800;

  // Both iOS and Android give the screen's own edges to the system Back
  // gesture. A swipe starting there belongs to the phone, and turning the
  // page as well would move the reader twice.
  var EDGE_GUTTER = 24;

  // What a gesture means: "next", "prev" or null.
  //
  //   pointerType   only "touch" turns pages; a mouse drag is a selection
  //   startX, startY, endX, endY, duration (ms), width (viewport, px)
  //   onControl     it started on a link, a button, a player, a field
  //   inScroller    it started inside something that scrolls sideways
  //                 (a wide table, a code block) — that swipe pans it
  //   hasSelection  it ended with text selected
  //   blocked       something is on top of the page (the lightbox)
  //
  // Leftward (finger moving left, the next page sliding in from the
  // right) goes on, as it does in every book app and photo viewer.
  function swipeAction(g) {
    var s = g || {};
    if (s.pointerType !== "touch") return null;
    if (s.onControl || s.inScroller || s.hasSelection || s.blocked) return null;
    var width = Number(s.width);
    var x0 = Number(s.startX);
    var y0 = Number(s.startY);
    var x1 = Number(s.endX);
    var y1 = Number(s.endY);
    var duration = Number(s.duration);
    if (!(width > 0)) return null;
    if (![x0, y0, x1, y1, duration].every(isFinite)) return null;
    if (duration < 0 || duration > MAX_DURATION_MS) return null;
    if (x0 < EDGE_GUTTER || x0 > width - EDGE_GUTTER) return null;
    var dx = x1 - x0;
    var dy = y1 - y0;
    var needed = Math.max(MIN_DISTANCE, width * MIN_FRACTION);
    if (Math.abs(dx) < needed) return null;
    if (Math.abs(dx) < DOMINANCE * Math.abs(dy)) return null;
    return dx < 0 ? "next" : "prev";
  }

  return {
    MIN_DISTANCE: MIN_DISTANCE,
    MIN_FRACTION: MIN_FRACTION,
    DOMINANCE: DOMINANCE,
    MAX_DURATION_MS: MAX_DURATION_MS,
    EDGE_GUTTER: EDGE_GUTTER,
    swipeAction: swipeAction,
  };
});

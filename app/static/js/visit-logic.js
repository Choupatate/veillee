// What is new since a reader's last visit (FEATURES.md F67) — pure, so the
// rules are tested under plain Node (tests/js/visit_logic_test.mjs) and
// visit.js only reads the page and localStorage.
//
// Remembered in the reader's own browser, never on the server: the book
// keeps no log of who read what and when (F64's "Nothing remembered").
// That makes it per device rather than per person, which is the honest
// trade — a grandparent's tablet knows what that tablet has shown.
//
// Every time here is the *server's* clock, in whole seconds: the page says
// what time it is (`now`) and when each story arrived. Mixing in the
// browser's own clock would mark everything new, or nothing, for a reader
// whose phone is in another time zone than the book.
(function (root, factory) {
  if (typeof module === "object" && module.exports) {
    module.exports = factory();
  } else {
    root.VisitLogic = factory();
  }
})(typeof self !== "undefined" ? self : this, function () {
  "use strict";

  // Away this long and the next page is a new visit. Long enough that
  // reading a page, putting the phone down for the kettle and coming back
  // is still the same visit; short enough that this evening is not.
  var AWAY_SECONDS = 60 * 60;

  // How many opened pages are remembered within one visit. A visit that
  // opens more than this many new pages has read the book, not caught up.
  var MAX_READ = 300;

  // How many new pages the timeline lists by name; the rest are counted.
  var LISTED = 5;

  function isTime(n) {
    return typeof n === "number" && isFinite(n) && n > 0;
  }

  function clean(state) {
    if (!state || typeof state !== "object") return null;
    if (!isTime(state.baseline) || !isTime(state.lastSeen)) return null;
    var read = Array.isArray(state.read)
      ? state.read.filter(function (id) { return typeof id === "string" && id; })
      : [];
    return { baseline: state.baseline, lastSeen: state.lastSeen, read: read.slice(-MAX_READ) };
  }

  // The state after a page is opened at server time `now`.
  //
  // A first visit (nothing remembered, or something unreadable) starts the
  // clock and marks nothing: the whole book would be "new", which says
  // nothing. After being away, everything that arrived since the end of
  // the last visit is new, and what was opened then is forgotten.
  function visit(state, now) {
    if (!isTime(now)) return clean(state);
    var s = clean(state);
    if (!s) return { baseline: now, lastSeen: now, read: [] };
    if (now - s.lastSeen >= AWAY_SECONDS) {
      return { baseline: s.lastSeen, lastSeen: now, read: [] };
    }
    return { baseline: s.baseline, lastSeen: Math.max(s.lastSeen, now), read: s.read };
  }

  // The state once the story `id` has been opened: it stops being new.
  function markRead(state, id) {
    var s = clean(state);
    if (!s || typeof id !== "string" || !id) return s;
    if (s.read.indexOf(id) === -1) {
      s.read.push(id);
      s.read = s.read.slice(-MAX_READ);
    }
    return s;
  }

  // Of `entries` ({id, arrived}), the ones that are new: arrived after the
  // last visit ended, by now, and not opened since. Newest arrival first.
  function newEntries(entries, state, now) {
    var s = clean(state);
    if (!s || !Array.isArray(entries)) return [];
    var limit = isTime(now) ? now : Infinity;
    return entries
      .filter(function (e) {
        return e && isTime(e.arrived) && e.arrived > s.baseline && e.arrived <= limit &&
          s.read.indexOf(e.id) === -1;
      })
      .sort(function (a, b) { return b.arrived - a.arrived; });
  }

  // How the timeline's summary splits `found` (newEntries' answer): the
  // ones listed by name, and how many more there are.
  function summary(found) {
    var list = Array.isArray(found) ? found : [];
    return { listed: list.slice(0, LISTED), more: Math.max(0, list.length - LISTED) };
  }

  // The localStorage key for one reader of one book on this device.
  function storageKey(reader) {
    var r = typeof reader === "string" && reader ? reader : "book";
    return "storybook-visit:" + r;
  }

  return {
    AWAY_SECONDS: AWAY_SECONDS,
    MAX_READ: MAX_READ,
    LISTED: LISTED,
    visit: visit,
    markRead: markRead,
    newEntries: newEntries,
    summary: summary,
    storageKey: storageKey,
  };
});

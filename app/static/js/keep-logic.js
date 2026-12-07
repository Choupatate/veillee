// "Pages I keep" (FEATURES.md F68): a reader's private bookmarks — the
// dog-eared corners of the book. Pure list rules, tested under plain Node
// (tests/js/keep_logic_test.mjs); keep.js does the page and the storage.
//
// Kept in the reader's own browser for the same reason F67's visits are:
// the book records no reader's behaviour, and a bookmark nobody else can
// see is exactly the point. Per device, like F67, and said so on screen.
(function (root, factory) {
  if (typeof module === "object" && module.exports) {
    module.exports = factory();
  } else {
    root.KeepLogic = factory();
  }
})(typeof self !== "undefined" ? self : this, function () {
  "use strict";

  // A lifetime of favourite pages, not a copy of the book.
  var MAX_KEPT = 500;

  // A story id as storage.py allows one — anything else in the list came
  // from somewhere other than this file and is dropped.
  var ID_RE = /^[a-z0-9][a-z0-9-]*$/;

  // The stored list, cleaned: strings that look like story ids, no
  // duplicates, newest-kept first, bounded.
  function clean(list) {
    if (!Array.isArray(list)) return [];
    var out = [];
    for (var i = 0; i < list.length && out.length < MAX_KEPT; i++) {
      var id = list[i];
      if (typeof id === "string" && ID_RE.test(id) && out.indexOf(id) === -1) out.push(id);
    }
    return out;
  }

  function has(list, id) {
    return clean(list).indexOf(id) !== -1;
  }

  // The list with `id` kept (at the front) or let go.
  function toggle(list, id) {
    var l = clean(list);
    if (typeof id !== "string" || !ID_RE.test(id)) return l;
    var at = l.indexOf(id);
    if (at !== -1) {
      l.splice(at, 1);
      return l;
    }
    l.unshift(id);
    return l.slice(0, MAX_KEPT);
  }

  // How many of the pages on screen (`presentIds`) are kept: a kept page
  // since sealed again, archived, or moved out of the reader's sight is
  // still remembered, but is not counted as something the filter can show.
  function countPresent(list, presentIds) {
    var l = clean(list);
    if (!Array.isArray(presentIds)) return 0;
    var n = 0;
    for (var i = 0; i < presentIds.length; i++) if (l.indexOf(presentIds[i]) !== -1) n++;
    return n;
  }

  function storageKey(reader) {
    var r = typeof reader === "string" && reader ? reader : "book";
    return "storybook-kept:" + r;
  }

  return {
    MAX_KEPT: MAX_KEPT,
    clean: clean,
    has: has,
    toggle: toggle,
    countPresent: countPresent,
    storageKey: storageKey,
  };
});

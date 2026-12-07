// Catching up from a pile of photos (FEATURES.md F71): the pure part.
// Which photos make which day, what each day's draft says, and how many
// photos one go may hold. Tested under plain Node
// (tests/js/catchup_logic_test.mjs); catchup.js reads the files (through
// PhotoDate, F66), draws the days and talks to the API.
(function (root, factory) {
  if (typeof module === "object" && module.exports) {
    module.exports = factory();
  } else {
    root.CatchupLogic = factory();
  }
})(typeof self !== "undefined" ? self : this, function () {
  "use strict";

  // One go is one sitting: a holiday, a month. A phone uploading more than
  // this in one page is a phone that runs out of memory or patience
  // half-way, and the half it did is the confusing part.
  var MAX_PHOTOS = 60;

  var ISO_RE = /^\d{4}-\d{2}-\d{2}$/;

  // Group `items` ({index, date: "YYYY-MM-DD" or null}) by day, oldest day
  // first, each day's photos in the order they were picked. A photo with
  // no date of its own joins `fallback`'s day (today, as the page passes
  // it) and marks that day `undated`, so the page can say so and offer to
  // move it.
  function groupByDay(items, fallback) {
    var byDay = {};
    var order = [];
    (Array.isArray(items) ? items : []).forEach(function (item) {
      if (!item || typeof item.index !== "number") return;
      var dated = typeof item.date === "string" && ISO_RE.test(item.date);
      var day = dated ? item.date : fallback;
      if (!day) return;
      if (!byDay[day]) {
        byDay[day] = { date: day, indexes: [], undated: false };
        order.push(day);
      }
      byDay[day].indexes.push(item.index);
      if (!dated) byDay[day].undated = true;
    });
    order.sort();
    return order.map(function (day) { return byDay[day]; });
  }

  // Which of `count` picked photos go this time: all of them, or the first
  // MAX_PHOTOS with the rest reported, so the page can say "the first 60;
  // pick the rest next".
  function take(count) {
    var n = Math.max(0, Math.floor(Number(count) || 0));
    return { taken: Math.min(n, MAX_PHOTOS), left: Math.max(0, n - MAX_PHOTOS) };
  }

  // A day's draft: its first photo is the cover (what the timeline shows
  // for an instant), the line is its text, and every other photo follows
  // the line in the order picked. Bare filenames, as story markdown always
  // stores them (see media-links.js).
  function draftFor(line, filenames) {
    var text = typeof line === "string" ? line.trim() : "";
    var names = (Array.isArray(filenames) ? filenames : []).filter(function (f) {
      return typeof f === "string" && f;
    });
    var parts = [];
    if (text) parts.push(text);
    names.slice(1).forEach(function (f) { parts.push("![](" + f + ")"); });
    return { cover: names[0] || null, markdown: parts.join("\n\n"), title: text.slice(0, 60) };
  }

  return {
    MAX_PHOTOS: MAX_PHOTOS,
    groupByDay: groupByDay,
    take: take,
    draftFor: draftFor,
  };
});

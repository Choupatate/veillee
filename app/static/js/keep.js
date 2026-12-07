// "Pages I keep" (FEATURES.md F68): the browser half. On a story page, a
// toggle that keeps the page or lets it go; on the timeline, a small ribbon
// on every kept entry and a "Kept" filter beside the search box. The list
// lives in this browser's localStorage (KeepLogic decides what it may
// hold), one per reader — the same reader the page names for F67's visits.
(function () {
  var K = window.KeepLogic;
  var Store = window.SafeStorage;
  if (!K || !Store) return;

  var reader = "";
  var dataEl = document.getElementById("storybook-visit");
  if (dataEl) {
    try {
      reader = (JSON.parse(dataEl.textContent) || {}).reader || "";
    } catch (e) {
      reader = "";
    }
  }
  var key = K.storageKey(reader);

  function load() {
    return K.clean(Store.getJSON(key));
  }

  // --- the story page ---------------------------------------------------------
  var button = document.getElementById("story-keep");
  var article = document.querySelector("article.story[data-story-id]");
  if (button && article) {
    var id = article.getAttribute("data-story-id");
    var label = button.querySelector(".story__keep-label");
    var paint = function (kept) {
      button.setAttribute("aria-pressed", kept ? "true" : "false");
      if (label) label.textContent = button.getAttribute(kept ? "data-on" : "data-off");
    };
    paint(K.has(load(), id));
    button.hidden = false;
    button.addEventListener("click", function () {
      var list = K.toggle(load(), id);
      Store.setJSON(key, list);
      paint(K.has(list, id));
    });
  }

  // --- the timeline -------------------------------------------------------------
  var entries = document.querySelectorAll(".timeline__entry[data-story-id]");
  var filter = document.getElementById("timeline-kept-filter");
  if (!entries.length) return;
  var list = load();
  var ribbon = document.getElementById("timeline-kept-ribbon");
  var present = [];
  entries.forEach(function (el) {
    var sid = el.getAttribute("data-story-id");
    present.push(sid);
    if (!K.has(list, sid)) return;
    el.classList.add("is-kept");
    var date = el.querySelector(".timeline__date");
    if (ribbon && date && ribbon.content) date.insertBefore(ribbon.content.cloneNode(true), date.firstChild);
  });

  var count = K.countPresent(list, present);
  if (!filter || !count) return;
  var note = document.getElementById("timeline-kept-note");
  filter.querySelector(".timeline__kept-count").textContent = String(count);
  filter.hidden = false;
  filter.addEventListener("click", function () {
    var on = filter.getAttribute("aria-pressed") !== "true";
    filter.setAttribute("aria-pressed", on ? "true" : "false");
    if (note) note.hidden = !on;
    if (window.StorybookTimeline) window.StorybookTimeline.setKeptOnly(on);
  });
})();

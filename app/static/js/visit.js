// "New since your last visit" (FEATURES.md F67): the browser half. Reads
// what the page says (#storybook-visit: whose visit, the server's time
// now), remembers the visit in localStorage, and on the timeline marks the
// pages that arrived since the last one and lists them at the top. On a
// story page it only notes that the page has been read. Every decision is
// VisitLogic's (visit-logic.js); this file reads and writes the page.
(function () {
  var V = window.VisitLogic;
  var Store = window.SafeStorage;
  var dataEl = document.getElementById("storybook-visit");
  if (!V || !Store || !dataEl) return;

  var data;
  try {
    data = JSON.parse(dataEl.textContent) || {};
  } catch (e) {
    return;
  }
  var now = Number(data.now);
  var key = V.storageKey(data.reader);
  var state = V.visit(Store.getJSON(key), now);

  // A story page: that page is read now, whatever else happens.
  var article = document.querySelector("article.story[data-story-id]");
  if (article) state = V.markRead(state, article.getAttribute("data-story-id"));
  Store.setJSON(key, state);

  var entries = document.querySelectorAll(".timeline__entry[data-arrived]");
  if (!entries.length) return;

  var byId = {};
  var list = [];
  entries.forEach(function (el) {
    var id = el.getAttribute("data-story-id");
    byId[id] = el;
    list.push({ id: id, arrived: Number(el.getAttribute("data-arrived")) });
  });
  var found = V.newEntries(list, state, now);
  if (!found.length) return;

  var pill = document.getElementById("timeline-new-pill");
  found.forEach(function (e) {
    var el = byId[e.id];
    el.classList.add("is-new");
    var date = el.querySelector(".timeline__date");
    if (pill && date && pill.content) date.appendChild(pill.content.cloneNode(true));
  });

  var since = document.getElementById("timeline-since");
  if (!since) return;
  var heading = since.querySelector(".timeline__since-heading");
  var ul = since.querySelector(".timeline__since-list");
  var more = since.querySelector(".timeline__since-more");
  heading.textContent = found.length === 1
    ? heading.getAttribute("data-one")
    : heading.getAttribute("data-many").replace("{n}", found.length);
  var parts = V.summary(found);
  parts.listed.forEach(function (e) {
    var el = byId[e.id];
    var link = el.querySelector("a.timeline__link");
    var li = document.createElement("li");
    var a = document.createElement("a");
    a.href = link ? link.getAttribute("href") : "#";
    a.textContent = el.getAttribute("data-title") || "";
    li.appendChild(a);
    var when = document.createElement("span");
    when.className = "timeline__since-date";
    when.textContent = el.getAttribute("data-date-label") || "";
    li.appendChild(document.createTextNode(" "));
    li.appendChild(when);
    ul.appendChild(li);
  });
  if (parts.more && more) {
    more.textContent = parts.more === 1
      ? more.getAttribute("data-one")
      : more.getAttribute("data-many").replace("{n}", parts.more);
    more.hidden = false;
  }
  since.hidden = false;
})();

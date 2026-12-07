// Catching up from a pile of photos (FEATURES.md F71): the page. Reads
// each photo's own date (PhotoDate, F66), groups them by day
// (CatchupLogic), lets the writer fix a day's date and add a line, then
// saves one draft instant per day through the same three calls the instant
// form makes — create, upload each photo, set the cover — one day at a
// time, so a dropped connection loses at most the day it was on.
(function () {
  var root = document.getElementById("catchup");
  var C = window.CatchupLogic;
  var P = window.PhotoDate;
  if (!root || !C || !P) return;

  var input = document.getElementById("catchup-files");
  var status = document.getElementById("catchup-status");
  var list = document.getElementById("catchup-days");
  var template = document.getElementById("catchup-day");
  var saveRow = document.getElementById("catchup-save-row");
  var saveButton = document.getElementById("catchup-save");
  var spinner = document.getElementById("catchup-spinner");
  var done = document.getElementById("catchup-done");
  var authorsRow = document.getElementById("catchup-authors-row");
  var authorChips = window.StorybookAuthorChips
    ? window.StorybookAuthorChips.init(document.getElementById("editor-authors"))
    : null;
  var today = root.getAttribute("data-today");
  var lang = document.documentElement.lang === "en" ? "en-GB" : document.documentElement.lang;

  var files = [];
  var days = []; // {date, indexes, undated, el}
  var urls = [];
  var saving = false;
  var savedCount = 0;

  function say(text, isError) {
    status.textContent = text || "";
    status.hidden = !text;
    status.classList.toggle("catchup__status--error", !!isError);
  }

  function msg(name) {
    return root.getAttribute("data-" + name) || "";
  }

  function isHeic(file) {
    var n = (file.name || "").toLowerCase();
    return /\.(heic|heif)$/.test(n) || /heic|heif/.test(file.type || "");
  }

  function clearUrls() {
    urls.forEach(function (u) { URL.revokeObjectURL(u); });
    urls = [];
  }

  function draw() {
    list.innerHTML = "";
    days.forEach(function (day, i) {
      var node = template.content.firstElementChild.cloneNode(true);
      var date = node.querySelector(".catchup__date");
      date.value = day.date;
      date.setAttribute("aria-label", msg("day-label") + " " + (i + 1));
      date.addEventListener("input", function () {
        if (date.value) day.date = date.value;
      });
      if (day.undated) {
        var note = node.querySelector(".catchup__undated");
        note.textContent = msg("undated");
        note.hidden = false;
      }
      var line = node.querySelector(".catchup__line");
      line.placeholder = msg("line");
      var thumbs = node.querySelector(".catchup__thumbs");
      day.indexes.forEach(function (index) {
        var file = files[index];
        var tile;
        if (isHeic(file)) {
          // A browser cannot draw a HEIC; the server converts it on upload.
          tile = document.createElement("span");
          tile.className = "catchup__thumb catchup__thumb--name";
          tile.textContent = file.name || "HEIC";
        } else {
          tile = document.createElement("img");
          tile.className = "catchup__thumb";
          tile.alt = "";
          var url = URL.createObjectURL(file);
          urls.push(url);
          tile.src = url;
        }
        thumbs.appendChild(tile);
      });
      day.el = node;
      day.line = line;
      list.appendChild(node);
    });
    saveRow.hidden = !days.length;
    if (authorsRow) authorsRow.hidden = !days.length;
  }

  input.addEventListener("change", function () {
    if (saving) return;
    clearUrls();
    done.hidden = true;
    var picked = Array.prototype.slice.call(input.files || []);
    var plan = C.take(picked.length);
    files = picked.slice(0, plan.taken);
    days = [];
    draw();
    if (!files.length) {
      say("");
      return;
    }
    say(msg("reading"));
    Promise.all(files.map(function (f) { return P.readTakenDate(f); })).then(function (dates) {
      days = C.groupByDay(dates.map(function (d, i) { return { index: i, date: d }; }), today);
      draw();
      say(plan.left ? msg("too-many").replace("{n}", C.MAX_PHOTOS) : "");
    });
  });

  function api(url, method, body) {
    var init = { method: method };
    if (body instanceof FormData) {
      init.body = body;
    } else {
      init.headers = { "Content-Type": "application/json" };
      init.body = JSON.stringify(body);
    }
    // The status rides on the error, so a refusal (the server answered)
    // can be told from a dropped connection (it did not).
    return fetch(url, window.CsrfFetch.withToken(init)).then(function (response) {
      return window.FetchJson.parse(response).catch(function (error) {
        error.status = response.status;
        throw error;
      });
    });
  }

  // One day: an instant draft, its photos, then its cover and text. A
  // photo the server cannot read is left out rather than failing the day.
  // Resumable: a day remembers the draft it made and the photos already up,
  // so trying again after a dropped connection finishes that day rather
  // than starting a second draft of it.
  function saveDay(day) {
    var line = day.line.value.trim();
    var author = authorChips ? authorChips.getSelected() || "" : "";
    day.uploaded = day.uploaded || {};
    day.skipped = day.skipped || {};
    var create = day.created
      ? Promise.resolve(day.created)
      : api("/api/stories", "POST", {
          title: line, date: day.date, markdown: line, kind: "instant", draft: true, author: author,
        }).then(function (created) {
          day.created = created;
          return created;
        });
    return create.then(function (created) {
      var chain = Promise.resolve();
      day.indexes.forEach(function (index) {
        chain = chain.then(function () {
          if (day.uploaded[index] || day.skipped[index]) return undefined;
          var form = new FormData();
          var file = files[index];
          form.append("file", file, file.name || "photo.jpg");
          return api("/api/stories/" + created.id + "/images", "POST", form)
            .then(function (uploaded) { day.uploaded[index] = uploaded.filename; })
            .catch(function (error) {
              // The server answered and refused this file: leave it out.
              // No answer at all is a connection, and stops the day.
              if (error && error.status) day.skipped[index] = true;
              else throw error;
            });
        });
      });
      return chain.then(function () {
        var names = day.indexes
          .map(function (index) { return day.uploaded[index]; })
          .filter(Boolean);
        var draft = C.draftFor(line, names);
        var body = {
          title: created.title, date: day.date, markdown: draft.markdown,
          draft: true, author: author,
        };
        if (draft.cover) body.cover = draft.cover;
        return api("/api/stories/" + created.id, "PUT", body).then(function () {
          return Object.keys(day.skipped).length;
        });
      });
    });
  }

  function guard(event) {
    if (!saving) return undefined;
    event.preventDefault();
    event.returnValue = "";
    return "";
  }
  window.addEventListener("beforeunload", guard);

  saveButton.addEventListener("click", function () {
    if (saving || !days.length) return;
    saving = true;
    saveButton.disabled = true;
    input.disabled = true;
    if (spinner) spinner.hidden = false;
    var total = days.length;
    var skippedTotal = 0;
    var i = 0;

    function next() {
      if (!days.length) return Promise.resolve();
      var day = days[0];
      i++;
      say(msg("saving").replace("{i}", i).replace("{n}", total));
      return saveDay(day).then(function (skipped) {
        skippedTotal += skipped;
        savedCount++;
        day.el.remove();
        days.shift();
        return next();
      });
    }

    next()
      .then(function () {
        clearUrls();
        say(skippedTotal === 1 ? msg("skipped-one")
          : skippedTotal ? msg("skipped").replace("{n}", skippedTotal) : "");
        var text = done.querySelector(".catchup__done-text");
        text.textContent = savedCount === 1
          ? msg("done-one")
          : msg("done-many").replace("{n}", savedCount);
        done.hidden = false;
        saveRow.hidden = true;
        if (authorsRow) authorsRow.hidden = true;
        input.value = "";
      })
      .catch(function () {
        var label = days.length ? P.formatDay(days[0].date, lang) : "";
        say(msg("failed").replace("{date}", label), true);
      })
      .then(function () {
        saving = false;
        saveButton.disabled = false;
        input.disabled = false;
        if (spinner) spinner.hidden = true;
      });
  });
})();

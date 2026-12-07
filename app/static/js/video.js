// Videos on a page (FEATURES.md F74). A video is converted after it is
// uploaded, so for a few minutes its page refers to an MP4 that does not
// exist yet. Here the player says so instead of showing a broken box, asks
// the server now and then how the conversion is going, and loads the video
// the moment it is ready.
(function () {
  "use strict";

  var strings = document.getElementById("video-strings");
  if (!strings) return;
  var POLL_MS = 15000;
  var MEDIA_SRC = /^\/story\/([a-z0-9-]+)\/media\/(video-\d{3}\.mp4)$/;

  function note(video, text) {
    var el = video.nextElementSibling;
    if (!el || !el.classList.contains("story__video-note")) {
      el = document.createElement("p");
      el.className = "story__video-note";
      el.setAttribute("role", "status");
      video.parentNode.insertBefore(el, video.nextSibling);
    }
    el.textContent = text;
    el.hidden = !text;
  }

  function watch(video) {
    var m = MEDIA_SRC.exec(new URL(video.currentSrc || video.src, window.location.href).pathname);
    if (!m) return;
    var statusUrl = "/api/stories/" + m[1] + "/videos/" + m[2];
    var checking = false;
    var waited = false;

    function check() {
      if (checking) return;
      checking = true;
      fetch(statusUrl, { credentials: "same-origin" })
        .then(function (r) { return r.ok ? r.json() : null; })
        .then(function (data) {
          checking = false;
          var status = data && data.status;
          if (status === "ready") {
            if (!waited) return;
            note(video, "");
            video.classList.remove("story__video--waiting");
            var poster = video.getAttribute("poster");
            if (poster) video.setAttribute("poster", poster + "?ready");
            video.load();
          } else if (status === "failed") {
            note(video, strings.getAttribute("data-failed"));
          } else if (status === "converting") {
            waited = true;
            video.classList.add("story__video--waiting");
            note(video, strings.getAttribute("data-converting"));
            window.setTimeout(check, POLL_MS);
          }
        })
        .catch(function () {
          checking = false;
          window.setTimeout(check, POLL_MS);
        });
    }

    // preload="none" means a missing file is only discovered on play, so
    // ask once up front: a page just saved should say "being prepared" at
    // once, not after a tap on a black box.
    video.addEventListener("error", function () {
      waited = true;
      check();
    });
    check();
  }

  document.querySelectorAll("video.story__video").forEach(watch);
})();

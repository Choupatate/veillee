// The listening bar (FEATURES.md F73). A memo started on a story page
// plays here, in a bar that stays at the foot of every page, so a reader
// can listen and keep browsing.
//
// The app is ordinary pages, and loading a page stops every sound in the
// one before it. So while something is playing, a link is opened in a
// full-screen frame *above* the page that is playing rather than in place
// of it: the bar and its <audio> live in that first page and never unload.
// Every page in the frame is still a whole, normal page load, which is
// the point — no page script had to learn to be swapped in and out. The
// address bar, the tab title and the back button follow the frame; going
// back past the first framed page closes the frame on the page underneath.
//
// Anything that does reload the top page (a refresh, a typed address, a
// link followed while paused) saves where the memo was, and the next page
// picks it up at the same second — playing if the browser allows it,
// paused and one tap away if it does not (iPhones do not).
//
// The pure rules are player-logic.js, tested under Node.
(function () {
  "use strict";

  var L = window.PlayerLogic;
  if (!L) return;

  var STATE_KEY = "storybook-player";
  var FRAME_NAME = "storybook-player-frame";

  function readState() {
    try {
      return L.cleanState(JSON.parse(window.sessionStorage.getItem(STATE_KEY) || "null"), Date.now());
    } catch (e) {
      return null;
    }
  }

  function writeState(state) {
    try {
      if (state) window.sessionStorage.setItem(STATE_KEY, JSON.stringify(state));
      else window.sessionStorage.removeItem(STATE_KEY);
    } catch (e) { /* private mode: the bar simply does not survive a reload */ }
  }

  // The window whose bar plays: this one, or — inside the listening
  // frame — the page underneath, when it is ours.
  function hostWindow() {
    if (window.top === window) return window;
    try {
      if (window.top.StorybookPlayer && window.top.location.origin === window.location.origin) {
        return window.top;
      }
    } catch (e) { /* another origin framed us: never talk to it */ }
    return null;
  }

  var framed = window.top !== window;
  var host = hostWindow();
  var bar = document.getElementById("player");

  // A page without a bar is a page for someone not logged in (the login
  // page, a question's answer link). Whatever was playing ends here, and
  // if it is showing inside the frame, the whole window goes to it.
  if (!bar) {
    if (!framed) writeState(null);
    else if (host) host.location.replace(window.location.href);
    return;
  }

  // --- memo buttons: in whichever page holds the memo ---------------------

  function enhanceMemos(player) {
    var buttons = [];
    document.querySelectorAll("audio[data-player]").forEach(function (audio) {
      var src = audio.getAttribute("src");
      if (!src) return;
      var button = document.createElement("button");
      button.type = "button";
      button.className = "btn player-memo";
      button.setAttribute("data-src", src);
      audio.parentNode.insertBefore(button, audio);
      audio.hidden = true;
      button.addEventListener("click", function () {
        player.toggle({
          src: src,
          title: audio.getAttribute("data-player-title") || document.title,
          href: window.location.pathname,
          book: audio.getAttribute("data-player-book") || "",
          artwork: audio.getAttribute("data-player-artwork") || "",
        });
      });
      buttons.push(button);
    });
    function refresh() {
      var now = player.current();
      buttons.forEach(function (b) {
        var on = now.src === b.getAttribute("data-src") && now.playing;
        b.textContent = on ? bar.getAttribute("data-pause-memo") : bar.getAttribute("data-play-memo");
        b.setAttribute("aria-pressed", on ? "true" : "false");
      });
    }
    refresh();
    return refresh;
  }

  if (framed) {
    // Inside the frame: this page's own bar stays hidden, its memo buttons
    // drive the bar underneath, and room is left at the foot for it.
    if (!host) return;
    document.documentElement.classList.add("in-player-frame");
    var refreshHere = enhanceMemos(host.StorybookPlayer);
    var unsubscribe = host.StorybookPlayer.subscribe(refreshHere);
    window.addEventListener("pagehide", unsubscribe);
    // A link that must not open in the frame (logging out, a media file)
    // is followed by the whole window instead.
    document.addEventListener("click", function (event) {
      var link = event.target.closest && event.target.closest("a[href]");
      if (!link || event.defaultPrevented) return;
      var info = clickInfo(event, link);
      if (info.target || info.download || info.modified || info.button !== 0) return;
      if (L.opensInFrame(info)) return;
      if (new URL(link.href).origin !== window.location.origin) return;
      event.preventDefault();
      host.location.assign(link.href);
    });
    return;
  }

  // --- the bar: only in the top window --------------------------------------

  var audio = document.getElementById("player-audio");
  var toggle = document.getElementById("player-toggle");
  var titleLink = document.getElementById("player-title");
  var seek = document.getElementById("player-seek");
  var time = document.getElementById("player-time");
  var close = document.getElementById("player-close");
  var listeners = [];
  var track = null;
  var frame = null;
  var pendingSeek = 0;

  function notify() {
    listeners.slice().forEach(function (fn) {
      try { fn(); } catch (e) { /* a page that has gone away */ }
    });
  }

  function draw() {
    var playing = !!track && !audio.paused;
    bar.hidden = !track;
    document.documentElement.classList.toggle("has-player", !!track);
    toggle.setAttribute("aria-label", bar.getAttribute(playing ? "data-pause" : "data-play"));
    toggle.classList.toggle("player__toggle--playing", playing);
    var duration = isFinite(audio.duration) ? audio.duration : 0;
    seek.max = String(Math.floor(duration));
    seek.value = String(Math.floor(audio.currentTime || 0));
    time.textContent = L.formatTime(audio.currentTime) + (duration ? " / " + L.formatTime(duration) : "");
    notify();
  }

  function mediaSession(t) {
    if (!("mediaSession" in navigator) || typeof window.MediaMetadata !== "function") return;
    try {
      navigator.mediaSession.metadata = new window.MediaMetadata({
        title: t.title || "",
        artist: t.book || "",
        artwork: t.artwork ? [{ src: t.artwork, sizes: "512x512", type: "image/png" }] : [],
      });
    } catch (e) { /* metadata is a nicety */ }
  }

  function load(t, at) {
    track = t;
    pendingSeek = at || 0;
    audio.src = t.src;
    titleLink.textContent = t.title || "";
    if (t.href) titleLink.href = t.href;
    else titleLink.removeAttribute("href");
    mediaSession(t);
    draw();
  }

  function play() {
    var p = audio.play();
    if (p && p.catch) p.catch(draw);
  }

  var api = {
    toggle: function (t) {
      if (track && track.src === t.src) {
        if (audio.paused) play();
        else audio.pause();
        return;
      }
      load(t, 0);
      play();
    },
    current: function () {
      return { src: track ? track.src : null, playing: !!track && !audio.paused };
    },
    subscribe: function (fn) {
      listeners.push(fn);
      return function () {
        listeners = listeners.filter(function (x) { return x !== fn; });
      };
    },
  };
  window.StorybookPlayer = api;

  audio.addEventListener("loadedmetadata", function () {
    if (pendingSeek && pendingSeek < audio.duration) audio.currentTime = pendingSeek;
    pendingSeek = 0;
    draw();
  });
  ["play", "pause", "ended", "timeupdate", "durationchange"].forEach(function (name) {
    audio.addEventListener(name, draw);
  });
  toggle.addEventListener("click", function () {
    if (!track) return;
    if (audio.paused) play();
    else audio.pause();
  });
  seek.addEventListener("input", function () {
    audio.currentTime = Number(seek.value) || 0;
  });
  close.addEventListener("click", function () {
    audio.pause();
    audio.removeAttribute("src");
    audio.load();
    track = null;
    writeState(null);
    draw();
    // Leave the frame for the page it was showing, as an ordinary page.
    if (frame) window.location.replace(framedPath() || window.location.href);
  });

  // --- the listening frame --------------------------------------------------

  function framedPath() {
    try {
      var loc = frame.contentWindow.location;
      return loc.pathname + loc.search + loc.hash;
    } catch (e) {
      return null;
    }
  }

  function openFrame(href, push) {
    if (frame) {
      frame.contentWindow.location.assign(href);
      return;
    }
    frame = document.createElement("iframe");
    frame.name = FRAME_NAME;
    frame.className = "player-frame";
    frame.title = document.title;
    frame.addEventListener("load", function () {
      // The empty document a frame starts with is not a page of the book.
      try {
        if (frame.contentWindow.location.protocol === "about:") return;
      } catch (e) { /* not ours to read */ }
      var path = framedPath();
      if (path) window.history.replaceState({ playerFrame: true }, "", path);
      try {
        var doc = frame.contentDocument;
        document.title = doc.title;
        frame.title = doc.title;
        var scheme = doc.documentElement.getAttribute("data-theme");
        if (scheme) document.documentElement.setAttribute("data-theme", scheme);
      } catch (e) { /* not ours to read */ }
      frame.focus();
    });
    // The address is set before the frame is in the page, so it starts on
    // that page rather than on an empty one with a history entry of its own.
    if (href) frame.src = href;
    if (push !== false) window.history.pushState({ playerFrame: true }, "", href || window.location.href);
    document.body.appendChild(frame);
    document.documentElement.classList.add("player-framed");
  }

  function closeFrame() {
    if (!frame) return;
    frame.remove();
    frame = null;
    document.documentElement.classList.remove("player-framed");
    document.title = originalTitle;
  }

  var originalTitle = document.title;

  function clickInfo(event, link) {
    return {
      href: link.href,
      pageHref: window.location.href,
      target: link.getAttribute("target") || "",
      download: link.hasAttribute("download"),
      button: event.button,
      modified: event.metaKey || event.ctrlKey || event.shiftKey || event.altKey,
    };
  }

  document.addEventListener("click", function (event) {
    if (event.defaultPrevented || !track || audio.paused) return;
    var link = event.target.closest && event.target.closest("a[href]");
    if (!link || !L.opensInFrame(clickInfo(event, link))) return;
    event.preventDefault();
    openFrame(link.href);
  });

  // A form sent while listening goes to the frame too: the same rules as a
  // link, with the frame named as its target before the browser sends it.
  document.addEventListener("submit", function (event) {
    if (event.defaultPrevented || !track || audio.paused) return;
    var form = event.target;
    if (form.target) return;
    var action = form.action || window.location.href;
    var info = { href: action, pageHref: window.location.href, target: "", download: false, button: 0, modified: false };
    if (!L.opensInFrame(info)) return;
    openFrame("", true);
    form.target = FRAME_NAME;
    window.setTimeout(function () { form.removeAttribute("target"); }, 0);
  });

  window.addEventListener("popstate", function (event) {
    var wantsFrame = !!(event.state && event.state.playerFrame);
    if (wantsFrame && !frame) openFrame(window.location.href, false);
    else if (!wantsFrame && frame) closeFrame();
  });

  // --- surviving a real page load -------------------------------------------

  function save() {
    if (!track) return;
    writeState({
      src: track.src,
      title: track.title,
      href: track.href,
      book: track.book,
      artwork: track.artwork,
      time: audio.currentTime || 0,
      playing: !audio.paused,
      savedAt: Date.now(),
    });
  }
  window.addEventListener("pagehide", save);
  audio.addEventListener("pause", save);

  var saved = readState();
  if (saved) {
    load(saved, saved.time);
    audio.preload = "metadata";
    if (saved.playing) play();
  } else {
    writeState(null);
  }

  // The memo buttons on this page follow the bar.
  api.subscribe(enhanceMemos(api));
  draw();
})();

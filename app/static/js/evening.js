// An evening's page turns, made pleasant (FEATURES.md F64).
//
// Every page of an evening works without this file: the way on and the way
// back are plain links. What it adds is how a family actually reads
// together —
//   * the keyboard turns the pages: arrows, space, Page Up/Down;
//   * on a touch screen, a tap on the left or right third of the page;
//   * a full-screen button, shown only where the Fullscreen API exists;
//   * the screen kept awake while a story is being read.
// Which key or tap means what is decided in evening-logic.js. A turn always
// follows the page's own link ([data-evening-turn]), so the server alone
// decides which page comes next.
//
// Full screen is the one wrinkle: a browser leaves it on every navigation.
// So while full screen is on, a turn fetches the next page and swaps its
// [data-evening] part into this one (and pushes its address), rather than
// following the link. Anything that goes wrong with that — an error, a
// login page, no fetch at all — falls back to following the link.
(function () {
  "use strict";

  var Logic = window.EveningLogic;
  if (!Logic || !document.querySelector || !window.addEventListener) return;

  var T = window.storybookT || function (text) { return text; };
  var WakeLock = window.StorybookWakeLock;
  var doc = document;
  var page = document.documentElement;

  // What a tap may land on without turning the page: it belongs to them.
  var CONTROLS = "a, button, input, select, textarea, label, summary, details, " +
    "audio, video, [contenteditable], [role='button'], .evening__bar";

  function closest(node, selector) {
    while (node && node.nodeType !== 1) node = node.parentNode;
    return node && node.closest ? node.closest(selector) : null;
  }

  function evening() {
    return doc.querySelector("[data-evening]");
  }

  function kind() {
    var root = evening();
    return root ? root.getAttribute("data-evening-kind") : null;
  }

  function turnLink(direction) {
    var root = evening();
    return root ? root.querySelector('[data-evening-turn="' + direction + '"]') : null;
  }

  // --- full screen ----------------------------------------------------------

  function fullscreenElement() {
    return doc.fullscreenElement || doc.webkitFullscreenElement || null;
  }

  function fullscreenSupported() {
    return !!((doc.fullscreenEnabled || doc.webkitFullscreenEnabled) &&
      (page.requestFullscreen || page.webkitRequestFullscreen));
  }

  function quietly(result) {
    if (result && typeof result.catch === "function") result.catch(function () {});
  }

  function toggleFullscreen() {
    try {
      if (fullscreenElement()) {
        quietly(doc.exitFullscreen ? doc.exitFullscreen() : doc.webkitExitFullscreen());
      } else {
        quietly(page.requestFullscreen ? page.requestFullscreen() : page.webkitRequestFullscreen());
      }
    } catch (e) {
      // Refused (no user gesture, a policy): the page is no worse off.
    }
  }

  function syncFullscreenButton() {
    var root = evening();
    var button = root && root.querySelector("[data-evening-fullscreen]");
    if (!button) return;
    button.hidden = !fullscreenSupported();
    button.textContent = fullscreenElement() ? T("Leave full screen") : T("Full screen");
  }

  // --- keeping the screen awake ----------------------------------------------

  var lastActivity = Date.now();
  var awake = false;

  function syncWakeLock() {
    if (!WakeLock) return;
    var want = Logic.keepAwake(kind(), Date.now() - lastActivity);
    if (want === awake) return;
    awake = want;
    if (want) WakeLock.request(); else WakeLock.release();
  }

  function activity() {
    lastActivity = Date.now();
    syncWakeLock();
  }

  // --- turning the page --------------------------------------------------------

  var shown = location.pathname + location.search;
  var turning = false;

  function motionAllowed() {
    return !!(window.matchMedia &&
      window.matchMedia("(prefers-reduced-motion: no-preference)").matches);
  }

  function swapTo(url, push) {
    if (turning) return;
    turning = true;
    fetch(url, { credentials: "same-origin", headers: { Accept: "text/html" } })
      .then(function (response) {
        // A redirect or an error page is not the next page of an evening:
        // let the browser go there for real.
        if (!response.ok || response.redirected) throw new Error("navigate");
        return response.text();
      })
      .then(function (html) {
        var next = new DOMParser().parseFromString(html, "text/html");
        var incoming = next.querySelector("[data-evening]");
        var current = evening();
        if (!incoming || !current) throw new Error("navigate");
        function apply() {
          current.parentNode.replaceChild(doc.adoptNode(incoming), current);
          if (next.title) doc.title = next.title;
          if (push) history.pushState({ evening: true }, "", url);
          shown = location.pathname + location.search;
          window.scrollTo(0, 0);
          var fresh = evening();
          if (fresh && fresh.focus) fresh.focus({ preventScroll: true });
          syncFullscreenButton();
          syncWakeLock();
        }
        if (doc.startViewTransition && motionAllowed()) {
          doc.startViewTransition(apply);
        } else {
          apply();
        }
      })
      .catch(function () {
        location.href = url;
      })
      .then(function () {
        turning = false;
      });
  }

  function canSwap() {
    return !!(fullscreenElement() && window.fetch && window.DOMParser &&
      window.history && history.pushState);
  }

  function go(url) {
    if (canSwap()) swapTo(url, true);
    else location.href = url;
  }

  function turn(direction) {
    var link = turnLink(direction);
    if (!link) return false;
    go(link.href);
    return true;
  }

  // Back and forward between pages swapped in full screen. Only a change of
  // page counts: a footnote link inside a story changes the fragment, and
  // the page on screen is still the right one.
  window.addEventListener("popstate", function () {
    if (location.pathname + location.search === shown) return;
    if (canSwap()) swapTo(location.href, false);
    else location.reload();
  });

  // --- input -------------------------------------------------------------------

  function focusKind(node) {
    if (!node || node.nodeType !== 1) return "page";
    if (node.isContentEditable || closest(node, "input, textarea, select")) return "field";
    if (closest(node, "audio, video")) return "media";
    if (closest(node, "a, button, summary, [role='button']")) return "control";
    return "page";
  }

  doc.addEventListener("keydown", function (event) {
    activity();
    if (event.defaultPrevented) return;
    var action = Logic.keyAction({
      key: event.key,
      shiftKey: event.shiftKey,
      altKey: event.altKey,
      ctrlKey: event.ctrlKey,
      metaKey: event.metaKey,
      repeat: event.repeat,
      target: focusKind(event.target),
    }, Logic.scrollEdges(window.scrollY, window.innerHeight, page.scrollHeight));
    if (action && turn(action)) event.preventDefault();
  });

  var lastPointerType = "";
  doc.addEventListener("pointerdown", function (event) {
    lastPointerType = event.pointerType || "";
    activity();
  }, { passive: true });
  window.addEventListener("scroll", activity, { passive: true });

  doc.addEventListener("click", function (event) {
    if (event.defaultPrevented || event.button !== 0) return;
    var target = event.target;
    if (closest(target, "[data-evening-fullscreen]")) {
      toggleFullscreen();
      return;
    }
    var root = evening();
    if (!root || !root.contains(target)) return;
    var link = closest(target, "a[href]");
    if (link) {
      // In full screen, a link that stays inside the evening is swapped in
      // rather than followed; every other link simply leaves.
      var inEvening = link.hasAttribute("data-evening-turn") || link.hasAttribute("data-evening-link");
      if (inEvening && canSwap() && !event.ctrlKey && !event.metaKey && !event.shiftKey && !event.altKey) {
        event.preventDefault();
        swapTo(link.href, true);
      }
      return;
    }
    var selection = window.getSelection ? String(window.getSelection()) : "";
    var action = Logic.tapAction({
      x: event.clientX,
      width: window.innerWidth || page.clientWidth,
      pointerType: event.pointerType || lastPointerType,
      onControl: !!closest(target, CONTROLS),
      hasSelection: selection.length > 0,
    });
    if (action && turn(action)) event.preventDefault();
  });

  doc.addEventListener("fullscreenchange", syncFullscreenButton);
  doc.addEventListener("webkitfullscreenchange", syncFullscreenButton);

  syncFullscreenButton();
  syncWakeLock();
  // The idle check: a page nobody has touched for a while lets go of the
  // screen, and the next touch takes it back.
  setInterval(syncWakeLock, 30 * 1000);
})();

// The listening bar (FEATURES.md F73): the pure part. Which link clicks
// may open in the listening frame rather than unload the page that is
// playing, what a saved "where was I" may be trusted to say, and how a
// time is written. Tested under plain Node (tests/js/player_logic_test.mjs);
// player.js owns the bar, the audio element and the frame.
(function (root, factory) {
  if (typeof module === "object" && module.exports) {
    module.exports = factory();
  } else {
    root.PlayerLogic = factory();
  }
})(typeof self !== "undefined" ? self : this, function () {
  "use strict";

  // A saved position older than this is a memo from another sitting, not
  // one that was interrupted by a page load: it is dropped, not resumed.
  var STALE_MS = 6 * 60 * 60 * 1000;

  // Where a click must stay an ordinary navigation even while listening.
  // Downloads and logging out are not pages to read inside the frame; the
  // media files themselves would replace the frame with a bare player.
  var LEAVE_ALONE = [
    /^\/logout(\/|$)/,
    /^\/export(\/|$)/,
    /\.epub$/,
    /\/media\//,
    /^\/static\//,
    /^\/manifest\.webmanifest$/,
  ];

  // A memo's own URL, as story.html builds it — the only thing the bar
  // will ever be asked to play back from a saved state.
  var MEMO_SRC = /^\/story\/[A-Za-z0-9][A-Za-z0-9._-]*\/media\/[A-Za-z0-9][A-Za-z0-9._-]*$/;

  function formatTime(seconds) {
    var s = Math.max(0, Math.floor(Number(seconds) || 0));
    var h = Math.floor(s / 3600);
    var m = Math.floor((s % 3600) / 60);
    var sec = s % 60;
    var pad = function (n) { return (n < 10 ? "0" : "") + n; };
    return h ? h + ":" + pad(m) + ":" + pad(sec) : m + ":" + pad(sec);
  }

  // Whether a click on a link should open in the listening frame. `click`
  // carries plain values read off the event and the link: href (absolute),
  // pageHref (absolute, the page now showing), target, download, button,
  // and modified (any of ctrl/meta/shift/alt held).
  function opensInFrame(click) {
    if (!click || typeof click.href !== "string") return false;
    if (click.button !== 0 || click.modified || click.download) return false;
    if (click.target && click.target !== "_self") return false;
    var url, page;
    try {
      url = new URL(click.href);
      page = new URL(click.pageHref);
    } catch (e) {
      return false;
    }
    if (url.origin !== page.origin) return false;
    if (url.protocol !== "http:" && url.protocol !== "https:") return false;
    // A jump within this page (#year-2024) scrolls; it does not navigate.
    if (url.hash && url.pathname === page.pathname && url.search === page.search) return false;
    for (var i = 0; i < LEAVE_ALONE.length; i++) {
      if (LEAVE_ALONE[i].test(url.pathname)) return false;
    }
    return true;
  }

  // A saved state, or null when there is nothing safe to resume: wrong
  // shape, a source that is not a memo of this book, or too old.
  function cleanState(raw, now) {
    if (!raw || typeof raw !== "object") return null;
    if (typeof raw.src !== "string" || !MEMO_SRC.test(raw.src)) return null;
    var savedAt = Number(raw.savedAt);
    if (!isFinite(savedAt) || savedAt > now || now - savedAt > STALE_MS) return null;
    var href = typeof raw.href === "string" && /^\/[^/]/.test(raw.href) ? raw.href : null;
    var time = Number(raw.time);
    return {
      src: raw.src,
      title: typeof raw.title === "string" ? raw.title.slice(0, 200) : "",
      book: typeof raw.book === "string" ? raw.book.slice(0, 200) : "",
      artwork: typeof raw.artwork === "string" && /^\/static\/[A-Za-z0-9._/-]+$/.test(raw.artwork) ? raw.artwork : "",
      href: href,
      time: isFinite(time) && time > 0 ? time : 0,
      playing: raw.playing === true,
      savedAt: savedAt,
    };
  }

  return {
    STALE_MS: STALE_MS,
    formatTime: formatTime,
    opensInFrame: opensInFrame,
    cleanState: cleanState,
  };
});

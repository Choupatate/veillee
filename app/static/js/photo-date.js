// When a photo was taken, read from its own EXIF (FEATURES.md F66), so a
// story or an instant made from an old photo can be dated the day it
// happened rather than the day it was uploaded.
//
// Read in the browser, before anything is uploaded, on purpose: a story's
// folder is named after its date when it is created (2023-06-18-first-bike-
// ride/), and that name never changes. Learning the date from the server's
// answer to the upload would be one request too late.
//
// One scanner for both formats a phone sends. A JPEG keeps its EXIF in an
// APP1 segment that starts "Exif\0\0" and then a TIFF header; a HEIC keeps
// the same TIFF block as an item inside the file, usually with the same
// prefix and sometimes without it. So: look for a TIFF header (after
// "Exif\0\0" first, then bare), parse the few tags we need, and believe a
// candidate only if it yields a real date. No dependency, no full parser —
// the date is all this ever reads.
//
// `takenDate(bytes, today)` is pure and tested under plain Node
// (tests/js/photo_date_test.mjs); `readTakenDate(file)` is the thin
// browser wrapper around it.
(function (root, factory) {
  if (typeof module === "object" && module.exports) {
    module.exports = factory();
  } else {
    root.PhotoDate = factory();
  }
})(typeof self !== "undefined" ? self : this, function () {
  "use strict";

  var TAG_EXIF_IFD = 0x8769;
  var TAG_DATE_TIME_ORIGINAL = 0x9003;
  var TAG_DATE_TIME_DIGITIZED = 0x9004;
  var TYPE_ASCII = 2;

  // How much of a file is read, from each end. EXIF sits near the start of
  // a JPEG, and in a HEIC either near the start or, on some phones, at the
  // end with the rest of the metadata.
  var WINDOW_BYTES = 256 * 1024;

  // Never older than this: a scanned photo of a great-grandmother may well
  // carry a real 1920s date, but a camera with a dead clock says 1970 or
  // 0000, and neither is the day anything happened.
  var EARLIEST_YEAR = 1900;
  var DEAD_CLOCK_YEARS = { 1970: true, 1980: true };

  function pad(n) {
    return (n < 10 ? "0" : "") + n;
  }

  function isoOf(y, m, d) {
    return String(y) + "-" + pad(m) + "-" + pad(d);
  }

  // "2023:06:18 14:02:11" → "2023-06-18", or null if it is not a real
  // day, is a dead clock's default, or is in the future (a day's grace for
  // a camera a time zone ahead).
  function parseExifDate(text, today) {
    var m = /^(\d{4})[:\-](\d{2})[:\-](\d{2})/.exec(String(text || "").trim());
    if (!m) return null;
    var y = +m[1];
    var mo = +m[2];
    var d = +m[3];
    if (y < EARLIEST_YEAR || DEAD_CLOCK_YEARS[y]) return null;
    if (mo < 1 || mo > 12 || d < 1) return null;
    var probe = new Date(Date.UTC(y, mo - 1, d));
    if (probe.getUTCMonth() !== mo - 1 || probe.getUTCDate() !== d) return null;
    var iso = isoOf(y, mo, d);
    if (today) {
      var t = /^(\d{4})-(\d{2})-(\d{2})$/.exec(today);
      if (t) {
        var limit = new Date(Date.UTC(+t[1], +t[2] - 1, +t[3] + 1));
        if (probe.getTime() > limit.getTime()) return null;
      }
    }
    return iso;
  }

  // Reads the TIFF block starting at `base`. Returns the raw date string
  // of the first date tag found, or null.
  function readTiff(bytes, base) {
    var len = bytes.length;
    if (base + 8 > len) return null;
    var little;
    if (bytes[base] === 0x49 && bytes[base + 1] === 0x49) little = true;
    else if (bytes[base] === 0x4d && bytes[base + 1] === 0x4d) little = false;
    else return null;

    function u16(at) {
      if (at < 0 || at + 2 > len) return -1;
      return little ? bytes[at] | (bytes[at + 1] << 8) : (bytes[at] << 8) | bytes[at + 1];
    }
    function u32(at) {
      if (at < 0 || at + 4 > len) return -1;
      var b0 = bytes[at], b1 = bytes[at + 1], b2 = bytes[at + 2], b3 = bytes[at + 3];
      return little
        ? (b0 | (b1 << 8) | (b2 << 16)) + b3 * 0x1000000
        : ((b1 << 16) | (b2 << 8) | b3) + b0 * 0x1000000;
    }

    if (u16(base + 2) !== 42) return null;

    // The entries of the IFD at `offset` (relative to the TIFF header), as
    // {tag: entryPosition}. Bounded, so a corrupt count reads nothing
    // rather than walking off into the pixels.
    function entries(offset) {
      var at = base + offset;
      var count = u16(at);
      if (count < 0 || count > 512) return null;
      var found = {};
      for (var i = 0; i < count; i++) {
        var entry = at + 2 + i * 12;
        if (entry + 12 > len) return null;
        found[u16(entry)] = entry;
      }
      return found;
    }

    function ascii(entry) {
      if (u16(entry + 2) !== TYPE_ASCII) return null;
      var count = u32(entry + 4);
      if (count < 10 || count > 64) return null;
      var start = count <= 4 ? entry + 8 : base + u32(entry + 8);
      if (start < 0 || start + count > len) return null;
      var text = "";
      for (var i = 0; i < count; i++) {
        var c = bytes[start + i];
        if (c === 0) break;
        text += String.fromCharCode(c);
      }
      return text;
    }

    var ifd0 = entries(u32(base + 4));
    if (!ifd0 || ifd0[TAG_EXIF_IFD] === undefined) return null;
    var exifOffset = u32(ifd0[TAG_EXIF_IFD] + 8);
    if (exifOffset < 8) return null;
    var exif = entries(exifOffset);
    if (!exif) return null;
    var tags = [TAG_DATE_TIME_ORIGINAL, TAG_DATE_TIME_DIGITIZED];
    for (var t = 0; t < tags.length; t++) {
      if (exif[tags[t]] !== undefined) {
        var text = ascii(exif[tags[t]]);
        if (text) return text;
      }
    }
    return null;
  }

  function indexOfSeq(bytes, seq, from) {
    var n = bytes.length - seq.length;
    outer: for (var i = from; i <= n; i++) {
      for (var j = 0; j < seq.length; j++) {
        if (bytes[i + j] !== seq[j]) continue outer;
      }
      return i;
    }
    return -1;
  }

  var EXIF_MARK = [0x45, 0x78, 0x69, 0x66, 0x00, 0x00]; // "Exif\0\0"
  var TIFF_LE = [0x49, 0x49, 0x2a, 0x00, 0x08, 0x00, 0x00, 0x00];
  var TIFF_BE = [0x4d, 0x4d, 0x00, 0x2a, 0x00, 0x00, 0x00, 0x08];

  // The day the photo in `bytes` (a Uint8Array of the whole file, or of a
  // window of it) was taken, as "YYYY-MM-DD", or null when it does not say
  // or says something no one should believe. `today` ("YYYY-MM-DD") bounds
  // it from above.
  function takenDate(bytes, today) {
    if (!bytes || typeof bytes.length !== "number") return null;
    var candidates = [];
    var at = 0;
    while ((at = indexOfSeq(bytes, EXIF_MARK, at)) !== -1 && candidates.length < 8) {
      candidates.push(at + EXIF_MARK.length);
      at += 1;
    }
    [TIFF_LE, TIFF_BE].forEach(function (sig) {
      var from = 0;
      var found;
      while ((found = indexOfSeq(bytes, sig, from)) !== -1 && candidates.length < 16) {
        if (candidates.indexOf(found) === -1) candidates.push(found);
        from = found + 1;
      }
    });
    for (var i = 0; i < candidates.length; i++) {
      var date = parseExifDate(readTiff(bytes, candidates[i]), today);
      if (date) return date;
    }
    return null;
  }

  function todayIso(now) {
    var d = now || new Date();
    return isoOf(d.getFullYear(), d.getMonth() + 1, d.getDate());
  }

  // Browser wrapper: resolves to "YYYY-MM-DD" or null, and never rejects —
  // a photo whose date cannot be read is just a photo.
  function readTakenDate(file) {
    if (!file || typeof file.slice !== "function") return Promise.resolve(null);
    var today = todayIso();
    function read(blob) {
      if (typeof blob.arrayBuffer === "function") {
        return blob.arrayBuffer().then(function (buf) { return new Uint8Array(buf); });
      }
      return new Promise(function (resolve, reject) {
        var reader = new FileReader();
        reader.onload = function () { resolve(new Uint8Array(reader.result)); };
        reader.onerror = reject;
        reader.readAsArrayBuffer(blob);
      });
    }
    var size = file.size || 0;
    return read(file.slice(0, WINDOW_BYTES))
      .then(function (head) {
        var date = takenDate(head, today);
        if (date || size <= WINDOW_BYTES) return date;
        return read(file.slice(Math.max(WINDOW_BYTES, size - WINDOW_BYTES))).then(function (tail) {
          return takenDate(tail, today);
        });
      })
      .catch(function () {
        return null;
      });
  }

  // "2023-06-18" → "18 June 2023" / "18 juin 2023", in the page's language.
  function formatDay(iso, lang) {
    var m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(iso || "");
    if (!m) return String(iso || "");
    var d = new Date(Date.UTC(+m[1], +m[2] - 1, +m[3]));
    try {
      return d.toLocaleDateString(lang || undefined, {
        day: "numeric", month: "long", year: "numeric", timeZone: "UTC",
      });
    } catch (e) {
      return iso;
    }
  }

  // The line under a date field that says what a photo's date did to it
  // (browser only). `el` is a `.date-from-photo` paragraph holding a
  // `.date-from-photo__text` span and a `.date-from-photo__use` button;
  // `t` is window.storybookT. `onChange` runs after the field changes.
  //
  //   adopt(iso)  the field was still on its default: set it, and say so
  //   offer(iso)  the field was chosen on purpose: ask, change nothing
  //   clear()     say nothing
  function dateNote(el, dateInput, t, onChange) {
    var noop = { adopt: function () {}, offer: function () {}, clear: function () {} };
    if (!el || !dateInput) return noop;
    var text = el.querySelector(".date-from-photo__text");
    var use = el.querySelector(".date-from-photo__use");
    // Day first in both languages, as the server writes dates (i18n.py) —
    // plain "en" would give the American "June 18, 2023".
    var pageLang = (document.documentElement && document.documentElement.lang) || "";
    var lang = pageLang === "en" ? "en-GB" : pageLang || undefined;
    var offered = null;
    function set(iso) {
      dateInput.value = iso;
      if (onChange) onChange(iso);
    }
    if (use) {
      use.addEventListener("click", function () {
        if (!offered) return;
        set(offered);
        show(t("Dated {date}, from the photo.").replace("{date}", formatDay(offered, lang)), false);
        offered = null;
      });
    }
    function show(message, withButton) {
      if (text) text.textContent = message;
      if (use) use.hidden = !withButton;
      el.hidden = !message;
    }
    return {
      adopt: function (iso) {
        offered = null;
        set(iso);
        show(t("Dated {date}, from the photo.").replace("{date}", formatDay(iso, lang)), false);
      },
      offer: function (iso) {
        offered = iso;
        show(t("This photo was taken on {date}.").replace("{date}", formatDay(iso, lang)), true);
      },
      clear: function () {
        offered = null;
        show("", false);
      },
    };
  }

  return {
    formatDay: formatDay,
    dateNote: dateNote,
    WINDOW_BYTES: WINDOW_BYTES,
    parseExifDate: parseExifDate,
    takenDate: takenDate,
    todayIso: todayIso,
    readTakenDate: readTakenDate,
  };
});

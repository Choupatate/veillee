// Plain-Node tests for app/static/js/photo-date.js — no framework, no npm
// dependency, run via `node tests/js/photo_date_test.mjs`. Wired into the
// pytest suite by test_tree_logic_js.py, which skips gracefully if node
// isn't on PATH. Real JPEG and HEIC files made by Pillow are checked
// against it separately, by tests/test_photo_date.py.
import assert from "node:assert/strict";
import { createRequire } from "node:module";

const require = createRequire(import.meta.url);
const PhotoDate = require("../../app/static/js/photo-date.js");
const { takenDate, parseExifDate, todayIso } = PhotoDate;

let passed = 0;

function check(name, fn) {
  fn();
  passed++;
  console.log("ok -", name);
}

// A minimal TIFF block: IFD0 with one entry (the Exif IFD pointer), and an
// Exif IFD with the given ASCII date tags.
function tiff(dates, little = true) {
  const tags = Object.entries(dates).map(([tag, text]) => [Number(tag), text]);
  const buf = [];
  const u16 = (n) => (little ? [n & 255, n >> 8] : [n >> 8, n & 255]);
  const u32 = (n) =>
    little
      ? [n & 255, (n >> 8) & 255, (n >> 16) & 255, (n >>> 24) & 255]
      : [(n >>> 24) & 255, (n >> 16) & 255, (n >> 8) & 255, n & 255];
  buf.push(...(little ? [0x49, 0x49] : [0x4d, 0x4d]), ...u16(42), ...u32(8));
  // IFD0 at 8: count, one entry, next-IFD.
  const exifAt = 8 + 2 + 12 + 4;
  buf.push(...u16(1), ...u16(0x8769), ...u16(4), ...u32(1), ...u32(exifAt), ...u32(0));
  // Exif IFD.
  const dataAt = exifAt + 2 + tags.length * 12 + 4;
  let cursor = dataAt;
  const data = [];
  buf.push(...u16(tags.length));
  for (const [tag, text] of tags) {
    const bytes = [...Buffer.from(text, "latin1"), 0];
    buf.push(...u16(tag), ...u16(2), ...u32(bytes.length), ...u32(cursor));
    data.push(...bytes);
    cursor += bytes.length;
  }
  buf.push(...u32(0), ...data);
  return buf;
}

function jpeg(dates, little) {
  const app1 = [0x45, 0x78, 0x69, 0x66, 0, 0, ...tiff(dates, little)];
  const len = app1.length + 2;
  return Uint8Array.from([0xff, 0xd8, 0xff, 0xe1, len >> 8, len & 255, ...app1, 0xff, 0xd9]);
}

const TODAY = "2026-12-07";

check("reads DateTimeOriginal from a little-endian JPEG", () => {
  assert.equal(takenDate(jpeg({ 0x9003: "2023:06:18 14:02:11" }), TODAY), "2023-06-18");
});

check("and from a big-endian one", () => {
  assert.equal(takenDate(jpeg({ 0x9003: "2021:02:03 09:00:00" }, false), TODAY), "2021-02-03");
});

check("falls back to DateTimeDigitized, prefers Original", () => {
  assert.equal(takenDate(jpeg({ 0x9004: "2020:01:02 00:00:00" }), TODAY), "2020-01-02");
  assert.equal(
    takenDate(jpeg({ 0x9003: "2019:05:05 00:00:00", 0x9004: "2020:01:02 00:00:00" }), TODAY),
    "2019-05-05",
  );
});

check("a bare TIFF block, as some HEIC files carry it, is found too", () => {
  const junk = new Array(300).fill(7);
  const bytes = Uint8Array.from([...junk, ...tiff({ 0x9003: "2024:08:09 10:11:12" }), ...junk]);
  assert.equal(takenDate(bytes, TODAY), "2024-08-09");
});

check("no EXIF, or no date in it, is null", () => {
  assert.equal(takenDate(Uint8Array.from([0xff, 0xd8, 0xff, 0xd9]), TODAY), null);
  assert.equal(takenDate(jpeg({ 0x010f: "Camera maker" }), TODAY), null);
  assert.equal(takenDate(new Uint8Array(0), TODAY), null);
  assert.equal(takenDate(null, TODAY), null);
});

check("a dead clock's date is not believed", () => {
  assert.equal(takenDate(jpeg({ 0x9003: "0000:00:00 00:00:00" }), TODAY), null);
  assert.equal(takenDate(jpeg({ 0x9003: "1970:01:01 00:00:00" }), TODAY), null);
  assert.equal(takenDate(jpeg({ 0x9003: "1980:01:01 00:00:00" }), TODAY), null);
  assert.equal(takenDate(jpeg({ 0x9003: "    :  :     :  :  " }), TODAY), null);
});

check("nor a future one, beyond a day's grace for time zones", () => {
  assert.equal(takenDate(jpeg({ 0x9003: "2026:12:08 23:00:00" }), TODAY), "2026-12-08");
  assert.equal(takenDate(jpeg({ 0x9003: "2026:12:09 00:00:00" }), TODAY), null);
});

check("parseExifDate: impossible days are refused", () => {
  assert.equal(parseExifDate("2023:02:29 00:00:00"), null);
  assert.equal(parseExifDate("2024:02:29 00:00:00"), "2024-02-29");
  assert.equal(parseExifDate("2023:13:01 00:00:00"), null);
  assert.equal(parseExifDate("1899:12:31 00:00:00"), null);
  assert.equal(parseExifDate("1925:07:14 00:00:00"), "1925-07-14");
});

check("a corrupt IFD count or offset reads nothing rather than throwing", () => {
  const bytes = jpeg({ 0x9003: "2023:06:18 14:02:11" });
  const broken = Uint8Array.from(bytes);
  // IFD0's entry count sits right after the 8-byte TIFF header, which
  // starts after FFD8 FFE1 len(2) "Exif\0\0" = 12 bytes.
  broken[12 + 8] = 0xff;
  broken[12 + 9] = 0xff;
  assert.equal(takenDate(broken, TODAY), null);
  const truncated = bytes.slice(0, 40);
  assert.equal(takenDate(truncated, TODAY), null);
});

check("todayIso is local and zero-padded", () => {
  assert.equal(todayIso(new Date(2025, 0, 5, 12)), "2025-01-05");
});

console.log(`\n${passed} checks passed`);

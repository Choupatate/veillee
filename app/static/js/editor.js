(function () {
  var form = document.getElementById("editor-form");
  var titleInput = document.getElementById("story-title");
  var dateInput = document.getElementById("story-date");
  var unlockInput = document.getElementById("story-unlock");
  var draftToggle = document.getElementById("draft-toggle");
  var archiveToggle = document.getElementById("archive-toggle");
  var root = document.getElementById("editor-root");
  var sourceTextarea = document.getElementById("markdown-source");
  var saveButton = document.getElementById("save-story");
  var saveSpinner = document.getElementById("editor-spinner");
  var saveMessageEl = document.getElementById("editor-save-message");
  var saveButtonDefaultLabel = saveButton.textContent;

  // Shared by every "show/clear a status line" spot below (save, photo,
  // voice) — each just needs its own element remembered.
  function makeMessageSetter(el) {
    return function (text) {
      if (!el) return;
      el.textContent = text || "";
      el.hidden = !text;
    };
  }

  var showSaveMessage = makeMessageSetter(saveMessageEl);

  var storyId = form.dataset.storyId || null;
  var dirty = false;

  // True while a voice recording is running or a finished one has not
  // reached the server yet (F47) — audio that exists nowhere but this tab,
  // and so is worth stopping a page from being closed over.
  var audioAtRisk = false;

  // --- Endpoint parametrization (FEATURES.md F14) ---------------------------
  //
  // Story and person editors share this file rather than forking it. The
  // story editor template leaves these data attributes unset, so behavior
  // stays byte-for-byte identical to before; the person editor template
  // supplies the /api/people... equivalents.
  var relationInput = document.getElementById("person-relation");
  var authorColorInput = document.getElementById("person-author-color");
  var bornInput = document.getElementById("person-born");
  var diedInput = document.getElementById("person-died");
  if (bornInput) bornInput.addEventListener("input", markDirty);
  if (diedInput) diedInput.addEventListener("input", markDirty);
  var createUrl = form.dataset.createUrl || "/api/stories";
  var updateUrlTemplate = form.dataset.updateUrlTemplate || "/api/stories/__ID__";
  var imageUrlTemplate = form.dataset.imageUrlTemplate || "/api/stories/__ID__/images";
  var redirectTemplate = form.dataset.redirectTemplate || "/story/__ID__";
  var editUrlTemplate = form.dataset.editUrlTemplate || "/edit/__ID__";

  function fillUrlTemplate(template, id) {
    return template.replace("__ID__", id);
  }

  function wireToggleButton(btn) {
    if (!btn) return;
    btn.addEventListener("click", function () {
      var pressed = btn.getAttribute("aria-pressed") === "true";
      btn.setAttribute("aria-pressed", pressed ? "false" : "true");
      markDirty();
    });
  }

  wireToggleButton(draftToggle);
  wireToggleButton(archiveToggle);

  // Who this story is kept to (F40). Absent entirely when no groups exist,
  // or when accounts mode is off — the route simply doesn't pass any.
  var audiencePicker = window.createAudiencePicker
    ? window.createAudiencePicker(document.getElementById("editor-audience"), markDirty)
    : null;

  if (unlockInput) {
    unlockInput.addEventListener("input", markDirty);
  }

  function isDraft() {
    return !!draftToggle && draftToggle.getAttribute("aria-pressed") === "true";
  }

  function isArchived() {
    return !!archiveToggle && archiveToggle.getAttribute("aria-pressed") === "true";
  }

  function unlockValue() {
    return unlockInput ? unlockInput.value : "";
  }

  var authorsRoot = document.getElementById("editor-authors");
  var authorChipsController = window.StorybookAuthorChips.init(authorsRoot, function () {
    markDirty();
  });

  // --- Family pickers (FEATURES.md F18) --------------------------------------
  var familyRoot = document.getElementById("editor-family");

  // A searchable, scrollable list rather than a wrapped wall of chips — a
  // ticked row always sorts to the top and is never hidden by the search
  // filter, so a selection can't get lost to scrolling or searching.
  function initPeoplePicker(root, maxSelected) {
    if (!root) {
      return { getSelected: function () { return []; }, setSelected: function () {} };
    }

    var searchInput = root.querySelector(".people-picker__search");
    var listEl = root.querySelector(".people-picker__list");
    var rows = listEl ? Array.prototype.slice.call(listEl.querySelectorAll(".people-picker__row")) : [];

    function isSelected(row) {
      return row.getAttribute("aria-pressed") === "true";
    }

    function selected() {
      return rows.filter(isSelected).map(function (r) {
        return r.dataset.personSlug;
      });
    }

    function byName(a, b) {
      return a.dataset.personName < b.dataset.personName ? -1 : a.dataset.personName > b.dataset.personName ? 1 : 0;
    }

    function reorder() {
      var selectedRows = rows.filter(isSelected).sort(byName);
      var unselectedRows = rows.filter(function (r) { return !isSelected(r); }).sort(byName);
      selectedRows.concat(unselectedRows).forEach(function (row) {
        listEl.appendChild(row);
      });
    }

    function applyFilter() {
      var query = searchInput ? searchInput.value.trim().toLowerCase() : "";
      rows.forEach(function (row) {
        if (isSelected(row)) {
          row.hidden = false;
          return;
        }
        row.hidden = !!query && row.dataset.personName.indexOf(query) === -1;
      });
    }

    rows.forEach(function (row) {
      row.addEventListener("click", function () {
        var pressed = isSelected(row);
        if (!pressed && maxSelected && selected().length >= maxSelected) return;
        row.setAttribute("aria-pressed", pressed ? "false" : "true");
        reorder();
        applyFilter();
        markDirty();
      });
    });

    if (searchInput) {
      searchInput.addEventListener("input", applyFilter);
    }

    reorder();
    applyFilter();

    return {
      getSelected: selected,
      setSelected: function (slugs) {
        var set = {};
        (slugs || []).forEach(function (s) {
          set[s] = true;
        });
        rows.forEach(function (r) {
          r.setAttribute("aria-pressed", set[r.dataset.personSlug] ? "true" : "false");
        });
        reorder();
        applyFilter();
      },
    };
  }

  var parentsPicker = initPeoplePicker(document.getElementById("family-parents"), 2);
  var partnersPicker = initPeoplePicker(document.getElementById("family-partners"));
  var friendOfPicker = initPeoplePicker(document.getElementById("family-friend-of"));

  // --- Story people picker + tags + sources -----------------------------
  var storyPeopleRoot = document.getElementById("story-people");
  var storyPeoplePicker = initPeoplePicker(storyPeopleRoot);
  var tagsInput = document.getElementById("story-tags");
  if (tagsInput) tagsInput.addEventListener("input", markDirty);
  var milestoneInput = document.getElementById("story-milestone");
  if (milestoneInput) milestoneInput.addEventListener("input", markDirty);

  function parseTags(raw) {
    var seen = {};
    var result = [];
    (raw || "").split(",").forEach(function (t) {
      t = t.trim();
      if (!t || seen[t]) return;
      seen[t] = true;
      result.push(t);
    });
    return result;
  }

  var sourcesListEl = document.getElementById("editor-sources-list");
  var sourcesAddBtn = document.getElementById("editor-sources-add");
  var sourcesDataEl = document.getElementById("editor-sources-data");

  function makeSourceRow(url, note) {
    var row = document.createElement("div");
    row.className = "editor__source-row";

    var urlInput = document.createElement("input");
    urlInput.type = "url";
    urlInput.placeholder = window.storybookT("https://...");
    urlInput.className = "editor__source-url";
    urlInput.value = url || "";
    urlInput.addEventListener("input", markDirty);

    var noteInput = document.createElement("input");
    noteInput.type = "text";
    noteInput.placeholder = window.storybookT("Note (optional)");
    noteInput.className = "editor__source-note";
    noteInput.value = note || "";
    noteInput.addEventListener("input", markDirty);

    var removeBtn = document.createElement("button");
    removeBtn.type = "button";
    removeBtn.className = "btn editor__source-remove";
    removeBtn.setAttribute("aria-label", window.storybookT("Remove source"));
    removeBtn.textContent = "✕";
    removeBtn.addEventListener("click", function () {
      row.remove();
      markDirty();
    });

    row.appendChild(urlInput);
    row.appendChild(noteInput);
    row.appendChild(removeBtn);
    return row;
  }

  if (sourcesListEl && sourcesDataEl) {
    var initialSources = [];
    try {
      initialSources = JSON.parse(sourcesDataEl.textContent) || [];
    } catch (e) {
      initialSources = [];
    }
    initialSources.forEach(function (s) {
      sourcesListEl.appendChild(makeSourceRow(s.url, s.note));
    });
  }

  if (sourcesAddBtn) {
    sourcesAddBtn.addEventListener("click", function () {
      sourcesListEl.appendChild(makeSourceRow("", ""));
      markDirty();
    });
  }

  function getSources() {
    if (!sourcesListEl) return [];
    return Array.prototype.slice
      .call(sourcesListEl.querySelectorAll(".editor__source-row"))
      .map(function (row) {
        return {
          url: row.querySelector(".editor__source-url").value.trim(),
          note: row.querySelector(".editor__source-note").value.trim(),
        };
      })
      .filter(function (s) {
        return s.url;
      });
  }

  // --- Unions: wedding/PACS/union dates on a partner link (FEATURES.md F27) --
  var unionsListEl = document.getElementById("editor-unions-list");
  var unionsAddBtn = document.getElementById("editor-unions-add");
  var unionsDataEl = document.getElementById("editor-unions-data");
  var unionsMessageEl = document.getElementById("editor-unions-message");
  var showUnionsMessage = makeMessageSetter(unionsMessageEl);
  var UNION_KINDS = [
    ["wedding", window.storybookT("Wedding")],
    ["pacs", window.storybookT("PACS")],
    ["union", window.storybookT("Union")],
  ];

  function partnerName(slug) {
    var row = document.querySelector('#family-partners .people-picker__row[data-person-slug="' + slug + '"]');
    return row ? row.querySelector(".people-picker__name").textContent : slug;
  }

  function makeUnionRow(partnerSlug, kind, since, until) {
    var row = document.createElement("div");
    row.className = "editor__union-row";

    var partnerSelect = document.createElement("select");
    partnerSelect.className = "editor__union-partner";
    (partnersPicker.getSelected() || []).forEach(function (slug) {
      var opt = document.createElement("option");
      opt.value = slug;
      opt.textContent = partnerName(slug);
      if (slug === partnerSlug) opt.selected = true;
      partnerSelect.appendChild(opt);
    });
    partnerSelect.addEventListener("change", markDirty);

    var kindSelect = document.createElement("select");
    kindSelect.className = "editor__union-kind";
    UNION_KINDS.forEach(function (pair) {
      var opt = document.createElement("option");
      opt.value = pair[0];
      opt.textContent = pair[1];
      if (pair[0] === kind) opt.selected = true;
      kindSelect.appendChild(opt);
    });
    kindSelect.addEventListener("change", markDirty);

    var sinceInput = document.createElement("input");
    sinceInput.type = "date";
    sinceInput.className = "editor__union-since";
    sinceInput.title = window.storybookT("Since");
    sinceInput.value = since || "";
    sinceInput.addEventListener("input", markDirty);

    var untilInput = document.createElement("input");
    untilInput.type = "date";
    untilInput.className = "editor__union-until";
    untilInput.title = window.storybookT("Until (optional)");
    untilInput.value = until || "";
    untilInput.addEventListener("input", markDirty);

    var removeBtn = document.createElement("button");
    removeBtn.type = "button";
    removeBtn.className = "btn editor__union-remove";
    removeBtn.setAttribute("aria-label", window.storybookT("Remove union"));
    removeBtn.textContent = "✕";
    removeBtn.addEventListener("click", function () {
      row.remove();
      markDirty();
    });

    row.appendChild(partnerSelect);
    row.appendChild(kindSelect);
    row.appendChild(sinceInput);
    row.appendChild(untilInput);
    row.appendChild(removeBtn);
    return row;
  }

  if (unionsListEl && unionsDataEl) {
    var initialUnions = [];
    try {
      initialUnions = JSON.parse(unionsDataEl.textContent) || [];
    } catch (e) {
      initialUnions = [];
    }
    initialUnions.forEach(function (u) {
      unionsListEl.appendChild(makeUnionRow(u.partner, u.kind, u.since, u.until));
    });
  }

  if (unionsAddBtn) {
    unionsAddBtn.addEventListener("click", function () {
      var available = partnersPicker.getSelected();
      if (!available.length) {
        showUnionsMessage(window.storybookT("Add a partner above first."));
        return;
      }
      showUnionsMessage("");
      unionsListEl.appendChild(makeUnionRow(available[0], "wedding", "", ""));
      markDirty();
    });
  }

  function getUnions() {
    if (!unionsListEl) return [];
    return Array.prototype.slice
      .call(unionsListEl.querySelectorAll(".editor__union-row"))
      .map(function (row) {
        return {
          partner: row.querySelector(".editor__union-partner").value,
          kind: row.querySelector(".editor__union-kind").value,
          since: row.querySelector(".editor__union-since").value,
          until: row.querySelector(".editor__union-until").value,
        };
      })
      .filter(function (u) {
        return u.partner && u.since;
      });
  }

  var genderRoot = document.getElementById("family-gender");
  var genderButtons = genderRoot
    ? Array.prototype.slice.call(genderRoot.querySelectorAll(".editor__gender-btn"))
    : [];

  function getGender() {
    var pressed = genderButtons.filter(function (b) {
      return b.getAttribute("aria-pressed") === "true";
    })[0];
    return pressed ? pressed.dataset.gender : "";
  }

  function setGender(value) {
    genderButtons.forEach(function (b) {
      b.setAttribute("aria-pressed", b.dataset.gender === (value || "") ? "true" : "false");
    });
  }

  genderButtons.forEach(function (btn) {
    btn.addEventListener("click", function () {
      setGender(btn.dataset.gender);
      markDirty();
    });
  });

  // --- Dedicated photo panel: upload -> pan/zoom crop -> sepia tone ----------
  // (people only). The crop is rasterized client-side and uploaded as the
  // final image — there is no separate stored focus point.
  var photoPreview = document.getElementById("editor-photo-preview");
  var photoPlaceholder = document.getElementById("editor-photo-placeholder");
  var photoImg = document.getElementById("editor-photo-img");
  var photoFileInput = document.getElementById("editor-photo-file");
  var photoUploadLabel = document.getElementById("editor-photo-upload-label");
  var photoMessageEl = document.getElementById("editor-photo-message");
  var photoSepiaGroup = document.getElementById("editor-photo-sepia-group");
  var photoSepiaRange = document.getElementById("editor-photo-sepia-range");
  var photoSepiaNumber = document.getElementById("editor-photo-sepia-number");
  var photoUrlTemplate = form.dataset.photoUrlTemplate || "";
  var mediaUrlTemplate = form.dataset.mediaUrlTemplate || "";

  var hasPhoto = !!(photoPreview && !photoPreview.hidden);

  var showPhotoMessage = makeMessageSetter(photoMessageEl);

  function buildMediaUrl(filename) {
    return mediaUrlTemplate.replace("__ID__", storyId).replace("__FILENAME__", filename);
  }

  // Where this story's/person's uploaded images are served from, e.g.
  // "/story/<id>/media". Empty until the story exists on disk, which is
  // fine: a story with no id has no images yet either.
  function mediaBaseUrl() {
    if (!mediaUrlTemplate || !storyId) return "";
    return buildMediaUrl("").replace(/\/+$/, "");
  }

  // Saved markdown keeps bare filenames (rendering.py resolves them); the
  // editor needs resolvable URLs or it shows a broken image. media-links.js
  // converts between the two — see its header. Both are no-ops if the
  // script somehow didn't load, leaving the previous behaviour.
  function toEditorMarkdown(value) {
    if (!window.MediaLinks) return value;
    return window.MediaLinks.toEditorMarkdown(value, mediaBaseUrl());
  }

  function toStoredMarkdown(value) {
    if (!window.MediaLinks) return value;
    return window.MediaLinks.toStoredMarkdown(value, mediaBaseUrl());
  }

  function toEditorSrc(filename) {
    if (!window.MediaLinks) return filename;
    return window.MediaLinks.toEditorSrc(filename, mediaBaseUrl());
  }

  function setPhotoSepia(value) {
    value = Math.max(0, Math.min(100, Math.round(value)));
    if (photoImg) photoImg.style.setProperty("--photo-sepia", value + "%");
    if (photoSepiaRange) photoSepiaRange.value = value;
    if (photoSepiaNumber) photoSepiaNumber.value = value;
  }

  if (photoSepiaRange) {
    photoSepiaRange.addEventListener("input", function () {
      setPhotoSepia(photoSepiaRange.value);
      markDirty();
    });
  }

  if (photoSepiaNumber) {
    photoSepiaNumber.addEventListener("input", function () {
      if (photoSepiaNumber.value === "") return;
      setPhotoSepia(photoSepiaNumber.value);
      markDirty();
    });
  }

  function revealPhoto(mediaUrl) {
    hasPhoto = true;
    if (photoPlaceholder) photoPlaceholder.hidden = true;
    if (photoPreview) photoPreview.hidden = false;
    if (photoImg) photoImg.src = mediaUrl;
    if (photoSepiaGroup) photoSepiaGroup.hidden = false;
    if (photoUploadLabel) photoUploadLabel.textContent = window.storybookT("Change photo");
    setPhotoSepia(30);
  }

  // --- Pan/zoom crop overlay -------------------------------------------------
  var cropperRoot = document.getElementById("editor-photo-cropper");
  var cropperStage = document.getElementById("editor-photo-cropper-stage");
  var cropperImg = document.getElementById("editor-photo-cropper-img");
  var zoomRange = document.getElementById("editor-photo-zoom-range");
  var zoomOutBtn = document.getElementById("editor-photo-zoom-out");
  var zoomInBtn = document.getElementById("editor-photo-zoom-in");
  var cropCancelBtn = document.getElementById("editor-photo-crop-cancel");
  var cropConfirmBtn = document.getElementById("editor-photo-crop-confirm");

  // Every number below comes from CropLogic (crop-logic.js), which is also
  // what rasterizeCrop uses — the preview and the saved JPEG are the same
  // arithmetic asked at two scales, not two copies of it.
  var Crop = window.CropLogic;

  var cropObjectUrl = null;
  var stageSize = 0;
  var naturalW = 0;
  var naturalH = 0;
  var zoomPct = 0;
  var panX = 0;
  var panY = 0;
  var dragging = false;
  var dragStartX = 0;
  var dragStartY = 0;
  var panStartX = 0;
  var panStartY = 0;
  var activePointers = {};
  var pinchStartDist = null;
  var pinchStartZoom = 0;

  function cropState() {
    return {
      naturalW: naturalW, naturalH: naturalH, stageSize: stageSize,
      zoomPct: zoomPct, panX: panX, panY: panY,
    };
  }

  function clampPan() {
    var clamped = Crop.clampPan(cropState());
    panX = clamped.panX;
    panY = clamped.panY;
  }

  function updateCropTransform() {
    var box = Crop.placement(cropState());
    cropperImg.style.width = box.width + "px";
    cropperImg.style.height = box.height + "px";
    cropperImg.style.left = box.left + "px";
    cropperImg.style.top = box.top + "px";
  }

  function setZoom(value) {
    zoomPct = Crop.clampZoom(value);
    if (zoomRange) zoomRange.value = zoomPct;
    clampPan();
    updateCropTransform();
  }

  if (zoomRange) {
    zoomRange.addEventListener("input", function () {
      setZoom(parseFloat(zoomRange.value));
    });
  }
  if (zoomOutBtn) {
    zoomOutBtn.addEventListener("click", function () {
      setZoom(zoomPct - 10);
    });
  }
  if (zoomInBtn) {
    zoomInBtn.addEventListener("click", function () {
      setZoom(zoomPct + 10);
    });
  }

  function beginDragFrom(x, y) {
    dragging = true;
    dragStartX = x;
    dragStartY = y;
    panStartX = panX;
    panStartY = panY;
  }

  if (cropperStage) {
    cropperStage.addEventListener("pointerdown", function (event) {
      activePointers[event.pointerId] = { x: event.clientX, y: event.clientY };
      try {
        cropperStage.setPointerCapture(event.pointerId);
      } catch (e) {
        // Capture is a robustness nicety (keeps the drag tracking even if
        // the finger slides outside the stage); its absence shouldn't stop
        // the drag from working.
      }
      var ids = Object.keys(activePointers);
      if (ids.length === 1) {
        beginDragFrom(event.clientX, event.clientY);
      } else if (ids.length === 2) {
        dragging = false;
        var pts = ids.map(function (id) { return activePointers[id]; });
        pinchStartDist = Crop.distance(pts[0], pts[1]);
        pinchStartZoom = zoomPct;
      }
      event.preventDefault();
    });

    cropperStage.addEventListener("pointermove", function (event) {
      if (!(event.pointerId in activePointers)) return;
      activePointers[event.pointerId] = { x: event.clientX, y: event.clientY };
      var ids = Object.keys(activePointers);
      if (ids.length === 2 && pinchStartDist) {
        var pts = ids.map(function (id) { return activePointers[id]; });
        setZoom(Crop.pinchZoom(
          pinchStartZoom, pinchStartDist, Crop.distance(pts[0], pts[1])
        ));
      } else if (dragging) {
        var panned = Crop.dragPan(
          { panX: panStartX, panY: panStartY },
          { x: dragStartX, y: dragStartY },
          { x: event.clientX, y: event.clientY }
        );
        panX = panned.panX;
        panY = panned.panY;
        clampPan();
        updateCropTransform();
      }
    });

    function endPointer(event) {
      delete activePointers[event.pointerId];
      var ids = Object.keys(activePointers);
      if (ids.length < 2) pinchStartDist = null;
      if (ids.length === 1) {
        var pt = activePointers[ids[0]];
        beginDragFrom(pt.x, pt.y);
      } else if (ids.length === 0) {
        dragging = false;
      }
    }
    cropperStage.addEventListener("pointerup", endPointer);
    cropperStage.addEventListener("pointercancel", endPointer);
  }

  function isHeicFile(file) {
    var type = (file.type || "").toLowerCase();
    if (type === "image/heic" || type === "image/heif") return true;
    return /\.(heic|heif)$/i.test(file.name || "");
  }

  function openCropperFromUrl(url) {
    cropperImg.onload = function () {
      stageSize = cropperStage.clientWidth;
      naturalW = cropperImg.naturalWidth;
      naturalH = cropperImg.naturalHeight;
      panX = 0;
      panY = 0;
      if (!naturalW || !naturalH || !stageSize) {
        showPhotoMessage("Could not read that photo. Try a different one.");
        closeCropper();
        return;
      }
      setZoom(0);
    };
    cropperImg.onerror = function () {
      showPhotoMessage("Could not read that photo. Try a different one.");
      closeCropper();
    };
    cropperImg.src = url;
    if (photoPreview) photoPreview.hidden = true;
    if (photoPlaceholder) photoPlaceholder.hidden = true;
    if (cropperRoot) cropperRoot.hidden = false;
  }

  function openCropper(file) {
    if (cropObjectUrl) {
      URL.revokeObjectURL(cropObjectUrl);
      cropObjectUrl = null;
    }
    if (isHeicFile(file)) {
      // Browsers (Chrome on Android included) cannot decode HEIC/HEIF in an
      // <img> or canvas at all, so a HEIC photo can't be cropped in the
      // browser directly. Route it through the server's existing
      // Pillow/pillow-heif conversion (the same one F11 body-image uploads
      // already use) first, then crop the resulting JPEG.
      showPhotoMessage("Converting photo…");
      uploadImage(file)
        .then(function (filename) {
          showPhotoMessage("");
          openCropperFromUrl(buildMediaUrl(filename));
        })
        .catch(function (error) {
          showPhotoMessage(error.message || "Could not read that photo.");
        });
      return;
    }
    cropObjectUrl = URL.createObjectURL(file);
    openCropperFromUrl(cropObjectUrl);
  }

  function closeCropper() {
    if (cropperRoot) cropperRoot.hidden = true;
    if (photoPreview) photoPreview.hidden = !hasPhoto;
    if (photoPlaceholder) photoPlaceholder.hidden = hasPhoto;
    if (cropObjectUrl) {
      URL.revokeObjectURL(cropObjectUrl);
      cropObjectUrl = null;
    }
  }

  if (cropCancelBtn) {
    cropCancelBtn.addEventListener("click", function () {
      if (photoFileInput) photoFileInput.value = "";
      closeCropper();
    });
  }

  function rasterizeCrop() {
    return new Promise(function (resolve, reject) {
      var canvas = document.createElement("canvas");
      canvas.width = Crop.OUTPUT_SIZE;
      canvas.height = Crop.OUTPUT_SIZE;
      var ctx = canvas.getContext("2d");
      // The same placement the preview is drawn from, asked for in output
      // pixels instead of stage pixels. One function, two scales.
      var box = Crop.placement(cropState(), Crop.outputScale(stageSize));
      try {
        ctx.drawImage(cropperImg, box.left, box.top, box.width, box.height);
      } catch (e) {
        reject(new Error("Could not process that photo. Try a different one."));
        return;
      }
      canvas.toBlob(function (blob) {
        if (!blob) {
          reject(new Error("Could not process that photo. Try a different one."));
          return;
        }
        resolve(blob);
      }, "image/jpeg", 0.92);
    });
  }

  if (cropConfirmBtn) {
    cropConfirmBtn.addEventListener("click", function () {
      showPhotoMessage("");
      cropConfirmBtn.disabled = true;
      rasterizeCrop()
        .then(function (blob) {
          return ensureStoryId().then(function (id) {
            var formData = new FormData();
            formData.append("file", blob, "photo.jpg");
            return fetch(fillUrlTemplate(photoUrlTemplate, id), window.CsrfFetch.withToken({
              method: "POST",
              body: formData,
            })).then(window.FetchJson.parse);
          });
        })
        .then(function (data) {
          revealPhoto(buildMediaUrl(data.filename));
          if (photoFileInput) photoFileInput.value = "";
          closeCropper();
          markDirty();
        })
        .catch(function (error) {
          showPhotoMessage(error.message || "Could not upload that photo.");
        })
        .then(function () {
          cropConfirmBtn.disabled = false;
        });
    });
  }

  if (photoFileInput && photoUrlTemplate) {
    photoFileInput.addEventListener("change", function () {
      var file = photoFileInput.files[0];
      if (!file) return;
      showPhotoMessage("");
      openCropper(file);
    });
  }

  // A photo taken in the browser (F34) enters the same crop -> upload
  // path as a chosen file; the camera hands back a JPEG File either way.
  var photoCameraBtn = document.getElementById("editor-photo-camera");
  if (photoCameraBtn && photoUrlTemplate && cameraAvailable()) {
    photoCameraBtn.hidden = false;
    photoCameraBtn.addEventListener("click", function () {
      window.StorybookCamera.open().then(function (file) {
        if (!file) return;
        showPhotoMessage("");
        if (photoFileInput) photoFileInput.value = "";
        openCropper(file);
      });
    });
  }

  function addFamilyFields(payload) {
    if (familyRoot) {
      payload.parents = parentsPicker.getSelected();
      payload.partners = partnersPicker.getSelected();
      payload.friend_of = friendOfPicker.getSelected();
      payload.gender = getGender();
    }
    if (hasPhoto) {
      payload.photo_sepia = photoSepiaRange ? parseInt(photoSepiaRange.value, 10) : 30;
    }
  }

  // Shared by the placeholder create (ensureStoryId), the autosave
  // snapshot (currentDraftPayload), and the real save (submit handler) —
  // each supplies its own title/markdown (the one thing that legitimately
  // differs: a placeholder needs a fallback title, autosave doesn't) and
  // layers any extra fields of its own on top of the result.
  function buildStoryPayload(title, markdown) {
    var payload = {
      title: title,
      date: dateInput ? dateInput.value : "",
      markdown: markdown,
      author: authorChipsController.getSelected() || "",
      draft: isDraft(),
      unlock: unlockValue(),
      archived: isArchived(),
    };
    if (relationInput) payload.relation = relationInput.value.trim();
    if (authorColorInput) payload.author_color = authorColorInput.value;
    if (bornInput) payload.born = bornInput.value;
    if (diedInput) payload.died = diedInput.value;
    addFamilyFields(payload);
    if (storyPeopleRoot) payload.people = storyPeoplePicker.getSelected();
    if (tagsInput) payload.tags = parseTags(tagsInput.value);
    if (milestoneInput) payload.milestone = milestoneInput.value.trim();
    if (sourcesListEl) payload.sources = getSources();
    if (unionsListEl) payload.unions = getUnions();
    if (audiencePicker) payload.audience = audiencePicker.getSelected();
    // F69: set once, on create; the server ignores it on an update.
    if (form.dataset.answers) payload.answers = form.dataset.answers;
    return payload;
  }

  // --- Writing prompt cycling (F16) — never inserted into the story itself.
  var promptTextEl = document.getElementById("editor-prompt-text");
  var promptCycleBtn = document.getElementById("editor-prompt-cycle");
  var promptsDataEl = document.getElementById("editor-prompts-data");
  if (promptCycleBtn && promptsDataEl) {
    var allPrompts = JSON.parse(promptsDataEl.textContent);
    var remainingPrompts = allPrompts.filter(function (p) {
      return p !== promptTextEl.textContent;
    });
    promptCycleBtn.addEventListener("click", function () {
      if (!remainingPrompts.length) remainingPrompts = allPrompts.slice();
      var index = Math.floor(Math.random() * remainingPrompts.length);
      promptTextEl.textContent = remainingPrompts[index];
      remainingPrompts.splice(index, 1);
    });
  }

  // --- Voice memos (F12, kept alive across screen locks in F47) --------------
  var voiceSection = document.getElementById("editor-voice");
  if (voiceSection) {
    var recordBtn = document.getElementById("voice-record-btn");
    var pauseBtn = document.getElementById("voice-pause-btn");
    var stopBtn = document.getElementById("voice-stop-btn");
    var timerEl = document.getElementById("voice-timer");
    var meterEl = document.getElementById("voice-meter");
    var meterFillEl = document.getElementById("voice-meter-fill");
    var voiceMessageEl = document.getElementById("voice-message");
    var voiceListEl = document.getElementById("voice-list");

    var mediaRecorder = null;
    var activeStream = null;
    var recordedChunks = [];
    var clock = window.RecorderLogic.createClock();
    var timerInterval = null;
    var audioContext = null;
    var meterFrame = null;
    var silenceWatch = null;
    var recordMimeType = null;
    var recordExt = null;
    // Finished recordings still on their way to the server. A queue rather
    // than one blob: an upload the phone froze mid-flight has to survive
    // until the page is looked at again, and must not be dropped because
    // another recording was started in the meantime.
    var uploadQueue = [];
    var uploading = false;
    // Set when a recording ended by itself; shown once its audio is safe,
    // so the news arrives with the memo rather than instead of it.
    var interruptionMessage = "";

    var showVoiceMessage = makeMessageSetter(voiceMessageEl);

    function supportsRecording() {
      return !!(
        navigator.mediaDevices &&
        navigator.mediaDevices.getUserMedia &&
        window.MediaRecorder
      );
    }

    function pickMimeType() {
      if (
        window.MediaRecorder &&
        MediaRecorder.isTypeSupported &&
        MediaRecorder.isTypeSupported("audio/webm;codecs=opus")
      ) {
        return { mimeType: "audio/webm;codecs=opus", ext: "webm" };
      }
      return { mimeType: "audio/mp4", ext: "m4a" };
    }

    function updateTimer() {
      timerEl.textContent = window.RecorderLogic.formatElapsed(
        window.RecorderLogic.elapsed(clock, Date.now())
      );
    }

    function stopTimer() {
      clearInterval(timerInterval);
      timerInterval = null;
    }

    function appendMemoToList(filename) {
      var li = document.createElement("li");
      li.className = "editor__voice-item";
      li.dataset.filename = filename;

      var audio = document.createElement("audio");
      audio.controls = true;
      audio.preload = "none";
      audio.src = "/story/" + storyId + "/media/" + filename;
      li.appendChild(audio);

      var deleteBtn = document.createElement("button");
      deleteBtn.type = "button";
      deleteBtn.className = "btn editor__voice-delete";
      deleteBtn.dataset.filename = filename;
      deleteBtn.textContent = window.storybookT("Delete");
      li.appendChild(deleteBtn);

      voiceListEl.appendChild(li);
    }

    function uploadMemo(item) {
      return ensureStoryId().then(function (id) {
        var formData = new FormData();
        formData.append("file", item.blob, "memo." + item.ext);
        return fetch("/api/stories/" + id + "/memos", window.CsrfFetch.withToken({
          method: "POST",
          body: formData,
        })).then(window.FetchJson.parse, function () {
          // The request never reached the server — offline, or the page
          // was frozen mid-upload behind a locked screen. Flagged so the
          // message can promise another go instead of blaming the file.
          var offline = new Error("");
          offline.offline = true;
          throw offline;
        });
      });
    }

    // A recording is over: hand its audio to the queue, which owns it from
    // here, and let the page know it is no longer the only copy.
    function finishRecording(blob, ext) {
      if (blob && blob.size) {
        uploadQueue.push({ blob: blob, ext: ext });
      } else {
        resetRecordUI();
        showVoiceMessage(interruptionMessage);
        interruptionMessage = "";
      }
      audioAtRisk = uploadQueue.length > 0;
      drainUploads();
    }

    function drainUploads() {
      if (uploading || !uploadQueue.length) return;
      uploading = true;
      recordBtn.disabled = true;
      showVoiceMessage(window.storybookT("Saving…"));
      uploadMemo(uploadQueue[0])
        .then(function (data) {
          uploadQueue.shift();
          uploading = false;
          audioAtRisk = uploadQueue.length > 0;
          appendMemoToList(data.filename);
          resetRecordUI();
          recordBtn.disabled = false;
          showVoiceMessage(interruptionMessage);
          interruptionMessage = "";
          drainUploads();
        })
        .catch(function (error) {
          // The recording stays at the head of the queue: every way back to
          // this page tries again, and beforeunload guards the one way of
          // losing it that is left.
          uploading = false;
          resetRecordUI();
          recordBtn.disabled = false;
          showVoiceMessage(
            error && error.offline
              ? window.storybookT("Could not reach the server. The recording is still here — keep this page open and it will try again.")
              : (error && error.message) || window.storybookT("Could not save the recording.")
          );
        });
    }

    // --- the level meter, and the microphone watchdog behind it -------------
    //
    // A MediaRecorder whose microphone has been switched off does not stop
    // and does not error: it records silence, and nothing on the page looks
    // any different. So the input is measured while it runs — shown as a
    // bar, which is what lets someone see it go flat while they are still
    // talking, and watched for a run of mathematical silence long enough to
    // mean the microphone is gone rather than the room is quiet.
    function startMeter(stream) {
      var Ctx = window.AudioContext || window.webkitAudioContext;
      if (!Ctx || !meterFillEl) return;
      try {
        audioContext = new Ctx();
        var analyser = audioContext.createAnalyser();
        analyser.fftSize = 1024;
        audioContext.createMediaStreamSource(stream).connect(analyser);
        // The watchdog needs to tell a noise floor from a true zero, which
        // 8-bit time-domain data cannot do — where only that is available
        // the bar still moves and only the watchdog stands down.
        var samples = analyser.getFloatTimeDomainData
          ? new Float32Array(analyser.fftSize)
          : null;
        if (samples) silenceWatch = window.RecorderLogic.createSilenceWatch();
        meterEl.hidden = false;
        meterFrame = requestAnimationFrame(function tick() {
          meterFrame = requestAnimationFrame(tick);
          if (!mediaRecorder || mediaRecorder.state !== "recording") {
            // Paused: no input is being kept, so neither the bar nor the
            // watchdog should read anything into the silence.
            meterFillEl.style.width = "0%";
            if (samples) silenceWatch = window.RecorderLogic.createSilenceWatch();
            return;
          }
          var level = samples ? rms(analyser, samples) : byteRms(analyser);
          meterFillEl.style.width = window.RecorderLogic.meterWidth(level) * 100 + "%";
          if (!samples) return;
          silenceWatch = window.RecorderLogic.watchSilence(silenceWatch, level, Date.now());
          if (silenceWatch.dead) interrupt("muted");
        });
      } catch (e) {
        stopMeter();
      }
    }

    function rms(analyser, samples) {
      analyser.getFloatTimeDomainData(samples);
      var sum = 0;
      for (var i = 0; i < samples.length; i++) sum += samples[i] * samples[i];
      return Math.sqrt(sum / samples.length);
    }

    function byteRms(analyser) {
      var bytes = new Uint8Array(analyser.fftSize);
      analyser.getByteTimeDomainData(bytes);
      var sum = 0;
      for (var i = 0; i < bytes.length; i++) {
        var v = (bytes[i] - 128) / 128;
        sum += v * v;
      }
      return Math.sqrt(sum / bytes.length);
    }

    function stopMeter() {
      if (meterFrame) cancelAnimationFrame(meterFrame);
      meterFrame = null;
      silenceWatch = null;
      if (audioContext) {
        try {
          audioContext.close();
        } catch (e) {
          /* already closed */
        }
        audioContext = null;
      }
      if (meterEl) meterEl.hidden = true;
      if (meterFillEl) meterFillEl.style.width = "0%";
    }

    function releaseStream() {
      stopMeter();
      if (window.StorybookWakeLock) window.StorybookWakeLock.release();
      if (!activeStream) return;
      activeStream.getTracks().forEach(function (track) {
        track.stop();
      });
      activeStream = null;
    }

    // Something took the microphone or the page away. The audio recorded so
    // far exists nowhere but this tab, so end the recording deliberately —
    // that is what hands the chunks over — rather than letting it be killed.
    function interrupt(reason) {
      if (!mediaRecorder || mediaRecorder.state === "inactive") return;
      var policy = window.RecorderLogic.interruption(reason);
      if (!policy.salvage) return;
      interruptionMessage = window.storybookT(policy.message);
      try {
        mediaRecorder.stop();
      } catch (e) {
        // A recorder the browser already tore down never fires "stop", so
        // the chunks it did give us are salvaged by hand.
        var chunks = recordedChunks;
        recordedChunks = [];
        releaseStream();
        stopTimer();
        finishRecording(new Blob(chunks, { type: recordMimeType }), recordExt);
      }
    }

    function resetRecordUI() {
      recordBtn.hidden = false;
      pauseBtn.hidden = true;
      pauseBtn.textContent = window.storybookT("Pause");
      stopBtn.hidden = true;
      timerEl.hidden = true;
      timerEl.textContent = "00:00";
    }

    if (!supportsRecording()) {
      recordBtn.hidden = true;
    } else {
      recordBtn.addEventListener("click", function () {
        showVoiceMessage("");
        interruptionMessage = "";
        navigator.mediaDevices
          .getUserMedia({ audio: true })
          .then(function (stream) {
            var picked = pickMimeType();
            activeStream = stream;
            recordMimeType = picked.mimeType;
            recordExt = picked.ext;
            recordedChunks = [];
            var ext = picked.ext;
            try {
              mediaRecorder = new MediaRecorder(stream, { mimeType: recordMimeType });
            } catch (e) {
              mediaRecorder = new MediaRecorder(stream);
            }
            mediaRecorder.addEventListener("dataavailable", function (event) {
              if (event.data && event.data.size > 0) recordedChunks.push(event.data);
            });
            mediaRecorder.addEventListener("stop", function () {
              var chunks = recordedChunks;
              recordedChunks = [];
              releaseStream();
              stopTimer();
              finishRecording(new Blob(chunks, { type: recordMimeType }), ext);
            });
            mediaRecorder.addEventListener("error", function () {
              interrupt("error");
            });
            stream.getAudioTracks().forEach(function (track) {
              track.addEventListener("ended", function () {
                interrupt("ended");
              });
              track.addEventListener("mute", function () {
                interrupt("muted");
              });
            });
            mediaRecorder.start(1000);
            audioAtRisk = true;
            startMeter(stream);
            // Keep the screen from locking under a recording that is still
            // only in this page. Best-effort: see wake-lock.js.
            if (window.StorybookWakeLock) window.StorybookWakeLock.request();
            recordBtn.hidden = true;
            pauseBtn.hidden = false;
            stopBtn.hidden = false;
            timerEl.hidden = false;
            clock = window.RecorderLogic.startClock(Date.now());
            updateTimer();
            timerInterval = setInterval(updateTimer, 1000);
          })
          .catch(function () {
            showVoiceMessage(window.storybookT("Microphone access was denied."));
          });
      });

      pauseBtn.addEventListener("click", function () {
        if (!mediaRecorder) return;
        if (mediaRecorder.state === "recording") {
          mediaRecorder.pause();
          clock = window.RecorderLogic.pauseClock(clock, Date.now());
          updateTimer();
          pauseBtn.textContent = window.storybookT("Resume");
        } else if (mediaRecorder.state === "paused") {
          mediaRecorder.resume();
          clock = window.RecorderLogic.resumeClock(clock, Date.now());
          updateTimer();
          pauseBtn.textContent = window.storybookT("Pause");
        }
      });

      stopBtn.addEventListener("click", function () {
        if (mediaRecorder && mediaRecorder.state !== "inactive") {
          mediaRecorder.stop();
        }
      });

      // A backgrounded page loses the microphone on a phone and may be
      // frozen outright, so leaving is treated as the end of the recording;
      // coming back is the moment to finish whatever the freeze cut off.
      document.addEventListener("visibilitychange", function () {
        if (document.visibilityState === "hidden") {
          interrupt("hidden");
        } else {
          drainUploads();
        }
      });
      window.addEventListener("pagehide", function () {
        interrupt("hidden");
      });
    }

    voiceListEl.addEventListener("click", function (event) {
      var btn = event.target.closest(".editor__voice-delete");
      if (!btn) return;
      if (!window.confirm("Delete this recording?")) return;
      var filename = btn.dataset.filename;
      fetch("/api/stories/" + storyId + "/memos/" + encodeURIComponent(filename), window.CsrfFetch.withToken({
        method: "DELETE",
      })).then(function (response) {
        if (response.ok) {
          btn.closest(".editor__voice-item").remove();
        } else {
          showVoiceMessage(window.storybookT("Could not delete the recording."));
        }
      });
    });
  }

  function isDarkTheme() {
    return !!window.StorybookTheme && window.StorybookTheme.current() === "dark";
  }

  function markDirty() {
    dirty = true;
    scheduleAutosave();
  }

  // False without a secure context (camera.js explains why), in which case
  // every "Take a photo" button stays hidden and the file inputs are the
  // only way in — same graceful degradation as the F12 voice recorder.
  function cameraAvailable() {
    return !!(window.StorybookCamera && window.StorybookCamera.isSupported());
  }

  function ensureStoryId() {
    if (storyId) return Promise.resolve(storyId);
    var payload = buildStoryPayload(titleInput.value.trim() || "Untitled", "");
    return fetch(createUrl, window.CsrfFetch.withToken({
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }))
      .then(window.FetchJson.parse)
      .then(function (data) {
        storyId = data.id;
        form.dataset.storyId = storyId;
        history.replaceState(null, "", fillUrlTemplate(editUrlTemplate, storyId));
        return storyId;
      });
  }

  // --- A photo's own date (F66) ---------------------------------------------
  // A new story whose date nobody has touched takes the date its first photo
  // was taken — read before ensureStoryId creates the folder, because the
  // folder is named after the date and never renamed. Any other time, a
  // photo with a different date only offers it. Story editor only: the
  // person editor has no #story-date.
  // An answer (F69) starts on the date of the page it answers, on purpose.
  var dateChosen = !!storyId || !!form.dataset.answers;
  var dateNote = { adopt: function () {}, offer: function () {}, clear: function () {} };
  if (dateInput && window.PhotoDate) {
    dateNote = window.PhotoDate.dateNote(
      document.getElementById("date-from-photo"), dateInput, window.storybookT,
      function () {
        markDirty();
      }
    );
    dateInput.addEventListener("input", function () {
      dateChosen = true;
      dateNote.clear();
    });
  }

  function considerPhotoDate(file) {
    if (!dateInput || !window.PhotoDate || !file) return Promise.resolve();
    return window.PhotoDate.readTakenDate(file).then(function (taken) {
      if (!taken || taken === dateInput.value) return;
      if (!dateChosen && !storyId) {
        dateNote.adopt(taken);
        dateChosen = true;
      } else {
        dateNote.offer(taken);
      }
    });
  }

  function uploadImage(file) {
    return considerPhotoDate(file).then(ensureStoryId).then(function (id) {
      var formData = new FormData();
      formData.append("file", file, file.name || "photo.jpg");
      return fetch(fillUrlTemplate(imageUrlTemplate, id), window.CsrfFetch.withToken({
        method: "POST",
        body: formData,
      }))
        .then(window.FetchJson.parse)
        .then(function (data) {
          return data.filename;
        });
    });
  }

  function createToastEditor() {
    var editor = new window.toastui.Editor({
      el: root,
      height: "60vh",
      initialEditType: "wysiwyg",
      previewStyle: "vertical",
      initialValue: toEditorMarkdown(sourceTextarea.value),
      theme: isDarkTheme() ? "dark" : undefined,
      usageStatistics: false,
      toolbarItems: [
        ["heading", "bold", "italic", "strike"],
        ["quote"],
        ["ul", "ol"],
        ["image", "link"],
      ],
      hooks: {
        addImageBlobHook: function (blob, callback) {
          uploadImage(blob)
            .then(function (filename) {
              callback(toEditorSrc(filename), "");
            })
            .catch(function (error) {
              showSaveMessage(error.message);
            });
        },
      },
    });

    editor.insertToolbarItem(
      { groupIndex: 3, itemIndex: 2 },
      {
        name: "highlight",
        tooltip: "Highlight",
        text: "==",
        className: "toastui-editor-toolbar-icons editor__highlight-btn",
        style: { backgroundImage: "none" },
        onClick: function () {
          var selected = editor.getSelectedText();
          if (selected) {
            editor.replaceSelection("==" + selected + "==");
          } else {
            editor.insertText("====");
          }
        },
      }
    );

    editor.on("change", markDirty);

    // F44: every colour in editor-theme.css is a CSS variable, so the
    // editor follows the theme toggle on its own — except the toolbar
    // icons, which are one sprite whose row is picked by a class. Re-apply
    // that class on a theme change so the glyphs don't stay light on a
    // suddenly-cream toolbar.
    window.addEventListener("storybook:themechange", function () {
      var ui = root.querySelector(".toastui-editor-defaultUI");
      if (ui) ui.classList.toggle("toastui-editor-dark", isDarkTheme());
    });

    return {
      getMarkdown: function () {
        return toStoredMarkdown(editor.getMarkdown());
      },
      setMarkdown: function (value) {
        editor.setMarkdown(toEditorMarkdown(value));
      },
      insertImage: function (filename) {
        editor.exec("addImage", { imageUrl: toEditorSrc(filename), altText: "" });
      },
    };
  }

  function createFallbackEditor() {
    sourceTextarea.classList.add("editor__source--visible");

    var toolbar = document.createElement("div");
    toolbar.className = "editor__fallback-toolbar";
    root.insertBefore(toolbar, sourceTextarea);

    function wrapSelection(before, after) {
      after = after === undefined ? before : after;
      var start = sourceTextarea.selectionStart;
      var end = sourceTextarea.selectionEnd;
      var value = sourceTextarea.value;
      var selected = value.slice(start, end);
      sourceTextarea.value = value.slice(0, start) + before + selected + after + value.slice(end);
      sourceTextarea.focus();
      sourceTextarea.selectionStart = start + before.length;
      sourceTextarea.selectionEnd = start + before.length + selected.length;
      markDirty();
    }

    function insertLinePrefix(prefix) {
      var start = sourceTextarea.selectionStart;
      var value = sourceTextarea.value;
      var lineStart = value.lastIndexOf("\n", start - 1) + 1;
      sourceTextarea.value = value.slice(0, lineStart) + prefix + value.slice(lineStart);
      sourceTextarea.focus();
      var pos = start + prefix.length;
      sourceTextarea.selectionStart = pos;
      sourceTextarea.selectionEnd = pos;
      markDirty();
    }

    var buttons = [
      { label: "H", title: "Heading", action: function () { insertLinePrefix("## "); } },
      { label: "B", title: "Bold", action: function () { wrapSelection("**"); } },
      { label: "I", title: "Italic", action: function () { wrapSelection("*"); } },
      { label: "S", title: "Strikethrough", action: function () { wrapSelection("~~"); } },
      { label: "“", title: "Quote", action: function () { insertLinePrefix("> "); } },
      { label: "• List", title: "Bulleted list", action: function () { insertLinePrefix("- "); } },
      { label: "1. List", title: "Numbered list", action: function () { insertLinePrefix("1. "); } },
      { label: "Link", title: "Link", action: function () { wrapSelection("[", "](url)"); } },
      { label: "==", title: "Highlight", action: function () { wrapSelection("=="); } },
    ];

    buttons.forEach(function (btn) {
      var el = document.createElement("button");
      el.type = "button";
      el.textContent = btn.label;
      el.title = btn.title;
      el.className = "editor__fallback-btn";
      el.addEventListener("click", btn.action);
      toolbar.appendChild(el);
    });

    var imageInput = document.createElement("input");
    imageInput.type = "file";
    imageInput.accept = "image/*";
    imageInput.className = "editor__fallback-file-input";

    var imageBtn = document.createElement("button");
    imageBtn.type = "button";
    imageBtn.textContent = "Image";
    imageBtn.title = "Insert image";
    imageBtn.className = "editor__fallback-btn";
    imageBtn.addEventListener("click", function () {
      imageInput.click();
    });
    toolbar.appendChild(imageBtn);
    toolbar.appendChild(imageInput);

    function insertImageAtCursor(filename) {
      var start = sourceTextarea.selectionStart;
      var value = sourceTextarea.value;
      var insertion = "![](" + filename + ")\n";
      sourceTextarea.value = value.slice(0, start) + insertion + value.slice(start);
      sourceTextarea.focus();
      markDirty();
    }

    imageInput.addEventListener("change", function () {
      var file = imageInput.files[0];
      if (!file) return;
      uploadImage(file)
        .then(function (filename) {
          insertImageAtCursor(filename);
          imageInput.value = "";
        })
        .catch(function (error) {
          showSaveMessage(error.message);
          imageInput.value = "";
        });
    });

    sourceTextarea.addEventListener("input", markDirty);

    return {
      getMarkdown: function () {
        return sourceTextarea.value;
      },
      setMarkdown: function (value) {
        sourceTextarea.value = value;
      },
      insertImage: insertImageAtCursor,
    };
  }

  var editor =
    window.toastui && window.toastui.Editor ? createToastEditor() : createFallbackEditor();

  titleInput.addEventListener("input", markDirty);
  if (dateInput) dateInput.addEventListener("input", markDirty);
  if (relationInput) relationInput.addEventListener("input", markDirty);

  // --- Take a photo into the story body (F34) -------------------------------
  // Sits beside the toolbar's image button rather than replacing it: that
  // one adds a photo you already have, this one takes a new one. Both end
  // up as the same uploaded file and the same ![](photo-NNN.jpg).
  var cameraSection = document.getElementById("editor-camera");
  var cameraBtn = document.getElementById("camera-btn");
  if (cameraSection && cameraBtn && cameraAvailable()) {
    var showCameraMessage = makeMessageSetter(document.getElementById("camera-message"));
    cameraSection.hidden = false;
    cameraBtn.addEventListener("click", function () {
      window.StorybookCamera.open().then(function (file) {
        if (!file) return;
        showCameraMessage(window.storybookT("Adding the photo…"));
        cameraBtn.disabled = true;
        uploadImage(file)
          .then(function (filename) {
            editor.insertImage(filename);
            showCameraMessage("");
            markDirty();
          })
          .catch(function (error) {
            showCameraMessage((error && error.message) || window.storybookT("Could not add that photo."));
          })
          .then(function () {
            cameraBtn.disabled = false;
          });
      });
    });
  }

  // --- A video into the story body (F74) ------------------------------------
  // Sent with XMLHttpRequest rather than fetch for one reason: a video can
  // be a gigabyte, and fetch cannot say how much of it has gone. The answer
  // is a filename for an MP4 the server is still making; it goes into the
  // text at once, and the story page shows it once it is ready.
  var videoSection = document.getElementById("editor-video");
  var videoInput = document.getElementById("video-input");
  if (videoSection && videoInput) {
    var videoProgress = document.getElementById("video-progress");
    var showVideoMessage = makeMessageSetter(document.getElementById("video-message"));
    var videoUploading = false;
    var videoText = function (name) { return videoSection.getAttribute("data-" + name) || ""; };
    window.addEventListener("beforeunload", function (event) {
      if (!videoUploading) return undefined;
      event.preventDefault();
      event.returnValue = "";
      return "";
    });
    videoInput.addEventListener("change", function () {
      var file = videoInput.files && videoInput.files[0];
      videoInput.value = "";
      if (!file || videoUploading) return;
      if (file.size > Number(videoSection.getAttribute("data-max-bytes"))) {
        showVideoMessage(videoText("too-big"));
        return;
      }
      videoUploading = true;
      videoInput.disabled = true;
      ensureStoryId().then(function (id) {
        return new Promise(function (resolve, reject) {
          var xhr = new XMLHttpRequest();
          xhr.open("POST", fillUrlTemplate(videoSection.getAttribute("data-upload-url-template"), id));
          var headers = window.CsrfFetch.withToken({}).headers || {};
          Object.keys(headers).forEach(function (k) { xhr.setRequestHeader(k, headers[k]); });
          xhr.upload.addEventListener("progress", function (e) {
            if (!e.lengthComputable) return;
            var pct = Math.floor((e.loaded / e.total) * 100);
            videoProgress.hidden = false;
            videoProgress.value = pct;
            showVideoMessage(videoText("uploading").replace("{n}", pct));
          });
          xhr.addEventListener("load", function () {
            var data = null;
            try { data = JSON.parse(xhr.responseText); } catch (e) { data = null; }
            if (xhr.status >= 200 && xhr.status < 300 && data && data.filename) resolve(data.filename);
            else reject(new Error((data && data.error) || videoText("failed")));
          });
          xhr.addEventListener("error", function () { reject(new Error(videoText("failed"))); });
          var formData = new FormData();
          formData.append("file", file, file.name || "video.mp4");
          xhr.send(formData);
        });
      })
        .then(function (filename) {
          editor.insertImage(filename);
          markDirty();
          showVideoMessage(videoText("added"));
        })
        .catch(function (error) {
          showVideoMessage((error && error.message) || videoText("failed"));
        })
        .then(function () {
          videoUploading = false;
          videoInput.disabled = false;
          videoProgress.hidden = true;
        });
    });
  }

  // --- Autosave to localStorage + crash/close recovery ---------------------
  //
  // Protects against losing an in-progress edit to a browser crash, a
  // dropped connection, or an accidental tab close before the first manual
  // save — separate from server-side version history, which only records
  // content that was actually saved.

  var AUTOSAVE_KEY = "storybook-autosave-" + (storyId || "new");
  var recoveryBanner = document.getElementById("editor-recovery");
  var recoveryTimeEl = document.getElementById("editor-recovery-time");
  var recoveryRestoreBtn = document.getElementById("editor-recovery-restore");
  var recoveryDiscardBtn = document.getElementById("editor-recovery-discard");
  var autosaveTimer = null;

  function currentDraftPayload() {
    var payload = buildStoryPayload(titleInput.value.trim(), editor.getMarkdown());
    payload.savedAt = Date.now();
    return payload;
  }

  function readAutosave() {
    return window.SafeStorage ? window.SafeStorage.getJSON(AUTOSAVE_KEY) : null;
  }

  function clearAutosave() {
    if (window.SafeStorage) window.SafeStorage.removeString(AUTOSAVE_KEY);
  }

  function scheduleAutosave() {
    if (autosaveTimer) return;
    autosaveTimer = setTimeout(function () {
      autosaveTimer = null;
      if (window.SafeStorage) window.SafeStorage.setJSON(AUTOSAVE_KEY, currentDraftPayload());
    }, 2000);
  }

  function applyDraft(draftData) {
    titleInput.value = draftData.title || "";
    if (dateInput && draftData.date) dateInput.value = draftData.date;
    editor.setMarkdown(draftData.markdown || "");
    if (unlockInput) unlockInput.value = draftData.unlock || "";
    if (draftToggle) draftToggle.setAttribute("aria-pressed", draftData.draft ? "true" : "false");
    if (archiveToggle) {
      archiveToggle.setAttribute("aria-pressed", draftData.archived ? "true" : "false");
    }
    if (relationInput) relationInput.value = draftData.relation || "";
    authorChipsController.setSelected(draftData.author || null);
    if (familyRoot) {
      parentsPicker.setSelected(draftData.parents || []);
      partnersPicker.setSelected(draftData.partners || []);
      friendOfPicker.setSelected(draftData.friend_of || []);
      setGender(draftData.gender || "");
    }
    if (hasPhoto && draftData.photo_sepia !== undefined) {
      setPhotoSepia(draftData.photo_sepia);
    }
    if (storyPeopleRoot) storyPeoplePicker.setSelected(draftData.people || []);
    if (tagsInput) tagsInput.value = (draftData.tags || []).join(", ");
    if (sourcesListEl && draftData.sources) {
      sourcesListEl.innerHTML = "";
      draftData.sources.forEach(function (s) {
        sourcesListEl.appendChild(makeSourceRow(s.url, s.note));
      });
    }
    markDirty();
  }

  // What this page would submit untouched, built the same way the autosave
  // was — so the comparison below is like for like across every field,
  // not just the two it used to look at. See draft-logic.js.
  var baselineDraft = buildStoryPayload(titleInput.value.trim(), sourceTextarea.value);

  var pendingDraft = readAutosave();
  if (pendingDraft) {
    if (recoveryBanner && window.DraftLogic.hasRecoverableChanges(pendingDraft, baselineDraft)) {
      recoveryTimeEl.textContent = window.DraftLogic.savedAtLabel(
        pendingDraft, function (when) { return when.toLocaleString(); }
      );
      recoveryBanner.hidden = false;
    } else {
      clearAutosave();
      pendingDraft = null;
    }
  }

  if (recoveryRestoreBtn) {
    recoveryRestoreBtn.addEventListener("click", function () {
      if (pendingDraft) applyDraft(pendingDraft);
      recoveryBanner.hidden = true;
    });
  }

  if (recoveryDiscardBtn) {
    recoveryDiscardBtn.addEventListener("click", function () {
      clearAutosave();
      recoveryBanner.hidden = true;
    });
  }

  form.addEventListener("submit", function (event) {
    event.preventDefault();
    if (saveButton.disabled) return;
    var title = titleInput.value.trim();
    if (!title) {
      titleInput.focus();
      return;
    }
    showSaveMessage("");
    saveButton.disabled = true;
    saveButton.textContent = window.storybookT("Saving…");
    if (saveSpinner) saveSpinner.hidden = false;
    var payload = buildStoryPayload(title, editor.getMarkdown());

    // A brand-new story is created with its real content in one request
    // rather than going through ensureStoryId()'s empty-body POST followed
    // by an immediate PUT — avoids a redundant write (and, now that saves
    // are versioned, a spurious near-empty entry in that story's history).
    var request = storyId
      ? fetch(fillUrlTemplate(updateUrlTemplate, storyId), window.CsrfFetch.withToken({
          method: "PUT",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(payload),
        }))
      : fetch(createUrl, window.CsrfFetch.withToken({
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(payload),
        }));

    request
      .then(window.FetchJson.parse)
      .then(function (data) {
        dirty = false;
        clearAutosave();
        window.location.href = fillUrlTemplate(redirectTemplate, data.id);
      })
      .catch(function (error) {
        saveButton.disabled = false;
        saveButton.textContent = saveButtonDefaultLabel;
        if (saveSpinner) saveSpinner.hidden = true;
        showSaveMessage(
          (error && error.message) ||
            "Could not save your story. Please check your connection and try again."
        );
      });
  });

  window.addEventListener("beforeunload", function (event) {
    if (!dirty && !audioAtRisk) return;
    event.preventDefault();
    event.returnValue = "";
  });
})();

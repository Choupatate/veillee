(function () {
  var prevLink = document.querySelector(".story__prev");
  var nextLink = document.querySelector(".story__next");

  var overlay = null;
  var lastFocused = null;

  function closeLightbox(viaPopstate) {
    if (!overlay) return;
    overlay.remove();
    overlay = null;
    document.body.style.overflow = "";
    if (lastFocused) lastFocused.focus();
    if (!viaPopstate) history.back();
  }

  function openLightbox(img) {
    lastFocused = img;
    if (!img.hasAttribute("tabindex")) img.tabIndex = -1;
    var figure = img.closest("figure");
    var caption = figure ? figure.querySelector("figcaption") : null;
    var captionText = caption ? caption.textContent.trim() : "";

    overlay = document.createElement("div");
    overlay.className = "lightbox";
    overlay.setAttribute("role", "dialog");
    overlay.setAttribute("aria-label", captionText || "Photo");
    overlay.tabIndex = -1;
    overlay.addEventListener("click", function () {
      closeLightbox(false);
    });

    var closeBtn = document.createElement("button");
    closeBtn.type = "button";
    closeBtn.className = "lightbox__close";
    closeBtn.setAttribute("aria-label", window.storybookT("Close"));
    closeBtn.textContent = "×";
    closeBtn.addEventListener("click", function (event) {
      event.stopPropagation();
      closeLightbox(false);
    });
    overlay.appendChild(closeBtn);

    var bigImg = document.createElement("img");
    bigImg.src = img.currentSrc || img.src;
    bigImg.alt = img.alt || "";
    bigImg.className = "lightbox__image";
    overlay.appendChild(bigImg);

    if (captionText) {
      var cap = document.createElement("p");
      cap.className = "lightbox__caption";
      cap.textContent = captionText;
      overlay.appendChild(cap);
    }

    document.body.appendChild(overlay);
    document.body.style.overflow = "hidden";
    overlay.focus();
    history.pushState({ storybookLightbox: true }, "");
  }

  // Every photo in a story opens the lightbox, not just the ones on their
  // own line (F35) — an image the author mixed into a paragraph is still a
  // photo worth seeing big. One exception: an image the author wrapped in a
  // link belongs to that link, so leave the click alone.
  document.querySelectorAll(".story__body img, .story__cover").forEach(function (img) {
    if (img.closest("a")) return;
    img.classList.add("story__zoomable");
    img.addEventListener("click", function () {
      openLightbox(img);
    });
  });

  window.addEventListener("popstate", function () {
    if (overlay) closeLightbox(true);
  });

  document.addEventListener("keydown", function (event) {
    if (overlay) {
      if (event.key === "Escape") closeLightbox(false);
      return;
    }
    if (event.altKey || event.ctrlKey || event.metaKey || event.shiftKey) return;
    var target = event.target;
    var tag = target && target.tagName;
    if (tag === "INPUT" || tag === "TEXTAREA" || (target && target.isContentEditable)) return;

    if (event.key === "ArrowLeft" && prevLink) {
      window.location.href = prevLink.href;
    } else if (event.key === "ArrowRight" && nextLink) {
      window.location.href = nextLink.href;
    }
  });

  // F65: a sideways swipe turns the page, the way the arrow keys above do.
  // Whether a gesture is a swipe is SwipeLogic's call (swipe-logic.js);
  // this only measures it. Touch events rather than pointer events on
  // purpose: the browser cancels a pointer the moment it starts scrolling,
  // and a swipe that drifted a little is exactly the case to measure.
  var Swipe = window.SwipeLogic;
  var CONTROLS = "a, button, audio, video, input, textarea, select, summary, label, [contenteditable]";
  var touchStart = null;

  function scrollsSideways(el) {
    for (var node = el; node && node !== document.body; node = node.parentElement) {
      if (node.scrollWidth > node.clientWidth + 1) {
        var overflow = window.getComputedStyle(node).overflowX;
        if (overflow === "auto" || overflow === "scroll") return true;
      }
    }
    return false;
  }

  function pinchZoomed() {
    return !!(window.visualViewport && window.visualViewport.scale > 1.01);
  }

  if (Swipe && (prevLink || nextLink)) {
    document.addEventListener("touchstart", function (event) {
      if (event.touches.length !== 1 || pinchZoomed()) {
        touchStart = null;
        return;
      }
      var t = event.touches[0];
      var target = event.target instanceof Element ? event.target : null;
      touchStart = {
        x: t.clientX,
        y: t.clientY,
        at: Date.now(),
        onControl: !!(target && target.closest(CONTROLS)),
        inScroller: !!(target && scrollsSideways(target)),
      };
    }, { passive: true });

    document.addEventListener("touchmove", function (event) {
      // A second finger makes it a pinch, never a page turn.
      if (event.touches.length > 1) touchStart = null;
    }, { passive: true });

    document.addEventListener("touchcancel", function () {
      touchStart = null;
    }, { passive: true });

    document.addEventListener("touchend", function (event) {
      var start = touchStart;
      touchStart = null;
      if (!start || event.touches.length > 0) return;
      var t = event.changedTouches[0];
      if (!t) return;
      var selection = window.getSelection ? String(window.getSelection()) : "";
      var action = Swipe.swipeAction({
        pointerType: "touch",
        startX: start.x,
        startY: start.y,
        endX: t.clientX,
        endY: t.clientY,
        duration: Date.now() - start.at,
        width: window.innerWidth,
        onControl: start.onControl,
        inScroller: start.inScroller,
        hasSelection: selection.length > 0,
        blocked: !!overlay || pinchZoomed(),
      });
      var link = action === "next" ? nextLink : action === "prev" ? prevLink : null;
      if (link) window.location.href = link.href;
    }, { passive: true });
  }
})();

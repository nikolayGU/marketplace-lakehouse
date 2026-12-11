// Scrollable diagram frames open at the start of the path instead of the empty top-left
// corner. A frame is `<div class="diagram-scroll">` around an <object> that is wider than the
// frame; the older markup, a div with inline `overflow:auto` around an <object>, works too.
// Start position: the leftmost text in the top of the SVG (its title and first nodes), when the
// SVG document is readable (http); otherwise the middle of the top edge.
(function () {
  "use strict";

  var TOP_PX = 1500;
  var MARGIN_PX = 40;

  function frames() {
    var found = new Set(document.querySelectorAll("div.diagram-scroll"));
    document
      .querySelectorAll('div[style*="overflow:auto"] > object, div[style*="overflow: auto"] > object')
      .forEach(function (object) {
        found.add(object.parentElement);
      });
    return Array.from(found);
  }

  function pathStart(frame) {
    var object = frame.querySelector("object");
    var inner = null;
    try {
      inner = object && object.contentDocument;
    } catch (error) {
      inner = null;
    }
    if (inner) {
      var left = Infinity;
      inner.querySelectorAll("text").forEach(function (text) {
        var box = text.getBoundingClientRect();
        if (box.width > 0 && box.top < TOP_PX && box.left < left) {
          left = box.left;
        }
      });
      if (isFinite(left)) {
        return left - MARGIN_PX;
      }
    }
    return (frame.scrollWidth - frame.clientWidth) / 2;
  }

  function start(frame) {
    var max = frame.scrollWidth - frame.clientWidth;
    frame.scrollLeft = Math.min(Math.max(0, pathStart(frame)), Math.max(0, max));
    frame.scrollTop = 0;
  }

  function init() {
    frames().forEach(function (frame) {
      start(frame);
      // The SVG document exists only after the <object> has loaded.
      frame.querySelectorAll("object").forEach(function (object) {
        object.addEventListener("load", function () {
          start(frame);
        });
      });
    });
  }

  if (window.document$ && typeof window.document$.subscribe === "function") {
    window.document$.subscribe(init);
  } else if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();

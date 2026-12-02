// Language switcher: send the header links to the same page in the other language.
// Zensical points every switcher link at the other site's home page. On click this script
// swaps the current language root in location.href for the target root, so the reader lands on
// the same page. One delegated listener on document survives navigation.instant, and the
// addresses are computed at click time, so it works from file:// and over http alike.
// Outside the two-site layout (or without this script) the link keeps its default target.
(function () {
  "use strict";

  function siteRoot(link) {
    return link.href.replace(/index\.html$/, "");
  }

  document.addEventListener("click", function (event) {
    if (event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) {
      return;
    }
    var link = event.target instanceof Element ? event.target.closest("a.md-select__link[hreflang]") : null;
    if (!link) {
      return;
    }
    var own = null;
    var links = document.querySelectorAll("a.md-select__link[hreflang]");
    for (var i = 0; i < links.length; i++) {
      if (links[i].getAttribute("hreflang") === document.documentElement.lang) {
        own = links[i];
        break;
      }
    }
    if (!own) {
      return;
    }
    var ownRoot = siteRoot(own);
    if (location.href.indexOf(ownRoot) !== 0) {
      return;
    }
    event.preventDefault();
    location.href = siteRoot(link) + location.href.slice(ownRoot.length);
  });
})();

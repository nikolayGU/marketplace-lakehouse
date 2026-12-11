// Render every <div class="bpmn-diagram"> with the vendored bpmn-js viewer.
// The BPMN XML comes from data-bpmn-xml (inlined by tools/stage.py, works from disk);
// under `serve` the data-src file is fetched as a fallback. The bpmn.io watermark stays.
(function () {
  "use strict";

  function showError(el, message) {
    el.textContent = "BPMN diagram not rendered: " + message;
  }

  function loadXml(el) {
    if (el.dataset.bpmnXml) {
      return Promise.resolve(el.dataset.bpmnXml);
    }
    if (!el.dataset.src) {
      return Promise.reject(new Error("no data-bpmn-xml and no data-src"));
    }
    return fetch(el.dataset.src).then(function (response) {
      if (!response.ok) {
        throw new Error("HTTP " + response.status + " for " + el.dataset.src);
      }
      return response.text();
    });
  }

  function render(el) {
    if (el.dataset.bpmnReady) {
      return;
    }
    el.dataset.bpmnReady = "1";
    if (typeof BpmnJS === "undefined") {
      showError(el, "bpmn-viewer script is not loaded");
      return;
    }
    if (!el.style.height) {
      el.style.height = "560px";
    }
    var xml = loadXml(el);
    xml
      .then(function (source) {
        el.textContent = "";
        var viewer = new BpmnJS({ container: el });
        return viewer.importXML(source).then(function () {
          // The theme sets `.md-typeset svg{height:auto}`, which beats the viewer's
          // height="100%" and leaves the canvas at 150 px: fill the block, then fit.
          var svg = el.querySelector("svg");
          if (svg) {
            svg.style.height = "100%";
          }
          viewer.get("canvas").zoom("fit-viewport");
        });
      })
      .catch(function (error) {
        showError(el, error.message || String(error));
      });
  }

  function init() {
    document.querySelectorAll("div.bpmn-diagram").forEach(render);
  }

  if (window.document$ && typeof window.document$.subscribe === "function") {
    window.document$.subscribe(init);
  } else if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();

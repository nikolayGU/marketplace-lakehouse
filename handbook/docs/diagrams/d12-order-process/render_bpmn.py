"""Render a .bpmn to .svg and .png with bpmn-js in headless Chromium.

Usage, from this folder (paths are relative to where you run it):

    uv run --no-project --with playwright python render_bpmn.py \\
        order-process.bpmn <path to bpmn-viewer.production.min.js> .

Needs Playwright for Python and a Chromium installed with
`python -m playwright install chromium`. Prints import warnings and page errors as JSON.
"""

import json
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

PAGE = (
    "<!doctype html><html><body style='margin:0;background:#fff'>"
    "<div id='c' style='width:100vw;height:100vh'></div></body></html>"
)
IMPORT_AND_EXPORT = """async (xml) => {
    const v = new BpmnJS({container: '#c'});
    const r = await v.importXML(xml);
    v.get('canvas').zoom('fit-viewport', 'auto');
    const svg = (await v.saveSVG()).svg;
    return {warnings: r.warnings.map(w => w.message), svg};
}"""
SET_WIDTH = """() => {
    const s = document.querySelector('svg');
    const vb = s.viewBox.baseVal; const w = 2000;
    s.setAttribute('width', w);
    s.setAttribute('height', Math.round(w * vb.height / vb.width));
}"""


def write_svg(path: Path, svg: str) -> None:
    path.write_text(svg.rstrip("\n") + "\n", encoding="utf-8")


def main(bpmn: Path, viewer: Path, out: Path) -> None:
    xml = bpmn.read_text(encoding="utf-8")
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        page = browser.new_page(viewport={"width": 2000, "height": 1100})
        errors: list[str] = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.set_content(PAGE)
        page.add_script_tag(content=viewer.read_text(encoding="utf-8"))
        result = page.evaluate(IMPORT_AND_EXPORT, xml)
        write_svg(out / bpmn.with_suffix(".svg").name, result["svg"])
        # Re-render the exported SVG at its natural size for the PNG, 2000 px wide.
        page.set_content("<body style='margin:0;background:#fff'>" + result["svg"] + "</body>")
        page.evaluate(SET_WIDTH)
        page.set_viewport_size({"width": 2000, "height": 1400})
        page.locator("svg").screenshot(path=str(out / bpmn.with_suffix(".png").name))
        browser.close()
    print(json.dumps({"warnings": result["warnings"], "errors": errors}))


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]))

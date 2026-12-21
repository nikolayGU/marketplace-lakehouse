"""Check the built handbook site in headless Chromium. Not part of `./build.sh --check`.

Run from the repository root:

    uv run --no-project --with playwright==1.48.0 python handbook/tools/browser_check.py [SITE]

SITE defaults to handbook/site. The site is opened twice: from disk (file://) and through a
local http server that this script starts on a free 127.0.0.1 port and stops at the end.
Checks: a click on a node of the quality flow diagram (d18-quality-flow) leaves the object and
opens a page in the top window (http mode: the frame of that diagram opens scrolled to the start
of the path, with the first text of the SVG inside the frame; in file mode the SVG is not readable
and the frame opens on the middle of its top edge, so this is not checked there);
the language switcher keeps the page path; dbt docs and colibri lineage make no request to an
external host and render their app; with every non-local request blocked, Mermaid and BPMN
diagrams are drawn (a BPMN svg fills at least 90% of its block) and search answers, in both
modes; in http mode a GitHub Pages emulation (pages.invalid, served only by a route from site/, a
missing path answered with site/404.html and status 404) checks that the language links of the 404
page keep the project prefix and open the English home page. One line per check:
`ok|fail|skip <what> <details>`, then a summary line. `skip` is only for the optional dbt docs
and colibri pages; a missing required page or diagram is `fail`. The exit code is not zero when
any check failed. Playwright is imported only where a browser starts,
so the pure helpers can be tested without it.
"""

from __future__ import annotations

import argparse
import functools
import http.server
import mimetypes
import sys
import threading
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

MODES = ("file", "http")
LOCAL_HOSTS = frozenset({"127.0.0.1", "localhost", "::1"})
LOCAL_SCHEMES = frozenset({"file", "data", "blob", "about"})
LANGUAGES = ("ru", "en")
DIAGRAM_PAGE = "ru/architecture/quality.html"
SWITCH_PAGES = (
    "ru/architecture/index.html",
    "en/guides/index.html",
    "ru/learn/index.html",
    "ru/start/glossary.html#offset",
    "en/data/index.html",
)
DIAGRAM_FRAME = "/d18-quality-flow/enterprise.svg"
OPTIONAL_SITES = ("dbt-docs", "lineage-colibri")
APP_READY = {"dbt-docs": ".menu-node", "lineage-colibri": ".react-flow__node"}
THEME_MARK = "a.md-select__link[hreflang]"
STEP_TIMEOUT_MS = 15_000
PAGES_HOST = "pages.invalid"
PAGES_PROJECT = "/marketplace-lakehouse/"


@dataclass(frozen=True)
class Result:
    status: str
    what: str
    details: str = ""


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n")[0])
    parser.add_argument("site", nargs="?", type=Path, default=Path("handbook/site"))
    parser.add_argument("--mode", choices=("both", *MODES), default="both")
    args = parser.parse_args(argv)
    args.modes = MODES if args.mode == "both" else (args.mode,)
    return args


def is_external(url: str) -> bool:
    if url.startswith("//"):
        return True
    parts = urlsplit(url)
    if parts.scheme in LOCAL_SCHEMES:
        return False
    return parts.hostname not in LOCAL_HOSTS


def external_hosts(urls: list[str]) -> list[str]:
    return sorted({urlsplit(u).hostname or u for u in urls if is_external(u)})


def format_result(result: Result) -> str:
    return " ".join(part for part in (result.status, result.what, result.details) if part)


def summary(results: list[Result]) -> str:
    count = {s: sum(r.status == s for r in results) for s in ("ok", "fail", "skip")}
    return f"browser_check: {count['ok']} ok, {count['fail']} fail, {count['skip']} skip"


def exit_code(results: list[Result]) -> int:
    return 1 if any(r.status == "fail" for r in results) else 0


def switched_path(path: str, current: str, target: str) -> str:
    prefix = f"/{current}/"
    if not path.startswith(prefix):
        raise ValueError(f"{path} is not under {prefix}")
    return f"/{target}/" + path[len(prefix) :]


def scrub(text: str) -> str:
    home = str(Path.home())
    return text.replace(home, "<home>") if home not in ("", "/") else text


def generated(site: Path, lang: str, name: str) -> bool:
    return (site / lang / name / "index.html").is_file()


def find_page(site: Path, lang: str, marker: str, prefer: str) -> str | None:
    """A page of the language whose HTML holds marker; prefer is tried first."""
    root = site / lang
    for page in [root / prefer, *sorted(root.rglob("*.html"))]:
        if page.is_file() and marker in page.read_text(encoding="utf-8", errors="replace"):
            return page.relative_to(site).as_posix()
    return None


def missing_result(what: str, required: bool, details: str = "page missing") -> Result:
    """A required page that is absent fails; only an optional site may be skipped."""
    return Result("fail" if required else "skip", what, details)


def page_problem(status: int | None, themed: bool) -> str | None:
    """Why an opened page is not a handbook page; status is None or 0 for file://."""
    if status not in (None, 0, 200):
        return f"HTTP {status}"
    if not themed:
        return "not a handbook page (no language switcher)"
    return None


def search_hint(site: Path, lang: str, mode: str) -> str:
    """On file:// the theme loads search.js, which the build does not emit."""
    if mode == "file" and not (site / lang / "search.js").is_file():
        return "search.js did not load on file://, the build does not emit it"
    return ""


def first_line(error: Exception) -> str:
    text = str(error).strip()
    return scrub(text.splitlines()[0]) if text else type(error).__name__


def pages_response(site: Path, prefix: str, url_path: str) -> tuple[int, Path]:
    """What GitHub Pages answers under prefix: a file with 200, else 404.html with status 404."""
    not_found = (404, site / "404.html")
    if not url_path.startswith(prefix):
        return not_found
    relative = url_path[len(prefix) :]
    if relative == "" or relative.endswith("/"):
        relative += "index.html"
    target = (site / relative).resolve()
    if not target.is_relative_to(site.resolve()) or not target.is_file():
        return not_found
    return 200, target


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, format: str, *args: Any) -> None:
        pass


@contextmanager
def http_server(site: Path) -> Iterator[str]:
    handler = functools.partial(QuietHandler, directory=str(site))
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_address[1]}/"
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)


@contextmanager
def open_page(browser: Any, requests: list[str]) -> Iterator[Any]:
    """A page in a context that records every request and aborts those leaving the machine."""
    context = browser.new_context()
    try:

        def handle(route: Any) -> None:
            url = route.request.url
            requests.append(url)
            if is_external(url):
                route.abort()
            else:
                route.continue_()

        context.route("**/*", handle)
        context.set_default_timeout(STEP_TIMEOUT_MS)
        yield context.new_page()
    finally:
        context.close()


def open_site_page(page: Any, url: str) -> None:
    """Open a page and raise unless it is a handbook page with a good status."""
    response = page.goto(url)
    page.wait_for_load_state("load")
    problem = page_problem(
        response.status if response else None, page.locator(THEME_MARK).count() > 0
    )
    if problem:
        raise AssertionError(f"{urlsplit(url).path}: {problem}")


def check_click(browser: Any, site: Path, base: str, what: str) -> Result:
    if not (site / DIAGRAM_PAGE).is_file():
        return missing_result(what, required=True)
    with open_page(browser, []) as page:
        open_site_page(page, base + DIAGRAM_PAGE)
        page.wait_for_selector("object[type='image/svg+xml']", state="attached")
        frame = None
        for _ in range(50):
            frame = next((f for f in page.frames if f.url.endswith(DIAGRAM_FRAME)), None)
            if frame is not None:
                break
            page.wait_for_timeout(100)
        if frame is None:
            return Result("fail", what, "diagram frame inside object not found")
        frame.wait_for_selector("a", timeout=STEP_TIMEOUT_MS)
        hrefs = frame.eval_on_selector_all("a", "els => els.map(e => e.getAttribute('href'))")
        internal = [h for h in hrefs if h and not h.startswith(("http:", "https:", "#"))]
        targets = [h for h in internal if not h.endswith("/quality.html")]
        if not targets:
            return Result("fail", what, "no internal link in the diagram")
        link = frame.locator(f"a[href='{targets[0]}']").first
        expected = link.evaluate("el => new URL(el.href.baseVal, el.ownerDocument.baseURI).href")
        with page.expect_navigation(timeout=STEP_TIMEOUT_MS) as navigation:
            link.click(timeout=STEP_TIMEOUT_MS)
        page.wait_for_load_state("load")
        response = navigation.value
        problem = page_problem(
            response.status if response else None, page.locator(THEME_MARK).count() > 0
        )
        if problem:
            return Result("fail", what, f"{urlsplit(page.url).path}: {problem}")
        if page.url.split("#")[0] != expected.split("#")[0]:
            return Result(
                "fail", what, f"top window at {urlsplit(page.url).path}, link led to {expected}"
            )
        return Result("ok", what, f"{targets[0]} opened in the top window")


def check_switch(browser: Any, site: Path, base: str, what: str, page_ref: str) -> Result:
    path, _, fragment = page_ref.partition("#")
    if not (site / path).is_file():
        return missing_result(what, required=True)
    current = path.split("/")[0]
    target = next(lang for lang in LANGUAGES if lang != current)
    with open_page(browser, []) as page:
        open_site_page(page, base + page_ref)
        link = page.locator(f"a.md-select__link[hreflang='{target}']").first
        page.locator(".md-select").first.hover()
        with page.expect_navigation(timeout=STEP_TIMEOUT_MS) as navigation:
            link.click(timeout=STEP_TIMEOUT_MS)
        page.wait_for_load_state("load")
        response = navigation.value
        problem = page_problem(
            response.status if response else None, page.locator(THEME_MARK).count() > 0
        )
        if problem:
            return Result("fail", what, f"{urlsplit(page.url).path}: {problem}")
        expected = switched_path("/" + path, current, target)
        got = urlsplit(page.url)
        lang = page.evaluate("document.documentElement.lang")
        if not got.path.endswith(expected) or lang != target or got.fragment != fragment:
            return Result(
                "fail",
                what,
                f"landed on {got.path}#{got.fragment} lang={lang}, expected {expected}",
            )
        return Result("ok", what, f"{current} -> {target}, same page")


def check_pages_404(browser: Any, site: Path, what: str) -> Result:
    """The 404 page under a project prefix and at a domain root, with Pages emulated by a route."""
    if not (site / "404.html").is_file():
        return missing_result(what, required=True, details="site/404.html missing")
    outside: list[str] = []
    notes: list[str] = []
    for prefix, start, expected_base in (
        (PAGES_PROJECT, "nope/deeper/page.html", PAGES_PROJECT),
        ("/", "ru/nope.html", "/"),
    ):
        context = browser.new_context()
        try:

            def handle(route: Any, _request: Any = None, prefix: str = prefix) -> None:
                parts = urlsplit(route.request.url)
                if parts.hostname != PAGES_HOST:
                    outside.append(route.request.url)
                    route.abort()
                    return
                status, path = pages_response(site, prefix, parts.path)
                kind = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
                route.fulfill(status=status, body=path.read_bytes(), content_type=kind)

            context.route("**/*", handle)
            context.set_default_timeout(STEP_TIMEOUT_MS)
            page = context.new_page()
            response = page.goto(f"http://{PAGES_HOST}{prefix}{start}")
            page.wait_for_load_state("load")
            if not response or response.status != 404:
                return Result("fail", what, f"{prefix}{start}: expected HTTP 404")
            hrefs = {i: page.get_attribute(f"#to-{i}", "href") for i in LANGUAGES}
            want = {i: f"{expected_base}{i}/index.html" for i in LANGUAGES}
            if hrefs != want:
                return Result("fail", what, f"{prefix}{start}: links {hrefs}, expected {want}")
            with page.expect_navigation(timeout=STEP_TIMEOUT_MS) as navigation:
                page.click("#to-en")
            page.wait_for_load_state("load")
            landed = navigation.value
            problem = page_problem(
                landed.status if landed else None, page.locator(THEME_MARK).count() > 0
            )
            lang = page.evaluate("document.documentElement.lang")
            if problem or lang != "en" or urlsplit(page.url).path != want["en"]:
                return Result(
                    "fail",
                    what,
                    f"{prefix}{start}: landed on {urlsplit(page.url).path} lang={lang} {problem}",
                )
            notes.append(f"{prefix}{start} -> {want['en']}")
        finally:
            context.close()
    if outside:
        return Result("fail", what, f"requests outside {PAGES_HOST}: {external_hosts(outside)}")
    return Result("ok", what, "; ".join(notes) + "; no external request")


def check_network(browser: Any, site: Path, base: str, what: str, lang: str, name: str) -> Result:
    if not generated(site, lang, name):
        return missing_result(what, required=False, details="not generated")
    requests: list[str] = []
    errors: list[str] = []
    with open_page(browser, requests) as page:
        page.on("pageerror", lambda error: errors.append(first_line(Exception(str(error)))))
        response = page.goto(f"{base}{lang}/{name}/index.html")
        status = response.status if response else None
        if status not in (None, 0, 200):
            return Result("fail", what, f"HTTP {status}")
        try:
            page.wait_for_selector(APP_READY[name], state="attached", timeout=STEP_TIMEOUT_MS)
        except Exception:
            return Result("fail", what, f"app not rendered, no {APP_READY[name]}")
        page.wait_for_load_state("networkidle")
        page.wait_for_timeout(1000)
        if errors:
            return Result("fail", what, f"page error: {errors[0]}")
        hosts = external_hosts(requests)
        if hosts:
            return Result("fail", what, f"{len(requests)} requests, external: {', '.join(hosts)}")
        drawn = page.locator(APP_READY[name]).count()
        return Result(
            "ok", what, f"{drawn} {APP_READY[name]}, {len(requests)} requests, none external"
        )


SEARCH_HITS = """() => {
  const host = [...document.querySelectorAll('body > div')].find(e => e.shadowRoot);
  return host ? host.shadowRoot.querySelectorAll('a[href]').length : 0;
}"""
MERMAID_DRAWN = """() => {
  const boxes = [...document.querySelectorAll('.mermaid')];
  return boxes.length > 0 && !document.querySelector('pre.mermaid') &&
    boxes.every(e => e.getBoundingClientRect().height > 50);
}"""
BPMN_DRAWN = """() => {
  const boxes = [...document.querySelectorAll('div.bpmn-diagram')];
  return boxes.length > 0 && boxes.every(e => {
    const svg = e.querySelector('svg');
    return e.querySelector('.djs-shape') && svg &&
      svg.getBoundingClientRect().height >= 0.9 * e.getBoundingClientRect().height;
  });
}"""


BPMN_HEIGHTS = """() => [...document.querySelectorAll('div.bpmn-diagram')].map(e => {
  const svg = e.querySelector('svg');
  return [svg ? Math.round(svg.getBoundingClientRect().height) : null,
          Math.round(e.getBoundingClientRect().height)];
})"""
D18_START = """() => {
  const frame = document.querySelector('div.diagram-scroll');
  const object = frame && frame.querySelector('object');
  const doc = object && object.contentDocument;
  if (!doc) return null;
  let first = Infinity;
  doc.querySelectorAll('text').forEach(t => {
    const box = t.getBoundingClientRect();
    if (box.width > 0 && box.top < 1500 && box.left < first) first = box.left;
  });
  return {scrollLeft: frame.scrollLeft, width: frame.clientWidth, first: first};
}"""


def check_d18_start(browser: Any, site: Path, base: str, what: str) -> Result:
    if not (site / DIAGRAM_PAGE).is_file():
        return missing_result(what, required=True)
    with open_page(browser, []) as page:
        open_site_page(page, base + DIAGRAM_PAGE)
        page.wait_for_selector("div.diagram-scroll object", state="attached")
        state = None
        for _ in range(50):
            state = page.evaluate(D18_START)
            if state and state["first"] != float("inf") and state["scrollLeft"] > 0:
                break
            page.wait_for_timeout(100)
        if not state or state["first"] == float("inf"):
            return Result("fail", what, "SVG text of the frame is not readable")
        visible = state["first"] - state["scrollLeft"]
        if state["scrollLeft"] <= 0 or not 0 <= visible < state["width"]:
            return Result(
                "fail",
                what,
                f"scrollLeft {state['scrollLeft']}, first text at {state['first']}, "
                f"frame width {state['width']}",
            )
        return Result(
            "ok",
            what,
            f"scrollLeft {state['scrollLeft']:.0f}, first text at {visible:.0f} in frame",
        )


def offline_probe(browser: Any, base: str, what: str, page_path: str, probe: str) -> Result:
    requests: list[str] = []
    with open_page(browser, requests) as page:
        page.goto(base + page_path)
        if probe == "mermaid":
            page.wait_for_function(MERMAID_DRAWN)
            detail = f"{page.locator('.mermaid').count()} drawn, no pre.mermaid left"
        elif probe == "bpmn":
            try:
                page.wait_for_function(BPMN_DRAWN)
            except Exception as error:
                heights = page.evaluate(BPMN_HEIGHTS)
                raise RuntimeError(
                    f"{first_line(error)} (svg and block heights in px: {heights})"
                ) from error
            detail = f"{page.locator('div.bpmn-diagram').count()} diagrams with drawn shapes"
        else:
            page.click(".md-search__button")
            page.keyboard.type("kafka")
            page.wait_for_function(f"({SEARCH_HITS})() > 0")
            detail = f"{page.evaluate(SEARCH_HITS)} hits for 'kafka'"
    blocked = len(external_hosts(requests))
    return Result(
        "ok", what, f"{page_path}: {detail}; {blocked} external hosts requested and blocked"
    )


def check_offline(browser: Any, site: Path, base: str, mode: str) -> list[Result]:
    mermaid_page = find_page(site, "ru", 'class="mermaid"', "architecture/context.html")
    bpmn_page = find_page(site, "ru", 'class="bpmn-diagram"', "architecture/context.html")
    out: list[Result] = []
    for what, page_path, probe in (
        (f"offline-mermaid [{mode}]", mermaid_page, "mermaid"),
        (f"offline-bpmn [{mode}]", bpmn_page, "bpmn"),
        (f"offline-search [{mode}]", "ru/index.html", "search"),
    ):
        if page_path is None or not (site / page_path).is_file():
            out.append(missing_result(what, required=True, details="no page with this diagram"))
            continue
        try:
            out.append(offline_probe(browser, base, what, page_path, probe))
        except Exception as error:
            hint = search_hint(site, "ru", mode) if probe == "search" else ""
            detail = f"{page_path}: {first_line(error)}"
            out.append(Result("fail", what, f"{detail}; {hint}" if hint else detail))
    return out


def run_mode(browser: Any, site: Path, base: str, mode: str) -> list[Result]:
    jobs: list[tuple[str, Callable[[str], Result]]] = [
        (
            f"click-d18 [{mode}] {DIAGRAM_PAGE}",
            functools.partial(check_click, browser, site, base),
        )
    ]
    if mode == "http":
        jobs.append(
            (
                f"d18-start [{mode}] {DIAGRAM_PAGE}",
                functools.partial(check_d18_start, browser, site, base),
            )
        )
        jobs.append(
            (f"pages-404 [{mode}]", functools.partial(check_pages_404, browser, site)),
        )
    for ref in SWITCH_PAGES:
        jobs.append(
            (
                f"lang-switch [{mode}] {ref}",
                functools.partial(check_switch, browser, site, base, page_ref=ref),
            )
        )
    for name in OPTIONAL_SITES:
        for lang in LANGUAGES:
            jobs.append(
                (
                    f"network {name} {lang} [{mode}]",
                    functools.partial(check_network, browser, site, base, lang=lang, name=name),
                )
            )
    results: list[Result] = []
    for what, job in jobs:
        try:
            results.append(job(what))
        except Exception as error:
            results.append(Result("fail", what, first_line(error)))
    return results + check_offline(browser, site, base, mode)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    site: Path = args.site.resolve()
    if not (site / "ru" / "index.html").is_file():
        print(f"fail site {args.site} has no ru/index.html, run ./build.sh first")
        return 1
    from playwright.sync_api import sync_playwright

    results: list[Result] = []

    def emit(batch: list[Result]) -> None:
        for result in batch:
            print(scrub(format_result(result)), flush=True)
        results.extend(batch)

    with sync_playwright() as playwright:
        try:
            browser = playwright.chromium.launch()
        except Exception as error:
            print(f"fail browser {first_line(error)}")
            print("hint: apt-get install -y libnss3 libnspr4 libasound2t64")
            return 1
        try:
            for mode in args.modes:
                if mode == "file":
                    emit(run_mode(browser, site, site.as_uri() + "/", mode))
                else:
                    with http_server(site) as base:
                        emit(run_mode(browser, site, base, mode))
        finally:
            browser.close()
    print(summary(results))
    return exit_code(results)


if __name__ == "__main__":
    sys.exit(main())

"""Pure logic of the browser check: arguments, host classification, output format.
No browser is started here; the script imports Playwright only inside the browser functions."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

import browser_check as bc


def test_defaults():
    args = bc.parse_args([])
    assert args.site == Path("handbook/site")
    assert args.modes == ("file", "http")


def test_site_and_mode_arguments():
    args = bc.parse_args(["some/site", "--mode", "http"])
    assert args.site == Path("some/site")
    assert args.modes == ("http",)
    assert bc.parse_args(["--mode", "file"]).modes == ("file",)


def test_unknown_mode_is_rejected():
    with pytest.raises(SystemExit):
        bc.parse_args(["--mode", "ftp"])


@pytest.mark.parametrize(
    "url",
    [
        "file:///site/ru/index.html",
        "http://127.0.0.1:5123/ru/index.html",
        "http://localhost:5123/x",
        "http://[::1]:5123/x",
        "data:image/png;base64,AAAA",
        "blob:http://127.0.0.1:5123/uuid",
        "about:blank",
    ],
)
def test_local_urls_are_not_external(url):
    assert bc.is_external(url) is False


@pytest.mark.parametrize(
    "url",
    [
        "https://cdn.jsdelivr.net/npm/mermaid.js",
        "http://fonts.googleapis.com/css",
        "//example.org/x.js",
        "https://127.0.0.1.evil.example/x",
        "wss://example.org/socket",
    ],
)
def test_other_hosts_are_external(url):
    assert bc.is_external(url) is True


def test_external_hosts_sorted_and_unique():
    urls = [
        "https://b.example/x",
        "http://127.0.0.1:1/y",
        "https://a.example/z",
        "https://b.example/again",
    ]
    assert bc.external_hosts(urls) == ["a.example", "b.example"]


def test_result_line_format():
    assert (
        bc.format_result(bc.Result("ok", "click", "d18 -> ru/x.html"))
        == "ok click d18 -> ru/x.html"
    )
    assert (
        bc.format_result(bc.Result("skip", "dbt-docs ru", "not generated"))
        == "skip dbt-docs ru not generated"
    )
    assert bc.format_result(bc.Result("fail", "lang", "")) == "fail lang"


def test_summary_and_exit_code():
    results = [
        bc.Result("ok", "a"),
        bc.Result("skip", "b", "not generated"),
        bc.Result("fail", "c", "x"),
    ]
    assert bc.summary(results) == "browser_check: 1 ok, 1 fail, 1 skip"
    assert bc.exit_code(results) == 1
    assert bc.exit_code(results[:2]) == 0
    assert bc.exit_code([]) == 0


def test_language_switch_target():
    assert (
        bc.switched_path("/ru/architecture/index.html", "ru", "en") == "/en/architecture/index.html"
    )
    assert bc.switched_path("/en/guides/index.html", "en", "ru") == "/ru/guides/index.html"
    assert bc.switched_path("/ru/ru-notes/ru/a.html", "ru", "en") == "/en/ru-notes/ru/a.html"


def test_home_directory_is_scrubbed(monkeypatch):
    monkeypatch.setattr(Path, "home", lambda: Path("/home/user"))
    assert bc.scrub("open /home/user/x/site failed") == "open <home>/x/site failed"
    assert bc.scrub("nothing here") == "nothing here"


def test_generated_checks_the_language_folder(tmp_path):
    (tmp_path / "ru" / "dbt-docs").mkdir(parents=True)
    (tmp_path / "ru" / "dbt-docs" / "index.html").write_text("x")
    assert bc.generated(tmp_path, "ru", "dbt-docs") is True
    assert bc.generated(tmp_path, "en", "dbt-docs") is False


def write_pages(root: Path, pages: dict[str, str]) -> None:
    for name, text in pages.items():
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)


def test_find_page_prefers_the_named_page(tmp_path):
    write_pages(
        tmp_path,
        {
            "ru/a.html": '<div class="mermaid">',
            "ru/architecture/context.html": '<div class="mermaid">',
        },
    )
    found = bc.find_page(tmp_path, "ru", 'class="mermaid"', "architecture/context.html")
    assert found == "ru/architecture/context.html"


def test_find_page_walks_the_language_folder_when_the_preferred_page_has_no_marker(tmp_path):
    write_pages(
        tmp_path,
        {
            "ru/architecture/context.html": "plain",
            "ru/z/deep.html": '<div class="mermaid">',
            "en/other.html": '<div class="mermaid">',
        },
    )
    found = bc.find_page(tmp_path, "ru", 'class="mermaid"', "architecture/context.html")
    assert found == "ru/z/deep.html"


def test_find_page_returns_none_without_a_marker(tmp_path):
    write_pages(tmp_path, {"ru/a.html": "plain", "en/b.html": '<div class="mermaid">'})
    assert bc.find_page(tmp_path, "ru", 'class="mermaid"', "missing.html") is None


def test_missing_required_page_fails():
    result = bc.missing_result("click-d18 [file]", required=True)
    assert result.status == "fail"
    assert "missing" in result.details


def test_missing_optional_site_is_skipped():
    result = bc.missing_result(
        "network dbt-docs ru [file]", required=False, details="not generated"
    )
    assert result == bc.Result("skip", "network dbt-docs ru [file]", "not generated")


def test_click_fails_when_the_diagram_page_is_missing(tmp_path):
    result = bc.check_click(None, tmp_path, "file:///", "click-d18 [file]")
    assert result.status == "fail"
    assert "page missing" in result.details


@pytest.mark.parametrize("page_ref", bc.SWITCH_PAGES)
def test_switch_fails_when_a_required_page_is_missing(tmp_path, page_ref):
    result = bc.check_switch(None, tmp_path, "file:///", "lang-switch [file]", page_ref)
    assert result.status == "fail"
    assert "page missing" in result.details


def test_offline_fails_three_times_on_an_empty_site(tmp_path):
    results = bc.check_offline(None, tmp_path, "file:///", "file")
    assert [r.status for r in results] == ["fail", "fail", "fail"]


@pytest.mark.parametrize("name", bc.OPTIONAL_SITES)
def test_network_skips_an_ungenerated_optional_site(tmp_path, name):
    result = bc.check_network(None, tmp_path, "file:///", "network", "ru", name)
    assert result.status == "skip"
    assert "not generated" in result.details


@pytest.mark.parametrize("status", [None, 0, 200])
def test_page_problem_accepts_a_themed_page(status):
    assert bc.page_problem(status, themed=True) is None


def test_page_problem_rejects_an_error_status():
    assert "404" in (bc.page_problem(404, themed=True) or "")


def test_page_problem_rejects_a_page_without_the_theme():
    assert bc.page_problem(200, themed=False) is not None


def test_search_hint_names_the_missing_search_script_on_disk(tmp_path):
    (tmp_path / "ru").mkdir()
    assert "search.js" in bc.search_hint(tmp_path, "ru", "file")
    assert bc.search_hint(tmp_path, "ru", "http") == ""
    (tmp_path / "ru" / "search.js").write_text("x")
    assert bc.search_hint(tmp_path, "ru", "file") == ""


def test_switch_pages_include_a_non_root_pair_per_language():
    roots = {"ru/index.html", "en/index.html"}
    for lang in bc.LANGUAGES:
        pages = [p for p in bc.SWITCH_PAGES if p.startswith(f"{lang}/") and p not in roots]
        assert pages, lang


def test_pages_response_serves_files_and_the_404_page_with_status_404(tmp_path):
    (tmp_path / "ru").mkdir()
    (tmp_path / "ru/index.html").write_text("ru")
    (tmp_path / "404.html").write_text("nope")
    prefix = "/marketplace-lakehouse/"
    assert bc.pages_response(tmp_path, prefix, prefix + "ru/index.html") == (
        200,
        tmp_path / "ru/index.html",
    )
    assert bc.pages_response(tmp_path, prefix, prefix + "ru/") == (200, tmp_path / "ru/index.html")
    assert bc.pages_response(tmp_path, prefix, prefix + "nope/deeper/page.html") == (
        404,
        tmp_path / "404.html",
    )
    assert bc.pages_response(tmp_path, prefix, "/other/ru/index.html")[0] == 404
    assert bc.pages_response(tmp_path, prefix, prefix + "../etc/passwd")[0] == 404
    assert bc.pages_response(tmp_path, "/", "/ru/nope.html") == (404, tmp_path / "404.html")

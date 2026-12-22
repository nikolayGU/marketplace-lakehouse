"""Zensical configs differ only in language keys; home pages link each section in the table."""

import copy
import re
import tomllib
from pathlib import Path
from typing import Any

HANDBOOK = Path(__file__).resolve().parents[1]
CONFIGS = {"ru": "zensical.toml", "en": "zensical.en.toml"}
ALTERNATE_LINKS = {"../ru/index.html", "../en/index.html"}


def load(lang: str, text: str | None = None) -> dict[str, Any]:
    if text is not None:
        return tomllib.loads(text)
    with (HANDBOOK / CONFIGS[lang]).open("rb") as handle:
        return tomllib.load(handle)


def nav_shape(items: list[Any]) -> list[Any]:
    """The nav tree with every label replaced by a placeholder: nesting and order stay."""
    shape: list[Any] = []
    for item in items:
        if isinstance(item, str):
            shape.append(item)
        else:
            ((_, value),) = item.items()
            shape.append({"label": nav_shape(value) if isinstance(value, list) else value})
    return shape


def without_language_keys(config: dict[str, Any]) -> dict[str, Any]:
    stripped = copy.deepcopy(config)
    project = stripped["project"]
    for key in ("site_dir", "docs_dir", "site_name", "nav"):
        project.pop(key)
    project["theme"].pop("language")
    for palette in project["theme"]["palette"]:
        palette["toggle"].pop("name")  # the toggle labels are language keys
    return stripped


def test_configs_are_equal_without_language_keys() -> None:
    assert without_language_keys(load("ru")) == without_language_keys(load("en"))


def test_language_keys_point_at_their_own_language() -> None:
    for lang in CONFIGS:
        project = load(lang)["project"]
        assert project["site_dir"] == f"site/{lang}"
        assert project["docs_dir"] == f".cache/stage/{lang}"
        assert project["theme"]["language"] == lang


def test_nav_shape_matches_in_nesting_and_order() -> None:
    ru, en = (nav_shape(load(lang)["project"]["nav"]) for lang in CONFIGS)
    assert ru and ru == en


def test_nav_shape_catches_a_section_split_into_top_level_items() -> None:
    text = (HANDBOOK / CONFIGS["en"]).read_text(encoding="utf-8")
    start = text.index('  { "Evidence" = [')
    end = text.index("] },", start) + len("] },")
    flat = (
        '  { "Evidence" = "repo/docs/evidence.md" },\n'
        '  { "Interview notes" = "repo/docs/interview-notes.md" },'
    )
    mutated = load("en", text[:start] + flat + text[end:])
    assert nav_shape(mutated["project"]["nav"]) != nav_shape(load("ru")["project"]["nav"])


def test_alternate_links_and_switch_script_in_both() -> None:
    for lang in CONFIGS:
        project = load(lang)["project"]
        alternate = project["extra"]["alternate"]
        assert {item["link"] for item in alternate} == ALTERNATE_LINKS
        assert {item["lang"] for item in alternate} == {"ru", "en"}
        assert project["extra_javascript"][-1] == "assets/js/lang-switch.js"
    assert (HANDBOOK / "docs/assets/js/lang-switch.js").is_file()


HOME_PAGES = {"ru": "docs/index.md", "en": "docs/index.en.md"}
# The home page is the nav's own first item, so it does not link to itself.
HOME_ENTRY = "index.md"


def section_entry(item: Any) -> str:
    """The first page of a top-level nav item (a bare page, a labelled page or a section)."""
    if isinstance(item, str):
        return item
    ((_, value),) = item.items()
    return section_entry(value[0]) if isinstance(value, list) else value


def link_target(entry: str) -> str:
    """How docs/index.md spells a link to the nav entry: repo files sit two levels up."""
    return "../../" + entry.removeprefix("repo/") if entry.startswith("repo/") else entry


def sections_table(home_text: str) -> str:
    """The text under the home page's sections heading, up to the next heading."""
    match = re.search(r"^## (?:Разделы|Sections)\b.*?$(.*?)(?=^## |\Z)", home_text, re.M | re.S)
    return match.group(1) if match else ""


def missing_entries(nav: list[Any], home_text: str) -> list[str]:
    table = sections_table(home_text)
    linked = {target.split("#")[0] for target in re.findall(r"\]\(([^)\s]+)\)", table)}
    entries = [section_entry(item) for item in nav]
    return [e for e in entries if e != HOME_ENTRY and link_target(e) not in linked]


def test_home_check_catches_a_section_without_a_link() -> None:
    nav = load("ru")["project"]["nav"]
    text = (HANDBOOK / HOME_PAGES["ru"]).read_text(encoding="utf-8")
    stripped = "\n".join(line for line in text.splitlines() if "guides/index.md" not in line)
    assert "guides/index.md" in missing_entries(nav, stripped)
    assert missing_entries(nav, "") != []


def test_section_link_elsewhere_on_the_page_does_not_count() -> None:
    nav = load("ru")["project"]["nav"]
    text = (HANDBOOK / HOME_PAGES["ru"]).read_text(encoding="utf-8")
    stripped = "\n".join(
        line for line in text.splitlines() if not line.startswith("| [Учебный маршрут](learn/")
    )
    assert "learn/index.md" in stripped  # the roles table still links it
    assert "learn/index.md" in missing_entries(nav, stripped)


def test_home_pages_link_to_every_top_level_section() -> None:
    for lang, page in HOME_PAGES.items():
        text = (HANDBOOK / page).read_text(encoding="utf-8")
        assert missing_entries(load(lang)["project"]["nav"], text) == [], page


THEME_TOGGLE_NAMES = {
    "ru": ["Светлая тема", "Тёмная тема", "Как в системе"],
    "en": [
        "Switch to light mode",
        "Switch to dark mode",
        "Switch to system preference",
    ],
}


def test_theme_toggle_labels_are_in_the_page_language() -> None:
    for lang in CONFIGS:
        palette = load(lang)["project"]["theme"]["palette"]
        assert [entry["toggle"]["name"] for entry in palette] == THEME_TOGGLE_NAMES[lang]


def test_extra_css_and_diagram_scroll_script_in_both() -> None:
    for lang in CONFIGS:
        project = load(lang)["project"]
        assert project["extra_css"] == ["assets/css/extra.css"]
        assert "assets/js/diagram-scroll.js" in project["extra_javascript"]
    for name in ("css/extra.css", "js/diagram-scroll.js"):
        assert (HANDBOOK / "docs/assets" / name).is_file()


def test_both_configs_link_the_repository_in_the_footer() -> None:
    for lang in CONFIGS:
        project = load(lang)["project"]
        assert project["extra"].get("social") == [
            {
                "icon": "fontawesome/brands/github",
                "link": "https://github.com/nikolayGU/marketplace-lakehouse",
                "name": "GitHub",
            }
        ], lang
        assert not project.get("repo_url"), "repo_url makes the theme call api.github.com"
        assert not project.get("site_url"), "site_url breaks the language switch"

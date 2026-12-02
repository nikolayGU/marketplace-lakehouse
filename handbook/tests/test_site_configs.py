"""The two Zensical configs differ only in language keys and nav labels."""

import copy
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

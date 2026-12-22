"""social_meta.py adds link preview tags to the theme pages of the built site."""

import re
import sys
from html.parser import HTMLParser
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

import social_meta

BASE = "https://nikolaygu.github.io/marketplace-lakehouse/"
LONG = "A first paragraph that is long enough to describe the page it opens, "


def theme_page(body: str, title: str = "Page - Marketplace Lakehouse: handbook") -> str:
    return (
        '<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n'
        '<meta name="generator" content="zensical-0.1.3">\n'
        f"<title>{title}</title>\n</head>\n<body>\n<p>Header text outside the article, "
        "long enough to be taken if the search were not limited.</p>\n"
        f'<article class="md-content__inner md-typeset">\n{body}\n</article>\n</body>\n</html>\n'
    )


class Metas(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.found: dict[str, list[str]] = {}

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        values = dict(attrs)
        key = values.get("property") or values.get("name")
        if tag == "meta" and key:
            self.found.setdefault(key, []).append(values.get("content") or "")


def metas(path: Path) -> dict[str, list[str]]:
    parser = Metas()
    parser.feed(path.read_text(encoding="utf-8").split("</head>")[0])
    return parser.found


def one(path: Path, key: str) -> str:
    values = metas(path)[key]
    assert len(values) == 1, (key, values)
    return values[0]


def write(path: Path, text: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


ROOT = (
    '<!doctype html>\n<html lang="ru">\n<head>\n<meta charset="utf-8">\n'
    "<title>Marketplace Lakehouse</title>\n"
    '<meta http-equiv="refresh" content="0; url=ru/index.html">\n</head>\n'
    '<body><a href="ru/index.html">ru/index.html</a></body>\n</html>\n'
)


def make_site(tmp_path: Path, body: str = f"<p>{LONG}</p>") -> Path:
    site = tmp_path / "site"
    write(site / "index.html", ROOT)
    for lang in ("ru", "en"):
        write(site / lang / "index.html", theme_page(body))
    return site


def test_theme_page_gets_every_tag(tmp_path: Path) -> None:
    site = make_site(tmp_path)
    page = write(site / "en/learn/06 x.html", theme_page(f"<p>{LONG}</p>", "Lesson &amp; one"))
    social_meta.annotate(site)
    description = LONG.strip()
    expected = {
        "description": description,
        "og:type": "website",
        "og:site_name": "Marketplace Lakehouse: handbook",
        "og:title": "Lesson & one",
        "og:description": description,
        "og:url": BASE + "en/learn/06%20x.html",
        "og:image": BASE + "en/assets/img/social-card.png",
        "og:image:width": "1200",
        "og:image:height": "630",
        "og:locale": "en_US",
        "twitter:card": "summary_large_image",
    }
    assert {key: one(page, key) for key in expected} == expected
    assert one(site / "ru/index.html", "og:locale") == "ru_RU"
    assert one(site / "ru/index.html", "og:image") == BASE + "en/assets/img/social-card.png"
    assert one(site / "ru/index.html", "og:url") == BASE + "ru/index.html"


def test_description_is_escaped(tmp_path: Path) -> None:
    body = (
        "<p>Run <code>a &lt; b</code> with &quot;quotes&quot; and\n   an <em>emphasis</em>, "
        "then read the result of the whole run.</p>"
    )
    site = make_site(tmp_path, body)
    social_meta.annotate(site)
    head = (site / "en/index.html").read_text(encoding="utf-8").split("</head>")[0]
    assert "a &lt; b" in head and "&quot;quotes&quot;" in head
    assert one(site / "en/index.html", "description") == (
        'Run a < b with "quotes" and an emphasis, then read the result of the whole run.'
    )


def test_description_is_cut_at_a_word_boundary(tmp_path: Path) -> None:
    site = make_site(tmp_path, f"<p>{'word ' * 100}</p>")
    social_meta.annotate(site)
    text = one(site / "en/index.html", "description")
    assert text == ("word " * 39 + "word").strip() + "\u2026"
    assert len(text) <= 200


def test_cut_description_does_not_end_with_a_dangling_comma(tmp_path: Path) -> None:
    site = make_site(tmp_path, f"<p>{'word, ' * 100}</p>")
    social_meta.annotate(site)
    assert one(site / "en/index.html", "description").endswith("word\u2026")


def test_lesson_header_lines_and_notes_are_not_the_description(tmp_path: Path) -> None:
    goal = "Goal: explain how one order row is found in object storage through the catalog."
    body = (
        '<div class="admonition note"><p class="admonition-title">This page exists only in '
        "Russian, the title is long enough to be picked up</p></div>\n"
        "<p>Level: advanced</p>\n"
        '<p>Нужно знать: <a href="x.html">урок 5</a>, глоссарий, раздел про каталог и хранилище '
        "объектов целиком</p>\n"
        "<p>Generated at build time from contracts/silver/*.json, contracts/README.md; "
        "do not edit.</p>\n"
        "<p>Status: complete, maintained occasionally; changes ship as a new release.</p>\n"
        f"<p>{goal}</p>"
    )
    site = make_site(tmp_path, body)
    social_meta.annotate(site)
    assert one(site / "en/index.html", "description") == goal


def test_page_without_a_paragraph_gets_the_general_description(tmp_path: Path) -> None:
    site = make_site(tmp_path, "<table><tr><td>x</td></tr></table>")
    social_meta.annotate(site)
    for lang in ("ru", "en"):
        assert one(site / lang / "index.html", "description") == social_meta.SITES[lang].description


def test_second_run_changes_nothing(tmp_path: Path) -> None:
    site = make_site(tmp_path)
    social_meta.annotate(site)
    first = {p: p.read_bytes() for p in site.rglob("*.html")}
    social_meta.annotate(site)
    assert {p: p.read_bytes() for p in site.rglob("*.html")} == first
    assert len(metas(site / "index.html")["og:url"]) == 1


def test_pages_outside_the_theme_are_not_touched(tmp_path: Path) -> None:
    site = make_site(tmp_path)
    foreign = "<!doctype html>\n<html><head><title>dbt docs</title></head><body></body></html>\n"
    pages = [
        write(site / "en/dbt-docs/index.html", foreign),
        write(site / "ru/lineage-colibri/index.html", foreign),
        write(site / "404.html", foreign),
    ]
    social_meta.annotate(site)
    for page in pages:
        assert page.read_text(encoding="utf-8") == foreign


def test_root_page_gets_russian_tags_and_keeps_the_redirect(tmp_path: Path) -> None:
    site = make_site(tmp_path)
    social_meta.annotate(site)
    root = site / "index.html"
    text = root.read_text(encoding="utf-8")
    assert '<meta http-equiv="refresh" content="0; url=ru/index.html">' in text
    assert one(root, "og:url") == BASE
    assert one(root, "og:locale") == "ru_RU"
    assert one(root, "og:title") == social_meta.SITES["ru"].name
    assert one(root, "description") == social_meta.SITES["ru"].description
    assert re.search("[\u0430-\u044f]", one(root, "og:description"))


@pytest.mark.parametrize("missing", ["ru", "en"])
def test_a_language_without_theme_pages_is_an_error(tmp_path: Path, missing: str) -> None:
    site = make_site(tmp_path)
    (site / missing / "index.html").unlink()
    with pytest.raises(SystemExit, match="no theme pages"):
        social_meta.annotate(site)


def test_an_empty_site_is_an_error(tmp_path: Path) -> None:
    with pytest.raises(SystemExit, match="no theme pages"):
        social_meta.main([str(tmp_path)])


def test_site_names_match_the_configs() -> None:
    import tomllib

    handbook = Path(__file__).resolve().parents[1]
    for lang, config in (("ru", "zensical.toml"), ("en", "zensical.en.toml")):
        with (handbook / config).open("rb") as handle:
            assert tomllib.load(handle)["project"]["site_name"] == social_meta.SITES[lang].name

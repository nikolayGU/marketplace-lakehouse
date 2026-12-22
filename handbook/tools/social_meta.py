"""Add link preview tags (description, Open Graph, Twitter card) to the built site.

Runs after the build over site/ru, site/en and site/index.html. `site_url` stays empty (it
breaks the language switch), so the theme writes none of these itself.
"""

from __future__ import annotations

import html
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import quote

BASE = "https://nikolaygu.github.io/marketplace-lakehouse/"
IMAGE = f"{BASE}en/assets/img/social-card.png"
LIMIT = 200
# A shorter paragraph is a label such as the level of a lesson, not a description.
SHORTEST = 60
NOT_A_DESCRIPTION = ("Нужно знать:", "Generated at build time", "Status:")

THEME_MARK = '<meta name="generator" content="zensical'
ARTICLE = re.compile(r"<article\b[^>]*>(.*?)</article>", re.S)
PARAGRAPH = re.compile(r"<p>(.*?)</p>", re.S)  # bare <p> only: admonition titles have a class
TITLE = re.compile(r"<title>(.*?)</title>", re.S)
TAG = re.compile(r"<[^>]+>")


@dataclass(frozen=True)
class Site:
    name: str
    locale: str
    description: str


SITES = {
    "ru": Site(
        "Marketplace Lakehouse: справочник",
        "ru_RU",
        "Справочник учебной data platform: CDC из PostgreSQL через Kafka и Spark в Iceberg, "
        "витрины dbt, проверки и эксплуатация.",
    ),
    "en": Site(
        "Marketplace Lakehouse: handbook",
        "en_US",
        "Handbook of a study data platform: CDC from PostgreSQL through Kafka and Spark into "
        "Iceberg, dbt marts, checks and operations.",
    ),
}


def plain(fragment: str) -> str:
    return " ".join(html.unescape(TAG.sub("", fragment)).split())


def shorten(text: str) -> str:
    if len(text) <= LIMIT:
        return text
    return text[:LIMIT].rsplit(" ", 1)[0].rstrip(" ,;:(") + "\u2026"


def description_of(page: str) -> str | None:
    article = ARTICLE.search(page)
    for found in PARAGRAPH.finditer(article.group(1) if article else ""):
        text = plain(found.group(1))
        if len(text) >= SHORTEST and not text.startswith(NOT_A_DESCRIPTION):
            return shorten(text)
    return None


def add_tags(path: Path, site: Site, title: str, description: str, url: str) -> None:
    page = path.read_text(encoding="utf-8")
    if 'property="og:url"' in page:
        return
    tags = [
        ("name", "description", description),
        ("property", "og:type", "website"),
        ("property", "og:site_name", site.name),
        ("property", "og:title", title),
        ("property", "og:description", description),
        ("property", "og:url", url),
        ("property", "og:image", IMAGE),
        ("property", "og:image:width", "1200"),
        ("property", "og:image:height", "630"),
        ("property", "og:locale", site.locale),
        ("name", "twitter:card", "summary_large_image"),
    ]
    block = "".join(
        f'<meta {kind}="{key}" content="{html.escape(value)}">\n' for kind, key, value in tags
    )
    path.write_text(page.replace("</head>", block + "</head>", 1), encoding="utf-8")


def annotate(root: Path) -> int:
    """Tag the theme pages of both sites and the root redirect; return the number of pages."""
    pages: list[tuple[str, Path, str]] = []
    for lang in SITES:
        found = [
            (lang, path, text)
            for path in sorted((root / lang).rglob("*.html"))
            if THEME_MARK in (text := path.read_text(encoding="utf-8"))
        ]
        if not found:
            raise SystemExit(f"social_meta: no theme pages under {root / lang}")
        pages += found
    for lang, path, text in pages:
        site = SITES[lang]
        title = TITLE.search(text)
        add_tags(
            path,
            site,
            plain(title.group(1)) if title else site.name,
            description_of(text) or site.description,
            BASE + quote(path.relative_to(root).as_posix()),
        )
    main_site = SITES["ru"]
    add_tags(root / "index.html", main_site, main_site.name, main_site.description, BASE)
    return len(pages) + 1


def main(argv: list[str]) -> None:
    root = Path(argv[0] if argv else "site")
    print(f"social_meta: {annotate(root)} pages")


if __name__ == "__main__":
    main(sys.argv[1:])

"""Tests of the SVG drift check and of fetch.sh, on temporary trees."""

import hashlib
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

import check_svg

TOOLS = Path(__file__).resolve().parents[1] / "tools"


def git(repo: Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=repo, check=True, capture_output=True)


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    git(tmp_path, "init", "-q")
    return tmp_path


def diagram(repo: Path, rel: str, text: str = "<svg/>") -> Path:
    path = repo / "handbook/docs/diagrams" / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def problems(repo: Path) -> list[str]:
    return check_svg.check(repo, repo / "handbook/docs/diagrams")


def test_svg_never_added_to_git_is_a_finding(repo: Path) -> None:
    diagram(repo, "d1/enterprise.d2", "a")
    diagram(repo, "d1/enterprise.svg")
    assert any("not tracked" in p for p in problems(repo))


def test_tracked_unchanged_svg_passes_and_staged_counts(repo: Path) -> None:
    diagram(repo, "d1/enterprise.d2", "a")
    diagram(repo, "d1/enterprise.svg")
    git(repo, "add", "-A")
    assert problems(repo) == []


def test_changed_svg_is_a_finding(repo: Path) -> None:
    diagram(repo, "d1/enterprise.d2", "a")
    svg = diagram(repo, "d1/enterprise.svg")
    git(repo, "add", "-A")
    svg.write_text("<svg>new</svg>", encoding="utf-8")
    assert any("differs" in p for p in problems(repo))


def test_svg_without_d2_source_is_a_finding(repo: Path) -> None:
    diagram(repo, "d1/enterprise.svg")
    git(repo, "add", "-A")
    assert any("source" in p for p in problems(repo))


def test_bpmn_export_with_bpmn_source_passes(repo: Path) -> None:
    diagram(repo, "d1/process.bpmn", "<x/>")
    diagram(repo, "d1/process.svg")
    git(repo, "add", "-A")
    assert problems(repo) == []


def test_style_folders_are_skipped(repo: Path) -> None:
    diagram(repo, "_style/x.svg")
    assert problems(repo) == []


def fetch_env(tmp_path: Path, payload: Path) -> tuple[dict[str, str], Path]:
    digest = hashlib.sha256(payload.read_bytes()).hexdigest()
    versions = tmp_path / "versions.txt"
    versions.write_text(f"thing file {digest} vendor/thing.js {payload.as_uri()}\n")
    cache = tmp_path / "cache"
    env = {
        "PATH": "/usr/bin:/bin",
        "HANDBOOK_CACHE": str(cache),
        "HANDBOOK_VERSIONS": str(versions),
    }
    return env, cache


def run_fetch(env: dict[str, str]) -> str:
    result = subprocess.run(
        [str(TOOLS / "fetch.sh")], env=env, capture_output=True, text=True, check=True
    )
    return result.stdout


def test_fetch_is_idempotent_and_repairs_a_tampered_install(tmp_path: Path) -> None:
    payload = tmp_path / "payload.js"
    payload.write_text("good", encoding="utf-8")
    env, cache = fetch_env(tmp_path, payload)
    assert "1 new" in run_fetch(env)
    assert "0 new" in run_fetch(env)
    installed = cache / "vendor/thing.js"
    installed.write_text("evil", encoding="utf-8")
    assert "1 new" in run_fetch(env)
    assert installed.read_text(encoding="utf-8") == "good"


def handbook_cache() -> Path:
    """The same lookup as build.sh and stage.default_vendor()."""
    base = os.environ.get("HANDBOOK_CACHE") or str(
        Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache") / "lakehouse-handbook"
    )
    return Path(base)


LYCHEE = handbook_cache() / "bin/lychee"
HANDBOOK = Path(__file__).resolve().parents[1]


@pytest.mark.skipif(not LYCHEE.is_file(), reason="lychee is not installed in the handbook cache")
def test_lychee_skips_generated_dbt_pages_but_checks_the_rest(tmp_path: Path) -> None:
    site = tmp_path / "site/ru"
    for rel in ("dbt-docs/index.html", "lineage-colibri/index.html"):
        (site / rel).parent.mkdir(parents=True)
        (site / rel).write_text('<a href="../overview">broken</a>', encoding="utf-8")
    (site / "index.html").write_text(
        '<a href="ok.html">ok</a><a href="/ok.html">root</a>', encoding="utf-8"
    )
    (site / "ok.html").write_text("ok", encoding="utf-8")

    def run() -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [
                str(LYCHEE),
                "--config",
                str(HANDBOOK / "lychee.toml"),
                "--root-dir",
                str(site),
                str(site),
            ],
            cwd=tmp_path,
            capture_output=True,
            text=True,
        )

    assert run().returncode == 0
    (site / "ok.html").unlink()
    assert run().returncode != 0


def test_lychee_config_has_no_fixed_root_and_no_link_exclusions() -> None:
    import tomllib

    with (HANDBOOK / "lychee.toml").open("rb") as handle:
        config = tomllib.load(handle)
    assert "root_dir" not in config
    assert "exclude" not in config  # mirrors show off-site links as text (tools/stage.py)
    assert any("site/(ru|en)/dbt-docs/" in item for item in config["exclude_path"])


def test_serve_port_is_not_a_published_compose_port() -> None:
    import re

    import yaml

    script = (HANDBOOK / "build.sh").read_text(encoding="utf-8")
    match = re.search(r"serve_addr=\"[\d.]+:(\d+)\"", script)
    assert match, "build.sh must define serve_addr=host:port"
    assert re.search(
        r'http\.server --bind "\$\{serve_addr%:\*\}" --directory site "\$\{serve_addr##\*:\}"',
        script,
    )
    compose = yaml.safe_load((HANDBOOK.parent / "docker/compose.yaml").read_text(encoding="utf-8"))
    published = set()
    for service in compose["services"].values():
        for item in service.get("ports") or []:
            parts = re.sub(r"\$\{[^}]*\}:", "", str(item)).split(":")
            published.add(int(parts[-2] if len(parts) > 1 else parts[0]))
    assert int(match.group(1)) not in published


def run_site_pages(tmp_path: Path) -> Path:
    """Run build.sh's write_site_404 alone, in a directory with the languages set."""
    script = (HANDBOOK / "build.sh").read_text(encoding="utf-8")
    match = re.search(r"^write_site_404\(\) \{\n.*?^\}\n", script, re.M | re.S)
    assert match, "build.sh must define write_site_404()"
    snippet = "set -euo pipefail\nlangs=(ru en)\n" + match.group(0) + "\nwrite_site_404\n"
    subprocess.run(["bash", "-c", snippet], cwd=tmp_path, check=True, capture_output=True)
    return tmp_path / "site/404.html"


def test_site_404_is_in_the_site_root_in_both_languages_and_stands_alone(tmp_path: Path) -> None:
    page = run_site_pages(tmp_path)
    assert page.is_file(), "GitHub Pages serves only 404.html from the site root"
    html = page.read_text(encoding="utf-8")
    assert 'lang="ru"' in html and "Страница не найдена" in html
    assert "Page not found" in html
    assert html.index("Страница не найдена") < html.index("Page not found")
    assert '"ru/index.html"' in html and '"en/index.html"' in html
    assert "http://" not in html and "https://" not in html and "//cdn" not in html
    assert not re.search(r'(?:href|src)="/', html), "a root-relative address breaks under /project/"
    assert "\u2014" not in html and "\u2013" not in html  # no em or en dash


def test_site_404_removes_the_theme_language_404_pages_and_keeps_the_rest(tmp_path: Path) -> None:
    for lang in ("ru", "en"):
        (tmp_path / "site" / lang).mkdir(parents=True)
        (tmp_path / "site" / lang / "404.html").write_text("404 - Not found", encoding="utf-8")
        (tmp_path / "site" / lang / "index.html").write_text("home", encoding="utf-8")
    root = run_site_pages(tmp_path)
    assert root.is_file()
    for lang in ("ru", "en"):
        assert not (tmp_path / "site" / lang / "404.html").exists()
        assert (tmp_path / "site" / lang / "index.html").read_text(encoding="utf-8") == "home"


def test_site_404_without_language_pages_does_not_fail(tmp_path: Path) -> None:
    assert run_site_pages(tmp_path).is_file()


def test_site_404_script_takes_the_base_from_the_first_path_segment(tmp_path: Path) -> None:
    html = run_site_pages(tmp_path).read_text(encoding="utf-8")
    script = re.search(r"<script>(.*?)</script>", html, re.S)
    assert script, "the links need the base path computed at run time"
    lines = [line.strip() for line in script.group(1).splitlines()]
    assert 'var first = location.pathname.split("/")[1] || "";' in lines
    assert (
        'var base = first && first !== "ru" && first !== "en" ? "/" + first + "/" : "/";' in lines
    )
    assert 'document.getElementById("to-ru").href = base + "ru/index.html";' in lines
    assert 'document.getElementById("to-en").href = base + "en/index.html";' in lines


def test_build_site_writes_the_404_page() -> None:
    script = (HANDBOOK / "build.sh").read_text(encoding="utf-8")
    body = re.search(r"^build_site\(\) \{\n.*?^\}\n", script, re.M | re.S)
    assert body and "write_site_404" in body.group(0)


def test_build_site_adds_link_preview_tags_after_the_root_pages() -> None:
    script = (HANDBOOK / "build.sh").read_text(encoding="utf-8")
    body = re.search(r"^build_site\(\) \{\n.*?^\}\n", script, re.M | re.S)
    assert body and "write_site_404; write_social_meta" in body.group(0)
    assert re.search(r"^write_social_meta\(\) \{ py tools/social_meta\.py site; \}$", script, re.M)

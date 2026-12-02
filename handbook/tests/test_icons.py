"""Tool logos in diagram SVGs: files, licences, links, and the target="_top" rewrite."""

import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

import check_svg
import check_svg_links
import png_source
import svg_links

REPO = Path(__file__).resolve().parents[2]
DIAGRAMS = REPO / "handbook/docs/diagrams"
ICONS = DIAGRAMS / "_icons"
# Named in text only, never as a logo: no logo is offered by the owner of the mark (Trino:
# https://trino.io/foundation, "use of the brand ... by other entities is not permitted"; MinIO:
# https://min.io/legal/trademark-policy, no colour change, notice and TM sign required) or no
# logo is wanted (PostgreSQL, Grafana, Debezium, dbt).
NO_LOGO = ("postgres", "grafana", "debezium", "dbt", "trino", "minio")
ROW = re.compile(r"^\|\s*`([\w.-]+\.(?:svg|png))`\s*\|\s*(https://\S+?)\s*\|")
KEY = r"[\w.-]+"
ICON = re.compile(r"\bicon:\s*([^\s;}]+)")


def licensed(text: str) -> dict[str, str]:
    """file name -> project site, from the table rows of LICENSES.md."""
    return {m.group(1): m.group(2) for line in text.splitlines() if (m := ROW.match(line))}


def final_folders(root: Path) -> list[Path]:
    return sorted(
        d for d in root.iterdir() if d.is_dir() and d.name != "prototypes" and d.name[0] != "_"
    )


def node_attrs(folder: Path) -> dict[str, dict[str, list[str]]]:
    """node key -> {attribute: values} for icon and link, over every .d2 of the folder.

    Forms read: `key: {icon: v; link: v}` on one line, a `key: {` block with one attribute per
    line, and `key.icon: v` / `key.link: v`; keys of nested blocks are joined with dots.
    """
    found: dict[str, dict[str, list[str]]] = {}

    def add(key: str, attr: str, value: str) -> None:
        found.setdefault(key, {}).setdefault(attr, []).append(value.strip().strip("\"'"))

    for d2 in sorted(folder.glob("*.d2")):
        stack: list[str] = []
        for line in d2.read_text(encoding="utf-8").splitlines():
            text = line.strip()
            inline = re.match(
                rf"({KEY}):\s*(?:\"(?:[^\"\\]|\\.)*\"\s*|[^{{\"]*?\s)?\{{(.*)\}}\s*$", text
            )
            if inline:
                prefix = ".".join([*stack, inline.group(1)])
                for part in inline.group(2).split(";"):
                    attr = re.match(r"\s*(icon|link):\s*(.+?)\s*$", part)
                    if attr:
                        add(prefix, attr.group(1), attr.group(2))
                continue
            opener = re.match(rf"({KEY}):\s*(?:\"(?:[^\"\\]|\\.)*\"\s*|[^{{]*?)\{{\s*$", text)
            if opener:
                stack.append(opener.group(1))
            elif text == "}" and stack:
                stack.pop()
            else:
                dotted = re.match(rf"({KEY})\.(icon|link):\s*(.+?)\s*$", text)
                plain = re.match(r"(icon|link):\s*(.+?)\s*$", text)
                if dotted:
                    add(".".join([*stack, dotted.group(1)]), dotted.group(2), dotted.group(3))
                elif plain and stack:
                    add(".".join(stack), plain.group(1), plain.group(2))
    return found


def icon_problems(root: Path) -> list[str]:
    icons = root / "_icons"
    table = licensed((icons / "LICENSES.md").read_text(encoding="utf-8"))
    problems: list[str] = []
    for svg in sorted(p for p in icons.iterdir() if p.suffix in (".svg", ".png")):
        if svg.name.startswith("apache") and svg.suffix == ".svg":
            problems.append(
                f"{svg.name}: ASF logos are the official PNG files, no simple-icons glyph"
            )
        if svg.name not in table:
            problems.append(f"{svg.name}: not described in LICENSES.md")
        if svg.name.startswith(NO_LOGO):
            problems.append(f"{svg.name}: this project is named in text only, no logo")
    for name in table:
        if not (icons / name).is_file():
            problems.append(f"{name}: in LICENSES.md but missing")
    for folder in final_folders(root):
        for d2 in sorted(folder.glob("*.d2")):
            for ref in ICON.findall(d2.read_text(encoding="utf-8")):
                target = (d2.parent / ref).resolve()
                if ref.startswith("http") or target.parent != icons.resolve():
                    problems.append(f"{d2.name}: icon {ref} is not a file of _icons")
                elif not target.is_file():
                    problems.append(f"{d2.parent.name}/{d2.name}: icon {ref} does not exist")
                elif target.name not in table:
                    problems.append(f"{d2.parent.name}/{d2.name}: icon {ref} is not in LICENSES.md")
        for plain_name in ("dark", "sketch"):
            plain = folder / f"{plain_name}.d2"
            if not plain.is_file():
                continue
            try:
                png_source.plain(plain)
            except ValueError as exc:
                problems.append(f"{folder.name}/{plain_name}.d2: {exc}")
        attrs = node_attrs(folder)
        for key, values in sorted(attrs.items()):
            icon_values = values.get("icon", [])
            if not icon_values:
                continue
            sites = {table.get(Path(i).name) for i in icon_values}
            links = set(values.get("link", []))
            if links != sites or None in sites:
                problems.append(f"{folder.name} {key}: link must be {sorted(map(str, sites))}")
    return problems


def write(path: Path, text: str = "") -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


@pytest.fixture
def root(tmp_path: Path) -> Path:
    write(tmp_path / "_icons/kafka.svg", "<svg/>")
    write(
        tmp_path / "_icons/LICENSES.md",
        "| `kafka.svg` | https://kafka.apache.org | src |\n",
    )
    write(tmp_path / "d1/model.d2", "k: Kafka\n")
    write(tmp_path / "d1/dark.d2", "...@model\n")
    write(tmp_path / "d1/enterprise.d2", "...@model\n...@icons\n")
    write(
        tmp_path / "d1/icons.d2",
        "k: {\n  icon: ../_icons/kafka.svg\n  link: https://kafka.apache.org\n}\n",
    )
    return tmp_path


def test_valid_tree_has_no_problems(root: Path) -> None:
    assert icon_problems(root) == []


def test_icon_must_exist_and_be_licensed(root: Path) -> None:
    write(root / "d1/enterprise.d2", "k: x {icon: ../_icons/nope.svg}\n")
    assert any("does not exist" in p for p in icon_problems(root))
    write(root / "_icons/other.svg", "<svg/>")
    write(root / "d1/enterprise.d2", "k: x\nk.icon: ../_icons/other.svg\n")
    assert any("other.svg" in p and "not" in p for p in icon_problems(root))


def test_remote_icon_is_refused(root: Path) -> None:
    write(root / "d1/enterprise.d2", "k: x\n  icon: https://icons.example.com/k.svg\n")
    assert any("not a file of _icons" in p for p in icon_problems(root))


@pytest.mark.parametrize(
    "name", ["postgresql.svg", "grafana.svg", "debezium.svg", "dbt.svg", "trino.svg", "minio.svg"]
)
def test_no_logo_for_text_only_projects(root: Path, name: str) -> None:
    write(root / "_icons" / name, "<svg/>")
    assert any(name in p for p in icon_problems(root))


def test_dark_must_not_import_icons(root: Path) -> None:
    write(root / "d1/dark.d2", "...@model\n...@icons\n")
    assert any("dark.d2" in p for p in icon_problems(root))


def test_dark_must_not_import_links(root: Path) -> None:
    write(root / "d1/dark.d2", "...@model\n...@links\n")
    assert any("dark.d2" in p for p in icon_problems(root))


def test_dark_must_not_import_a_file_with_icons(root: Path) -> None:
    write(root / "d1/model.d2", "k: Kafka {\n  icon: ../_icons/kafka.svg\n}\n")
    assert any("dark.d2" in p and "model.d2" in p for p in icon_problems(root))


def test_sketch_is_held_to_the_same_rule_as_dark(root: Path) -> None:
    write(root / "d1/sketch.d2", "...@model\n")
    assert icon_problems(root) == []
    write(root / "d1/sketch.d2", "...@model\n...@icons\n")
    assert any("sketch.d2" in p for p in icon_problems(root))


@pytest.mark.parametrize("bad", ["k: x {link: ../p.html}", "k: x {tooltip: t}", "n: Click here"])
def test_site_only_content_in_a_shared_import_is_refused(root: Path, bad: str) -> None:
    write(root / "d1/model.d2", f"k: Kafka\n{bad}\n")
    write(root / "d1/sketch.d2", "...@model\n")
    assert any("dark.d2" in p for p in icon_problems(root))
    assert any("sketch.d2" in p for p in icon_problems(root))
    with pytest.raises(ValueError):
        png_source.png_source(root / "d1/enterprise.d2", root / "out")
    (root / "d1/icons.d2").unlink()
    write(root / "d1/enterprise.d2", "...@model\n")
    with pytest.raises(ValueError):  # a folder without overlays is scanned too
        png_source.png_source(root / "d1/enterprise.d2", root / "out")


ONE_LINE = "k: {icon: ../_icons/kafka.svg; link: https://kafka.apache.org; tooltip: Kafka}\n"


def test_one_line_icons_file_is_read(root: Path) -> None:
    write(root / "d1/icons.d2", ONE_LINE)
    assert icon_problems(root) == []
    assert node_attrs(root / "d1")["k"]["link"] == ["https://kafka.apache.org"]


def test_one_line_node_without_link_or_with_a_foreign_link_is_caught(root: Path) -> None:
    write(root / "d1/icons.d2", "k: {icon: ../_icons/kafka.svg; tooltip: Kafka}\n")
    assert any("link must be" in p for p in icon_problems(root))
    wrong = "k: {icon: ../_icons/kafka.svg; link: https://other.org}\n"
    write(root / "d1/icons.d2", wrong)
    assert any("link must be" in p for p in icon_problems(root))


def test_dotted_and_split_file_forms_are_read(root: Path) -> None:
    write(root / "d1/icons.d2", "k.icon: ../_icons/kafka.svg\n")
    assert any("link must be" in p for p in icon_problems(root))
    write(root / "d1/links.d2", "k.link: https://kafka.apache.org\n")
    assert icon_problems(root) == []
    write(root / "d1/links.d2", "k: {\n  link: https://other.org\n}\n")
    assert any("link must be" in p for p in icon_problems(root))


def test_nested_block_node_is_keyed_by_its_path(root: Path) -> None:
    write(root / "d1/icons.d2", "g: {\n  k: {icon: ../_icons/kafka.svg}\n}\n")
    assert node_attrs(root / "d1")["g.k"]["icon"] == ["../_icons/kafka.svg"]


def test_real_icons_files_are_read_and_every_logo_node_has_its_site() -> None:
    attrs = node_attrs(DIAGRAMS / "d18-quality-flow")
    with_icon = {k for k, v in attrs.items() if v.get("icon")}
    assert len(with_icon) == 7, with_icon


def test_icon_node_needs_the_project_link(root: Path) -> None:
    write(root / "d1/icons.d2", "k: {\n  icon: ../_icons/kafka.svg\n}\n")
    assert any("link must be" in p for p in icon_problems(root))
    write(root / "d1/icons.d2", "k: {\n  icon: ../_icons/kafka.svg\n  link: https://x.org\n}\n")
    assert any("link must be" in p for p in icon_problems(root))


def test_file_listed_but_missing_is_reported(root: Path) -> None:
    (root / "_icons/kafka.svg").unlink()
    assert any("missing" in p for p in icon_problems(root))


def test_licences_are_stated_per_source() -> None:
    rows = {
        line.split("|")[1].strip(" `"): line
        for line in (ICONS / "LICENSES.md").read_text(encoding="utf-8").splitlines()
        if ROW.match(line)
    }
    for name in EXPECTED_ASF:
        assert "apache.org/logos/res/" in rows[name] and "CC0" not in rows[name], name
        assert "ASF marks policy" in rows[name], name
        assert re.search(r"checked \d{4}-\d{2}-\d{2}", rows[name]), name
    assert "cncf/artwork" in rows["prometheus.svg"]
    assert "linuxfoundation.org/legal/trademark-usage" in rows["prometheus.svg"]
    assert "no trademark policy published" in rows["lakekeeper.svg"]


EXPECTED_ASF = ("apachekafka.png", "apachespark.png", "apacheairflow.png", "apachesuperset.png")


def test_expected_files_in_the_real_icons_folder() -> None:
    names = {p.name for p in ICONS.iterdir()}
    assert names == {
        "LICENSES.md",
        *EXPECTED_ASF,
        "iceberg.svg",
        "lakekeeper.svg",
        "prometheus.svg",
    }


def test_asf_png_is_a_real_unmodified_png_of_icon_size() -> None:
    import struct

    for name in EXPECTED_ASF:
        data = (ICONS / name).read_bytes()
        assert data[:8] == b"\x89PNG\r\n\x1a\n", name
        width, height = struct.unpack(">II", data[16:24])
        assert 200 <= width <= 1200 and 100 <= height <= 1200, (name, width, height)


def test_real_icons_tree() -> None:
    assert icon_problems(DIAGRAMS) == []
    assert len(licensed((ICONS / "LICENSES.md").read_text(encoding="utf-8"))) == 7


# ---------------------------------------------------------------- target="_top"


def test_every_anchor_gets_target_top_and_the_rewrite_is_idempotent() -> None:
    svg = (
        '<a href="https://a" xlink:href="https://a"><g/></a>'
        '<a href="b" target="_blank">x</a><a>y</a>'
    )
    once = svg_links.add_target_top(svg)
    assert once.count('target="_top"') == 2 and 'target="_blank"' in once
    assert svg_links.add_target_top(once) == once


def test_a_lookalike_tag_is_not_an_anchor() -> None:
    svg = "<abbr>x</abbr><a href='u'>y</a>"
    assert svg_links.add_target_top(svg).count("target=") == 1


def rendered_svgs() -> list[Path]:
    return sorted(p for p in DIAGRAMS.glob("d*/*.svg") if not p.parent.name.startswith("_"))


@pytest.mark.parametrize("svg", rendered_svgs(), ids=lambda p: f"{p.parent.name}/{p.name}")
def test_every_anchor_in_a_rendered_svg_opens_in_top(svg: Path) -> None:
    text = svg.read_text(encoding="utf-8")
    anchors = re.findall(r"<a\b[^>]*>", text)
    assert all('target="_top"' in a for a in anchors), anchors
    has_overlay = any((svg.parent / f"{n}.d2").is_file() for n in ("icons", "links"))
    if svg.name == "enterprise.svg" and has_overlay:
        assert anchors, f"{svg.parent.name}: icons.d2 or links.d2 exist but the SVG has no link"
    if svg.name == "sketch.svg":
        assert not anchors, "sketch.d2 imports no overlay, so the SVG carries no link"


def test_rendered_svgs_were_found() -> None:
    assert len(rendered_svgs()) >= 14


def test_check_svg_ignores_the_icons_folder(tmp_path: Path) -> None:
    repo = tmp_path
    subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
    write(repo / "handbook/docs/diagrams/_icons/a.svg", "<svg/>")
    subprocess.run(["git", "add", "-A"], cwd=repo, check=True)
    assert check_svg.check(repo, repo / "handbook/docs/diagrams") == []


# ---------------------------------------------------------------- PNG source without logos


def handbook_cache() -> Path:
    """The same lookup as build.sh and stage.default_vendor()."""
    base = os.environ.get("HANDBOOK_CACHE") or str(
        Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache") / "lakehouse-handbook"
    )
    return Path(base)


D2_BIN = handbook_cache() / "bin/d2"


def png_tree(tmp_path: Path) -> Path:
    write(tmp_path / "docs/diagrams/_style/enterprise.d2", "classes: {box: {shape: rectangle}}\n")
    write(tmp_path / "docs/diagrams/_icons/kafka.svg", '<svg xmlns="http://www.w3.org/2000/svg"/>')
    folder = tmp_path / "docs/diagrams/d1"
    write(folder / "model.d2", "k: Kafka\n")
    write(
        folder / "icons.d2",
        "k: {\n  icon: ../_icons/kafka.svg\n  link: https://kafka.apache.org\n}\n",
    )
    write(folder / "links.d2", "k: {\n  link: ../x.html\n  tooltip: t\n}\nnote: Click a node\n")
    write(
        folder / "enterprise.d2",
        "...@../_style/enterprise\n...@model\n...@icons\n...@links\n",
    )
    return folder


def test_png_source_drops_icons_and_keeps_other_imports(tmp_path: Path) -> None:
    folder = png_tree(tmp_path)
    out = tmp_path / ".cache/png-src"
    source = png_source.png_source(folder / "enterprise.d2", out)
    assert source.is_relative_to(out) and not source.is_relative_to(tmp_path / "docs")
    text = source.read_text(encoding="utf-8")
    assert "icons" not in text and "links" not in text and "icon:" not in text
    imports = re.findall(r"@(\S+)", text)
    assert len(imports) == 2
    for target in imports:
        assert (source.parent / target).with_suffix(".d2").is_file(), target


def test_folder_without_icons_renders_the_original(tmp_path: Path) -> None:
    folder = png_tree(tmp_path)
    (folder / "icons.d2").unlink()
    (folder / "links.d2").unlink()
    assert (
        png_source.png_source(folder / "enterprise.d2", tmp_path / "o") == folder / "enterprise.d2"
    )


@pytest.mark.skipif(not D2_BIN.is_file(), reason="d2 is not installed in the handbook cache")
def test_render_of_the_png_source_has_no_logo_and_no_link(tmp_path: Path) -> None:
    folder = png_tree(tmp_path)
    source = png_source.png_source(folder / "enterprise.d2", tmp_path / ".cache/png-src")
    svg = tmp_path / "x.svg"
    subprocess.run([str(D2_BIN), str(source), str(svg)], check=True, capture_output=True)
    text = svg.read_text(encoding="utf-8")
    assert "data:image" not in text and "<a " not in text and "Click" not in text
    with_icons = tmp_path / "y.svg"
    subprocess.run(
        [str(D2_BIN), str(folder / "enterprise.d2"), str(with_icons)],
        check=True,
        capture_output=True,
    )
    full = with_icons.read_text(encoding="utf-8")
    assert "data:image" in full and "<a " in full and "Click" in full


def test_png_source_refuses_other_icon_use(tmp_path: Path) -> None:
    folder = png_tree(tmp_path)
    write(folder / "enterprise.d2", "...@model\n...@icons\nk.icon: ../_icons/kafka.svg\n")
    with pytest.raises(ValueError):
        png_source.png_source(folder / "enterprise.d2", tmp_path / "o")


def real_copy(tmp_path: Path) -> Path:
    import shutil

    shutil.copytree(ICONS, tmp_path / "_icons")
    shutil.copytree(DIAGRAMS / "d18-quality-flow", tmp_path / "d18-quality-flow")
    return tmp_path


def test_real_tree_mutations_of_the_logo_links_are_caught(tmp_path: Path) -> None:
    root = real_copy(tmp_path)
    assert icon_problems(root) == []
    icons_d2 = root / "d18-quality-flow/icons.d2"
    text = icons_d2.read_text(encoding="utf-8")
    no_link = text.replace("link: https://kafka.apache.org; ", "")
    assert no_link != text
    icons_d2.write_text(no_link, encoding="utf-8")
    assert any("kafka" in p and "link must be" in p for p in icon_problems(root))
    foreign = text.replace("link: https://spark.apache.org", "link: https://example.org")
    assert foreign != text
    icons_d2.write_text(foreign, encoding="utf-8")
    assert any("spark" in p and "link must be" in p for p in icon_problems(root))


# ---------------------------------------------------------------- checksums


def licence_cells(line: str) -> list[str]:
    return [c.strip() for c in line.strip().strip("|").split("|")]


def test_every_icon_file_matches_its_checksum_in_licenses_md() -> None:
    import hashlib

    for line in (ICONS / "LICENSES.md").read_text(encoding="utf-8").splitlines():
        if not ROW.match(line):
            continue
        cells = licence_cells(line)
        name, downloaded, current, changed = cells[0].strip("`"), cells[3], cells[4], cells[7]
        actual = hashlib.sha256((ICONS / name).read_bytes()).hexdigest()
        assert current.strip("`") == actual, f"{name}: sha256 of this file differs from the table"
        if changed.startswith("none"):
            assert downloaded.strip("`") == actual, f"{name}: unchanged file, checksums differ"


# ---------------------------------------------------------------- links inside SVGs


def test_broken_relative_link_inside_an_svg_is_reported(tmp_path: Path) -> None:
    site = tmp_path / "site"
    write(site / "a/page.html", "x")
    write(site / "b/index.html", "x")
    svg = (
        '<svg><a href="../a/page.html"/><a xlink:href="../b/"/><a href="https://x.org/y"/>'
        '<a href="#frag"/><a href="data:image/png;base64,AA"/><a href="../a/gone.html"/></svg>'
    )
    write(site / "d/enterprise.svg", svg)
    problems = check_svg_links.check(site)
    assert len(problems) == 1 and "gone.html" in problems[0] and "enterprise.svg" in problems[0]


def test_svg_link_fragment_and_query_are_ignored(tmp_path: Path) -> None:
    site = tmp_path / "site"
    write(site / "a/page.html", "x")
    write(site / "d/e.svg", '<svg><a href="../a/page.html#top?x=1"/></svg>')
    assert check_svg_links.check(site) == []


# ---------------------------------------------------------------- object size on pages

OBJECT = re.compile(
    r'<object data="([^"]+\.svg)"[^>]*style="[^"]*?width:(\d+)px;\s*height:(\d+)px', re.S
)


def test_object_size_on_pages_equals_the_svg_view_box() -> None:
    pages = sorted((REPO / "handbook/docs").rglob("*.md"))
    checked = 0
    for page in pages:
        for data, width, height in OBJECT.findall(page.read_text(encoding="utf-8")):
            svg = (page.parent / data).resolve()
            head = svg.read_text(encoding="utf-8")[:2000]
            box = re.search(r'viewBox="[-\d.]+ [-\d.]+ ([\d.]+) ([\d.]+)"', head)
            assert box, svg
            assert (int(width), int(height)) == (round(float(box[1])), round(float(box[2]))), (
                f"{page.name}: object {width}x{height}, SVG viewBox {box[1]}x{box[2]}"
            )
            checked += 1
    assert checked >= 1


@pytest.mark.parametrize(
    "bad",
    [
        "prom: {icon: ../_icons/kafka.svg; link: https://kafka.apache.org}",
        "k1.link: ../../architecture/quality.html",
        "k1: {tooltip: t}",
        'note: "Click a check"',
    ],
)
@pytest.mark.parametrize("style", ["dark", "sketch"])
def test_site_only_line_in_the_plain_file_itself_is_refused(
    root: Path, style: str, bad: str
) -> None:
    write(root / f"d1/{style}.d2", f"...@model\n{bad}\n")
    with pytest.raises(ValueError):
        png_source.plain(root / f"d1/{style}.d2")
    assert any(f"{style}.d2" in p for p in icon_problems(root))


@pytest.mark.parametrize("bad", ["k: {link: ../p.html}", "k.tooltip: t", 'n: "Click here"'])
def test_site_only_line_in_enterprise_without_overlays_is_refused(root: Path, bad: str) -> None:
    (root / "d1/icons.d2").unlink()
    write(root / "d1/enterprise.d2", f"...@model\n{bad}\n")
    with pytest.raises(ValueError):
        png_source.png_source(root / "d1/enterprise.d2", root / "out")


def test_unquoted_label_one_line_node_is_read(root: Path) -> None:
    write(root / "d1/icons.d2", "k: Kafka {icon: ../_icons/kafka.svg; tooltip: Kafka}\n")
    assert node_attrs(root / "d1")["k"]["icon"] == ["../_icons/kafka.svg"]
    assert any("link must be" in p for p in icon_problems(root))
    write(
        root / "d1/icons.d2",
        "k: Kafka {icon: ../_icons/kafka.svg; link: https://kafka.apache.org}\n",
    )
    assert icon_problems(root) == []
    write(root / "d1/icons.d2", 'k: "A label" {icon: ../_icons/kafka.svg}\n')
    assert any("link must be" in p for p in icon_problems(root))


def test_pre_commit_leaves_the_official_logo_files_byte_for_byte() -> None:
    import yaml

    config = yaml.safe_load((REPO / ".pre-commit-config.yaml").read_text(encoding="utf-8"))
    hooks = {h["id"]: h for repo in config["repos"] for h in repo["hooks"]}
    for hook_id in ("trailing-whitespace", "end-of-file-fixer"):
        exclude = hooks[hook_id].get("exclude", "")
        assert re.search(exclude, "handbook/docs/diagrams/_icons/prometheus.svg"), hook_id
        assert re.search(exclude, "handbook/docs/diagrams/_icons/x.png"), hook_id
        assert not re.search(exclude, "handbook/docs/diagrams/_icons/LICENSES.md"), hook_id
        assert re.search(exclude, "data/sample/x.csv"), f"{hook_id}: data/sample stays excluded"
        assert not re.search(exclude, "handbook/docs/diagrams/d01-context/enterprise.svg"), hook_id


@pytest.mark.parametrize("suffix", ["", ".d2"])
def test_png_source_drops_overlay_imports_written_with_the_extension(
    tmp_path: Path, suffix: str
) -> None:
    folder = png_tree(tmp_path)
    write(
        folder / "enterprise.d2",
        f"...@../_style/enterprise\n...@model\n...@icons{suffix}\n...@links{suffix}\n",
    )
    source = png_source.png_source(folder / "enterprise.d2", tmp_path / ".cache/png-src")
    text = source.read_text(encoding="utf-8")
    assert "icons" not in text and "links" not in text
    assert len(re.findall(r"@(\S+)", text)) == 2


OVERLAY_FORMS = [
    "x: @icons",
    "x: @links",
    "x: @icons.d2",
    "x: @links.d2",
    "x: @./icons",
    "x: @icons # logos",
    "x: @icons; y: 1",
    "x: @icons.legend",
    'x: @"icons"',
    "...@icons # logos",
    '...@"icons"',
    "k: Bob's box; x: @icons",
    'k: "a \\" b"; x: @icons',
    "x: @'icons'",
    "...@'icons'",
    "x: {a: @icons}",
    "# x: @icons",
    'k: "see @icons"',
    "x: @ icons",
    "x: @icons/",
    "...@icons/",
    "...@./icons/",
    "...@ icons",
]
DROPPED_IN_ENTERPRISE = {"...@icons # logos", "...@icons/", "...@./icons/", "...@ icons"}


@pytest.mark.parametrize("line", OVERLAY_FORMS)
@pytest.mark.parametrize("place", ["enterprise", "model", "dark", "sketch"])
def test_overlay_import_in_a_form_the_copy_cannot_drop_is_refused(
    tmp_path: Path, line: str, place: str
) -> None:
    folder = png_tree(tmp_path)
    write(folder / "dark.d2", "...@model\n")
    write(folder / "sketch.d2", "...@model\n")
    if place == "model":
        write(folder / "model.d2", f"k: Kafka\n{line}\n")
    else:
        path = folder / f"{place}.d2"
        path.write_text(path.read_text(encoding="utf-8") + line + "\n", encoding="utf-8")
    if place == "enterprise" and line in DROPPED_IN_ENTERPRISE:
        source = png_source.png_source(folder / "enterprise.d2", tmp_path / "out")
        assert "icons" not in source.read_text(encoding="utf-8")
        return
    with pytest.raises(ValueError, match="overlay import"):
        if place in ("dark", "sketch"):
            png_source.plain(folder / f"{place}.d2")
        else:
            png_source.png_source(folder / "enterprise.d2", tmp_path / "out")


@pytest.mark.parametrize("line", ["...@icons", "...@icons.d2", "...@./icons", "...@icons # c"])
def test_whole_line_overlay_spread_in_enterprise_is_dropped(tmp_path: Path, line: str) -> None:
    folder = png_tree(tmp_path)
    write(folder / "enterprise.d2", f"...@../_style/enterprise\n...@model\n{line}\n...@links\n")
    text = png_source.png_source(folder / "enterprise.d2", tmp_path / "o").read_text("utf-8")
    assert "icons" not in text and "links" not in text and len(re.findall(r"@", text)) == 2


def test_map_import_of_a_file_with_site_content_is_followed(tmp_path: Path) -> None:
    folder = png_tree(tmp_path)
    write(folder / "extra.d2", "n: {link: ../x.html}\n")
    write(folder / "dark.d2", "...@model\nm: @extra\n")
    with pytest.raises(ValueError, match="link"):
        png_source.plain(folder / "dark.d2")


def test_task_marker_inside_a_label_is_not_an_import(tmp_path: Path) -> None:
    folder = png_tree(tmp_path)
    write(folder / "model.d2", 'k: "[@task]\\nname"\n')
    png_source.png_source(folder / "enterprise.d2", tmp_path / "o")


@pytest.mark.parametrize("line", ["m: @extra", "...@model; x: 1", '...@"model"', "x: 1; ...@model"])
def test_enterprise_import_that_is_not_a_whole_line_spread_is_refused(
    tmp_path: Path, line: str
) -> None:
    folder = png_tree(tmp_path)
    write(folder / "extra.d2", "e: 1\n")
    write(folder / "enterprise.d2", f"...@model\n{line}\n...@icons\n")
    with pytest.raises(ValueError, match="whole-line spread"):
        png_source.png_source(folder / "enterprise.d2", tmp_path / "o")


def test_indent_of_a_rewritten_import_is_kept(tmp_path: Path) -> None:
    folder = png_tree(tmp_path)
    write(folder / "enterprise.d2", "...@../_style/enterprise\nbox: {\n  ...@model\n}\n...@icons\n")
    text = png_source.png_source(folder / "enterprise.d2", tmp_path / "o").read_text("utf-8")
    assert any(re.match(r"  \.\.\.@\S*model$", row) for row in text.splitlines())


@pytest.mark.parametrize(
    "bad",
    ["n: click here", "n: CLICK", "n: Clicking a logo", "n: Clickable", "n: clicks", "n: onClick"],
)
def test_click_is_refused_in_any_case_and_inside_words(tmp_path: Path, bad: str) -> None:
    folder = png_tree(tmp_path)
    write(folder / "model.d2", f"k: Kafka\n{bad}\n")
    with pytest.raises(ValueError, match=r"model\.d2: 'n: \w*(?i:click)"):
        png_source.png_source(folder / "enterprise.d2", tmp_path / "out")


def test_spread_with_a_space_after_the_at_sign_is_rewritten(tmp_path: Path) -> None:
    folder = png_tree(tmp_path)
    write(folder / "enterprise.d2", "...@../_style/enterprise\n...@ model\n...@icons\n")
    text = png_source.png_source(folder / "enterprise.d2", tmp_path / "o").read_text("utf-8")
    assert len(re.findall(r"@", text)) == 2 and "@ " not in text
    for target in re.findall(r"@(\S+)", text):
        assert (tmp_path / "o/d1" / target).with_suffix(".d2").is_file(), target


@pytest.mark.parametrize(
    "bad",
    ["k: {icon : x.svg}", "k.icon : x.svg", "n: {link : https://x}", "n: {tooltip : t}"],
)
@pytest.mark.parametrize("place", ["model", "dark"])
def test_site_key_with_a_space_before_the_colon_is_refused(
    tmp_path: Path, bad: str, place: str
) -> None:
    folder = png_tree(tmp_path)
    write(folder / "model.d2", f"k: Kafka\n{bad}\n")
    write(folder / "dark.d2", "...@model\n")
    with pytest.raises(ValueError, match=r"model\.d2"):
        if place == "dark":
            png_source.plain(folder / "dark.d2")
        else:
            png_source.png_source(folder / "enterprise.d2", tmp_path / "out")

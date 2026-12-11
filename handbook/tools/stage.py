"""Build the staging tree that Zensical renders.

The tree is handbook/.cache/stage/<lang>/ and is recreated on every run:

1. handbook/docs/ is copied for one site language (--lang): a translation x.<lang>.md replaces
   x.md, a page in the other language gets a note, languages.toml says which language a page is in.
2. In those pages, relative links (Markdown links, images, HTML src/href/data-src) that leave
   handbook/docs/ but stay inside the repo are rewritten to repo/<path from repo root> and the
   targets are copied there. Linked Markdown is followed recursively, so the copied documents
   keep working relative links without being edited.
3. Vendored browser scripts from the fetch cache go to assets/vendor/.
4. <div class="bpmn-diagram" data-src="X.bpmn"> gets the XML of X inlined (data-bpmn-xml).
5. The reference generators run last and overwrite stub pages of the same path.

Nothing outside the stage directory is written.
"""

from __future__ import annotations

import argparse
import html
import os
import posixpath
import re
import shutil
import subprocess
import sys
import tomllib
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import quote, unquote

LINKED_IMAGE = re.compile(r"\[!\[[^\]]*\]\(([^)\s]+)\)\]\(([^)\s]+)\)")
SPLIT_LINK = re.compile(r"(?<!!)\[([^\]\n]*\n[^\]]*)\]\(([^)\s]+)\)")  # link text over two lines
MD_LINK = re.compile(r"(!?\[[^\]]*\]\()([^)\s]+)((?:\s+\"[^\"]*\")?\))")
HTML_ATTR = re.compile(r"""(\b(?:src|href|data-src)=)(["'])([^"']*)\2""")
BPMN_DIV = re.compile(
    r"""<div\b(?=[^>]*\bclass=["'][^"']*\bbpmn-diagram\b)(?P<attrs>[^>]*)>\s*</div>"""
)
DATA_SRC = re.compile(r"""\bdata-src=["']([^"']+)["']""")
FENCE = re.compile(r"^\s*(```|~~~)")
INLINE_CODE = re.compile(r"(`[^`]*`)")
SCHEME = re.compile(r"^[A-Za-z][A-Za-z0-9+.-]*:")

SKIP_DIRS = {".git", ".venv", "node_modules", "__pycache__", ".cache"}
SECRET_SUFFIXES = {".pem", ".key", ".p12", ".pfx", ".crt"}
SECRET_NAMES = {".mcp.json", ".pgpass", ".netrc"}
SECRET_WORDS = (
    "settings.local",
    "secret",
    "credential",
    "id_rsa",
    "id_ed25519",
    "password",
    "token",
)


# Process documents of the agent workflow: never mirrored into the site or its search.
# Mirrored documents show a link to them, to other files that are not mirrored (.env*) and to
# targets outside the repo (GitHub Actions pages) as plain text, without a link.
PROCESS_FILES = {
    "AGENTS.md",
    "CLAUDE.md",
    "docs/HANDOFF.md",
    "docs/NEXT_SESSION.md",
    "docs/agent-rules.md",
}
PROCESS_DIRS = ("docs/planning/", ".claude/")


def is_process_path(rel: Path) -> bool:
    text = rel.as_posix()
    return text in PROCESS_FILES or text.startswith(PROCESS_DIRS)


def is_excluded(rel: Path) -> bool:
    """Name blacklist: second barrier behind the git whitelist (see tracked_files)."""
    if is_process_path(rel):
        return True
    if any(part in SKIP_DIRS for part in rel.parts):
        return True
    if rel.parts[:2] == ("handbook", "site"):
        return True
    name = rel.name.lower()
    return (
        name.startswith(".env")
        or name in SECRET_NAMES
        or rel.suffix.lower() in SECRET_SUFFIXES
        or any(word in name for word in SECRET_WORDS)
    )


def map_lines_outside_fences(text: str, fn: Callable[[str], str]) -> str:
    """Apply fn to every line that is not inside a fenced code block."""
    out: list[str] = []
    in_fence = False
    for line in text.splitlines(keepends=True):
        if FENCE.match(line):
            in_fence = not in_fence
            out.append(line)
        else:
            out.append(line if in_fence else fn(line))
    return "".join(out)


def fenced_ranges(text: str) -> list[tuple[int, int]]:
    """Character ranges of fenced code blocks, fence lines included."""
    ranges: list[tuple[int, int]] = []
    offset = 0
    open_at: int | None = None
    for line in text.splitlines(keepends=True):
        if FENCE.match(line):
            if open_at is None:
                open_at = offset
            else:
                ranges.append((open_at, offset + len(line)))
                open_at = None
        offset += len(line)
    if open_at is not None:
        ranges.append((open_at, offset))
    return ranges


def sub_outside_code(
    pattern: re.Pattern[str], repl: Callable[[re.Match[str]], str], line: str
) -> str:
    """pattern.sub that leaves matches starting inside an inline code span alone."""
    spans = [m.span() for m in INLINE_CODE.finditer(line)]

    def guarded(match: re.Match[str]) -> str:
        if any(start <= match.start() < end for start, end in spans):
            return match.group(0)
        return repl(match)

    return pattern.sub(guarded, line)


def split_target(raw: str) -> tuple[str, str]:
    """Split a link target into its path and the trailing ?query or #fragment."""
    cut = min((i for i in (raw.find("#"), raw.find("?")) if i >= 0), default=len(raw))
    return raw[:cut], raw[cut:]


def resolve_local(raw: str, origin_dir: Path, repo: Path) -> tuple[Path, str] | None:
    """Return (absolute path inside the repo, suffix) for a relative file link, else None."""
    if not raw or raw.startswith(("#", "/", "//")) or SCHEME.match(raw):
        return None
    path, suffix = split_target(raw)
    if not path:
        return None
    target = Path(os.path.normpath(origin_dir / unquote(path)))
    if not target.is_relative_to(repo):
        return None
    return target, suffix


def tracked_files(repo: Path) -> set[str]:
    """Repo-relative paths git knows (committed or staged): the whitelist for mirroring."""
    result = subprocess.run(["git", "ls-files", "-z"], cwd=repo, capture_output=True, check=False)
    if result.returncode != 0:
        sys.exit(f"stage: git ls-files failed in {repo}: {result.stderr.decode().strip()}")
    return {p for p in result.stdout.decode().split("\0") if p}


def all_files(root: Path) -> set[str]:
    """Every regular file under root, for trees that are not git repositories (tests)."""
    return {p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file()}


def copyable(target: Path, repo: Path, tracked: set[str]) -> bool:
    """The link path and the file it really resolves to are both tracked and not excluded."""
    if not target.is_relative_to(repo):
        return False
    real = target.resolve()
    root = repo.resolve()
    if not real.is_file() or not real.is_relative_to(root):
        return False
    for rel in (target.relative_to(repo), real.relative_to(root)):
        if rel.as_posix() not in tracked or is_excluded(rel):
            return False
    return True


def safe_copy(repo: Path, out: Path, rel: str, tracked: set[str]) -> bool:
    """Copy repo/<rel> to out/repo/<rel> if it passes `copyable`; return whether it did."""
    target = Path(os.path.normpath(repo / rel))
    if not copyable(target, repo, tracked):
        return False
    dest = out / "repo" / stage_rel(target.relative_to(repo))
    if not dest.resolve().is_relative_to(out.resolve()):
        return False
    dest.parent.mkdir(parents=True, exist_ok=True)
    if not dest.exists():
        shutil.copyfile(target, dest)
    return True


def stage_rel(rel: Path) -> Path:
    """Path of a repo file under stage/repo/. Zensical ignores hidden folders, so a leading
    dot becomes a visible `dot-` prefix (.claude becomes dot-claude)."""
    return Path(*(f"dot-{part[1:]}" if part.startswith(".") else part for part in rel.parts))


def retarget_links(
    text: str,
    origin: Path,
    from_dir: str,
    repo: Path,
    docs: Path | None,
    staged: set[Path],
    label: str,
    tracked: set[str],
) -> str:
    """Point links at the staged copies of repo files and record the files to copy.

    origin is the source directory of the text, from_dir its staged directory (posix, relative
    to the stage root). Links into docs/ (own pages) and links that already resolve to the
    staged copy are kept verbatim.

    In mirrored documents (docs is None) a link to a target outside the site by design becomes
    plain text: process documents and folders (PROCESS_FILES, PROCESS_DIRS), any repo folder,
    `.env*` files and anything outside the repo (GitHub Actions pages); a linked image to such
    a target (the CI badge) is dropped. Links in fenced blocks and inline code are left alone;
    link text that spans two lines is handled too. Own pages (docs given) keep every link.
    Only Markdown links become text: an HTML `href` to a repo folder stays a link.
    """

    def new_target(raw: str) -> str:
        hit = resolve_local(raw, origin, repo)
        if hit is None:
            return raw
        target, suffix = hit
        if docs is not None and target.is_relative_to(docs):
            return raw
        if not copyable(target, repo, tracked):
            if docs is not None and not target.exists():
                print(f"stage: warning: {label}: missing target {raw}", file=sys.stderr)
            return raw
        rel = target.relative_to(repo)
        staged.add(rel)
        path = posixpath.relpath(f"repo/{stage_rel(rel).as_posix()}", from_dir)
        if posixpath.normpath(unquote(split_target(raw)[0])) == posixpath.normpath(path):
            return raw
        return (quote(path) if "%" in raw else path) + suffix

    def off_site(raw: str) -> bool:
        """Mirrored documents only: the target is outside the site by design."""
        if docs is not None or not raw or raw.startswith(("#", "/", "//")) or SCHEME.match(raw):
            return False
        path, _ = split_target(raw)
        if not path:
            return False
        target = Path(os.path.normpath(origin / unquote(path)))
        if not target.is_relative_to(repo):
            return True
        if target.is_dir():  # the site has no folder pages, a static host answers 404
            return True
        rel = target.relative_to(repo)
        # `rel / "x"` makes a process folder (docs/planning) match without a trailing slash.
        return is_process_path(rel) or is_process_path(rel / "x") or rel.name.startswith(".env")

    def unlink(match: re.Match[str]) -> str:
        if not off_site(match.group(2)):
            return match.group(1) + new_target(match.group(2)) + match.group(3)
        if match.group(1).startswith("!"):
            return ""
        return match.group(1)[1:-2]  # the link text without `[` and `](`

    def drop_badge(match: re.Match[str]) -> str:
        return "" if off_site(match.group(1)) or off_site(match.group(2)) else match.group(0)

    def rewrite(line: str) -> str:
        line = sub_outside_code(LINKED_IMAGE, drop_badge, line)
        line = sub_outside_code(MD_LINK, unlink, line)
        return sub_outside_code(
            HTML_ATTR,
            lambda m: f"{m.group(1)}{m.group(2)}{new_target(m.group(3))}{m.group(2)}",
            line,
        )

    fenced = fenced_ranges(text)

    def unlink_split(match: re.Match[str]) -> str:
        start = match.start()
        if any(a <= start < b for a, b in fenced):
            return match.group(0)
        line_start = text.rfind("\n", 0, start) + 1
        if text.count("`", line_start, start) % 2:  # an inline code span is open here
            return match.group(0)
        return match.group(1) if off_site(match.group(2)) else match.group(0)

    return map_lines_outside_fences(SPLIT_LINK.sub(unlink_split, text), rewrite)


def inline_bpmn(text: str, page_stage_dir: Path, page_rel: Path, stage_dir: Path) -> str:
    def inline(match: re.Match[str]) -> str:
        attrs = match.group("attrs")
        src = DATA_SRC.search(attrs)
        if src is None:
            return match.group(0)
        source = page_stage_dir / unquote(src.group(1))
        inside = source.resolve().is_relative_to(stage_dir.resolve())
        if not inside or not source.is_file():
            print(f"stage: warning: {page_rel}: BPMN {src.group(1)} not usable", file=sys.stderr)
            return match.group(0)
        xml = html.escape(source.read_text(encoding="utf-8"), quote=True)
        xml = xml.replace("\r", "").replace("\n", "&#10;")
        return f'<div{attrs} data-bpmn-xml="{xml}"></div>'

    return map_lines_outside_fences(text, lambda line: sub_outside_code(BPMN_DIV, inline, line))


def copy_linked_repo_files(stage_dir: Path, repo: Path, seed: set[Path], tracked: set[str]) -> None:
    """Copy seed files to stage/repo/ and follow relative links inside copied Markdown."""
    queue = sorted(seed)
    done: set[Path] = set()
    while queue:
        rel = queue.pop(0)
        if rel in done:
            continue
        done.add(rel)
        source = repo / rel
        dest = stage_dir / "repo" / stage_rel(rel)
        dest.parent.mkdir(parents=True, exist_ok=True)
        text = None
        if rel.suffix.lower() == ".md":
            try:
                text = source.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                text = None
        if text is None:
            shutil.copyfile(source, dest)
            continue
        found: set[Path] = set()
        from_dir = f"repo/{stage_rel(rel.parent).as_posix()}"
        dest.write_text(
            retarget_links(
                text, source.parent, from_dir, repo, None, found, rel.as_posix(), tracked
            ),
            encoding="utf-8",
        )
        queue.extend(sorted(found - done))


LANGS = ("ru", "en")
TRANSLATION = re.compile(r"^(?P<base>.+)\.(?P<lang>ru|en)\.md$")
NOTES = {
    "en": '!!! note "This page exists only in Russian"',
    "ru": '!!! note "Страница пока только на английском"',
}


def glob_regex(pattern: str) -> re.Pattern[str]:
    """`*` stays inside one folder, `**` crosses folders."""
    out = ""
    i = 0
    while i < len(pattern):
        if pattern.startswith("**", i):
            out += ".*"
            i += 2
        elif pattern[i] == "*":
            out += "[^/]*"
            i += 1
        else:
            out += re.escape(pattern[i])
            i += 1
    return re.compile(out + r"\Z")


@dataclass(frozen=True)
class LanguageRules:
    pages: tuple[tuple[re.Pattern[str], str], ...]
    single: tuple[re.Pattern[str], ...]

    def language_of(self, rel: str) -> str:
        for pattern, language in self.pages:
            if pattern.match(rel):
                return language
        sys.exit(f"stage: no pattern in languages.toml matches the page {rel}")

    def is_single(self, rel: str) -> bool:
        return any(p.match(rel) for p in self.single)


def load_rules(path: Path) -> LanguageRules:
    data = tomllib.loads(path.read_text(encoding="utf-8"))
    pages = tuple(
        (glob_regex(pattern), rule["language"])
        for rule in data.get("pages", [])
        for pattern in rule["patterns"]
    )
    for _, language in pages:
        if language not in LANGS:
            sys.exit(f"stage: unknown language {language!r} in {path.name}")
    single = tuple(glob_regex(p) for p in data.get("single_language", {}).get("patterns", []))
    return LanguageRules(pages, single)


def add_language_note(text: str, note: str) -> str:
    """Put the note right after the first `# ` heading outside code blocks (else at the top)."""
    in_fence = False
    lines = text.splitlines(keepends=True)
    for index, line in enumerate(lines):
        if FENCE.match(line):
            in_fence = not in_fence
        elif not in_fence and line.startswith("# "):
            rest = "".join(lines[index + 1 :]).lstrip("\n")
            head = "".join(lines[: index + 1]).rstrip("\n")
            return f"{head}\n\n{note}\n\n{rest}"
    return f"{note}\n\n{text}"


def select_pages(names: list[str], rules: LanguageRules, lang: str) -> dict[str, tuple[str, bool]]:
    """Map output path -> (source path, add note) for the site language `lang`."""
    present = set(names)
    translations: dict[str, dict[str, str]] = {}
    for name in names:
        match = TRANSLATION.match(name)
        if match:
            translations.setdefault(match["base"] + ".md", {})[match["lang"]] = name
    for base, found in sorted(translations.items()):
        if base not in present:
            sys.exit(f"stage: translation {', '.join(sorted(found.values()))} has no page {base}")
        if len(found) > 1:
            sys.exit(f"stage: {base} has two translations: {', '.join(sorted(found.values()))}")
        if rules.language_of(base) in found:
            sys.exit(f"stage: {found.popitem()[1]} has the same language as {base}")
    chosen: dict[str, tuple[str, bool]] = {}
    for name in names:
        if not name.endswith(".md"):
            chosen[name] = (name, False)
        elif TRANSLATION.match(name):
            continue
        else:
            own = rules.language_of(name)
            translated = translations.get(name, {}).get(lang)
            if translated:
                chosen[name] = (translated, False)
            else:
                chosen[name] = (name, own != lang and not rules.is_single(name))
    return chosen


def copy_docs(
    repo: Path,
    docs: Path,
    stage_dir: Path,
    tracked: set[str],
    lang: str,
    rules: LanguageRules,
) -> None:
    """Copy the tracked, non-symlink files of handbook/docs/ into the stage for one language."""
    stage_dir.mkdir(parents=True)
    prefix = docs.relative_to(repo).as_posix() + "/"
    names = []
    for name in sorted(t for t in tracked if t.startswith(prefix)):
        source = repo / name
        if os.path.realpath(source) != str(source) or not source.is_file():
            continue
        names.append(name[len(prefix) :])
    for out_rel, (source_rel, note) in select_pages(names, rules, lang).items():
        source = docs / source_rel
        dest = stage_dir / out_rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        if note:
            text = source.read_text(encoding="utf-8")
            dest.write_text(add_language_note(text, NOTES[lang]), encoding="utf-8")
        else:
            shutil.copyfile(source, dest)


def build_stage(
    repo: Path,
    docs: Path,
    stage_dir: Path,
    vendor: Path,
    lang: str,
    rules: LanguageRules,
    generator: Path | None = None,
    tracked: set[str] | None = None,
    dbt_cache: Path | None = None,
) -> None:
    repo, docs = repo.resolve(), docs.resolve()
    if tracked is None:
        tracked = tracked_files(repo)
    if stage_dir.exists():
        shutil.rmtree(stage_dir)
    copy_docs(repo, docs, stage_dir, tracked, lang, rules)

    staged: set[Path] = set()
    pages = sorted(stage_dir.rglob("*.md"))
    for page in pages:
        rel = page.relative_to(stage_dir)
        text = page.read_text(encoding="utf-8")
        rewritten = retarget_links(
            text,
            docs / rel.parent,
            rel.parent.as_posix(),
            repo,
            docs,
            staged,
            rel.as_posix(),
            tracked,
        )
        page.write_text(rewritten, encoding="utf-8")
    copy_linked_repo_files(stage_dir, repo, staged, tracked)

    for page in pages:
        rel = page.relative_to(stage_dir)
        text = page.read_text(encoding="utf-8")
        page.write_text(inline_bpmn(text, page.parent, rel, stage_dir), encoding="utf-8")

    if vendor.is_dir():
        shutil.copytree(vendor, stage_dir / "assets" / "vendor", dirs_exist_ok=True)
    else:
        sys.exit(f"stage: vendor dir {vendor} is missing, run tools/fetch.sh first")

    if generator is None:
        return
    if not generator.is_file():
        print(
            f"stage: warning: {generator.name} not found, reference pages skipped", file=sys.stderr
        )
        return
    subprocess.run(
        [
            sys.executable,
            str(generator),
            "--repo",
            str(repo),
            "--out",
            str(stage_dir),
            *(["--dbt-cache", str(dbt_cache)] if dbt_cache else []),
        ],
        check=True,
    )


def default_vendor() -> Path:
    cache = os.environ.get("HANDBOOK_CACHE") or str(
        Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache") / "lakehouse-handbook"
    )
    return Path(cache) / "vendor"


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--repo", type=Path, required=True)
    parser.add_argument("--lang", choices=LANGS, required=True)
    parser.add_argument("--handbook", type=Path, help="default: <repo>/handbook")
    parser.add_argument("--stage", type=Path, help="default: <handbook>/.cache/stage/<lang>")
    parser.add_argument("--vendor", type=Path, default=default_vendor())
    args = parser.parse_args(argv)

    repo = args.repo.resolve()
    handbook = (args.handbook or repo / "handbook").resolve()
    if not handbook.is_relative_to(repo):
        parser.error(f"--handbook must be a folder inside the repo {repo}, got {handbook}")
    stage_dir = (args.stage or handbook / ".cache" / "stage" / args.lang).resolve()
    if not stage_dir.is_relative_to(handbook / ".cache") or stage_dir == handbook / ".cache":
        parser.error(f"--stage must be a folder inside {handbook / '.cache'}")
    build_stage(
        repo=repo,
        docs=handbook / "docs",
        stage_dir=stage_dir,
        vendor=args.vendor.resolve(),
        lang=args.lang,
        rules=load_rules(handbook / "languages.toml"),
        generator=Path(__file__).resolve().parent / "gen_reference.py",
        dbt_cache=handbook / ".cache" / "dbt",
    )
    print(f"stage: ok ({stage_dir})")


if __name__ == "__main__":
    main()

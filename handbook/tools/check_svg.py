"""Fail when a rendered diagram SVG is not what git holds.

Usage: python handbook/tools/check_svg.py --repo <repo root> [--diagrams <folder>]

For every final diagram folder (not `prototypes`, not `_*`), each `<name>.svg` must have a
`<name>.d2` or `<name>.bpmn` source, be known to git (committed or staged) and match the
tracked content.
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

import stage


def check(repo: Path, diagrams: Path) -> list[str]:
    tracked = stage.tracked_files(repo)
    problems: list[str] = []
    folders = sorted(
        d for d in diagrams.iterdir() if d.is_dir() and d.name != "prototypes" and d.name[0] != "_"
    )
    for folder in folders:
        for svg in sorted(folder.glob("*.svg")):
            rel = svg.relative_to(repo).as_posix()
            if not any(svg.with_suffix(ext).is_file() for ext in (".d2", ".bpmn")):
                problems.append(f"{rel}: no .d2 or .bpmn source")
            elif rel not in tracked:
                problems.append(f"{rel}: not tracked by git, add it")
            elif (
                subprocess.run(
                    ["git", "diff", "--quiet", "--", rel], cwd=repo, check=False
                ).returncode
                != 0
            ):
                problems.append(f"{rel}: differs from the tracked file, re-render and add it")
    return problems


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, required=True)
    parser.add_argument("--diagrams", type=Path)
    args = parser.parse_args(argv)
    repo = args.repo.resolve()
    diagrams = (args.diagrams or repo / "handbook/docs/diagrams").resolve()
    problems = check(repo, diagrams)
    for problem in problems:
        print(f"check_svg: {problem}", file=sys.stderr)
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())

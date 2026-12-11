"""Generate dbt docs and the dbt-colibri column lineage into handbook/.cache/dbt.

Usage: python handbook/tools/dbt_docs.py --repo <repo> --handbook <handbook> --exclude-newer <date>

Manual only: `dbt docs generate` reads metadata from the running Trino. Output goes to
<handbook>/.cache/dbt/{target,logs,colibri}; dbt/target and dbt/logs are never used.
"""

from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import urlparse

COLIBRI_VERSION = "0.3.7"
URL = re.compile(r"https?://[^\s\"'<>()\\]+")


@dataclass
class Command:
    args: list[str]
    cwd: Path
    env: dict[str, str] = field(default_factory=dict)


def commands(repo: Path, handbook: Path, exclude_newer: str) -> list[Command]:
    repo, handbook = repo.resolve(), handbook.resolve()
    cache = handbook / ".cache" / "dbt"
    if cache.resolve().is_relative_to((repo / "dbt").resolve()):
        raise ValueError(f"output folder {cache} is inside dbt/, refusing to write there")
    target, logs, colibri = cache / "target", cache / "logs", cache / "colibri"
    dbt = Command(
        [
            "uv", "run", "--no-sync", "dbt", "docs", "generate", "--static",
            "--profiles-dir", ".", "--target", "dev",
            "--target-path", str(target), "--log-path", str(logs),
        ],
        cwd=repo / "dbt",
    )  # fmt: skip
    lineage = Command(
        [
            "uvx", "--from", f"dbt-colibri=={COLIBRI_VERSION}", "--exclude-newer", exclude_newer,
            "colibri", "generate",
            "--manifest", str(target / "manifest.json"),
            "--catalog", str(target / "catalog.json"),
            "--output-dir", str(colibri), "--disable-telemetry",
        ],
        cwd=handbook,
        env={"DO_NOT_TRACK": "1"},
    )  # fmt: skip
    return [dbt, lineage]


def external_hosts(files: list[Path]) -> list[str]:
    hosts: set[str] = set()
    for path in files:
        if not path.is_file():
            continue
        for url in URL.findall(path.read_text(encoding="utf-8", errors="replace")):
            host = urlparse(url).hostname
            if host:
                hosts.add(host)
    return sorted(hosts)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--repo", type=Path, required=True)
    parser.add_argument("--handbook", type=Path, required=True)
    parser.add_argument("--exclude-newer", required=True)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)
    try:
        plan = commands(args.repo, args.handbook, args.exclude_newer)
    except ValueError as exc:
        parser.error(str(exc))
    cache = args.handbook.resolve() / ".cache" / "dbt"
    for cmd in plan:
        print("+ " + " ".join(cmd.args), flush=True)
        if args.dry_run:
            continue
        cache.mkdir(parents=True, exist_ok=True)
        subprocess.run(cmd.args, cwd=cmd.cwd, env={**os.environ, **cmd.env}, check=True)
    if not args.dry_run:
        found = external_hosts([cache / "target/static_index.html", cache / "colibri/index.html"])
        print("external hosts found in the HTML (check against risk R5):")
        print("\n".join(f"  {h}" for h in found) if found else "  none")
    return 0


if __name__ == "__main__":
    sys.exit(main())

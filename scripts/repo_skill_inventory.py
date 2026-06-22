#!/usr/bin/env python3
"""Create a compact, context-safe inventory for a repository.

The output is intended for agents extracting reusable skills from GitHub repos:
read this JSON first, then open only the recommended files that matter.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
from typing import Any


IGNORED_DIRS = {
    ".git",
    ".hg",
    ".svn",
    ".next",
    ".nuxt",
    ".turbo",
    ".venv",
    "venv",
    "__pycache__",
    "node_modules",
    "dist",
    "build",
    "coverage",
    ".pytest_cache",
    ".mypy_cache",
    ".cache",
}

ENTRY_NAMES = {
    "skill.md",
    "readme.md",
    "readme",
    "license",
    "license.md",
    "copying",
    "install.sh",
    "setup.sh",
    "requirements.txt",
    "pyproject.toml",
    "package.json",
    "pnpm-lock.yaml",
    "yarn.lock",
    "bun.lockb",
    "dockerfile",
    "docker-compose.yml",
    "compose.yml",
}

DEPENDENCY_NAMES = {
    "requirements.txt",
    "pyproject.toml",
    "setup.py",
    "poetry.lock",
    "package.json",
    "package-lock.json",
    "pnpm-lock.yaml",
    "yarn.lock",
    "bun.lockb",
    "deno.json",
    "cargo.toml",
    "go.mod",
    "dockerfile",
    "docker-compose.yml",
    "compose.yml",
}

SCRIPT_EXTS = {".py", ".sh", ".js", ".mjs", ".ts", ".tsx", ".rb", ".go"}
TEXT_EXTS = {
    ".md",
    ".txt",
    ".toml",
    ".yaml",
    ".yml",
    ".json",
    ".py",
    ".sh",
    ".js",
    ".mjs",
    ".ts",
    ".tsx",
    ".html",
    ".css",
    ".rs",
    ".go",
}


def sha256_file(path: Path, limit: int) -> str | None:
    if path.stat().st_size > limit:
        return None
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def is_probably_text(path: Path) -> bool:
    if path.suffix.lower() in TEXT_EXTS:
        return True
    try:
        with path.open("rb") as handle:
            sample = handle.read(2048)
        return b"\0" not in sample
    except OSError:
        return False


def rel(path: Path, root: Path) -> str:
    return path.relative_to(root).as_posix()


def should_skip_dir(path: Path) -> bool:
    return path.name in IGNORED_DIRS or path.name.startswith(".helixmesh")


def collect(root: Path, max_files: int, max_hash_bytes: int, large_threshold: int) -> dict[str, Any]:
    files: list[dict[str, Any]] = []
    ignored: set[str] = set()
    visited = 0
    truncated = False

    for current, dirs, names in os.walk(root):
        current_path = Path(current)
        kept_dirs = []
        for dirname in dirs:
            child = current_path / dirname
            if should_skip_dir(child):
                ignored.add(rel(child, root))
            else:
                kept_dirs.append(dirname)
        dirs[:] = sorted(kept_dirs)

        for name in sorted(names):
            path = current_path / name
            if not path.is_file():
                continue
            visited += 1
            if len(files) >= max_files:
                truncated = True
                continue
            try:
                stat = path.stat()
            except OSError:
                continue
            entry = {
                "path": rel(path, root),
                "size": stat.st_size,
                "suffix": path.suffix.lower(),
                "text": is_probably_text(path),
            }
            digest = sha256_file(path, max_hash_bytes)
            if digest:
                entry["sha256"] = digest
            files.append(entry)

    by_path = {item["path"]: item for item in files}

    def paths_where(predicate) -> list[str]:
        return [item["path"] for item in files if predicate(item)]

    recommended = paths_where(
        lambda item: Path(item["path"]).name.lower() in ENTRY_NAMES
        or item["path"].lower().endswith("/skill.md")
        or item["path"].lower().endswith("/agents/openai.yaml")
    )
    skill_candidates = paths_where(
        lambda item: Path(item["path"]).name.lower() == "skill.md"
        or "/agents/" in item["path"].lower()
        or item["path"].lower().endswith(".agent.md")
        or item["path"].lower().endswith("-agent.md")
    )
    dependency_files = paths_where(lambda item: Path(item["path"]).name.lower() in DEPENDENCY_NAMES)
    scripts = paths_where(
        lambda item: Path(item["path"]).suffix.lower() in SCRIPT_EXTS
        and ("script" in item["path"].lower() or item["path"].startswith("bin/") or item["path"].startswith("cli/"))
    )
    large_files = paths_where(lambda item: item["size"] >= large_threshold)

    return {
        "summary": {
            "root": str(root),
            "files_seen": visited,
            "files_recorded": len(files),
            "truncated": truncated,
            "max_files": max_files,
        },
        "ignored_dirs": sorted(ignored),
        "recommended_files": sorted(set(recommended)),
        "skill_candidates": sorted(set(skill_candidates)),
        "dependency_files": sorted(set(dependency_files)),
        "scripts": sorted(set(scripts)),
        "large_files": sorted(set(large_files)),
        "files": sorted(by_path.values(), key=lambda item: item["path"]),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Build a context-safe repository inventory")
    parser.add_argument("--repo", required=True, help="Path to a local repository")
    parser.add_argument("--output", help="Write JSON to this path")
    parser.add_argument("--max-files", type=int, default=2000)
    parser.add_argument("--max-hash-bytes", type=int, default=512_000)
    parser.add_argument("--large-threshold", type=int, default=1_000_000)
    args = parser.parse_args()

    root = Path(args.repo).expanduser().resolve()
    if not root.exists() or not root.is_dir():
        raise SystemExit(f"repo is not a directory: {root}")

    result = collect(root, args.max_files, args.max_hash_bytes, args.large_threshold)
    text = json.dumps(result, ensure_ascii=False, indent=2)
    if args.output:
        Path(args.output).write_text(text + "\n", encoding="utf-8")
    print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

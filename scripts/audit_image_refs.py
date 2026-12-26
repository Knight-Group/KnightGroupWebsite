#!/usr/bin/env python3
"""Fail if any HTML references image files missing on disk."""

from __future__ import annotations

import os
import re
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[1]
SRC_RE = re.compile(r'src="([^"]+)"', re.I)
SKIP_PREFIXES = ("http://", "https://", "//", "data:", "tel:", "mailto:", "#")
SKIP_PARTS = frozenset({"node_modules", "scripts", ".git", ".venv"})


def normalize_src(src: str) -> str | None:
    raw = src.split("?")[0].strip()
    if not raw or raw.startswith(SKIP_PREFIXES):
        return None
    rel = unquote(raw.lstrip("/"))
    while rel.startswith("../"):
        rel = rel[3:]
    if rel.lower().startswith("galleryimages/"):
        rel = "GalleryImages/" + rel.split("/", 1)[1]
    if rel.lower().startswith("images/"):
        rel = "Images/" + rel.split("/", 1)[1]
    if not (rel.startswith("GalleryImages/") or rel.startswith("Images/")):
        return None
    return rel


def exists_exact_case(
    root: Path,
    rel_path: str,
    dir_cache: dict[Path, set[str]] | None = None,
) -> bool:
    parts = [part for part in rel_path.replace("\\", "/").split("/") if part]
    if not parts or any(part in {".", ".."} for part in parts):
        return False
    current = root
    for part in parts:
        if dir_cache is not None and current in dir_cache:
            entries = dir_cache[current]
        else:
            try:
                entries = set(os.listdir(current))
            except OSError:
                entries = set()
            if dir_cache is not None:
                dir_cache[current] = entries
        if part not in entries:
            return False
        current = current / part
    try:
        resolved_root = root.resolve()
        resolved_target = current.resolve()
    except OSError:
        return False
    return resolved_target.is_relative_to(resolved_root) and current.is_file()


def main() -> int:
    missing: list[tuple[str, str]] = []
    dir_cache: dict[Path, set[str]] = {}
    for html in sorted(ROOT.rglob("*.html")):
        rel_html = html.relative_to(ROOT)
        if any(part in SKIP_PARTS for part in rel_html.parts):
            continue
        text = html.read_text(encoding="utf-8", errors="ignore")
        for match in SRC_RE.finditer(text):
            rel = normalize_src(match.group(1))
            if not rel:
                continue
            if not exists_exact_case(ROOT, rel, dir_cache):
                missing.append((rel_html.as_posix(), rel))

    if missing:
        print(f"Missing image refs: {len(missing)}")
        seen: set[str] = set()
        for path, rel in missing:
            key = rel
            if key in seen:
                continue
            seen.add(key)
            print(f"  {rel}")
            for path, rel2 in missing:
                if rel2 == rel:
                    print(f"    <- {path}")
        return 1

    print("Missing image refs: 0")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""Audit title and meta description lengths across HTML pages."""

from __future__ import annotations

import argparse
from html import unescape
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKIP_PARTS = {"scripts", "legacy", "Chess-Game-main", "admin", "node_modules", ".git", ".venv"}
SKIP_REL_PREFIXES = (("seo", "geo-proof"),)
SKIP_FILES = {
    "page-template.html",
    "404.html",
    "footer.html",
    "header.html",
    "head-gtm.html",
    "socialCards.html",
    "index.html",
    "handcraftedfurniture&resins.html",
    "programming&databases.html",
}
TITLE_MAX = 60
DESC_MIN = 120
DESC_MAX = 159
BAD_DESC_PATTERNS = [
    re.compile(r"Memphis,\s*TN", re.I),
    re.compile(r"colorado-", re.I),
    re.compile(r"Quality home\s*\.", re.I),
    re.compile(r"in Clear\.", re.I),
    re.compile(r"â€", re.I),
    re.compile(r"ï¿½"),
    re.compile(r"\ufffd"),
]


def should_skip(rel_path: Path) -> bool:
    if rel_path.name in SKIP_FILES:
        return True
    parts = rel_path.parts
    if any(part in SKIP_PARTS for part in parts):
        return True
    if any(parts[: len(prefix)] == prefix for prefix in SKIP_REL_PREFIXES):
        return True
    return False


def audit_meta_lengths(root: Path = ROOT) -> dict[str, object]:
    audited_pages = 0
    title_long: list[tuple[str, int]] = []
    desc_short: list[tuple[str, int]] = []
    desc_long: list[tuple[str, int]] = []
    desc_bad: list[tuple[str, str]] = []
    missing_desc: list[str] = []

    for path in sorted(root.rglob("*.html")):
        rel_path = path.relative_to(root)
        if should_skip(rel_path):
            continue
        audited_pages += 1
        content = path.read_text(encoding="utf-8", errors="ignore")
        rel = rel_path.as_posix()

        title_match = re.search(r"<title>([^<]+)</title>", content, re.I)
        if title_match:
            title = unescape(title_match.group(1).strip())
            if len(title) > TITLE_MAX:
                title_long.append((rel, len(title)))

        desc_match = re.search(r'<meta name="description" content="([^"]*)"', content, re.I)
        if not desc_match:
            missing_desc.append(rel)
            continue
        desc = desc_match.group(1)
        desc_len = len(desc)
        if desc_len < DESC_MIN:
            desc_short.append((rel, desc_len))
        if desc_len > DESC_MAX:
            desc_long.append((rel, desc_len))
        for pattern in BAD_DESC_PATTERNS:
            if pattern.search(desc):
                desc_bad.append((rel, pattern.pattern))
                break

    return {
        "audited_pages": audited_pages,
        "title_long": title_long,
        "desc_short": desc_short,
        "desc_long": desc_long,
        "desc_bad": desc_bad,
        "missing_desc": missing_desc,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Audit HTML title and meta description lengths.")
    parser.add_argument("--quiet", action="store_true", help="Only print output when issues are found.")
    args = parser.parse_args(argv)

    result = audit_meta_lengths(ROOT)
    audited_pages = result["audited_pages"]
    title_long = result["title_long"]
    desc_short = result["desc_short"]
    desc_long = result["desc_long"]
    desc_bad = result["desc_bad"]
    missing_desc = result["missing_desc"]

    if audited_pages == 0:
        print(f"ERROR: No HTML pages audited under {ROOT}", file=sys.stderr)
        return 1

    issues = len(title_long) + len(desc_short) + len(desc_long) + len(missing_desc) + len(desc_bad)
    if issues or not args.quiet:
        print(f"audited HTML pages: {audited_pages}")
        print(f"title > {TITLE_MAX}: {len(title_long)}")
        for rel, n in title_long[:15]:
            print(f"  {n:3d} {rel}")
        print(f"description missing: {len(missing_desc)}")
        for rel in missing_desc[:15]:
            print(f"  {rel}")
        print(f"description < {DESC_MIN}: {len(desc_short)}")
        for rel, n in desc_short[:15]:
            print(f"  {n:3d} {rel}")
        print(f"description > {DESC_MAX}: {len(desc_long)}")
        for rel, n in desc_long[:15]:
            print(f"  {n:3d} {rel}")
        print(f"description quality defects: {len(desc_bad)}")
        for rel, pat in desc_bad[:15]:
            print(f"  {rel}  ({pat})")

    return 1 if issues else 0


if __name__ == "__main__":
    raise SystemExit(main())

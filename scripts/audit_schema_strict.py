#!/usr/bin/env python3
"""Stricter JSON-LD checks aligned with common crawler validators."""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKIP_PARTS = {
    "scripts",
    "legacy",
    "admin",
    "node_modules",
    ".venv",
    "seo",
    "Chess-Game-main",
    "page-template.html",
}


def walk_nodes(data: object, nodes: list[dict]) -> None:
    if isinstance(data, dict):
        if "@graph" in data and isinstance(data["@graph"], list):
            for item in data["@graph"]:
                walk_nodes(item, nodes)
            return
        nodes.append(data)
        for value in data.values():
            walk_nodes(value, nodes)
    elif isinstance(data, list):
        for item in data:
            walk_nodes(item, nodes)


def is_entity_definition(node: dict) -> bool:
    """Return True for actual entity definitions, False for bare {"@id": "..."} reference stubs."""
    return "@type" in node or len(node) > 1


def _node_types(node: dict) -> set[str]:
    raw = node.get("@type")
    if isinstance(raw, list):
        return {item for item in raw if isinstance(item, str)}
    if isinstance(raw, str):
        return {raw}
    return set()


def audit_html_tree(root: Path = ROOT) -> tuple[int, dict[str, list[str]]]:
    audited = 0
    issues_by_page: dict[str, list[str]] = {}
    for path in sorted(root.rglob("*.html")):
        rel_path = path.relative_to(root)
        if any(part in SKIP_PARTS for part in rel_path.parts):
            continue
        audited += 1
        rel = rel_path.as_posix()
        html = path.read_text(encoding="utf-8", errors="ignore")
        blocks = re.findall(
            r'<script type="application/ld\+json">\s*(.*?)\s*</script>',
            html,
            flags=re.S | re.I,
        )
        page_issues: list[str] = []
        ids_seen: dict[str, int] = {}
        for index, block in enumerate(blocks):
            try:
                data = json.loads(block)
            except json.JSONDecodeError as exc:
                page_issues.append(f"invalid JSON block {index + 1}: {exc}")
                continue
            if ".html" in block:
                page_issues.append("schema contains .html in URL")
            nodes: list[dict] = []
            walk_nodes(data, nodes)
            for node in nodes:
                node_id = node.get("@id")
                if isinstance(node_id, str) and is_entity_definition(node):
                    ids_seen[node_id] = ids_seen.get(node_id, 0) + 1
                node_types = _node_types(node)
                if "FAQPage" in node_types:
                    entities = node.get("mainEntity")
                    if not entities:
                        page_issues.append("FAQPage missing mainEntity")
                if "Service" in node_types:
                    if not node.get("name"):
                        page_issues.append("Service missing name")
                    image = node.get("image")
                    if not image:
                        page_issues.append("Service missing image")
                if "ImageObject" in node_types and not node.get("url") and not node.get("contentUrl"):
                    page_issues.append("ImageObject missing url/contentUrl")
        dupes = [node_id for node_id, count in ids_seen.items() if count > 1]
        if dupes:
            page_issues.append(f"duplicate @id values: {', '.join(dupes[:3])}")
        if page_issues:
            issues_by_page[rel] = page_issues
    return audited, issues_by_page


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run strict JSON-LD schema checks across HTML pages.")
    parser.add_argument(
        "--quiet",
        action="store_true",
        help="Suppress success summary output when no issues are found.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    audited, issues_by_page = audit_html_tree(ROOT)
    if audited == 0:
        print(f"ERROR: no HTML pages audited under {ROOT}")
        return 1
    for rel, page_issues in issues_by_page.items():
        print(f"SCHEMA {rel}")
        for issue in page_issues:
            print(f"  - {issue}")
    if not issues_by_page:
        if not args.quiet:
            print(f"Strict schema audit passed ({audited} HTML pages checked).")
        return 0
    return 1


if __name__ == "__main__":
    raise SystemExit(main())

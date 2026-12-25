#!/usr/bin/env python3
"""Validate Knight Group JSON-LD coverage on local HTML files."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from io_guards import atomic_write_json  # noqa: E402
from schema_graph import FAQ_SCHEMA_SLUGS, canonical_slug_for_rel_path  # noqa: E402

ROOT = SCRIPT_DIR.parent
MANIFEST = ROOT / "seo" / "page-manifest.json"

BASE_REQUIREMENTS = {
    "Organization",
    "HomeAndConstructionBusiness",
    "WebSite",
    "WebPage",
    "BreadcrumbList",
}

CORE_REQUIREMENTS: dict[str, set[str]] = {
    "index.html": BASE_REQUIREMENTS | {"ContactPoint", "Person"},
    "services.html": BASE_REQUIREMENTS | {"ItemList"},
    "pricing.html": BASE_REQUIREMENTS | {"OfferCatalog"},
    "booking.html": BASE_REQUIREMENTS | {"ContactPage", "ReserveAction", "Service"},
    "contact.html": BASE_REQUIREMENTS | {"ContactPage", "CommunicateAction"},
    "about.html": BASE_REQUIREMENTS | {"Person", "AboutPage"},
    "galleries.html": BASE_REQUIREMENTS | {"ImageGallery", "ImageObject", "ItemList"},
    "service-areas.html": BASE_REQUIREMENTS | {"Service"},
    "home-watch-pinellas.html": BASE_REQUIREMENTS | {"Service", "ImageObject", "OfferCatalog", "FAQPage"},
    "home-watch-pricing.html": BASE_REQUIREMENTS | {"Service", "ImageObject", "OfferCatalog", "FAQPage"},
    "home-watch-checklist.html": BASE_REQUIREMENTS | {"Service", "ImageObject", "Article", "FAQPage"},
    "home-watch-sample-report.html": BASE_REQUIREMENTS | {"Service", "ImageObject", "FAQPage"},
    "florida-snowbird-departure-checklist.html": BASE_REQUIREMENTS | {"ImageObject", "HowTo", "Article", "FAQPage"},
    "join.html": BASE_REQUIREMENTS | {"FAQPage"},
}

# Local-service and geo pages keep visible HTML FAQs, while FAQPage JSON-LD is
# emitted only for the explicit FAQ_SCHEMA_SLUGS allowlist in schema_graph.py.
GEO_REQUIREMENTS = BASE_REQUIREMENTS | {"Service", "ImageObject"}
SERVICE_REQUIREMENTS = BASE_REQUIREMENTS | {"Service", "ImageObject"}
NICHE_REQUIREMENTS = BASE_REQUIREMENTS | {"Service", "ImageObject"}
TRUST_REQUIREMENTS = BASE_REQUIREMENTS | {"Service", "ImageObject"}
POLICY_REQUIREMENTS = BASE_REQUIREMENTS


def with_faq_requirement(rel_path: str, required: set[str]) -> set[str]:
    """Require FAQPage on every page present in schema_graph.FAQ_SCHEMA_SLUGS."""
    if canonical_slug_for_rel_path(rel_path) in FAQ_SCHEMA_SLUGS:
        return set(required) | {"FAQPage"}
    return set(required)


def load_types(path: Path) -> tuple[set[str], list[str]]:
    html = path.read_text(encoding="utf-8")
    issues: list[str] = []
    types: set[str] = set()
    blocks = re.findall(
        r'<script type="application/ld\+json">\s*(.*?)\s*</script>',
        html,
        flags=re.S | re.I,
    )
    if not blocks:
        issues.append("missing JSON-LD block")
        return types, issues
    if len(blocks) > 1:
        issues.append(f"multiple JSON-LD blocks ({len(blocks)})")

    for index, block in enumerate(blocks):
        try:
            data = json.loads(block)
        except json.JSONDecodeError as exc:
            issues.append(f"invalid JSON-LD block #{index + 1}: {exc}")
            continue
        if ".html" in block:
            issues.append("schema URL contains .html")
        nodes = data.get("@graph", [data])
        if not isinstance(nodes, list):
            nodes = [nodes]
        for node in nodes:
            if not isinstance(node, dict):
                continue
            node_type = node.get("@type")
            if isinstance(node_type, list):
                types.update(node_type)
            elif node_type:
                types.add(node_type)
            type_list = node_type if isinstance(node_type, list) else [node_type]
            if any(t in {"ContactPage", "AboutPage", "CollectionPage"} for t in type_list):
                types.add("WebPage")
            action = node.get("potentialAction")
            if isinstance(action, dict) and action.get("@type"):
                types.add(action["@type"])
            contact_point = node.get("contactPoint")
            if contact_point:
                if isinstance(contact_point, list):
                    for item in contact_point:
                        if isinstance(item, dict) and item.get("@type"):
                            types.add(item["@type"])
                elif isinstance(contact_point, dict) and contact_point.get("@type"):
                    types.add(contact_point["@type"])

    return types, issues


def requirements_for(rel_path: str) -> set[str]:
    if rel_path in CORE_REQUIREMENTS:
        base = CORE_REQUIREMENTS[rel_path]
    elif rel_path.startswith("PolicyPages/"):
        base = POLICY_REQUIREMENTS
    elif rel_path.startswith("Services/"):
        base = SERVICE_REQUIREMENTS
    elif rel_path.startswith("pricing-"):
        base = BASE_REQUIREMENTS | {"OfferCatalog"}
    elif rel_path.startswith("gallery/"):
        base = BASE_REQUIREMENTS | {"CreativeWork"}
    elif (
        rel_path.endswith("-handyman.html")
        or "-repair" in rel_path
        or "-adjustment" in rel_path
        or "-painting" in rel_path
    ):
        base = GEO_REQUIREMENTS
    else:
        base = TRUST_REQUIREMENTS
    return with_faq_requirement(rel_path, base)


def collect_targets() -> list[tuple[str, set[str]]]:
    targets: list[tuple[str, set[str]]] = []
    for rel_path, required in CORE_REQUIREMENTS.items():
        targets.append((rel_path, with_faq_requirement(rel_path, required)))
    for path in sorted((ROOT / "PolicyPages").glob("*.html")):
        rel_path = f"PolicyPages/{path.name}"
        targets.append((rel_path, with_faq_requirement(rel_path, POLICY_REQUIREMENTS)))
    for path in sorted((ROOT / "Services").glob("*.html")):
        if path.name in {"index.html", "programming&databases.html", "handcraftedfurniture&resins.html"}:
            continue
        rel_path = f"Services/{path.name}"
        targets.append((rel_path, with_faq_requirement(rel_path, SERVICE_REQUIREMENTS)))
    if not MANIFEST.is_file():
        raise RuntimeError(f"Missing required page manifest: {MANIFEST}")
    try:
        manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise RuntimeError(f"Invalid JSON in page manifest {MANIFEST}: {exc}") from exc
    pages = manifest.get("pages") if isinstance(manifest, dict) else None
    if not isinstance(pages, list) or not pages:
        raise RuntimeError(f"Invalid or empty page manifest: {MANIFEST}")
    for entry in pages:
        if not isinstance(entry, dict) or not entry.get("path"):
            raise RuntimeError(f"Malformed manifest entry in {MANIFEST}: {entry!r}")
        rel_path = entry["path"]
        page_type = entry.get("pageType", "")
        if page_type in {"city", "county", "city-service"}:
            targets.append((rel_path, with_faq_requirement(rel_path, GEO_REQUIREMENTS)))
        elif page_type == "niche-service":
            targets.append((rel_path, with_faq_requirement(rel_path, NICHE_REQUIREMENTS)))
        elif page_type == "pricing-niche":
            targets.append((rel_path, with_faq_requirement(rel_path, BASE_REQUIREMENTS | {"OfferCatalog"})))
        elif page_type == "gallery-project":
            targets.append((rel_path, with_faq_requirement(rel_path, BASE_REQUIREMENTS | {"CreativeWork"})))
        elif page_type == "trust-guide":
            targets.append((rel_path, with_faq_requirement(rel_path, TRUST_REQUIREMENTS)))
    return targets


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Validate Knight Group JSON-LD coverage on local HTML files.")
    parser.add_argument(
        "--check",
        action="store_true",
        help="Run read-only verification without writing seo/schema-verification-report.json.",
    )
    parser.add_argument(
        "--quiet",
        action="store_true",
        help="Only print failures and the final summary.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    try:
        targets = collect_targets()
    except RuntimeError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    failures = 0
    report: list[dict[str, object]] = []
    seen: set[str] = set()

    for rel_path, required in targets:
        if rel_path in seen:
            continue
        seen.add(rel_path)
        path = ROOT / rel_path
        if not path.exists():
            print(f"FAIL {rel_path}: file missing")
            failures += 1
            report.append({"page": rel_path, "status": "fail", "types": [], "issues": ["file missing"]})
            continue
        types, issues = load_types(path)
        missing = sorted(required - types)
        if issues or missing:
            failures += 1
            print(f"FAIL {rel_path}")
            for issue in issues:
                print(f"  - {issue}")
            if missing:
                print(f"  - missing types: {', '.join(missing)}")
            report.append(
                {
                    "page": rel_path,
                    "status": "fail",
                    "types": sorted(types),
                    "issues": issues + ([f"missing types: {', '.join(missing)}"] if missing else []),
                }
            )
        else:
            if not args.quiet:
                print(f"OK   {rel_path}")
            report.append({"page": rel_path, "status": "ok", "types": sorted(types), "issues": []})

    print(f"\nChecked {len(seen)} pages. Failures: {failures}")
    if not args.check:
        report_path = ROOT / "seo" / "schema-verification-report.json"
        atomic_write_json(
            report_path,
            {"pages": report, "failed": failures, "checked": len(seen)},
            indent=2,
            trailing_newline=False,
        )
        print(f"Report written to {report_path.relative_to(ROOT)}")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())

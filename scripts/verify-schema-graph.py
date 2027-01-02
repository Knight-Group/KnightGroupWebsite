#!/usr/bin/env python3
"""Validate Knight Group JSON-LD coverage on local HTML files."""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path
from urllib.parse import unquote, urlparse

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from io_guards import atomic_write_json  # noqa: E402
from schema_graph import FAQ_SCHEMA_SLUGS, canonical_slug_for_rel_path  # noqa: E402

ROOT = SCRIPT_DIR.parent
MANIFEST = ROOT / "seo" / "page-manifest.json"
SITE_HOSTS: frozenset[str] = frozenset({"www.knightgroup.com", "knightgroup.com"})
IMAGE_URL_KEYS: frozenset[str] = frozenset({"image", "logo", "contentUrl", "thumbnailUrl"})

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
    "ballpark-estimator.html": BASE_REQUIREMENTS | {"OfferCatalog"},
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


def _site_hosts(root: Path) -> frozenset[str]:
    hosts = set(SITE_HOSTS)
    cname = root / "CNAME"
    if cname.is_file():
        domain = cname.read_text(encoding="utf-8", errors="ignore").strip().lower().rstrip(".")
        if domain:
            bare = domain[4:] if domain.startswith("www.") else domain
            hosts.add(bare)
            hosts.add(f"www.{bare}")
    return frozenset(hosts)


def _exists_exact_case(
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


def extract_schema_image_urls(data: object) -> list[str]:
    """Collect deduplicated image URL strings from any JSON-LD object or @graph."""
    urls: list[str] = []
    seen: set[str] = set()

    def record(value: object) -> None:
        if isinstance(value, str):
            stripped = value.strip()
            if stripped and stripped not in seen:
                seen.add(stripped)
                urls.append(stripped)

    def walk(obj: object) -> None:
        if isinstance(obj, dict):
            node_type = obj.get("@type")
            type_list = (
                node_type
                if isinstance(node_type, list)
                else ([node_type] if isinstance(node_type, str) else [])
            )
            if "ImageObject" in type_list:
                record(obj.get("url"))
                record(obj.get("contentUrl"))
            for key in IMAGE_URL_KEYS:
                val = obj.get(key)
                if isinstance(val, str):
                    record(val)
                elif isinstance(val, list):
                    for item in val:
                        if isinstance(item, str):
                            record(item)
                        elif isinstance(item, dict):
                            record(item.get("url"))
                            record(item.get("contentUrl"))
                elif isinstance(val, dict):
                    record(val.get("url"))
                    record(val.get("contentUrl"))
            for val in obj.values():
                if isinstance(val, (dict, list)):
                    walk(val)
        elif isinstance(obj, list):
            for item in obj:
                if isinstance(item, (dict, list)):
                    walk(item)

    walk(data)
    return urls


def validate_schema_image_url(
    raw_url: str,
    *,
    root: Path | None = None,
    site_hosts: frozenset[str] | None = None,
    dir_cache: dict[Path, set[str]] | None = None,
) -> str | None:
    """Return an error string if a same-origin or relative JSON-LD image asset is missing."""
    check_root = root if root is not None else ROOT
    hosts = site_hosts if site_hosts is not None else _site_hosts(check_root)
    raw = raw_url.strip()
    if any(ch.isspace() for ch in raw):
        return f"unencoded whitespace in JSON-LD image URL: {raw}"
    parsed = urlparse(raw)

    if parsed.scheme in {"http", "https"}:
        host = (parsed.hostname or "").lower()
        if host not in hosts:
            return None
        decoded = unquote(parsed.path)
        if not decoded or decoded.endswith("/"):
            return f"invalid JSON-LD image URL (missing file path): {raw}"
        rel = decoded.lstrip("/")
        if ".." in Path(rel).parts:
            return f"invalid JSON-LD image URL (path traversal): {raw}"
        if not _exists_exact_case(check_root, rel, dir_cache):
            return f"missing JSON-LD image asset: {raw} (expected {rel})"
        return None

    if parsed.scheme == "" and not raw.startswith("//"):
        decoded = unquote(parsed.path)
        rel = decoded.lstrip("/")
        if not rel or rel.endswith("/"):
            return f"invalid JSON-LD image URL (missing file path): {raw}"
        if ".." in Path(rel).parts:
            return f"invalid JSON-LD image URL (path traversal): {raw}"
        if not _exists_exact_case(check_root, rel, dir_cache):
            return f"missing JSON-LD image asset: {raw} (expected {rel})"
        return None

    return None


def verify_service_catalog_images(
    *,
    root: Path | None = None,
    dir_cache: dict[Path, set[str]] | None = None,
) -> list[str]:
    """Validate that every entry in seo/service-catalog.json resolves to a real image file."""
    check_root = root if root is not None else ROOT
    catalog_path = check_root / "seo" / "service-catalog.json"
    if not catalog_path.is_file():
        return []
    try:
        catalog = json.loads(catalog_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        return [f"invalid JSON in seo/service-catalog.json: {exc}"]
    services = catalog.get("services") if isinstance(catalog, dict) else None
    if not isinstance(services, list) or not services:
        return ["seo/service-catalog.json missing non-empty services list"]

    issues: list[str] = []
    for item in services:
        if not isinstance(item, dict):
            issues.append(f"malformed service entry: {item!r}")
            continue
        slug = str(item.get("slug") or "<unknown>").strip() or "<unknown>"
        image = str(item.get("image") or "").strip().replace("\\", "/")
        if not image:
            issues.append(f"service {slug!r} missing image field")
            continue
        rel = image.lstrip("/")
        if not rel.startswith("Images/"):
            rel = f"Images/{rel}"
        if ".." in Path(rel).parts or not _exists_exact_case(check_root, rel, dir_cache):
            issues.append(f"service {slug!r} image missing: {rel}")
    return issues


def load_types(
    path: Path,
    *,
    root: Path | None = None,
    site_hosts: frozenset[str] | None = None,
    dir_cache: dict[Path, set[str]] | None = None,
) -> tuple[set[str], list[str]]:
    html = path.read_text(encoding="utf-8")
    issues: list[str] = []
    types: set[str] = set()
    check_root = root if root is not None else ROOT
    hosts = site_hosts if site_hosts is not None else _site_hosts(check_root)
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
        for img_url in extract_schema_image_urls(data):
            err = validate_schema_image_url(
                img_url,
                root=check_root,
                site_hosts=hosts,
                dir_cache=dir_cache,
            )
            if err and err not in issues:
                issues.append(err)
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
        base = BASE_REQUIREMENTS | {"CreativeWork", "ImageObject"}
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
            targets.append((rel_path, with_faq_requirement(rel_path, BASE_REQUIREMENTS | {"CreativeWork", "ImageObject"})))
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
    dir_cache: dict[Path, set[str]] = {}
    site_hosts = _site_hosts(ROOT)

    catalog_issues = verify_service_catalog_images(root=ROOT, dir_cache=dir_cache)
    if catalog_issues:
        failures += 1
        print("FAIL seo/service-catalog.json")
        for issue in catalog_issues:
            print(f"  - {issue}")
        report.append(
            {
                "page": "seo/service-catalog.json",
                "status": "fail",
                "types": [],
                "issues": catalog_issues,
            }
        )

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
        types, issues = load_types(
            path,
            root=ROOT,
            site_hosts=site_hosts,
            dir_cache=dir_cache,
        )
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

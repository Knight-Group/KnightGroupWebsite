#!/usr/bin/env python3
"""Validate a tracked static site without network access or source mutations."""
from __future__ import annotations

import json
import re
import subprocess
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlparse
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parents[1]
TEXT_SUFFIXES = {".html", ".css", ".js", ".json", ".md", ".txt", ".xml", ".webmanifest"}
IMAGE_SUFFIXES = {".avif", ".gif", ".jpeg", ".jpg", ".png", ".webp"}
BYTECODE_SUFFIXES = {".pyc", ".pyo", ".pyd"}
IMAGE_BUDGET = 3_000_000
SKIP_CANONICAL = {"404.html", "thank-you.html"}
NONPUBLIC_DIRS = {".github", "admin", "docs", "node_modules", "scripts"}
COMPETITOR_MARKERS = (
    "reel construction",
    "specialties:",
    "family based construction",
    "trusted general contractor",
    "memphis, tn",
    "amarillo",
    "washington dc",
)
OWNER_PHRASES = (
    "owner-operated",
    "work directly with the owner",
    "vince knight, owner",
)
COMMERCIAL_24_7 = (
    "around-the-clock",
    "24/7 emergency",
    "available 24/7",
)
COMMERCIAL_SCOPE = (
    "new circuit install",
    "panel upgrade",
    "whole-home rewiring",
    "sewer main replacement",
    "gas line installation",
    "full window unit swaps",
)
REFERRAL_HINTS = (
    "referred",
    "requires a license",
    "requires an electrical",
    "licensed electrician",
    "licensed plumber",
    "do not",
    "does not",
    "not a 24/7",
    "not a 24/7 dispatch",
)
INCOMPLETE_LAST_WORDS = frozenset(
    {
        "a",
        "an",
        "and",
        "are",
        "at",
        "by",
        "customer",
        "for",
        "free",
        "from",
        "in",
        "is",
        "of",
        "or",
        "our",
        "personal",
        "request",
        "the",
        "to",
        "we",
        "with",
        "your",
    }
)
STALE_ELECTRICAL_SERVICE_TYPE = "electrical assessment and licensed-electrician coordination"
BUSINESS_ID = "https://www.knightgroup.com/#business"


def meta_contents(html: str) -> dict[str, list[str]]:
    return {
        "title": re.findall(r"<title>(.*?)</title>", html, flags=re.I | re.S),
        "description": re.findall(r'<meta name="description" content="([^"]*)"', html, flags=re.I),
        "og": re.findall(r'<meta property="og:description" content="([^"]*)"', html, flags=re.I),
        "twitter": re.findall(r'<meta name="twitter:description" content="([^"]*)"', html, flags=re.I),
    }


def looks_like_referral(window: str) -> bool:
    lowered = window.lower()
    return any(hint in lowered for hint in REFERRAL_HINTS)


def last_word(value: str) -> str:
    stripped = re.sub(r"[.!?…]+$", "", value.strip())
    tokens = re.findall(r"[A-Za-z0-9']+", stripped)
    return tokens[-1].lower() if tokens else ""


def is_incomplete_metadata(value: str) -> bool:
    return bool(value and value.strip() and last_word(value) in INCOMPLETE_LAST_WORDS)


def walk_nodes(data: object):
    if isinstance(data, dict):
        yield data
        for value in data.values():
            yield from walk_nodes(value)
    elif isinstance(data, list):
        for item in data:
            yield from walk_nodes(item)


def business_core(node: dict) -> tuple:
    served = node.get("areaServed")
    names: list[str] = []
    if isinstance(served, dict):
        names = [str(served.get("name") or "")]
    elif isinstance(served, list):
        for item in served:
            if isinstance(item, dict):
                names.append(str(item.get("name") or ""))
            else:
                names.append(str(item))
    payments = node.get("paymentAccepted") or []
    return (
        node.get("description"),
        tuple(sorted(name for name in names if name)),
        tuple(sorted(str(item) for item in payments)),
    )


def content_errors(rel: Path, text: str, parser: PageParser) -> list[str]:
    errors: list[str] = []
    if "gallery" in {part.lower() for part in rel.parts}:
        if "&lt;strong" in text or "&lt;a href" in text:
            errors.append(f"{rel}: escaped HTML visible as &lt;strong or &lt;a href")
        return errors

    metas = meta_contents(text)
    is_document = "<html" in text.lower()
    if is_document and rel.name not in SKIP_CANONICAL:
        if not metas["title"] or not str(metas["title"][0]).strip():
            errors.append(f"{rel}: missing title")
        if not metas["description"] or not str(metas["description"][0]).strip():
            errors.append(f"{rel}: missing meta description")

    for kind, values in metas.items():
        if kind == "title":
            continue
        for value in values:
            lowered = value.lower()
            if any(marker in lowered for marker in COMPETITOR_MARKERS):
                errors.append(f"{rel}: {kind} contains competitor or imported business copy")
            if "..." in value:
                errors.append(f"{rel}: {kind} ends with or contains ellipsis truncation")
            if re.search(r"\b\w{1,4}\.\.\.\s*$", value):
                errors.append(f"{rel}: {kind} has mid-word truncation")
            if is_incomplete_metadata(value):
                errors.append(f"{rel}: {kind} ends on an incomplete fragment {last_word(value)!r}")

    if metas["og"] and metas["twitter"]:
        if metas["description"] and metas["og"] and metas["description"][0] != metas["og"][0]:
            if any(marker in metas["og"][0].lower() for marker in COMPETITOR_MARKERS) or "..." in metas["og"][0]:
                errors.append(f"{rel}: og:description does not match intended meta or is contaminated")
        if metas["description"] and metas["twitter"] and metas["description"][0] != metas["twitter"][0]:
            if any(marker in metas["twitter"][0].lower() for marker in COMPETITOR_MARKERS) or "..." in metas["twitter"][0]:
                errors.append(f"{rel}: twitter:description does not match intended meta or is contaminated")

    if "&lt;strong" in text or "&lt;a href" in text:
        errors.append(f"{rel}: escaped HTML visible as &lt;strong or &lt;a href")

    lowered = text.lower()
    for phrase in OWNER_PHRASES:
        if phrase in lowered:
            errors.append(f"{rel}: outdated sole-owner phrase {phrase!r}")

    for phrase in COMMERCIAL_24_7:
        start = 0
        while True:
            idx = lowered.find(phrase, start)
            if idx < 0:
                break
            window = lowered[max(0, idx - 80) : idx + 80]
            if "not a 24/7" not in window and "not a 24/7 dispatch" not in window and "not 24/7" not in window:
                errors.append(f"{rel}: commercial 24/7 or around-the-clock claim")
                break
            start = idx + len(phrase)

    for phrase in COMMERCIAL_SCOPE:
        start = 0
        while True:
            idx = lowered.find(phrase, start)
            if idx < 0:
                break
            window = lowered[max(0, idx - 120) : idx + 140]
            if not looks_like_referral(window):
                errors.append(f"{rel}: commercial regulated-work claim {phrase!r}")
                break
            start = idx + len(phrase)

    schema_blob = "\n".join(parser.schemas)
    schema_lower = schema_blob.lower()
    if '"check"' in schema_lower and "no checks accepted" in lowered:
        errors.append(f"{rel}: schema paymentAccepted includes Check while copy says no checks")
    if '"$75-$200"' in schema_blob or '"$75-$200"' in schema_lower:
        errors.append(f"{rel}: global priceRange $75-$200 is still present")
    if "/#founder" in schema_blob:
        errors.append(f"{rel}: Vince entity still uses #founder instead of #vince-knight")
    if re.search(r'"@type"\s*:\s*"City"[^}]*"North Tampa', schema_blob, flags=re.S):
        errors.append(f"{rel}: North Tampa must not be a Schema.org City — use Tampa/Lutz and prose")
    for marker in COMPETITOR_MARKERS:
        if marker in schema_lower:
            errors.append(f"{rel}: JSON-LD contains competitor or imported business copy")
            break
    if STALE_ELECTRICAL_SERVICE_TYPE in schema_lower:
        errors.append(
            f"{rel}: electrical serviceType still says assessment/coordination while fixture work is advertised"
        )
    for schema in parser.schemas:
        try:
            data = json.loads(schema)
        except json.JSONDecodeError:
            continue
        for node in walk_nodes(data):
            desc = node.get("description")
            if isinstance(desc, str) and is_incomplete_metadata(desc):
                errors.append(
                    f"{rel}: JSON-LD description ends on an incomplete fragment {last_word(desc)!r}"
                )
    return errors


def tracked_files() -> list[Path]:
    result = subprocess.run(
        ["git", "ls-files", "-z"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )
    return [
        ROOT / item.decode("utf-8")
        for item in result.stdout.split(b"\0")
        if item
    ]


def tracked_bytecode_errors(tracked: list[Path], root: Path = ROOT) -> list[str]:
    errors: list[str] = []
    for path in tracked:
        try:
            rel = path.relative_to(root)
        except ValueError:
            rel = path
        parts_lower = {part.lower() for part in rel.parts}
        name_lower = rel.name.lower()
        if (
            "__pycache__" in parts_lower
            or rel.suffix.lower() in BYTECODE_SUFFIXES
            or name_lower.endswith("$py.class")
        ):
            errors.append(
                f"{rel.as_posix()}: tracked Python bytecode artifact must not be committed"
            )
    return errors


class PageParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.canonicals: list[str] = []
        self.refs: list[str] = []
        self.schemas: list[str] = []
        self._schema_parts: list[str] | None = None

    def handle_starttag(self, tag: str, attrs) -> None:
        values = dict(attrs)
        if tag == "link" and "canonical" in (values.get("rel") or "").lower().split():
            if values.get("href"):
                self.canonicals.append(values["href"])
        for key in ("href", "src"):
            if values.get(key):
                self.refs.append(values[key])
        if values.get("srcset"):
            self.refs.extend(
                part.strip().split()[0]
                for part in values["srcset"].split(",")
                if part.strip()
            )
        if tag == "script" and (values.get("type") or "").lower() == "application/ld+json":
            self._schema_parts = []

    def handle_data(self, data: str) -> None:
        if self._schema_parts is not None:
            self._schema_parts.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "script" and self._schema_parts is not None:
            self.schemas.append("".join(self._schema_parts).strip())
            self._schema_parts = None


def normalized_host(value: str) -> str:
    return value.lower().removeprefix("www.")


def local_target(page: Path, ref: str) -> Path | None:
    ref = ref.strip()
    if not ref or ref.startswith(("#", "mailto:", "tel:", "data:", "javascript:")):
        return None
    if any(token in ref for token in ("{{", "}}", "<%", "%>")):
        return None
    parsed = urlparse(ref)
    if parsed.scheme or parsed.netloc:
        return None
    clean = unquote(parsed.path)
    if not clean:
        return None
    target = ROOT / clean.lstrip("/") if clean.startswith("/") else page.parent / clean
    target = target.resolve()
    try:
        target.relative_to(ROOT)
    except ValueError:
        return target
    if clean.endswith("/"):
        return target / "index.html"
    if not target.suffix:
        html_target = target.with_suffix(".html")
        if html_target.exists():
            return html_target
        return target / "index.html"
    return target


def main() -> int:
    scripts_dir = str(ROOT / "scripts")
    if scripts_dir not in sys.path:
        sys.path.insert(0, scripts_dir)
    from schema_graph import business_entity  # noqa: E402

    canonical_business = business_core(business_entity())
    errors: list[str] = []
    tracked = tracked_files()
    errors.extend(tracked_bytecode_errors(tracked))
    domain = (ROOT / "CNAME").read_text(encoding="utf-8").strip()

    sitemap = ROOT / "sitemap.xml"
    locations: list[str] = []
    public_html = {ROOT / "index.html"}
    if not sitemap.exists():
        errors.append("sitemap.xml: missing")
    else:
        try:
            tree = ElementTree.parse(sitemap)
            locations = [
                (node.text or "").strip()
                for node in tree.iter()
                if node.tag.rsplit("}", 1)[-1] == "loc"
            ]
        except ElementTree.ParseError as exc:
            errors.append(f"sitemap.xml: invalid XML ({exc})")
        for location in locations:
            parsed = urlparse(location)
            if normalized_host(parsed.hostname or "") != normalized_host(domain):
                errors.append(f"sitemap.xml: domain mismatch {location}")
                continue
            route = unquote(parsed.path).lstrip("/")
            target = ROOT / ("index.html" if not route else route)
            if route.endswith("/"):
                target = target / "index.html"
            elif not target.suffix:
                target = target.with_suffix(".html")
            if not target.exists():
                errors.append(f"sitemap.xml: missing page for {location}")
            elif target.suffix.lower() == ".html":
                public_html.add(target)

    for path in tracked:
        relative_parts = {part.lower() for part in path.relative_to(ROOT).parts[:-1]}
        if path.suffix.lower() in TEXT_SUFFIXES and not relative_parts.intersection(NONPUBLIC_DIRS):
            try:
                text = path.read_text(encoding="utf-8")
            except UnicodeDecodeError as exc:
                errors.append(f"{path.relative_to(ROOT)}: invalid UTF-8 ({exc})")
                continue
            for marker in ("\ufffd", "â€", "Â·", "Ã©", "Ã¢"):
                if marker in text:
                    errors.append(f"{path.relative_to(ROOT)}: mojibake marker {marker!r}")

    html_files = sorted(path for path in public_html if path.exists())
    referenced_images: set[Path] = set()
    for page in html_files:
        text = page.read_text(encoding="utf-8")
        parser = PageParser()
        parser.feed(text)
        rel = page.relative_to(ROOT)
        is_document = "<html" in text.lower()
        if is_document and page.name not in SKIP_CANONICAL:
            if len(parser.canonicals) != 1:
                errors.append(f"{rel}: expected one canonical, found {len(parser.canonicals)}")
            else:
                canonical = urlparse(parser.canonicals[0])
                if canonical.scheme != "https" or normalized_host(canonical.hostname or "") != normalized_host(domain):
                    errors.append(f"{rel}: canonical does not match CNAME {domain}")
        for index, schema in enumerate(parser.schemas, start=1):
            try:
                data = json.loads(schema)
            except json.JSONDecodeError as exc:
                errors.append(f"{rel}: invalid JSON-LD block {index} ({exc})")
                continue
            for node in walk_nodes(data):
                if node.get("@id") != BUSINESS_ID:
                    continue
                if "areaServed" not in node and "description" not in node:
                    continue
                if business_core(node) != canonical_business:
                    errors.append(
                        f"{rel}: #business description/areaServed/payments differ from the canonical entity"
                    )
        errors.extend(content_errors(rel, text, parser))
        for ref in parser.refs:
            target = local_target(page, ref)
            if target is not None and not target.exists():
                errors.append(f"{rel}: missing local reference {ref}")
            elif target is not None and target.suffix.lower() in IMAGE_SUFFIXES:
                referenced_images.add(target)

    for image in sorted(referenced_images):
        if image.stat().st_size > IMAGE_BUDGET:
            errors.append(
                f"{image.relative_to(ROOT)}: {image.stat().st_size} bytes exceeds {IMAGE_BUDGET}"
            )

    if errors:
        print("\n".join(f"ERROR: {error}" for error in errors))
        print(f"Static-site validation failed with {len(errors)} error(s).")
        return 1
    print(
        f"Validated {len(html_files)} HTML files, sitemap, canonicals, JSON-LD, "
        "internal references, UTF-8 encoding, image budgets, and production-copy assertions."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())

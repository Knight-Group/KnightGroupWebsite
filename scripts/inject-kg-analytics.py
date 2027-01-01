#!/usr/bin/env python3
"""Insert the shared analytics loader and bump includes cache-busters."""

from __future__ import annotations

import re
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from asset_versions import (  # noqa: E402
    ANALYTICS_JS_VERSION,
    INCLUDES_JS_VERSION,
)
from io_guards import atomic_write_text  # noqa: E402

ROOT = SCRIPT_DIR.parent
SKIP_FILES = {"header.html", "footer.html", "head-gtm.html", "socialCards.html"}
SKIP_DIR_NAMES = {
    "node_modules",
    "website-audit",
    "gsc-audit",
    "Chess-Game-main",
    "audit-report",
    "PolicyPages",
    "admin",
    "geo-proof",
}
ANALYTICS_SRC = f"/JS/kg-analytics.min.js?v={ANALYTICS_JS_VERSION}"
ANALYTICS_TAG = f'    <script src="{ANALYTICS_SRC}" defer></script>\n'
NOSCRIPT = (
    '<noscript><iframe src="https://www.googletagmanager.com/ns.html?id=GTM-MNHVDBHG" '
    'height="0" width="0" style="display:none;visibility:hidden" '
    'title="Google Tag Manager"></iframe></noscript>\n'
)
INCLUDES_PAT = re.compile(r"/JS/includes\.min\.js\?v=[^\"']+")
INCLUDES_NEW = f"/JS/includes.min.js?v={INCLUDES_JS_VERSION}"
ANALYTICS_PAT = re.compile(r"/JS/kg-analytics(?:\.min)?\.js(?:\?v=[^\"']*)?")
ANALYTICS_PRESENT_RE = re.compile(r"kg-analytics(?:\.min)?\.js", re.IGNORECASE)
HEAD_CLOSE = re.compile(r"</head>", re.IGNORECASE)
BODY_OPEN = re.compile(r"<body\b[^>]*>", re.IGNORECASE)


def should_skip(path: Path) -> bool:
    if path.name in SKIP_FILES:
        return True
    if path.parent.name == "scripts" and path.name.startswith("legacy"):
        return True
    if path.parent.name == "scripts" and path.name.endswith("-legacy.html"):
        return True
    return any(part in SKIP_DIR_NAMES for part in path.parts)


def inject_analytics(text: str) -> tuple[str, bool]:
    if ANALYTICS_PRESENT_RE.search(text):
        return text, False
    match = HEAD_CLOSE.search(text)
    if not match:
        return text, False
    return text[: match.start()] + ANALYTICS_TAG + text[match.start() :], True


def inject_noscript(text: str) -> tuple[str, bool]:
    if "googletagmanager.com/ns.html" in text:
        return text, False
    match = BODY_OPEN.search(text)
    if not match:
        return text, False
    insert_at = match.end()
    return text[:insert_at] + "\n" + NOSCRIPT + text[insert_at:], True


def main() -> int:
    analytics_added = 0
    noscript_added = 0
    includes_updated = 0
    analytics_bumped = 0
    missing_head = []

    for path in sorted(ROOT.rglob("*.html")):
        if should_skip(path):
            continue
        text = path.read_text(encoding="utf-8")
        original = text

        if not HEAD_CLOSE.search(text):
            missing_head.append(str(path.relative_to(ROOT)))

        text, added_analytics = inject_analytics(text)
        if added_analytics:
            analytics_added += 1

        text, added_noscript = inject_noscript(text)
        if added_noscript:
            noscript_added += 1

        new_text, n = INCLUDES_PAT.subn(INCLUDES_NEW, text)
        if n and new_text != text:
            includes_updated += 1
            text = new_text

        new_text, n = ANALYTICS_PAT.subn(ANALYTICS_SRC, text)
        if n and new_text != text:
            analytics_bumped += 1
            text = new_text

        if text != original:
            atomic_write_text(path, text)

    print(f"kg-analytics injected: {analytics_added}")
    print(f"GTM noscript injected: {noscript_added}")
    print(f"includes version bumped: {includes_updated}")
    print(f"kg-analytics version bumped: {analytics_bumped}")
    if missing_head:
        print("pages without </head>:")
        for item in missing_head:
            print(f"  {item}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

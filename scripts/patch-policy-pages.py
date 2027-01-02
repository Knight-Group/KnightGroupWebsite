#!/usr/bin/env python3
"""Align policy pages with site-wide header/footer includes and dark theme."""

from __future__ import annotations

import re
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from asset_versions import (  # noqa: E402
    ANALYTICS_JS_VERSION,
    HEADER_CSS_VERSION,
    INCLUDES_JS_VERSION,
    REDESIGN_CSS_VERSION,
    REDESIGN_JS_VERSION,
)

ROOT = SCRIPT_DIR.parent
POLICY_DIR = ROOT / "PolicyPages"
INCLUDE_VERSION = INCLUDES_JS_VERSION

HEAD_ASSETS = f"""
    <link rel="stylesheet" href="/CSS/header.min.css?v={HEADER_CSS_VERSION}">
    <link rel="stylesheet" href="/CSS/kg-redesign.min.css?v={REDESIGN_CSS_VERSION}">
    <script src="/JS/kg-redesign.min.js?v={REDESIGN_JS_VERSION}" defer></script>
""".strip()

POLICY_INLINE_STYLE = (
    "<style>"
    ".kg-policy-page .page-hero{color:#fff;padding:clamp(72px,10vw,100px) 0;text-align:center}"
    ".kg-policy-page .page-hero h1{font-family:'Playfair Display',Georgia,serif;font-size:clamp(2rem,4vw,3rem);margin-bottom:16px}"
    ".kg-policy-page .page-hero p{font-size:1.15rem;opacity:.9;max-width:640px;margin:0 auto}"
    ".kg-policy-stack{padding:0 0 clamp(56px,7vw,84px)}"
    "@media (max-width:768px){.kg-policy-page .policy-content,.kg-policy-page .terms-content{margin:0 16px;padding:32px 22px}}"
    "</style>"
)

HEADER_PATTERN = re.compile(
    r'<div id="header-include">.*?</div>\s*(?=<main id="main-content">)',
    re.DOTALL,
)

INLINE_POLICY_STYLE = re.compile(
    r"<style>\*?\{margin:0;padding:0;box-sizing:border-box\}body\{[^<]*policy-content[^<]*</style>",
    re.DOTALL,
)
INLINE_TERMS_STYLE = re.compile(
    r"<style>\*?\{margin:0;padding:0;box-sizing:border-box\}body\{[^<]*terms-content[^<]*</style>",
    re.DOTALL,
)
INLINE_RETURN_STYLE = re.compile(
    r"<style>\*?\{margin:0;padding:0;box-sizing:border-box\}body\{[^<]*return-content[^<]*</style>",
    re.DOTALL,
)
HERO_FX_NOSCRIPT_RE = re.compile(
    r'[ \t]*<noscript>\s*<link\b[^>]*href=(["\'])[^"\']*CSS/hero-fx(?:\.min)?\.css(?:\?[^"\']*)?\1[^>]*>\s*</noscript>[ \t]*\r?\n?',
    re.IGNORECASE,
)
HERO_FX_LINK_RE = re.compile(
    r'[ \t]*<link\b[^>]*href=(["\'])[^"\']*CSS/hero-fx(?:\.min)?\.css(?:\?[^"\']*)?\1[^>]*>[ \t]*\r?\n?',
    re.IGNORECASE,
)
EMPTY_NOSCRIPT_RE = re.compile(
    r"[ \t]*<noscript>\s*</noscript>[ \t]*\r?\n?",
    re.IGNORECASE,
)


def patch_file(path: Path) -> bool:
    text = path.read_text(encoding="utf-8")
    original = text

    text = HEADER_PATTERN.sub('<div id="header-include"></div>\n\n    ', text)

    if '<body class="kg-page kg-policy-page">' not in text:
        text = text.replace("<body>", '<body class="kg-page kg-policy-page">', 1)

    if "header.min.css" not in text:
        text = text.replace("</head>", f"{HEAD_ASSETS}\n</head>", 1)

    for pattern in (INLINE_POLICY_STYLE, INLINE_TERMS_STYLE, INLINE_RETURN_STYLE):
        if pattern.search(text):
            text = pattern.sub(POLICY_INLINE_STYLE, text, count=1)
            break

    if 'class="kg-policy-stack"' not in text:
        text = text.replace(
            '<main id="main-content">',
            '<main id="main-content">\n    <div class="kg-policy-stack">',
            1,
        )
        text = text.replace(
            "\n    </main>",
            "\n    </div>\n    </main>",
            1,
        )

    text = HERO_FX_NOSCRIPT_RE.sub("", text)
    text = HERO_FX_LINK_RE.sub("", text)
    text = EMPTY_NOSCRIPT_RE.sub("", text)

    text = re.sub(
        r'<script src="/JS/includes\.min\.js\?v=[^"]+" defer></script>',
        f'<script src="/JS/includes.min.js?v={INCLUDE_VERSION}" defer></script>',
        text,
        count=1,
    )
    text = re.sub(
        r'src=(["\'])(?:\.\./|/)?JS/kg-redesign(?:\.min)?\.js(?:\?v=[^"\']*)?\1',
        lambda m: f'src={m.group(1)}/JS/kg-redesign.min.js?v={REDESIGN_JS_VERSION}{m.group(1)}',
        text,
    )
    text = re.sub(
        r'src=(["\'])(?:\.\./|/)?JS/kg-analytics(?:\.min)?\.js(?:\?v=[^"\']*)?\1',
        lambda m: f'src={m.group(1)}/JS/kg-analytics.min.js?v={ANALYTICS_JS_VERSION}{m.group(1)}',
        text,
    )

    if text != original:
        path.write_text(text, encoding="utf-8")
        return True
    return False


def main() -> int:
    changed = 0
    for path in sorted(POLICY_DIR.glob("*.html")):
        if patch_file(path):
            print(f"patched {path.relative_to(ROOT)}")
            changed += 1
    print(f"Done. {changed} policy page(s) updated.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

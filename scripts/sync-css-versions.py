#!/usr/bin/env python3
"""Synchronize and verify Knight Group CSS/includes cache-busting versions and inline critical header CSS.

Usage:
    python scripts/sync-css-versions.py          # apply updates idempotently
    python scripts/sync-css-versions.py --check  # exit 0 if in sync, 1 if drift found
"""

from __future__ import annotations

import argparse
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
    NAV_MEGA_JS_VERSION,
    PARTIAL_HTML_VERSION,
    REDESIGN_CSS_VERSION,
    REDESIGN_JS_VERSION,
    TURNSTILE_JS_VERSION,
)
from io_guards import atomic_write_text  # noqa: E402

ROOT = SCRIPT_DIR.parent
NONPUBLIC_DIRS = frozenset({
    ".git",
    ".github",
    "Chess-Game-main",
    "admin",
    "docs",
    "gsc-audit",
    "node_modules",
    "scripts",
})
PARTIAL_HTML_FILES = frozenset({
    "footer.html",
    "head-gtm.html",
    "header.html",
})
AUXILIARY_SYNC_HTML_FILES = ("admin/index.html",)

# Canonical header.min.css inline-critical brand lockup rules (aligned with CSS/header.min.css).
LEGACY_BASE_COMPANY_NAME = (
    '.company-name{color:#efe3de;font-family:"Playfair Display",Georgia,serif;'
    "font-size:1.02rem;font-weight:700;line-height:1.12;letter-spacing:.01em;max-width:190px}"
)
CANONICAL_BASE_COMPANY_NAME = (
    ".company-name{display:inline-flex;flex-direction:column;align-items:flex-start;"
    'color:#efe3de;font-family:"Playfair Display",Georgia,serif;'
    "font-size:1.02rem;font-weight:700;line-height:1.12;letter-spacing:.01em;max-width:none}"
    ".company-name__line{display:block}"
    ".company-name__suffix{display:block;font-size:.68rem;font-weight:600;letter-spacing:.03em;"
    "line-height:1.15;color:rgba(239,227,222,.86);white-space:nowrap}"
)

LEGACY_INDEX_TABLET_LOCKUP = (
    ".logo-section{position:static;transform:none;pointer-events:auto;min-width:0;flex:0 0 auto}"
    ".logo-section img{height:50px}"
    ".logo-section .kg-logo-coin--header .kg-logo-coin__scene{width:50px;height:50px}"
    ".logo-section .kg-logo-coin--header .kg-logo-coin__face img{height:100%;width:100%}"
    ".company-name{display:none}}@media (min-width:1201px)"
)
CANONICAL_INDEX_TABLET_LOCKUP = (
    ".logo-section{position:static;transform:none;pointer-events:auto;min-width:0;flex:0 1 auto;overflow:visible}"
    "#header-include .logo-section{overflow:visible}"
    "#header-include .logo-section .company-name{display:inline-flex;font-size:clamp(.78rem,2.1vw,.92rem);max-width:none;line-height:1.1}"
    "#header-include .logo-section .company-name__suffix{font-size:clamp(.6rem,1.7vw,.68rem);white-space:nowrap}"
    ".logo-section img{height:50px}"
    ".logo-section .kg-logo-coin--header .kg-logo-coin__scene{width:50px;height:50px}"
    ".logo-section .kg-logo-coin--header .kg-logo-coin__face img{height:100%;width:100%}}"
    "@media (max-width:600px){#header-include .header-actions .kg-header-estimate{display:none!important}"
    "#header-include .logo-section .company-name{display:none!important}}@media (min-width:1201px)"
)

LEGACY_SHARED_TABLET_LOCKUP = (
    ".logo-section{position:absolute;left:50%;top:50%;transform:translate(-50%,-50%);pointer-events:none;min-width:0}"
    ".logo-section a,.logo-section picture{pointer-events:auto}"
    ".logo-section img{height:56px}"
    ".company-name{display:none}}@media (min-width:1201px)"
)
CANONICAL_SHARED_TABLET_LOCKUP = (
    ".logo-section{position:static;transform:none;pointer-events:auto;min-width:0;flex:0 1 auto;overflow:visible}"
    "#header-include .logo-section{overflow:visible}"
    "#header-include .logo-section .company-name{display:inline-flex;font-size:clamp(.78rem,2.1vw,.92rem);max-width:none;line-height:1.1}"
    "#header-include .logo-section .company-name__suffix{font-size:clamp(.6rem,1.7vw,.68rem);white-space:nowrap}"
    ".logo-section img{height:50px}"
    ".logo-section .kg-logo-coin--header .kg-logo-coin__scene{width:50px;height:50px}}"
    "@media (max-width:600px){#header-include .header-actions .kg-header-estimate{display:none!important}"
    "#header-include .logo-section .company-name{display:none!important}}@media (min-width:1201px)"
)

HEADER_CSS_HREF_RE = re.compile(
    r'href=(["\'])(?:\.\./|/)?CSS/header\.min\.css(?:\?v=[^"\']*)?\1',
    re.IGNORECASE,
)
REDESIGN_CSS_HREF_RE = re.compile(
    r'href=(["\'])(?:\.\./|/)?CSS/kg-redesign(?:\.min)?\.css(?:\?v=[^"\']*)?\1',
    re.IGNORECASE,
)
INCLUDES_JS_SRC_RE = re.compile(
    r'src=(["\'])(?:\.\./|/)?JS/includes\.min\.js(?:\?v=[^"\']*)?\1',
    re.IGNORECASE,
)
ANALYTICS_JS_SRC_RE = re.compile(
    r'src=(["\'])(?:\.\./|/)?JS/kg-analytics(?:\.min)?\.js(?:\?v=[^"\']*)?\1',
    re.IGNORECASE,
)
SITE_CONFIG_JS_SRC_RE = re.compile(
    r'src=(["\'])(?:\.\./|/)?JS/kg-site-config\.js(?:\?v=[^"\']*)?\1',
    re.IGNORECASE,
)
FORM_GUARD_JS_SRC_RE = re.compile(
    r'src=(["\'])(?:\.\./|/)?JS/kg-form-guard\.js(?:\?v=[^"\']*)?\1',
    re.IGNORECASE,
)
NAV_MEGA_JS_SRC_RE = re.compile(
    r'src=(["\'])(?:\.\./|/)?JS/kg-nav-mega\.js(?:\?v=[^"\']*)?\1',
    re.IGNORECASE,
)
CANONICAL_REDIRECT_JS_SRC_RE = re.compile(
    r'src=(["\'])(?:\.\./|/)?JS/canonical-redirect\.js(?:\?v=[^"\']*)?\1',
    re.IGNORECASE,
)
RELATIVE_IMAGES_ATTR_RE = re.compile(
    r'(\b(?:href|src|srcset|imagesrcset)\s*=\s*)(["\'])([^"\']*\.\./Images/[^"\']*)\2',
    re.IGNORECASE,
)
RELATIVE_IMAGES_PREFIX_RE = re.compile(r'(?:\.\./)+Images/', re.IGNORECASE)
RELATIVE_CSS_ASSET_URL_RE = re.compile(
    r"""url\(\s*(?P<quote>['"]?)(?:\.\./)*(?P<dir>(?:Images|GalleryImages)/)(?P<rest>[^)'"]+?)(?P=quote)\s*\)""",
    re.IGNORECASE,
)
INLINE_STYLE_ATTR_RE = re.compile(
    r'(\bstyle\s*=\s*)(["\'])(.*?)\2',
    re.DOTALL | re.IGNORECASE,
)
PRECONNECT_FONTS_GAPI_RE = re.compile(
    r"""<link\b[^>]*\brel=(["'])preconnect\1[^>]*\bhref=(["'])https://fonts\.googleapis\.com/?\2[^>]*>|<link\b[^>]*\bhref=(["'])https://fonts\.googleapis\.com/?\3[^>]*\brel=(["'])preconnect\4[^>]*>""",
    re.IGNORECASE,
)
PRECONNECT_FONTS_GSTATIC_RE = re.compile(
    r"""<link\b[^>]*\brel=(["'])preconnect\1[^>]*\bhref=(["'])https://fonts\.gstatic\.com/?\2[^>]*>|<link\b[^>]*\bhref=(["'])https://fonts\.gstatic\.com/?\3[^>]*\brel=(["'])preconnect\4[^>]*>""",
    re.IGNORECASE,
)
INLINE_PARTIAL_CACHE_SCRIPT_RE = re.compile(
    r"(<script\b[^>]*>)(.*?__kgPartialCache.*?)(</script>)",
    re.DOTALL | re.IGNORECASE,
)
INLINE_PARTIAL_VERSION_RE = re.compile(
    r"(\b(?:var|const|let)\s+(?:v|version)\s*=\s*)(['\"])([^'\"]+)\2",
)
LITERAL_PARTIAL_URL_VERSION_RE = re.compile(
    r"/(?:header|footer)\.html\?v=([A-Za-z0-9._-]+)",
    re.IGNORECASE,
)
HEADER_PRELOAD_LINK_RE = re.compile(
    r'<link\b[^>]*\bhref=(["\'])[^"\']*header\.html(?:\?[^"\']*)?\1[^>]*>',
    re.IGNORECASE,
)
META_REFRESH_RE = re.compile(
    r'<meta\b[^>]*\bhttp-equiv=(["\'])refresh\1[^>]*>',
    re.IGNORECASE,
)
HERO_FX_REF_RE = re.compile(r'CSS/hero-fx(?:\.min)?\.css', re.IGNORECASE)
EMPTY_NOSCRIPT_RE = re.compile(r'<noscript\b[^>]*>\s*</noscript>', re.IGNORECASE | re.DOTALL)
ASSET_URL_ATTR_RE = re.compile(
    r'\b(?P<attr>href|src|srcset|imagesrcset)\s*=\s*(["\'])(?P<val>[^"\']*)\2',
    re.IGNORECASE,
)
ASSET_DIR_RE = re.compile(r'(?:^|/)((?:GalleryImages|Images)/)', re.IGNORECASE)
SRCSET_DESCRIPTOR_RE = re.compile(r'\s+\d+(?:\.\d+)?[wx]$', re.IGNORECASE)
HEADER_INCLUDE_DIV_RE = re.compile(r'<div\b[^>]*\bid=(["\'])header-include\1', re.IGNORECASE)
HEADER_INCLUDE_NONEMPTY_RE = re.compile(
    r'<div\b[^>]*\bid=(["\'])header-include\1[^>]*>(?P<inner>.*?)</div>',
    re.IGNORECASE | re.DOTALL,
)
LEGACY_STYLE_CSS_HREF_RE = re.compile(
    r'href=(["\'])(?:\.\./|/)?CSS/style\.css(?:\?[^"\']*)?\1',
    re.IGNORECASE,
)
LEGACY_X_HANDLE_RE = re.compile(
    r'(?:https?://(?:www\.)?(?:x|twitter)\.com/|@)KnightGroupSvcs\b',
    re.IGNORECASE,
)
TURNSTILE_FORM_RE = re.compile(r'(?:data-kg-guard\b|kg-contact-turnstile)', re.IGNORECASE)
REDESIGN_JS_SRC_RE = re.compile(
    r'src=(["\'])(?:\.\./|/)?JS/kg-redesign(?:\.min)?\.js(?:\?v=[^"\']*)?\1',
    re.IGNORECASE,
)
CANONICAL_REDESIGN_JS_SRC_RE = re.compile(
    r'src=(["\'])/JS/kg-redesign\.min\.js(?:\?v=[^"\']*)?\1',
    re.IGNORECASE,
)
STYLE_BLOCK_RE = re.compile(r"(<style[^>]*>)(.*?)(</style>)", re.DOTALL | re.IGNORECASE)


def iter_public_html_files(root: Path = ROOT) -> list[Path]:
    files: list[Path] = []
    for path in sorted(root.rglob("*.html")):
        rel = path.relative_to(root)
        parts = set(rel.parts[:-1])
        if parts & NONPUBLIC_DIRS:
            continue
        if len(rel.parts) >= 2 and rel.parts[0] == "seo" and rel.parts[1] == "geo-proof":
            continue
        if len(rel.parts) == 1 and rel.name in PARTIAL_HTML_FILES:
            continue
        files.append(path)
    return files


def sync_inline_critical_style(style_body: str) -> str:
    updated = style_body
    if LEGACY_BASE_COMPANY_NAME in updated:
        updated = updated.replace(LEGACY_BASE_COMPANY_NAME, CANONICAL_BASE_COMPANY_NAME)
    if LEGACY_INDEX_TABLET_LOCKUP in updated:
        updated = updated.replace(LEGACY_INDEX_TABLET_LOCKUP, CANONICAL_INDEX_TABLET_LOCKUP)
    if LEGACY_SHARED_TABLET_LOCKUP in updated:
        updated = updated.replace(LEGACY_SHARED_TABLET_LOCKUP, CANONICAL_SHARED_TABLET_LOCKUP)
    return updated


def sync_html_content(text: str) -> str:
    updated = HEADER_CSS_HREF_RE.sub(
        lambda m: f'href={m.group(1)}/CSS/header.min.css?v={HEADER_CSS_VERSION}{m.group(1)}',
        text,
    )
    updated = REDESIGN_CSS_HREF_RE.sub(
        lambda m: f'href={m.group(1)}/CSS/kg-redesign.min.css?v={REDESIGN_CSS_VERSION}{m.group(1)}',
        updated,
    )
    updated = INCLUDES_JS_SRC_RE.sub(
        lambda m: f'src={m.group(1)}/JS/includes.min.js?v={INCLUDES_JS_VERSION}{m.group(1)}',
        updated,
    )
    updated = REDESIGN_JS_SRC_RE.sub(
        lambda m: f'src={m.group(1)}/JS/kg-redesign.min.js?v={REDESIGN_JS_VERSION}{m.group(1)}',
        updated,
    )
    updated = ANALYTICS_JS_SRC_RE.sub(
        lambda m: f'src={m.group(1)}/JS/kg-analytics.min.js?v={ANALYTICS_JS_VERSION}{m.group(1)}',
        updated,
    )
    updated = SITE_CONFIG_JS_SRC_RE.sub(
        lambda m: f'src={m.group(1)}/JS/kg-site-config.js?v={TURNSTILE_JS_VERSION}{m.group(1)}',
        updated,
    )
    updated = FORM_GUARD_JS_SRC_RE.sub(
        lambda m: f'src={m.group(1)}/JS/kg-form-guard.js?v={TURNSTILE_JS_VERSION}{m.group(1)}',
        updated,
    )
    updated = NAV_MEGA_JS_SRC_RE.sub(
        lambda m: f'src={m.group(1)}/JS/kg-nav-mega.js?v={NAV_MEGA_JS_VERSION}{m.group(1)}',
        updated,
    )
    updated = CANONICAL_REDIRECT_JS_SRC_RE.sub(
        lambda m: f'src={m.group(1)}/JS/canonical-redirect.js{m.group(1)}',
        updated,
    )
    updated = RELATIVE_IMAGES_ATTR_RE.sub(
        lambda m: (
            f"{m.group(1)}{m.group(2)}"
            f"{RELATIVE_IMAGES_PREFIX_RE.sub('/Images/', m.group(3))}"
            f"{m.group(2)}"
        ),
        updated,
    )

    def _replace_inline_partial_cache(match: re.Match[str]) -> str:
        body = match.group(2)
        if "/header.html?v=" not in body and "/footer.html?v=" not in body:
            return match.group(0)
        synced_body = INLINE_PARTIAL_VERSION_RE.sub(
            lambda vm: f"{vm.group(1)}{vm.group(2)}{PARTIAL_HTML_VERSION}{vm.group(2)}",
            body,
        )
        return f"{match.group(1)}{synced_body}{match.group(3)}"

    updated = INLINE_PARTIAL_CACHE_SCRIPT_RE.sub(_replace_inline_partial_cache, updated)

    def _normalize_css_asset_urls(css_text: str) -> str:
        return RELATIVE_CSS_ASSET_URL_RE.sub(
            lambda cm: f"url({cm.group('quote')}/{cm.group('dir')}{cm.group('rest')}{cm.group('quote')})",
            css_text,
        )

    def _replace_style(match: re.Match[str]) -> str:
        body = _normalize_css_asset_urls(match.group(2))
        if ".company-name" in body:
            body = sync_inline_critical_style(body)
        return f"{match.group(1)}{body}{match.group(3)}"

    updated = STYLE_BLOCK_RE.sub(_replace_style, updated)
    updated = INLINE_STYLE_ATTR_RE.sub(
        lambda m: f"{m.group(1)}{m.group(2)}{_normalize_css_asset_urls(m.group(3))}{m.group(2)}",
        updated,
    )
    return updated


def check_header_include_assets(rel_label: str, text: str) -> list[str]:
    """Ensure every public HTML page with #header-include links header/redesign CSS and nav-fit JS."""
    if not HEADER_INCLUDE_DIV_RE.search(text):
        return []
    issues: list[str] = []
    if not HEADER_CSS_HREF_RE.search(text):
        issues.append(f"{rel_label}: #header-include page missing /CSS/header.min.css link")
    if not REDESIGN_CSS_HREF_RE.search(text):
        issues.append(f"{rel_label}: #header-include page missing /CSS/kg-redesign.min.css link")
    if not CANONICAL_REDESIGN_JS_SRC_RE.search(text):
        issues.append(f"{rel_label}: #header-include page missing canonical /JS/kg-redesign.min.js script (required for desktop kgFitHeaderNav)")
    if not INCLUDES_JS_SRC_RE.search(text):
        issues.append(f"{rel_label}: #header-include page missing /JS/includes.min.js script")
    nonempty = HEADER_INCLUDE_NONEMPTY_RE.search(text)
    if nonempty and nonempty.group("inner").strip():
        issues.append(
            f"{rel_label}: #header-include must be an empty container (no stale baked header markup)"
        )
    return issues


def check_turnstile_guard_assets(rel_label: str, text: str) -> list[str]:
    """Ensure every public HTML page with a Turnstile-guarded form loads canonical site-config and form-guard JS."""
    if not TURNSTILE_FORM_RE.search(text):
        return []
    issues: list[str] = []
    expected_site_config = re.compile(
        rf'src=(["\'])/JS/kg-site-config\.js\?v={re.escape(TURNSTILE_JS_VERSION)}\1',
        re.IGNORECASE,
    )
    expected_form_guard = re.compile(
        rf'src=(["\'])/JS/kg-form-guard\.js\?v={re.escape(TURNSTILE_JS_VERSION)}\1',
        re.IGNORECASE,
    )
    if not expected_site_config.search(text):
        issues.append(
            f"{rel_label}: Turnstile-guarded form page missing canonical /JS/kg-site-config.js?v={TURNSTILE_JS_VERSION}"
        )
    if not expected_form_guard.search(text):
        issues.append(
            f"{rel_label}: Turnstile-guarded form page missing canonical /JS/kg-form-guard.js?v={TURNSTILE_JS_VERSION}"
        )
    return issues


def check_redirect_stub_and_preload_hygiene(rel_label: str, text: str) -> list[str]:
    """Fail closed on stale static header.html preloads, bloated legacy redirect stubs, redundant hero-fx preloads, and empty noscript stubs."""
    issues: list[str] = []
    if HEADER_PRELOAD_LINK_RE.search(text):
        issues.append(
            f"{rel_label}: contains static <link> referencing header.html (partials are prefetched via JS with PARTIAL_HTML_VERSION)"
        )
    if META_REFRESH_RE.search(text) and not HEADER_INCLUDE_DIV_RE.search(text):
        if "#header-include" in text or ".company-name" in text:
            issues.append(
                f"{rel_label}: redirect stub without #header-include must not embed unused header critical CSS"
            )
    if HERO_FX_REF_RE.search(text):
        issues.append(
            f"{rel_label}: public HTML must not preload/load redundant /CSS/hero-fx.min.css (already embedded in header.min.css)"
        )
    if EMPTY_NOSCRIPT_RE.search(text):
        issues.append(
            f"{rel_label}: contains empty <noscript></noscript> stub"
        )
    if LEGACY_STYLE_CSS_HREF_RE.search(text):
        issues.append(
            f"{rel_label}: references legacy unversioned /CSS/style.css (use /CSS/header.min.css and /CSS/kg-redesign.min.css)"
        )
    if LEGACY_X_HANDLE_RE.search(text):
        issues.append(
            f"{rel_label}: contains legacy X handle KnightGroupSvcs (canonical handle is @_Knight_Group)"
        )
    lowered = text.lower()
    if PRECONNECT_FONTS_GAPI_RE.search(text) and "fonts.googleapis.com/css" not in lowered:
        issues.append(
            f"{rel_label}: unused <link rel=\"preconnect\" href=\"https://fonts.googleapis.com\"> without Google Fonts stylesheet"
        )
    if (
        PRECONNECT_FONTS_GSTATIC_RE.search(text)
        and "fonts.gstatic.com/s/" not in lowered
        and "fonts.googleapis.com/css" not in lowered
    ):
        issues.append(
            f"{rel_label}: unused <link rel=\"preconnect\" href=\"https://fonts.gstatic.com\"> without Google Fonts usage"
        )
    return issues


def check_unencoded_asset_urls(rel_label: str, text: str) -> list[str]:
    """Fail closed if any public HTML file emits unencoded whitespace in GalleryImages/Images asset URLs."""
    issues: list[str] = []
    for match in ASSET_URL_ATTR_RE.finditer(text):
        attr = match.group("attr").lower()
        val = match.group("val")
        if attr in {"srcset", "imagesrcset"}:
            candidates = [
                SRCSET_DESCRIPTOR_RE.sub("", chunk.strip())
                for chunk in val.split(",")
                if chunk.strip()
            ]
        else:
            candidates = [val.strip()]
        for url in candidates:
            path_part = url.split("?", 1)[0].split("#", 1)[0]
            if ASSET_DIR_RE.search(path_part) and any(ch.isspace() for ch in path_part):
                issues.append(
                    f"{rel_label}: unencoded whitespace in {attr} asset URL {url!r} (percent-encode spaces as %20)"
                )
    return issues


def check_relative_image_paths(rel_label: str, text: str) -> list[str]:
    """Fail closed if any public HTML file references relative ../Images/ paths or relative CSS url(Images/...) paths."""
    issues: list[str] = []
    if RELATIVE_IMAGES_ATTR_RE.search(text):
        issues.append(
            f"{rel_label}: contains relative ../Images/ attribute path (use root-relative /Images/...)"
        )
    for match in STYLE_BLOCK_RE.finditer(text):
        for cm in RELATIVE_CSS_ASSET_URL_RE.finditer(match.group(2)):
            issues.append(
                f"{rel_label}: contains relative CSS url({cm.group('dir')}{cm.group('rest')}) in <style> (use root-relative /{cm.group('dir')}...)"
            )
    for match in INLINE_STYLE_ATTR_RE.finditer(text):
        for cm in RELATIVE_CSS_ASSET_URL_RE.finditer(match.group(3)):
            issues.append(
                f"{rel_label}: contains relative CSS url({cm.group('dir')}{cm.group('rest')}) in style attribute (use root-relative /{cm.group('dir')}...)"
            )
    return issues


def check_inline_partial_prefetch_invariants(rel_label: str, text: str) -> list[str]:
    """Fail closed if an inline __kgPartialCache header/footer prefetch drifts from PARTIAL_HTML_VERSION."""
    issues: list[str] = []
    for match in INLINE_PARTIAL_CACHE_SCRIPT_RE.finditer(text):
        body = match.group(2)
        if "/header.html?v=" not in body and "/footer.html?v=" not in body:
            continue
        ver_matches = list(INLINE_PARTIAL_VERSION_RE.finditer(body))
        lit_matches = list(LITERAL_PARTIAL_URL_VERSION_RE.finditer(body))
        if not ver_matches and not lit_matches:
            issues.append(
                f"{rel_label}: inline __kgPartialCache prefetch script missing recognizable version matching {PARTIAL_HTML_VERSION}"
            )
            continue
        for vm in ver_matches:
            if vm.group(3) != PARTIAL_HTML_VERSION:
                issues.append(
                    f"{rel_label}: inline __kgPartialCache prefetch version {vm.group(3)!r} "
                    f"does not match PARTIAL_HTML_VERSION {PARTIAL_HTML_VERSION!r}"
                )
        for lm in lit_matches:
            if lm.group(1) != PARTIAL_HTML_VERSION:
                issues.append(
                    f"{rel_label}: inline __kgPartialCache literal partial version {lm.group(1)!r} "
                    f"does not match PARTIAL_HTML_VERSION {PARTIAL_HTML_VERSION!r}"
                )
    return issues


def check_inline_critical_invariants(rel_label: str, text: str) -> list[str]:
    issues: list[str] = []
    for match in STYLE_BLOCK_RE.finditer(text):
        body = match.group(2)
        if ".company-name" not in body:
            continue
        compact = re.sub(r"\s+", "", body)
        if "max-width:190px" in compact:
            issues.append(f"{rel_label}: inline critical CSS still caps .company-name at max-width:190px")
        if "max-width:none" not in compact:
            issues.append(f"{rel_label}: inline critical CSS missing .company-name max-width:none")
        if ".company-name__suffix{" not in compact:
            issues.append(f"{rel_label}: inline critical CSS missing .company-name__suffix rule")
        if "@media(max-width:600px){#header-include.header-actions.kg-header-estimate{display:none!important}#header-include.logo-section.company-name{display:none!important}}" not in compact:
            issues.append(f"{rel_label}: inline critical CSS missing <=600px mobile .company-name hide rule")
        if "#header-include.logo-section.company-name{display:inline-flex" not in compact:
            issues.append(f"{rel_label}: inline critical CSS missing <=1200px tablet .company-name lockup rule")
    return issues


def check_includes_runtime(root: Path = ROOT) -> list[str]:
    issues: list[str] = []
    expected_header = f"/CSS/header.min.css?v={HEADER_CSS_VERSION}"
    expected_redesign = f"/CSS/kg-redesign.min.css?v={REDESIGN_CSS_VERSION}"
    expected_analytics = f"/JS/kg-analytics.min.js?v={ANALYTICS_JS_VERSION}"
    expected_nav_mega = f"/JS/kg-nav-mega.js?v={NAV_MEGA_JS_VERSION}"

    includes_js = root / "JS" / "includes.js"
    if includes_js.is_file():
        src = includes_js.read_text(encoding="utf-8")
        if f"headerVersion = '{HEADER_CSS_VERSION}'" not in src and f'headerVersion = "{HEADER_CSS_VERSION}"' not in src:
            issues.append(f"JS/includes.js: headerVersion does not match {HEADER_CSS_VERSION}")
        if f"motionVersion = '{REDESIGN_CSS_VERSION}'" not in src and f'motionVersion = "{REDESIGN_CSS_VERSION}"' not in src:
            issues.append(f"JS/includes.js: motionVersion does not match {REDESIGN_CSS_VERSION}")
        if f"navVersion = '{NAV_MEGA_JS_VERSION}'" not in src and f'navVersion = "{NAV_MEGA_JS_VERSION}"' not in src:
            issues.append(f"JS/includes.js: navVersion does not match {NAV_MEGA_JS_VERSION}")
        if "/JS/kg-nav-mega.js?v=" not in src:
            issues.append("JS/includes.js: missing /JS/kg-nav-mega.js?v= loader")
        if f"partialVersion = '{PARTIAL_HTML_VERSION}'" not in src and f'partialVersion = "{PARTIAL_HTML_VERSION}"' not in src:
            issues.append(f"JS/includes.js: partialVersion does not match {PARTIAL_HTML_VERSION}")
        if f"includeVersion = '{PARTIAL_HTML_VERSION}'" not in src and f'includeVersion = "{PARTIAL_HTML_VERSION}"' not in src:
            issues.append(f"JS/includes.js: includeVersion does not match {PARTIAL_HTML_VERSION}")
        if f"var version = '{PARTIAL_HTML_VERSION}'" not in src and f'var version = "{PARTIAL_HTML_VERSION}"' not in src:
            issues.append(f"JS/includes.js: early partial prefetch version does not match {PARTIAL_HTML_VERSION}")
        if "kg-redesign.min.css" not in src:
            issues.append("JS/includes.js: ensureKgMotionAssets does not check/load kg-redesign.min.css")
        if expected_analytics not in src:
            issues.append(f"JS/includes.js: missing {expected_analytics}")
        if "/JS/kg-analytics.js" in src:
            issues.append("JS/includes.js: references unminified /JS/kg-analytics.js")
    else:
        issues.append("JS/includes.js: file missing")

    includes_min = root / "JS" / "includes.min.js"
    if includes_min.is_file():
        min_src = includes_min.read_text(encoding="utf-8")
        if expected_header not in min_src:
            issues.append(f"JS/includes.min.js: missing {expected_header}")
        if expected_redesign not in min_src:
            issues.append(f"JS/includes.min.js: missing {expected_redesign}")
        if expected_nav_mega not in min_src:
            issues.append(f"JS/includes.min.js: missing {expected_nav_mega}")
        if min_src.count(PARTIAL_HTML_VERSION) < 3:
            issues.append(
                f"JS/includes.min.js: expected >=3 occurrences of partial version {PARTIAL_HTML_VERSION}"
            )
        if 'link[href*="kg-redesign.min.css"]' not in min_src and "link[href*='kg-redesign.min.css']" not in min_src:
            issues.append("JS/includes.min.js: ensureKgMotionAssets missing kg-redesign.min.css selector")
        if expected_analytics not in min_src:
            issues.append(f"JS/includes.min.js: missing {expected_analytics}")
        if "/JS/kg-analytics.js" in min_src:
            issues.append("JS/includes.min.js: references unminified /JS/kg-analytics.js")
    else:
        issues.append("JS/includes.min.js: file missing")

    canonical_js = root / "JS" / "canonical-redirect.js"
    if canonical_js.is_file():
        canon_src = canonical_js.read_text(encoding="utf-8")
        if expected_analytics not in canon_src:
            issues.append(f"JS/canonical-redirect.js: missing {expected_analytics}")
        if "/JS/kg-analytics.js" in canon_src:
            issues.append("JS/canonical-redirect.js: references unminified /JS/kg-analytics.js")
    else:
        issues.append("JS/canonical-redirect.js: file missing")

    header_html = root / "header.html"
    if header_html.is_file():
        header_src = header_html.read_text(encoding="utf-8")
        if "kg-nav-mega.js" in header_src and expected_nav_mega not in header_src:
            issues.append(f"header.html: missing canonical {expected_nav_mega}")

    return issues


def sync_all(root: Path = ROOT, *, check_only: bool = False) -> tuple[int, list[str]]:
    html_files = iter_public_html_files(root)
    if not html_files:
        return 0, [f"No public HTML files found under {root}"]

    sync_targets = list(html_files)
    seen = set(sync_targets)
    for rel_extra in AUXILIARY_SYNC_HTML_FILES:
        extra_path = root / rel_extra
        if extra_path.is_file() and extra_path not in seen:
            sync_targets.append(extra_path)
            seen.add(extra_path)

    changed = 0
    drift: list[str] = []

    for path in sync_targets:
        rel_label = path.relative_to(root).as_posix()
        original = path.read_text(encoding="utf-8")
        updated = sync_html_content(original)
        if updated != original:
            if check_only:
                drift.append(
                    f"{rel_label}: out-of-sync CSS/JS asset version, inline __kgPartialCache prefetch version, relative ../Images/ path, or inline critical header CSS"
                )
            else:
                atomic_write_text(path, updated)
                changed += 1
        final_text = original if check_only else updated
        drift.extend(check_inline_critical_invariants(rel_label, final_text))
        drift.extend(check_header_include_assets(rel_label, final_text))
        drift.extend(check_turnstile_guard_assets(rel_label, final_text))
        drift.extend(check_redirect_stub_and_preload_hygiene(rel_label, final_text))
        drift.extend(check_unencoded_asset_urls(rel_label, final_text))
        drift.extend(check_relative_image_paths(rel_label, final_text))
        drift.extend(check_inline_partial_prefetch_invariants(rel_label, final_text))

    header_html = root / "header.html"
    if header_html.is_file():
        header_original = header_html.read_text(encoding="utf-8")
        header_updated = NAV_MEGA_JS_SRC_RE.sub(
            lambda m: f'src={m.group(1)}/JS/kg-nav-mega.js?v={NAV_MEGA_JS_VERSION}{m.group(1)}',
            header_original,
        )
        if header_updated != header_original:
            if check_only:
                drift.append(f"header.html: out-of-sync /JS/kg-nav-mega.js version (expected {NAV_MEGA_JS_VERSION})")
            else:
                atomic_write_text(header_html, header_updated)
                changed += 1

    drift.extend(check_includes_runtime(root))
    return changed, drift


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Synchronize header/redesign CSS cache-busting versions and inline critical header CSS."
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="Verify all public HTML files and JS/includes runtime without modifying files.",
    )
    args = parser.parse_args(argv)

    changed, drift = sync_all(ROOT, check_only=args.check)
    if drift:
        for item in drift[:40]:
            print(f"FAIL: {item}", file=sys.stderr)
        if len(drift) > 40:
            print(f"... and {len(drift) - 40} more issue(s).", file=sys.stderr)
        print(
            f"CSS version & inline critical sync failed ({len(drift)} issue(s)). "
            "Run: python scripts/sync-css-versions.py",
            file=sys.stderr,
        )
        return 1

    if args.check:
        print(
            f"OK: {len(iter_public_html_files(ROOT))} public HTML files (+ auxiliary/partials) and JS runtime "
            f"in sync (header={HEADER_CSS_VERSION}, redesign={REDESIGN_CSS_VERSION}, "
            f"redesign_js={REDESIGN_JS_VERSION}, includes={INCLUDES_JS_VERSION}, "
            f"analytics={ANALYTICS_JS_VERSION}, turnstile={TURNSTILE_JS_VERSION}, "
            f"nav_mega={NAV_MEGA_JS_VERSION}, partial={PARTIAL_HTML_VERSION})."
        )
    else:
        print(
            f"Synced {changed} HTML file(s) "
            f"(header={HEADER_CSS_VERSION}, redesign={REDESIGN_CSS_VERSION}, "
            f"redesign_js={REDESIGN_JS_VERSION}, includes={INCLUDES_JS_VERSION}, "
            f"analytics={ANALYTICS_JS_VERSION}, turnstile={TURNSTILE_JS_VERSION}, "
            f"nav_mega={NAV_MEGA_JS_VERSION}, partial={PARTIAL_HTML_VERSION})."
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

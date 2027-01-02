#!/usr/bin/env python3
"""Generate SEO expansion pages and page-manifest.json from seo_page_data definitions."""

from __future__ import annotations

import html
import json
import re
import subprocess
import sys
from pathlib import Path
from urllib.parse import quote, unquote

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from asset_versions import (  # noqa: E402
    ANALYTICS_JS_VERSION,
    HEADER_CSS_VERSION,
    INCLUDES_JS_VERSION,
    REDESIGN_CSS_VERSION,
    REDESIGN_JS_VERSION,
    TURNSTILE_JS_VERSION,
)
from io_guards import atomic_write_json, atomic_write_text  # noqa: E402
from gallery_longform import build_gallery_longform  # noqa: E402
from gallery_scope import gallery_should_index, is_regulated_gallery_group  # noqa: E402
from gallery_pool import (  # noqa: E402
    SERVICE_PARENT_TO_CATEGORY,
    prose_with_inline_gallery,
)
from geo_expansions import (  # noqa: E402
    build_city_body,
    build_combo_body,
    build_county_body,
    gallery_category_for_city,
    gallery_category_for_county,
    geo_faq_for_city,
    geo_faq_for_combo,
    geo_faq_for_county,
)
from geo_seo_copy import city_copy, combo_copy, county_copy  # noqa: E402
from service_sidebar import render_service_sidebar  # noqa: E402
from schema_graph import (  # noqa: E402
    build_graph_for_page,
    niche_service_payload,
    trust_service_payload,
)
from page_meta import clip_meta, clip_title, resolve_description, social_tags  # noqa: E402
from niche_detail import NICHE_BOOKING, NICHE_DETAIL, NICHE_LOCAL  # noqa: E402
from page_copy_helpers import cta_lead, ensure_section_heading, faq_intro, insert_gallery_images_before_first_h2, scope_disclaimer_html  # noqa: E402
from niche_expansions import NICHE_BODY, NICHE_FAQ, NICHE_RELATED  # noqa: E402
from service_related import (  # noqa: E402
    combo_related_services,
    geo_related_services,
    niche_related_fallback,
    pricing_related_services,
    related_card_src,
    safe_related_label,
)
from seo_page_data import (  # noqa: E402
    CITIES,
    CITY_COMBOS,
    COUNTY_REGIONS,
    NICHE_SERVICES,
    PARENT_LABELS,
    PRICING_PAGES,
    TRUST_PAGES,
)
from trust_content import build_trust_prose, trust_faqs, trust_related_links  # noqa: E402

ROOT = SCRIPT_DIR.parent
SEO = ROOT / "seo"
VERSION = "20261205-tier0"
TURNSTILE_VERSION = TURNSTILE_JS_VERSION
INCLUDES_VERSION = INCLUDES_JS_VERSION
ANALYTICS_VERSION = ANALYTICS_JS_VERSION
BASE = "https://www.knightgroup.com"

GALLERY_PICKS = [
    "bathroom-tub-window-remodel",
    "blinds-replacement-before-after",
    "bathroom-remodel-cobblestone",
    "garbage-disposal-install",
    "mold-wall-repair",
    "pipe-repair-before-after",
    "floor-subfloor-repair",
    "tub-drain-replacement",
    "ac-vent-filter-change-before-after",
    "fence-repair-before-after",
    "door-lock-repair-before-after",
    "kitchen-sink-leak-before-after",
    "curtain-rod-mount-before-after",
    "blind-repair-before-after",
    "carpet-removal-before-after",
    "fire-extinguisher-mount-before-after",
    "stair-tape-repair-before-after",
    "smoke-alarm-battery-swap-before-after",
    "filter-change-before-after",
    "door-wedge-before-after",
]

def esc(value: str) -> str:
    return html.escape(value.strip(), quote=True)


def path_prefix(output: Path) -> str:
    rel = output.relative_to(ROOT)
    depth = len(rel.parts) - 1
    return "../" * depth if depth else ""


def default_faqs(topic: str, city: str = "Pinellas County") -> list[tuple[str, str]]:
    return [
        (
            f"Do you offer {topic} in {city}?",
            f"Yes. Knight Group serves homeowners across {city} with registered, insured handyman-scope work. Share photos or a short description and we will confirm fit before scheduling.",
        ),
        (
            "How do I get a price before work starts?",
            "Request a free written quote online or call (813) 649-3341. For defined small scopes we can often quote a flat rate; mixed punch lists may be hourly depending on access and materials.",
        ),
        (
            "Are you registered and insured?",
            "Knight Group Handyman Services LLC is registered and insured in Florida. We perform handyman-scope repairs and refer licensed trades when a permit or specialist is required.",
        ),
        (
            "How soon can you schedule?",
            "Most standard requests schedule within one to two business days. Active leaks or urgent safety issues get priority when you call directly.",
        ),
        (
            "What should I prepare before your visit?",
            "Clear access to the work area, note any prior repairs, and list parts you already purchased. Photos through the booking form help us bring the right tools on the first trip.",
        ),
    ]


def render_faq(
    items: list[tuple[str, str]],
    slug: str,
    county_name: str = "Pinellas County",
    *,
    h1: str = "",
    intro: str | None = None,
) -> str:
    rows = []
    for question, answer in items:
        rows.append(
            f"""                        <details class="kg-faq-item">
                            <summary>{esc(question)}</summary>
                            <p>{esc(answer)}</p>
                        </details>"""
        )
    intro_text = intro or faq_intro(slug, h1 or slug.replace("-", " "), county_name)
    return f"""
            <section class="kg-section kg-service-faq" id="{slug}-faq" aria-labelledby="{slug}-faq-heading">
                    <div class="kg-heading-block">
                        <span class="kg-section-tag">FAQ</span>
                        <h2 id="{slug}-faq-heading">Frequently asked questions</h2>
                        <p>{esc(intro_text)}</p>
                    </div>
                    <div class="kg-faq-list">
{chr(10).join(rows)}
                    </div>
            </section>"""


def render_related(links: list[tuple[str, str]], prefix: str) -> str:
    cards = []
    for href, label in links:
        label = safe_related_label(href, label)
        img_src = related_card_src(href)
        cards.append(
            f"""                        <a class="kg-service-related-card" href="{href}">
                            <img src="{img_src}?v={VERSION}" alt="{esc(label)}" width="400" height="300" loading="lazy" decoding="async">
                            <span class="kg-service-related-card__label">{esc(label)}</span>
                        </a>"""
        )
    if not cards:
        return ""
    combined = "\n".join(cards)
    return f"""
            <section class="kg-section kg-service-related" aria-labelledby="related-services-heading">
                    <div class="kg-heading-block">
                        <span class="kg-section-tag">Related services</span>
                        <h2 id="related-services-heading">Other services we offer</h2>
                    </div>
                    <div class="kg-service-related-grid">
{combined}
                    </div>
            </section>"""


def prose_block(paragraphs: list[str]) -> str:
    # These strings are trusted generator-owned copy and intentionally include
    # internal links and emphasis. Escaping them exposes HTML to visitors.
    return "\n".join(f"<p>{p.strip()}</p>" for p in paragraphs)



NICHE_CITY_PAGES = {
    "drywall-repair": [
        ("/clearwater-drywall-repair", "Drywall Repair in Clearwater"),
        ("/palm-harbor-drywall-repair", "Drywall Repair in Palm Harbor"),
        ("/tampa-drywall-repair", "Drywall Repair in Tampa"),
    ],
}

def build_niche_prose(defn: dict) -> str:
    slug = defn["slug"]
    h1 = defn["h1"].rstrip(".")
    lead = defn["lead"]
    detail = NICHE_DETAIL.get(slug, "").strip()
    body = NICHE_BODY.get(slug, "").strip()
    local = NICHE_LOCAL.get(slug, "").strip()
    booking = NICHE_BOOKING.get(slug, "").strip()
    if not body and not detail:
        parent = PARENT_LABELS.get(defn["parent"], defn["parent"])
        body = prose_block(
            [
                f"Knight Group handles {h1.lower()} across Safety Harbor, Clearwater, and Pinellas County as part of our {parent.lower()} work.",
                "Request a free written quote with photos before work begins.",
            ]
        )
    parts: list[str] = []
    if detail:
        parts.append(detail)
    if body:
        parts.append(body)
    if not parts:
        parts.append(f"<p>{esc(lead)}</p>")
    if local:
        parts.append(local)
    if booking:
        parts.append(booking)
    city_pages = NICHE_CITY_PAGES.get(slug)
    if city_pages:
        links = ", ".join(f'<a href="{href}">{label}</a>' for href, label in city_pages)
        parts.append(f"<p>City pages: {links}.</p>")
    return "\n".join(parts)


def build_city_prose(city_slug: str, city_name: str, county_name: str, county_slug: str) -> str:
    body = build_city_body(city_slug, city_name, county_name, county_slug).strip()
    if body:
        return body
    return prose_block(
        [
            f"Knight Group provides local handyman services in {city_name}, Florida.",
            "Request a free written quote online or call (813) 649-3341.",
        ]
    )


def build_county_prose(county_slug: str, county_name: str, city_names: list[str]) -> str:
    body = build_county_body(county_slug, county_name, city_names).strip()
    if body:
        return body
    sample = ", ".join(city_names[:5])
    return prose_block(
        [
            f"Knight Group provides registered, insured handyman services across {county_name}, Florida.",
            f"We serve homeowners throughout {county_name}, including {sample}.",
        ]
    )


def build_combo_prose(
    combo_slug: str,
    city_slug: str,
    city_name: str,
    service_label: str,
    niche_slug: str,
    county_name: str,
) -> str:
    body = build_combo_body(combo_slug, city_name, city_slug, service_label, niche_slug, county_name).strip()
    if body:
        return body
    return prose_block(
        [
            f"Looking for {service_label} in {city_name}? Knight Group handles focused repair scopes for local homeowners.",
            f"See our dedicated {service_label} page for scope details, then book a {city_name} visit with photos.",
        ]
    )


def county_for_city(city_slug: str) -> tuple[str, str]:
    for region in COUNTY_REGIONS:
        for city in region["cities"]:
            if city["slug"] == city_slug:
                return region["hub_slug"], region["hub_name"]
    return "pinellas", "Pinellas County"


def build_pricing_prose(defn: dict) -> str:
    slug = defn.get("slug", "")
    if slug == "pricing-no-2-hour-minimum":
        return prose_block(
            [
                defn["lead"],
                "Many Tampa Bay handyman franchises bill a two-hour minimum even when the repair takes forty-five minutes. Knight Group’s published standard rate is <strong>$150 for the first hour and $75 each additional hour, with no two-hour minimum</strong> — not a $75 first-hour rate and not a 20-minute visit billed at a few dollars.",
                "That matters for small jobs: a single door adjustment, cabinet hardware swap, shelf install, or caulk refresh should not cost the same as a half-day block. Punch lists and mixed small tasks are a strong fit for this model.",
                "For defined scopes with known parts and finish, we still offer written flat-rate quotes after photos or a short visit. See <a href=\"/pricing\">full pricing</a> and <a href=\"/pricing-handyman-by-the-hour\">hourly handyman rates</a> for comparison.",
                "Request a free written quote online or call (813) 649-3341 to describe your list and confirm fit before we schedule.",
            ]
        )
    return prose_block(
        [
            defn["lead"],
            "Knight Group publishes clear pricing philosophy: defined small scopes can be quoted flat-rate after photos or a short site visit, while mixed punch lists and diagnostic work are often billed hourly with a minimum visit.",
            "Hourly handyman work covers multiple small tasks in one trip — hardware installs, adjustments, caulking, and minor repairs that share setup time. Flat-rate quotes work best when the scope, parts, and finish are known upfront.",
            "Pricing on this page is for handyman-scope work Knight Group can legally perform. Electrical connection work and plumbing that connects to drinking water require licensed trades — we diagnose first and refer when Florida DBPR requires a license.",
            "Every estimate is written before work begins. Request a free written quote online or call (813) 649-3341 to discuss your list and which pricing model fits best.",
        ]
    )


def vince_cutout_hero_wrap() -> str:
    return """
            <div class="kg-page-hero__cutout-wrap" aria-hidden="true">
                <picture>
                    <source type="image/webp" srcset="/Images/knight-hero-cutout-400w.webp 400w, /Images/knight-hero-cutout-680w.webp 680w, /Images/knight-hero-cutout-960w.webp 960w" sizes="(max-width: 760px) 72vw, 340px">
                    <img class="kg-page-hero-cutout" src="/Images/knight-hero-cutout-680w.webp" alt="Vince Knight, co-owner and Field Operations Lead of Knight Group Handyman Services" width="680" height="454" decoding="async" loading="eager" fetchpriority="high">
                </picture>
            </div>"""


def gallery_worker_attribution_html(group: dict, *, hero: bool = False) -> str:
    name = str(group.get("workerName") or "").strip()
    if not name:
        return ""
    role = str(group.get("workerRole") or "Knight Group technician").strip()
    modifier = " kg-gallery-attribution--hero" if hero else ""
    aria_label = "Project technician summary" if hero else "Field technician"
    return (
        f'<aside class="kg-gallery-attribution{modifier}" aria-label="{aria_label}">'
        f'<span class="kg-gallery-attribution__label">Completed by</span>'
        f'<strong class="kg-gallery-attribution__name">{esc(name)}</strong>'
        f'<span class="kg-gallery-attribution__role">{esc(role)}</span>'
        f"</aside>"
    )


def page_shell(
    *,
    output: Path,
    title: str,
    description: str,
    canonical: str,
    breadcrumb: list[tuple[str, str]],
    h1: str,
    lead: str,
    hero_image: str,
    body_html: str,
    faq_html: str,
    related_html: str,
    json_ld: dict,
    scope: bool = False,
    eyebrow: str = "Safety Harbor · Pinellas County",
    sidebar_lead: str = "Free written quotes from photos across Pinellas County.",
    sidebar_label: str = "service",
    sidebar_county: str = "Pinellas County",
    cta_lead_text: str | None = None,
    indexable: bool = True,
    hero_cutout: bool = True,
    hero_extra_html: str = "",
) -> str:
    prefix = path_prefix(output)
    slug = output.stem
    crumbs = []
    for href, label in breadcrumb:
        if href:
            crumbs.append(f'<a href="{href}">{esc(label)}</a><span aria-hidden="true">/</span>')
        else:
            crumbs.append(f'<span aria-current="page">{esc(label)}</span>')
    scope_block = scope_disclaimer_html(slug) if scope else ""
    body_html = ensure_section_heading(body_html, f"{slug}-detail-heading", "Project details")
    cta_text = cta_lead_text or cta_lead(slug, h1, sidebar_county)
    graph_json = json.dumps(json_ld, indent=4, ensure_ascii=False)
    cutout_wrap = vince_cutout_hero_wrap() if hero_cutout else ""
    sidebar_html = render_service_sidebar(slug, sidebar_label, sidebar_lead, sidebar_county)
    og_html = social_tags(title=title, description=description, canonical=canonical)
    robots = (
        "index, follow, max-snippet:-1, max-image-preview:large, max-video-preview:-1"
        if indexable
        else "noindex, follow"
    )
    sidebar_token = re.sub(r"[^a-z0-9-]+", "-", slug.lower()).strip("-") or "service"
    hero_actions_html = hero_extra_html or (
        f'<div class="kg-service-cta__actions" style="margin-top:20px;justify-content:flex-start;">'
        f'<a href="#{sidebar_token}-sidebar-heading" class="kg-btn kg-btn--solid">Get a free written quote</a>'
        f'<a href="tel:+18136493341" class="kg-btn kg-btn--ghost">Call (813) 649-3341</a>'
        f'<a href="sms:+18136493341?body=Photos%20for%20a%20written%20estimate" class="kg-btn kg-btn--ghost">Text photos</a>'
        f"</div>"
    )

    return f"""<!DOCTYPE html>
<html lang="en" class="kg-js">
<head>
    <script>window.dataLayer = window.dataLayer || [];</script>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <script src="/JS/canonical-redirect.js" defer></script>
    <link rel="icon" type="image/png" sizes="32x32" href="/Images/favicon-32x32.png">
    <link rel="apple-touch-icon" href="/Images/apple-touch-icon.png">
    <meta name="theme-color" content="#9a2f2f">
    <meta name="author" content="Knight Group Handyman Services LLC">
    <title>{esc(title)}</title>
    <meta name="description" content="{esc(description)}">
    <link rel="canonical" href="{canonical}">
    <meta name="robots" content="{robots}">
{og_html}
    <script type="application/ld+json">
{graph_json}
    </script>
    <link rel="stylesheet" href="/CSS/header.min.css?v={HEADER_CSS_VERSION}">
    <link rel="stylesheet" href="/CSS/kg-redesign.min.css?v={REDESIGN_CSS_VERSION}">
    <script src="/JS/kg-redesign.min.js?v={REDESIGN_JS_VERSION}" defer></script>
    <script src="/JS/kg-analytics.min.js?v={ANALYTICS_VERSION}" defer></script>
    <script src="/JS/kg-site-config.js?v={TURNSTILE_VERSION}" defer></script>
    <script src="/JS/kg-form-guard.js?v={TURNSTILE_VERSION}" defer></script>
</head>
<body class="kg-page kg-service">
    <div id="header-include"></div>
    <main id="main-content">
        <section class="kg-page-hero kg-service-hero" aria-labelledby="{slug}-hero-heading">
{cutout_wrap}
            <div class="kg-shell kg-page-hero__grid">
                <div class="kg-page-hero__copy">
                    <nav class="kg-breadcrumb" aria-label="Breadcrumb">
                        {''.join(crumbs)}
                    </nav>
                    <span class="kg-eyebrow">{esc(eyebrow)}</span>
                    <h1 id="{slug}-hero-heading">{esc(h1)}</h1>
                    <p class="kg-page-hero__lead">{esc(lead)}</p>
                    {hero_actions_html}
                </div>
            </div>
        </section>
        <div class="kg-service-stack">
            <div class="kg-shell kg-service-layout">
                <div class="kg-service-main">
            <section class="kg-section kg-service-detail" aria-labelledby="{slug}-detail-heading">
                        <div class="kg-service-prose">
                            {scope_block}
                            {body_html}
                        </div>
            </section>
            {faq_html}
            {related_html}
            <section class="kg-section kg-service-cta">
                    <div class="kg-heading-block">
                        <h2>Ready to schedule?</h2>
                        <p>{esc(cta_text)}</p>
                    </div>
                    <div class="kg-service-cta__actions">
                        <a href="/booking" class="kg-btn kg-btn--solid">Get a free written quote from photos</a>
                        <a href="/pricing" class="kg-btn kg-btn--ghost">View pricing</a>
                    </div>
            </section>
                </div>
{sidebar_html}
            </div>
        </div>
    </main>
    <div id="footer-include"></div>
    <script src="/JS/includes.min.js?v={INCLUDES_VERSION}" defer></script>
</body>
</html>
"""


def faq_entities(items: list[tuple[str, str]]) -> list[dict]:
    return [
        {
            "@type": "Question",
            "name": q,
            "acceptedAnswer": {"@type": "Answer", "text": a},
        }
        for q, a in items
    ]


def write_page(output: Path, html_text: str) -> None:
    atomic_write_text(output, html_text, encoding="utf-8")
    print(f"wrote {output.relative_to(ROOT)}")


def manifest_entry(
    page_type: str,
    slug: str,
    path: str,
    canonical: str,
    priority: str = "0.75",
    *,
    indexable: bool = True,
) -> dict:
    entry = {
        "pageType": page_type,
        "slug": slug,
        "path": path,
        "canonical": canonical,
        "priority": priority,
    }
    if not indexable:
        entry["indexable"] = False
    return entry


def generate_niche(defn: dict, manifest: list) -> None:
    slug = defn["slug"]
    output = ROOT / "Services" / f"{slug}.html"
    rel_path = f"Services/{slug}.html"
    canonical = f"{BASE}/Services/{slug}"
    description = resolve_description(rel_path, defn["lead"])
    parent_label = PARENT_LABELS.get(defn["parent"], defn["parent"])
    faqs = NICHE_FAQ.get(slug) or default_faqs(defn["h1"].lower())
    service = niche_service_payload(defn, description, root=ROOT)
    meta = {"title": defn["title"], "description": description, "canonical": canonical}
    graph = build_graph_for_page(
        page_key="service-detail",
        meta=meta,
        faq_entities=faq_entities(faqs),
        service=service,
    )
    related = NICHE_RELATED.get(slug) or niche_related_fallback(defn["parent"], slug)
    html_text = page_shell(
        output=output,
        title=clip_title(defn["title"]),
        description=description,
        canonical=canonical,
        breadcrumb=[
            ("/", "Home"),
            ("/services", "Services"),
            (f"/Services/{defn['parent']}", parent_label),
            ("", defn["h1"].title() if defn["h1"].islower() else defn["h1"]),
        ],
        h1=defn["h1"],
        lead=defn["lead"],
        hero_image=defn["hero"],
        # inline_gallery=False: no matching job photos yet, so do not pad the
        # page with unrelated gallery images (add real photos when available).
        body_html=build_niche_prose(defn)
        if defn.get("inline_gallery") is False
        else prose_with_inline_gallery(
            build_niche_prose(defn),
            slug,
            path_prefix(output),
            category=SERVICE_PARENT_TO_CATEGORY.get(defn["parent"]),
            alt_fallback=defn["h1"],
        ),
        faq_html=render_faq(faqs, slug, h1=defn["h1"]),
        related_html=render_related(related, path_prefix(output)),
        json_ld=graph,
        scope=bool(defn.get("scope")),
        sidebar_label=defn["h1"],
    )
    write_page(output, html_text)
    manifest.append(manifest_entry("niche-service", slug, f"Services/{slug}.html", canonical, "0.78"))


GEO_PROOF_DIR = ROOT / "seo" / "geo-proof"


def geo_proof_block(slug: str) -> str:
    """Hand-maintained job-proof section for a town page (seo/geo-proof/<slug>.html), or ''."""
    path = GEO_PROOF_DIR / f"{slug}.html"
    if not path.is_file():
        return ""
    return path.read_text(encoding="utf-8").strip() + "\n            \n            "


def generate_city(
    city_slug: str,
    city_name: str,
    county_name: str,
    county_slug: str,
    manifest: list,
    *,
    expand: bool = False,
    seo_primary: bool = False,
) -> None:
    slug = f"{city_slug}-handyman"
    output = ROOT / f"{slug}.html"
    canonical = f"{BASE}/{slug}"
    seo = city_copy(city_slug)
    title_name = "Town n Country" if city_slug == "town-n-country" else city_name
    title = clip_title(f"{title_name} Handyman | $150 First Hour")
    lead = str(seo.get("hero_lead") or f"Local handyman repairs, fixtures, and punch-list work for {city_name} homeowners.")
    description = resolve_description(
        f"{slug}.html",
        str(
            seo.get("meta_description")
            or f"{city_name} handyman for drywall, doors, screens, carpentry, and home repairs. Registered and insured. Free estimate."
        ),
    )
    faqs = geo_faq_for_city(city_slug, city_name, county_name)
    service = {
        "name": f"{city_name} handyman services",
        "serviceType": f"Handyman services in {city_name}",
        "description": description,
        "image": "handyman.jpg",
    }
    meta = {"title": title, "description": description, "canonical": canonical}
    graph = build_graph_for_page(
        page_key="geo-city",
        meta=meta,
        faq_entities=faq_entities(faqs),
        service=service,
    )
    related = geo_related_services()
    priority = "0.82" if expand or seo_primary else "0.78"
    html_text = page_shell(
        output=output,
        title=title,
        description=description,
        canonical=canonical,
        breadcrumb=[("/", "Home"), ("/service-areas", "Service Areas"), ("", city_name)],
        h1=f"{city_name} handyman services",
        lead=lead,
        hero_image="handyman.webp",
        body_html=prose_with_inline_gallery(
            build_city_prose(city_slug, city_name, county_name, county_slug),
            slug,
            "",
            city_slug=city_slug,
            city_name=city_name,
            county_name=county_name,
            category=gallery_category_for_city(city_slug),
            alt_fallback=f"{city_name} handyman project in {county_name}",
            cache_bust=VERSION,
        ),
        faq_html=geo_proof_block(slug) + render_faq(faqs, slug, county_name, h1=f"{city_name} handyman services"),
        related_html=render_related(related, ""),
        json_ld=graph,
        eyebrow=f"Safety Harbor · {county_name}",
        sidebar_lead=f"Free written quotes from photos across {county_name} and nearby Tampa Bay communities.",
        sidebar_label=f"{city_name} handyman",
        sidebar_county=county_name,
    )
    write_page(output, html_text)
    manifest.append(manifest_entry("city", slug, f"{slug}.html", canonical, priority))


def generate_county_hub(region: dict, manifest: list) -> None:
    hub_slug = region["hub_slug"]
    county_name = region["hub_name"]
    slug = f"{hub_slug}-handyman"
    output = ROOT / f"{slug}.html"
    canonical = f"{BASE}/{slug}"
    seo = county_copy(hub_slug)
    title = clip_title(f"{county_name} Handyman | $150 First Hour")
    lead = str(
        seo.get("hero_lead")
        or f"{county_name} handyman repairs, fixtures, drywall, doors, and punch-list work from a registered Safety Harbor team."
    )
    description = resolve_description(
        f"{slug}.html",
        str(
            seo.get("meta_description")
            or f"{county_name} handyman for drywall, doors, screens, carpentry, and home repairs. Registered and insured. Free estimate."
        ),
    )
    city_names = [city["name"] for city in region["cities"]]
    faqs = geo_faq_for_county(hub_slug, county_name)
    service = {
        "name": f"{county_name} handyman services",
        "serviceType": f"Handyman services in {county_name}",
        "description": description,
        "image": "handyman.jpg",
    }
    meta = {"title": title, "description": description, "canonical": canonical}
    graph = build_graph_for_page(
        page_key="geo-county",
        meta=meta,
        faq_entities=faq_entities(faqs),
        service=service,
    )
    related = geo_related_services()
    html_text = page_shell(
        output=output,
        title=title,
        description=description,
        canonical=canonical,
        breadcrumb=[("/", "Home"), ("/service-areas", "Service Areas"), ("", county_name)],
        h1=f"{county_name} handyman services",
        lead=lead,
        hero_image="handyman.webp",
        body_html=prose_with_inline_gallery(
            build_county_prose(hub_slug, county_name, city_names),
            slug,
            "",
            county_slug=hub_slug,
            city_name=county_name,
            county_name=county_name,
            category=gallery_category_for_county(hub_slug),
            alt_fallback=f"{county_name} handyman project",
            cache_bust=VERSION,
        ),
        faq_html=geo_proof_block(slug) + render_faq(faqs, slug, county_name, h1=f"{county_name} handyman services"),
        related_html=render_related(related, ""),
        json_ld=graph,
        eyebrow=f"Safety Harbor · {county_name}",
        sidebar_lead=f"Free written quotes from photos across {county_name} and nearby Tampa Bay communities.",
        sidebar_label=f"{county_name} handyman",
        sidebar_county=county_name,
    )
    write_page(output, html_text)
    manifest.append(manifest_entry("county", slug, f"{slug}.html", canonical, "0.84"))


def generate_pricing(defn: dict, manifest: list) -> None:
    slug = defn["slug"].replace("pricing-", "")
    filename = f"pricing-{slug}.html"
    output = ROOT / filename
    canonical = f"{BASE}/{filename.replace('.html', '')}"
    description = resolve_description(filename, defn["lead"])
    faqs = default_faqs(defn["h1"].lower())
    service = {
        "name": defn["h1"],
        "serviceType": defn["h1"],
        "description": description,
        "image": "handyman.jpg",
    }
    meta = {"title": defn["title"], "description": description, "canonical": canonical}
    graph = build_graph_for_page(
        page_key="pricing-niche",
        meta=meta,
        faq_entities=faq_entities(faqs),
        service=service,
    )
    related = pricing_related_services()
    html_text = page_shell(
        output=output,
        title=clip_title(defn["title"]),
        description=description,
        canonical=canonical,
        breadcrumb=[("/", "Home"), ("/pricing", "Pricing"), ("", defn["h1"])],
        h1=defn["h1"],
        lead=defn["lead"],
        hero_image="handyman.webp",
        body_html=build_pricing_prose(defn),
        faq_html=render_faq(faqs, slug, h1=defn["h1"]),
        related_html=render_related(related, ""),
        json_ld=graph,
        sidebar_label=defn["h1"],
    )
    write_page(output, html_text)
    manifest.append(manifest_entry("pricing-niche", slug, filename, canonical, "0.76"))


def generate_trust(defn: dict, manifest: list) -> None:
    slug = defn["slug"]
    filename = f"{slug}.html"
    output = ROOT / filename
    rel_path = filename
    canonical = f"{BASE}/{slug}"
    description = resolve_description(rel_path, defn["lead"])
    faqs = trust_faqs(slug) or default_faqs(defn["h1"].lower())
    service = trust_service_payload(defn, description, root=ROOT)
    meta = {"title": clip_title(defn["title"]), "description": description, "canonical": canonical}
    graph = build_graph_for_page(
        page_key="service-detail",
        meta=meta,
        faq_entities=faq_entities(faqs),
        service=service,
    )
    related = trust_related_links(slug)
    html_text = page_shell(
        output=output,
        title=clip_title(defn["title"]),
        description=description,
        canonical=canonical,
        breadcrumb=defn.get("breadcrumb") or [("/", "Home"), ("", defn["h1"])],
        h1=defn["h1"],
        lead=defn["lead"],
        hero_image=defn.get("hero", "handyman.webp"),
        body_html=build_trust_prose(defn),
        faq_html=render_faq(faqs, slug, h1=defn["h1"]),
        related_html=render_related(related, ""),
        json_ld=graph,
        sidebar_label=defn["h1"],
        eyebrow="Registered · Insured · Pinellas County",
    )
    write_page(output, html_text)
    manifest.append(manifest_entry("trust-guide", slug, filename, canonical, "0.74"))


def generate_combo(city_slug: str, service_slug: str, city_name: str, service_label: str, parent: str, niche_slug: str, manifest: list) -> None:
    slug = f"{city_slug}-{service_slug}"
    output = ROOT / f"{slug}.html"
    canonical = f"{BASE}/{slug}"
    seo = combo_copy(slug)
    title = clip_title(f"{service_label.title()} in {city_name} | Knight Group")
    lead = str(
        seo.get("hero_lead")
        or f"{service_label.title()} for {city_name} homes — one local handyman team, written estimates, and neat finish work."
    )
    _, county_name = county_for_city(city_slug)
    description = resolve_description(
        f"{slug}.html",
        str(
            seo.get("meta_description")
            or f"{service_label} in {city_name}, {county_name}. Handyman-scope repairs. Free estimate."
        ),
    )
    faqs = geo_faq_for_combo(slug, city_name, service_label)
    service = {
        "name": f"{service_label} in {city_name}",
        "serviceType": service_label,
        "description": description,
        "image": "handyman.jpg",
    }
    meta = {"title": title, "description": description, "canonical": canonical}
    graph = build_graph_for_page(
        page_key="geo-combo",
        meta=meta,
        faq_entities=faq_entities(faqs),
        service=service,
    )
    related = combo_related_services(parent, niche_slug, service_label)
    html_text = page_shell(
        output=output,
        title=title,
        description=description,
        canonical=canonical,
        breadcrumb=[("/", "Home"), ("/service-areas", "Service Areas"), (f"/{city_slug}-handyman", city_name), ("", service_label.title())],
        h1=f"{service_label} in {city_name}",
        lead=lead,
        hero_image=f"{parent}.webp" if (ROOT / "Images" / "services" / f"{parent}.webp").exists() else "handyman.webp",
        body_html=prose_with_inline_gallery(
            build_combo_prose(slug, city_slug, city_name, service_label, niche_slug, county_name),
            slug,
            "",
            city_slug=city_slug,
            city_name=city_name,
            county_name=county_name,
            category=SERVICE_PARENT_TO_CATEGORY.get(parent),
            alt_fallback=f"{city_name} {service_label} in {county_name}",
            cache_bust=VERSION,
        ),
        faq_html=geo_proof_block(slug) + render_faq(faqs, slug, county_name, h1=f"{service_label} in {city_name}"),
        related_html=render_related(related, ""),
        json_ld=graph,
        scope=parent == "plumbing-services",
        sidebar_label=f"{service_label} in {city_name}",
        sidebar_county=county_name,
    )
    write_page(output, html_text)
    manifest.append(manifest_entry("city-service", slug, f"{slug}.html", canonical, "0.77"))


def _short_city_for_title(city_name: str) -> str:
    city = (city_name or "").strip()
    if city == "St. Petersburg":
        return "St. Pete"
    return city


def _fit_title_with_brand(base: str, brand: str = " | Knight Group", max_len: int = 60) -> str:
    clean = " ".join((base or "").split()).strip(" -—|:")
    budget = max_len - len(brand)
    if len(clean) <= budget:
        return f"{clean}{brand}"
    clipped = clean[:budget].rsplit(" ", 1)[0].rstrip(" ,;:-—&")
    if not clipped:
        clipped = clean[:budget].rstrip(" ,;:-—&")
    return f"{clipped}{brand}"


def build_gallery_page_title(
    group: dict,
    *,
    licensed: bool,
    siblings: list[dict] | None = None,
    used_titles: set[str] | None = None,
) -> str:
    """Build a concise, non-truncated (<=60 chars), globally unique <title> for a gallery page."""
    brand = " | Knight Group"
    max_len = 60
    slug = str(group.get("id") or "")
    raw_title = str(group.get("title") or "Handyman project").strip()
    base_no_ba = re.sub(r"\s*[—–-]\s*before\s*&\s*after\s*$", "", raw_title, flags=re.I).strip()
    if not base_no_ba:
        base_no_ba = "Handyman project"
    prefix = "Historical: " if licensed else ""
    city = _short_city_for_title(str(group.get("cityName") or ""))
    county = str(group.get("countyName") or "").strip()
    place = city or ("Pinellas" if "Pinellas" in county else county.replace(" County", "").strip())
    month_raw = str(group.get("completedMonth") or "").strip()
    month_short = ""
    if month_raw:
        parts = month_raw.split()
        month_short = f"{parts[0][:3]} {parts[1]}" if len(parts) > 1 else parts[0][:3]
    hash_match = re.search(r"-([0-9a-f]{7})-before-after$", slug)
    short_ref = hash_match.group(1)[:4] if hash_match else slug[-4:]

    # Prefer full "title — before & after | Knight Group" only when concise & unique.
    full_display = f"{prefix}{raw_title}"
    candidates: list[str] = []
    if len(full_display) + len(brand) <= max_len:
        candidates.append(f"{full_display}{brand}")
    if place:
        with_place = f"{prefix}{base_no_ba}, {place}"
        if len(with_place) + len(brand) <= max_len:
            candidates.append(f"{with_place}{brand}")
    base_only = f"{prefix}{base_no_ba}"
    if len(base_only) + len(brand) <= max_len:
        candidates.append(f"{base_only}{brand}")
    else:
        candidates.append(_fit_title_with_brand(base_only, brand, max_len))
    if place:
        candidates.append(_fit_title_with_brand(f"{prefix}{base_no_ba}, {place}", brand, max_len))
    if place and month_short:
        tag = f", {place} ({month_short})"
        budget = max_len - len(brand) - len(tag)
        if budget >= 12:
            head = base_only[:budget].rsplit(" ", 1)[0].rstrip(" ,;:-—&") or base_only[:budget]
            candidates.append(f"{head}{tag}{brand}")
    if month_short:
        tag = f" ({month_short})"
        budget = max_len - len(brand) - len(tag)
        if budget >= 12:
            head = base_only[:budget].rsplit(" ", 1)[0].rstrip(" ,;:-—&") or base_only[:budget]
            candidates.append(f"{head}{tag}{brand}")
    ref_tag = f" ({short_ref})"
    ref_budget = max_len - len(brand) - len(ref_tag)
    ref_head = base_only[:ref_budget].rsplit(" ", 1)[0].rstrip(" ,;:-—&") or base_only[:ref_budget]
    candidates.append(f"{ref_head}{ref_tag}{brand}")

    # When multiple siblings share the exact raw title, prefer candidates that include place/month first.
    same_raw = [g for g in (siblings or []) if str(g.get("title") or "").strip().lower() == raw_title.lower()]
    if len(same_raw) > 1 and place:
        place_first = [c for c in candidates if place in c]
        others = [c for c in candidates if place not in c]
        candidates = place_first + others

    seen = used_titles if used_titles is not None else set()
    chosen = ""
    for cand in candidates:
        key = cand.lower()
        if key not in seen:
            chosen = cand
            break
    if not chosen:
        idx = 2
        while True:
            tag = f" ({short_ref}-{idx})"
            budget = max_len - len(brand) - len(tag)
            head = base_only[:budget].rsplit(" ", 1)[0].rstrip(" ,;:-—&") or base_only[:budget]
            cand = f"{head}{tag}{brand}"
            if cand.lower() not in seen:
                chosen = cand
                break
            idx += 1
    seen.add(chosen.lower())
    return chosen


def generate_gallery_project(
    group: dict,
    manifest: list,
    *,
    indexable: bool = True,
    siblings: list[dict] | None = None,
    used_titles: set[str] | None = None,
) -> None:
    slug = group["id"]
    output = ROOT / "gallery" / f"{slug}.html"
    canonical = f"{BASE}/gallery/{slug}"
    service_link = group.get("serviceLink", "/services")
    licensed_trade_gallery = is_regulated_gallery_group(group)
    display_title = f"Historical project: {group['title']}" if licensed_trade_gallery else group["title"]
    title = build_gallery_page_title(
        group,
        licensed=licensed_trade_gallery,
        siblings=siblings,
        used_titles=used_titles,
    )
    longform = build_gallery_longform(
        group,
        siblings=siblings or [],
        licensed=licensed_trade_gallery,
    )
    if licensed_trade_gallery:
        description_fallback = (
            f"Historical Knight Group project documentation in {longform['eyebrow']}. "
            "Regulated trade work is routed to licensed providers."
        )
    else:
        description_fallback = longform["lead"]
    description = clip_meta(description_fallback)
    images = group.get("images") or []
    img_html = ""
    prefix = "../"
    for img in images[:6]:
        src = img["src"]
        filename = src.rsplit("/", 1)[-1]
        if not filename.endswith(".webp") or not (ROOT / "GalleryImages" / filename).is_file():
            continue
        raw_path = src.replace("\\", "/").lstrip("/")
        if not raw_path.lower().startswith("galleryimages/"):
            raw_path = f"GalleryImages/{filename}"
        img_src = "/" + quote(unquote(raw_path), safe="/")
        image_alt = (
            f"Historical project photo: {group['title']}"
            if licensed_trade_gallery
            else img.get("seoAlt", group["title"])
        )
        img_html += f'<figure><img src="{img_src}" alt="{esc(image_alt)}" loading="lazy" width="800" height="600"></figure>'
    facts_html = (
        '<div class="kg-gallery-facts" hidden '
        f'data-worker="{esc(group.get("workerName") or "")}" '
        f'data-worker-key="{esc(group.get("workerKey") or "")}" '
        f'data-city="{esc(group.get("cityName") or "")}" '
        f'data-county="{esc(group.get("countyName") or "Pinellas County")}" '
        f'data-month="{esc(group.get("completedMonth") or "")}"></div>'
    )
    attribution_html = gallery_worker_attribution_html(group)
    worker_key = str(group.get("workerKey") or "")
    if licensed_trade_gallery:
        cta_copy = "Ask us to confirm lawful scope or coordinate the licensed trade before scheduling."
    else:
        cta_copy = "Want similar work at your property? Send photos of your space for a free written quote."
    body = longform["body_html"] + f"<p>{esc(cta_copy)}</p>"
    images_block = f'<div class="kg-gallery-project-images">{img_html}</div>' if img_html else ""
    body_with_images = insert_gallery_images_before_first_h2(body, images_block)
    faqs = longform["faqs"]
    related = longform["related"] or [
        ("/galleries", "All gallery projects"),
        (service_link, "Related service"),
        ("/booking", "Book estimate"),
    ]
    meta = {"title": title, "description": description, "canonical": canonical}
    gallery_body_html = facts_html + attribution_html + body_with_images
    graph = build_graph_for_page(
        page_key="gallery-project",
        meta=meta,
        faq_entities=faq_entities(faqs),
        html_content=gallery_body_html,
    )
    html_text = page_shell(
        output=output,
        title=title,
        description=description,
        canonical=canonical,
        breadcrumb=[("/", "Home"), ("/galleries", "Gallery"), ("", display_title)],
        h1=display_title,
        lead=longform["lead"],
        hero_image="home-renovations.webp",
        body_html=gallery_body_html,
        faq_html=render_faq(faqs, slug, h1=display_title),
        related_html=render_related(related, prefix),
        json_ld=graph,
        sidebar_label=("eligible documentation and finish closeout" if licensed_trade_gallery else group["title"]),
        sidebar_county=str(group.get("countyName") or "Pinellas County"),
        eyebrow=longform["eyebrow"],
        cta_lead_text=(
            "Send photos of the condition. We will confirm eligible handyman closeout and route regulated trade work before scheduling."
            if licensed_trade_gallery
            else None
        ),
        indexable=indexable,
        hero_cutout=worker_key == "vince",
        hero_extra_html=gallery_worker_attribution_html(group, hero=True),
    )
    write_page(output, html_text)
    manifest.append(
        manifest_entry(
            "gallery-project",
            slug,
            f"gallery/{slug}.html",
            canonical,
            "0.64" if indexable else "0.40",
            indexable=indexable,
        )
    )


def build_manifest() -> list[dict]:
    manifest: list[dict] = []
    for defn in NICHE_SERVICES:
        generate_niche(defn, manifest)
    for region in COUNTY_REGIONS:
        generate_county_hub(region, manifest)
        for city in region["cities"]:
            expand = city["slug"] in {"clearwater", "safety-harbor", "tampa", "new-port-richey"}
            generate_city(
                city["slug"],
                city["name"],
                region["hub_name"],
                region["hub_slug"],
                manifest,
                expand=expand,
                seo_primary=bool(city.get("seo_primary")),
            )
    for defn in PRICING_PAGES:
        generate_pricing(defn, manifest)
    for defn in TRUST_PAGES:
        generate_trust(defn, manifest)
    for city_slug, service_slug, city_name, service_label, parent, niche_slug in CITY_COMBOS:
        generate_combo(city_slug, service_slug, city_name, service_label, parent, niche_slug, manifest)
    extra_combos = [
        ("palm-harbor", "drywall-repair", "Palm Harbor", "drywall repair", "general-repairs", "drywall-repair"),
        ("tampa", "drywall-repair", "Tampa", "drywall repair", "general-repairs", "drywall-repair"),
        ("largo", "toilet-repair", "Largo", "toilet problem assessment", "plumbing-services", "toilet-repair"),
        ("oldsmar", "door-adjustment", "Oldsmar", "door adjustment", "doors-windows", "door-adjustment"),
        ("dunedin", "trim-repair", "Dunedin", "trim repair", "carpentry-framing", "trim-repair"),
        ("seminole", "interior-painting", "Seminole", "interior painting", "painting-finishing", "interior-painting"),
    ]
    for args in extra_combos:
        generate_combo(*args, manifest)
    gallery_manifest_path = ROOT / "GalleryImages" / "gallery-manifest.json"
    if not gallery_manifest_path.is_file():
        raise RuntimeError(f"Missing required gallery manifest: {gallery_manifest_path}")
    try:
        manifest_data = json.loads(gallery_manifest_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise RuntimeError(f"Invalid JSON in {gallery_manifest_path}: {exc}") from exc
    if not isinstance(manifest_data, dict) or not isinstance(manifest_data.get("groups"), list):
        raise RuntimeError(
            f"Invalid gallery manifest shape in {gallery_manifest_path}: expected object with 'groups' list"
        )
    groups_by_id = {g["id"]: g for g in manifest_data["groups"]}
    # Curated legacy pages stay explicit.  Dispatch composites use a stable
    # privacy hash in the group id; every such job needs a real destination
    # because the live gallery and Social Ops link to /gallery/<group-id>.
    dispatch_picks = [
        group_id
        for group_id in groups_by_id
        if re.search(r"-[0-9a-f]{7}-before-after$", group_id)
    ]
    curated_picks = set(GALLERY_PICKS)
    all_groups = [groups_by_id[pick] for pick in dict.fromkeys([*GALLERY_PICKS, *dispatch_picks]) if pick in groups_by_id]
    used_gallery_titles: set[str] = set()
    for pick in dict.fromkeys([*GALLERY_PICKS, *dispatch_picks]):
        group = groups_by_id.get(pick)
        if group:
            generate_gallery_project(
                group,
                manifest,
                indexable=gallery_should_index(group, curated_picks),
                siblings=all_groups,
                used_titles=used_gallery_titles,
            )
    # Hand-maintained pages that must stay in the sitemap when this script
    # rewrites page-manifest.json. Do not run generate_trust on these.
    if not any(entry.get("slug") == "pre-listing-punch-list" for entry in manifest):
        manifest.append(
            manifest_entry(
                "trust-guide",
                "pre-listing-punch-list",
                "pre-listing-punch-list.html",
                f"{BASE}/pre-listing-punch-list",
                "0.74",
            )
        )
    return manifest


def rebuild_gallery_ids(target_ids: set[str]) -> int:
    """Regenerate only specific gallery/<id>.html pages and update their seo/page-manifest.json entries."""
    gallery_manifest_path = ROOT / "GalleryImages" / "gallery-manifest.json"
    manifest_data = json.loads(gallery_manifest_path.read_text(encoding="utf-8"))
    groups_by_id = {g["id"]: g for g in manifest_data["groups"]}
    dispatch_picks = [
        group_id
        for group_id in groups_by_id
        if re.search(r"-[0-9a-f]{7}-before-after$", group_id)
    ]
    curated_picks = set(GALLERY_PICKS)
    all_groups = [
        groups_by_id[pick]
        for pick in dict.fromkeys([*GALLERY_PICKS, *dispatch_picks])
        if pick in groups_by_id
    ]
    page_manifest_path = SEO / "page-manifest.json"
    page_manifest = json.loads(page_manifest_path.read_text(encoding="utf-8"))
    pages_list = page_manifest.get("pages") or []
    by_slug = {
        entry.get("slug"): idx
        for idx, entry in enumerate(pages_list)
        if entry.get("pageType") == "gallery-project"
    }
    # Pre-seed used_titles with existing titles from untouched gallery pages so collisions never occur.
    used_gallery_titles: set[str] = set()
    for p in (ROOT / "gallery").glob("*.html"):
        if p.stem in target_ids:
            continue
        m = re.search(r"<title>(.*?)</title>", p.read_text(encoding="utf-8", errors="ignore"), flags=re.I | re.S)
        if m:
            used_gallery_titles.add(html.unescape(" ".join(m.group(1).split())).lower())

    rebuilt_entries: list[dict] = []
    for pick in dict.fromkeys([*GALLERY_PICKS, *dispatch_picks]):
        if pick not in target_ids:
            continue
        group = groups_by_id.get(pick)
        if not group:
            raise SystemExit(f"Gallery group not found in gallery-manifest.json: {pick}")
        generate_gallery_project(
            group,
            rebuilt_entries,
            indexable=gallery_should_index(group, curated_picks),
            siblings=all_groups,
            used_titles=used_gallery_titles,
        )
    for entry in rebuilt_entries:
        slug = entry["slug"]
        if slug in by_slug:
            pages_list[by_slug[slug]] = entry
        else:
            pages_list.append(entry)
    page_manifest["pages"] = pages_list
    atomic_write_json(page_manifest_path, page_manifest, indent=2)
    print(f"Surgically rebuilt {len(rebuilt_entries)} gallery page(s) and updated page-manifest.json.")
    return 0


def main() -> int:
    if len(sys.argv) >= 3 and sys.argv[1] == "--gallery-ids":
        ids = {s.strip() for s in sys.argv[2].split(",") if s.strip()}
        if not ids:
            raise SystemExit("--gallery-ids requires at least one gallery slug")
        return rebuild_gallery_ids(ids)
    manifest = build_manifest()
    if not manifest:
        raise SystemExit("Refusing to write empty seo/page-manifest.json")
    atomic_write_json(
        SEO / "page-manifest.json",
        {"generated": True, "version": VERSION, "pages": manifest},
        indent=2,
    )
    print(f"Wrote {len(manifest)} pages to manifest.")

    subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "encode-asset-paths.py")],
        check=True,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )
    from audit_gallery_refs import main as audit_gallery_refs
    from audit_image_refs import main as audit_image_refs

    if audit_gallery_refs() != 0:
        print("Gallery audit failed.", file=sys.stderr)
        return 1
    if audit_image_refs() != 0:
        print("Image ref audit failed.", file=sys.stderr)
        return 1
    print("Gallery audit passed.")
    print("Image ref audit passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

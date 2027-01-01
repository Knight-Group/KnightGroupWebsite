"""Unique FAQ intros, CTA copy, and trade-specific scope disclaimers for service pages."""

from __future__ import annotations

import hashlib
import re

FAQ_INTRO_TEMPLATES = (
    "Questions homeowners in {county} ask before booking {topic}.",
    "What to know about {topic} in {county} before you schedule.",
    "Straight answers about {topic} from a registered Safety Harbor handyman team serving {county}.",
    "Common {topic} questions across Safety Harbor, Clearwater, and {county}.",
    "Planning {topic}? Start with these homeowner questions we hear in {county}.",
    "Scope, pricing, and scheduling questions for {topic} in {county}.",
    "Before we roll a truck for {topic}, homeowners in {county} usually ask:",
    "Local {topic} FAQ — written for {county} homeowners, not a national template.",
)


def ensure_section_heading(content: str, heading_id: str, fallback: str) -> str:
    """Give a generated content section a real H2 and matching accessible ID."""
    heading = re.search(r"<h([2-6])([^>]*)>(.*?)</h\1>", content, flags=re.I | re.S)
    if not heading:
        return f'<h2 id="{heading_id}">{fallback}</h2>\n{content}'
    attrs = re.sub(r'\s+id=("[^"]*"|\'[^\']*\')', "", heading.group(2), flags=re.I)
    replacement = f'<h2 id="{heading_id}"{attrs}>{heading.group(3)}</h2>'
    return content[: heading.start()] + replacement + content[heading.end() :]


def insert_gallery_images_before_first_h2(content: str, images_html: str) -> str:
    """Place the before/after composite above the first section heading in gallery prose."""
    block = (images_html or "").strip()
    if not block:
        return content
    match = re.search(r"<h[2-6]\b", content, flags=re.I)
    if not match:
        return content + block
    pos = match.start()
    return content[:pos] + block + content[pos:]

CTA_LEAD_TEMPLATES = (
    "Share photos, your city, and a short description of the {topic} work — we reply with a written estimate before scheduling.",
    "Tell us the address, access notes, and what you want handled for {topic}. We confirm scope and pricing before tools come out.",
    "Describe the {topic} issue and upload pictures through our booking form or call (813) 649-3341 for urgent water or security concerns.",
    "List rooms affected and your target date for {topic}. Mixed punch lists are welcome — we quote the full scope upfront.",
    "Send dimensions, photos, and any parts you already purchased for {topic}. We confirm handyman scope versus licensed trade needs first.",
    "Note whether the property is owner-occupied or a rental turnover — it helps us plan {topic} visits across {county}.",
    "For {topic}, include close-ups and a wide shot of the work area. We follow up with a free written quote during business hours.",
    "Call for active leaks; otherwise book online with photos for {topic} in {county}. We confirm fit and pricing before work starts.",
)

PLUMBING_SCOPE_SLUGS = {
    "plumbing-services",
    "faucet-replacement",
    "sink-faucet-repair",
    "toilet-repair",
    "garbage-disposal-replacement",
    "shutoff-valve-repair",
    "drain-unclogging",
}

ELECTRICAL_SCOPE_SLUGS = {"electrical-work"}


def _topic_label(h1: str, slug: str) -> str:
    text = (h1 or slug.replace("-", " ")).strip().rstrip(".")
    if text.isupper():
        return text.lower()
    return text[0].lower() + text[1:] if text else slug.replace("-", " ")


def _slot(slug: str, modulo: int) -> int:
    digest = hashlib.sha256(slug.encode("utf-8")).hexdigest()
    return int(digest, 16) % modulo


def faq_intro(slug: str, h1: str, county_name: str = "Pinellas County") -> str:
    topic = _topic_label(h1, slug)
    template = FAQ_INTRO_TEMPLATES[_slot(slug, len(FAQ_INTRO_TEMPLATES))]
    return template.format(topic=topic, county=county_name)


def cta_lead(slug: str, h1: str, county_name: str = "Pinellas County") -> str:
    topic = _topic_label(h1, slug)
    template = CTA_LEAD_TEMPLATES[_slot(f"{slug}-cta", len(CTA_LEAD_TEMPLATES))]
    return template.format(topic=topic, county=county_name)


def scope_disclaimer_html(slug: str) -> str:
    if slug in PLUMBING_SCOPE_SLUGS or any(token in slug for token in ("plumb", "faucet", "toilet", "drain", "disposal", "shutoff", "sink")):
        body = (
            "<strong>Florida handyman scope notice:</strong> Knight Group Handyman Services LLC is experienced, "
            "registered, and insured for non-permitted kitchen and bath finish work (caulking, vanity and cabinet "
            "repairs, drywall/texture/paint closeout, and visual documentation) strictly under Florida’s $2,500 "
            "handyman cap (F.S. &sect; 489.103(9) &amp; &sect; 489.117(4)(a)1). We are not a state-licensed plumbing "
            "contractor; regulated plumbing, potable-water supply/drain connections, water heaters, repipes, sewer "
            "mains, and gas lines are referred to a Florida-licensed plumber. "
            "See <a href=\"/handyman-scope-florida\">handyman scope in Florida</a>."
        )
    elif slug in ELECTRICAL_SCOPE_SLUGS or "electrical" in slug:
        body = (
            "<strong>Florida handyman scope notice:</strong> Knight Group Handyman Services LLC is experienced, "
            "registered, and insured for non-electrical wall mounting, cover-plate and bulb swaps, battery "
            "replacements, and drywall/texture/paint closeout strictly under Florida’s $2,500 handyman cap "
            "(F.S. &sect; 489.103(9) &amp; &sect; 489.117(4)(a)1). We are not a state-licensed electrician; electrical "
            "wiring, circuits, panels, breakers, outlets, switches, hardwired fixtures, and electrical troubleshooting "
            "are referred to a Florida-licensed electrician. See "
            "<a href=\"/handyman-scope-florida\">handyman scope in Florida</a>."
        )
    elif slug == "emergency-services":
        body = (
            "<strong>Urgent property-damage response:</strong> Call (813) 649-3341 for active water, unsecured openings, "
            "or storm follow-up. Knight Group can stabilize what is lawful and safe (documentation, drying setup, "
            "hardware, temporary protection) during posted hours and after-hours callback. Panel work, new circuits, sewer "
            "mains, HVAC, roofing, and structural damage go to licensed trades. This is not a 24/7 dispatch "
            "operation. See <a href=\"/handyman-scope-florida\">handyman scope in Florida</a>."
        )
    else:
        body = (
            "<strong>Handyman scope notice:</strong> Knight Group Handyman Services LLC is experienced, registered, "
            "and insured for non-permitted handyman repairs strictly under Florida’s $2,500 aggregate cap "
            "(F.S. &sect; 489.103(9) &amp; &sect; 489.117(4)(a)1) — drywall, paint, trim carpentry, interior doors, "
            "screens, hardware, cabinets, caulking, and non-wire mounting. Florida licenses regulated electrical, "
            "plumbing, HVAC, gas, roofing, new-window installation, structural additions, and mold remediation over "
            "10 square feet; we identify those upfront and refer Florida-licensed contractors. "
            "See <a href=\"/handyman-scope-florida\">handyman scope in Florida</a>."
        )
    return f"""
<div class="kg-scope-disclaimer">
  <p>{body}</p>
</div>
"""

"""Gallery longform uniqueness, length, and PII guards."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from gallery_longform import build_gallery_longform  # noqa: E402
from gallery_public_web import alt_place_phrase, sanitize_page_text, strip_html_words  # noqa: E402
from gallery_scope import gallery_should_index, is_regulated_gallery_group  # noqa: E402
from schema_graph import build_graph_for_page, gallery_location_created  # noqa: E402


def _fence(slug: str, city: str, worker: str, notes: str) -> dict:
    return {
        "id": slug,
        "title": "Fence is falling down and needs to be put back up — before & after",
        "description": "Before-and-after proof",
        "cluster": "fence",
        "workerName": worker,
        "workerRole": "co-owner and Field Operations Lead",
        "workerKey": "vince" if "Vince" in worker else "tech",
        "cityName": city,
        "citySlug": city.lower().replace(" ", "-"),
        "countyName": "Pasco County" if "Richey" in city else "Pinellas County",
        "completedMonth": "August 2026",
        "workNotes": notes,
        "photoBefore": 3,
        "photoProcess": 2,
        "photoAfter": 3,
        "serviceLink": "/Services/carpentry-framing",
    }


def test_longform_is_unique_and_not_padded_for_search():
    a = build_gallery_longform(
        _fence(
            "fence-is-falling-down-and-needs-to-be-pu-b17b3ec-before-after",
            "Port Richey",
            "Vince Knight",
            "Reset leaning privacy panels and refastened the rails that had pulled free.",
        )
    )
    b = build_gallery_longform(
        _fence(
            "fence-repair-other-aaaaaaa-before-after",
            "Holiday",
            "Nicholas Alexopoulos",
            "Replaced a failed corner post and rebuilt the adjoining picket run.",
        )
    )
    assert a["word_count"] == strip_html_words(a["body_html"])
    assert a["word_count"] > 80
    assert a["body_html"] != b["body_html"]
    assert "What homeowners in this market actually search" not in a["body_html"]
    assert "because those phrases match the condition" not in a["body_html"]
    assert "How the" in a["body_html"]
    assert "Vince Knight" in a["body_html"]
    assert "Nicholas Alexopoulos" in b["body_html"]
    assert "Port Richey" in a["body_html"]
    assert "Holiday" in b["body_html"]
    assert "/Services/carpentry-framing" in a["body_html"]
    assert "/booking" in a["body_html"]
    assert "/llms.txt" in a["body_html"]
    assert "kg-howto-steps" in a["body_html"]


def test_longform_strips_ticket_pii():
    group = _fence(
        "fence-pii-bbbbbbb-before-after",
        "Port Richey",
        "Vince Knight",
        (
            "Work at 7324 Parrot Dr Apt 4B, Port Richey FL 34668 billed $263.39 "
            "on ticket KG-20260816-809A for Copeland Morgan LLC via Vendoroo "
            "(contact tenant@example.com or 727-555-0199). Reset leaning rails."
        ),
    )
    out = build_gallery_longform(group)
    body = out["body_html"]
    low = body.lower()
    assert "7324" not in low
    assert "parrot dr" not in low
    assert "34668" not in low
    assert "263.39" not in low
    assert "kg-20260816" not in low
    assert "copeland" not in low
    assert "vendoroo" not in low
    assert "tenant@example.com" not in low
    assert "555-0199" not in low
    assert "(813) 649-3341" in low
    assert "$150 first hour / $75 after" in body
    assert "$200 / $100" in body
    # Street-address stripping must not swallow closing HTML tags or subsequent headings.
    assert "<blockquote><p>" in body
    assert "</p></blockquote>" in body
    assert "<h2>How the fence repair was handled</h2>" in body


def test_sanitize_page_text_preserves_html_and_rates():
    raw = (
        "<blockquote><p>Visit 1400 Gulf to Bay Blvd Suite 200 billed $412.50 "
        "ticket KG-20260901-ABCD for ManageBuilding (owner@example.org / 813-555-0142) "
        "on a 3 way switch.</p></blockquote>"
        "<h2>Booking</h2><p>Published rates: $150 first hour / $75 after, specialty $200 / $100. "
        "Call (813) 649-3341.</p>"
    )
    cleaned = sanitize_page_text(raw)
    assert "1400" not in cleaned
    assert "Gulf to Bay" not in cleaned
    assert "412.50" not in cleaned
    assert "KG-20260901" not in cleaned
    assert "ManageBuilding" not in cleaned
    assert "owner@example.org" not in cleaned
    assert "555-0142" not in cleaned
    assert "3 way switch" in cleaned
    assert "</p></blockquote><h2>Booking</h2>" in cleaned
    assert "$150 first hour / $75 after" in cleaned
    assert "$200 / $100" in cleaned
    assert "(813) 649-3341" in cleaned


def test_alt_place_prefers_city():
    assert alt_place_phrase("Carrollwood", "Hillsborough County") == "Carrollwood FL"
    assert alt_place_phrase("  ", "Hillsborough County") == "Hillsborough County FL"
    assert alt_place_phrase("", "Pasco County") == "Pasco County FL"
    assert alt_place_phrase("", "") == "Pinellas County FL"


def test_gallery_location_created_expansion_cities():
    carrollwood = gallery_location_created("Carrollwood", "Hillsborough County")
    assert carrollwood["@type"] == "City"
    assert carrollwood["name"] == "Carrollwood, FL"
    assert carrollwood["containedInPlace"]["name"] == "Hillsborough County, Florida"
    trinity = gallery_location_created("Trinity", "Pasco County")
    assert trinity["name"] == "Trinity, FL"
    assert trinity["containedInPlace"]["name"] == "Pasco County, Florida"
    north = gallery_location_created("North Tampa", "Hillsborough County")
    assert north["@type"] == "AdministrativeArea"
    assert north["name"] == "Hillsborough County, Florida"
    lutz = gallery_location_created("Lutz", "Hillsborough County")
    assert lutz["@type"] == "AdministrativeArea"
    assert lutz["name"] == "Hillsborough County, Florida"

    # End-to-end check that build_graph_for_page uses gallery_location_created.
    sample_html = (
        '<div class="kg-gallery-facts" hidden data-worker="Vince Knight" '
        'data-worker-key="vince" data-city="Carrollwood" data-county="Hillsborough County" '
        'data-month="August 2026"></div>'
    )
    graph = build_graph_for_page(
        page_key="gallery-project",
        meta={
            "title": "Fence repair | Knight Group",
            "description": "Before-and-after proof.",
            "canonical": "https://www.knightgroup.com/gallery/sample-fence-before-after",
        },
        faq_entities=[],
        html_content=sample_html,
    )
    project_node = next(
        node for node in graph["@graph"] if node.get("@id", "").endswith("#project")
    )
    assert project_node["locationCreated"] == carrollwood


def test_live_gallery_manifest_uniqueness_and_pii_guards():
    manifest_path = ROOT / "GalleryImages" / "gallery-manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    groups = manifest.get("groups") or []
    assert groups, "Expected non-empty groups in GalleryImages/gallery-manifest.json"

    seen_bodies: dict[str, str] = {}
    ticket_re = re.compile(r"\b(?:KG|PM|KL|ST|FW)-?\d{8}-?[A-Z0-9]{3,}\b", re.I)
    email_re = re.compile(r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b", re.I)
    phone_re = re.compile(r"(?:\+?1[\s.-]?)?(?:\(?\d{3}\)?[\s.-]?)\d{3}[\s.-]?\d{4}")
    vendor_re = re.compile(r"\b(?:copeland|vendoroo|managebuilding)\b", re.I)

    for group in groups:
        gid = str(group.get("id") or "")
        out = build_gallery_longform(
            group,
            siblings=groups,
            licensed=is_regulated_gallery_group(group),
        )
        body = out["body_html"]
        assert out["word_count"] == strip_html_words(body), gid
        assert out["word_count"] > 80, gid
        assert body not in seen_bodies, f"Duplicate longform copy for {gid} and {seen_bodies[body]}"
        seen_bodies[body] = gid

        for chunk in [body, *(ans for _, ans in out["faqs"])]:
            assert not vendor_re.search(chunk), f"Vendor term leaked in {gid}"
            assert not ticket_re.search(chunk), f"Ticket ID leaked in {gid}"
            assert not email_re.search(chunk), f"Email leaked in {gid}"
            for phone in phone_re.findall(chunk):
                digits = re.sub(r"\D", "", phone)
                assert digits in {"8136493341", "18136493341"}, f"Unexpected phone {phone} in {gid}"


def test_dispatch_pages_are_indexable_except_vendor_titles():
    curated = {"fence-repair-before-after"}
    assert gallery_should_index(
        {"id": "fence-is-falling-down-and-needs-to-be-pu-b17b3ec-before-after", "title": "Fence"},
        curated,
    )
    assert not gallery_should_index(
        {"id": "copeland-morgan-llc-work-order-before-after", "title": "Copeland Morgan LLC: Work order"},
        curated,
    )
    assert gallery_should_index({"id": "fence-repair-before-after", "title": "Fence"}, curated)


def test_gallery_titles_are_unique_and_non_truncated():
    import importlib.util

    spec = importlib.util.spec_from_file_location("build_seo_pages", SCRIPT_DIR / "build-seo-pages.py")
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    # Identical raw titles in the same city must still produce distinct <=60-char titles without '...'
    dups = [
        {"id": "handyman-repair-1111111-before-after", "title": "Handyman repair — before & after", "cityName": "Clearwater", "countyName": "Pinellas County", "completedMonth": "July 2026"},
        {"id": "handyman-repair-2222222-before-after", "title": "Handyman repair — before & after", "cityName": "Clearwater", "countyName": "Pinellas County", "completedMonth": "August 2026"},
        {"id": "handyman-repair-3333333-before-after", "title": "Handyman repair — before & after", "cityName": "Clearwater", "countyName": "Pinellas County", "completedMonth": "August 2026"},
    ]
    used: set[str] = set()
    out = [mod.build_gallery_page_title(g, licensed=False, siblings=dups, used_titles=used) for g in dups]
    assert len(set(t.lower() for t in out)) == 3, out
    for t in out:
        assert len(t) <= 60, t
        assert "..." not in t, t
        assert t.endswith("| Knight Group"), t

    # Every gallery/*.html on disk must have a distinct <title>.
    seen: dict[str, str] = {}
    for html_file in sorted((ROOT / "gallery").glob("*.html")):
        raw = html_file.read_text(encoding="utf-8", errors="ignore")
        m = re.search(r"<title>(.*?)</title>", raw, re.I | re.S)
        assert m, f"Missing <title> in {html_file.name}"
        import html as html_mod
        title = html_mod.unescape(" ".join(m.group(1).split())).strip()
        key = title.lower()
        assert key not in seen, f"Duplicate gallery title {title!r} in {html_file.name} and {seen[key]}"
        seen[key] = html_file.name


if __name__ == "__main__":
    test_longform_is_unique_and_not_padded_for_search()
    test_longform_strips_ticket_pii()
    test_sanitize_page_text_preserves_html_and_rates()
    test_dispatch_pages_are_indexable_except_vendor_titles()
    test_gallery_titles_are_unique_and_non_truncated()
    test_alt_place_prefers_city()
    test_gallery_location_created_expansion_cities()
    test_live_gallery_manifest_uniqueness_and_pii_guards()
    print("gallery longform tests passed")

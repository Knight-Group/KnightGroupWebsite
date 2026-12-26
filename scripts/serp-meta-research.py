#!/usr/bin/env python3
"""Run Serper.dev SERP research for Knight Group — counties, services, geo, and core pages."""

from __future__ import annotations

import argparse
import csv
import os
import sys
import time
from collections.abc import Mapping
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

SCRIPT_DIR = Path(__file__).resolve().parent
ROOT = SCRIPT_DIR.parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from io_guards import atomic_write_json, atomic_write_text  # noqa: E402
from ops_paths import resolve_outreach_env_file  # noqa: E402
from serp_query_map import DEFAULT_LOCATION, build_full_page_query_map, query_locations  # noqa: E402

SEO = ROOT / "seo"
# Optional module-level override for callers/tests; otherwise resolved via env/ops_paths.
OUTREACH_ENV: Path | None = None
GSC_QUERIES = ROOT / "gsc-export-2026-06-03" / "Queries.csv"
SERPER_ENDPOINT = "https://google.serper.dev/search"
SITE_DOMAIN = "knightgroup.com"
REQUEST_DELAY_SEC = 1.0
SERPER_API_KEY_ENV = "SERPER_API_KEY"

PAGE_QUERY_MAP = build_full_page_query_map()


def _parse_serper_key_from_env_file(env_path: Path) -> str:
    if not env_path.is_file():
        raise FileNotFoundError(f"Serper env not found: {env_path}")
    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        if key.strip() == SERPER_API_KEY_ENV:
            token = value.strip().strip('"').strip("'")
            if token:
                return token
    raise RuntimeError(f"{SERPER_API_KEY_ENV} missing in {env_path}")


def load_serper_key(
    *,
    cli_env_file: str | Path | None = None,
    cli_outreach_root: str | Path | None = None,
    env: Mapping[str, str] | None = None,
    include_platform_defaults: bool = True,
    is_windows: bool | None = None,
) -> str:
    environ = os.environ if env is None else env

    if cli_env_file is not None and str(cli_env_file).strip():
        env_path = resolve_outreach_env_file(
            cli_env_file=cli_env_file,
            env=environ,
            repo_root=ROOT,
            required=True,
            include_platform_defaults=include_platform_defaults,
            is_windows=is_windows,
        )
        assert env_path is not None
        return _parse_serper_key_from_env_file(env_path)

    if cli_outreach_root is None and OUTREACH_ENV is not None:
        return _parse_serper_key_from_env_file(Path(OUTREACH_ENV))

    if cli_outreach_root is None:
        direct_token = (environ.get(SERPER_API_KEY_ENV) or "").strip()
        if direct_token:
            return direct_token

    env_path = resolve_outreach_env_file(
        cli_outreach_root=cli_outreach_root,
        env=environ,
        repo_root=ROOT,
        required=True,
        include_platform_defaults=include_platform_defaults,
        is_windows=is_windows,
    )
    assert env_path is not None
    return _parse_serper_key_from_env_file(env_path)


def normalize_domain(url: str) -> str:
    try:
        return urlparse(url).netloc.lower().removeprefix("www.")
    except Exception:
        return ""


def load_gsc_queries() -> list[dict[str, str]]:
    if not GSC_QUERIES.exists():
        return []
    rows: list[dict[str, str]] = []
    with GSC_QUERIES.open(encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        for row in reader:
            query = (row.get("Top queries") or "").strip()
            if not query:
                continue
            rows.append(
                {
                    "query": query,
                    "impressions": (row.get("Impressions") or "0").strip(),
                    "position": (row.get("Position") or "").strip(),
                }
            )
    return rows


def collect_queries() -> list[dict[str, Any]]:
    seen: set[str] = set()
    items: list[dict[str, Any]] = []

    def add(query: str, *, page: str, source: str, impressions: str = "", location: str = "") -> None:
        key = f"{query.strip().lower()}|{page}|{location or DEFAULT_LOCATION}"
        if not query.strip() or key in seen:
            return
        seen.add(key)
        items.append(
            {
                "query": query.strip(),
                "target_page": page,
                "source": source,
                "gsc_impressions": impressions,
                "location": location or query_locations(page),
            }
        )

    for page, queries in PAGE_QUERY_MAP.items():
        location = query_locations(page)
        for query in queries:
            add(query, page=page, source="page_map", location=location)

    for row in load_gsc_queries():
        query = row["query"]
        page = "index.html"
        for candidate_page, candidate_queries in PAGE_QUERY_MAP.items():
            if query.lower() in {q.lower() for q in candidate_queries}:
                page = candidate_page
                break
        # Avoid GSC mis-mapping to non-existent short city filenames.
        if not (ROOT / page).is_file() and page.endswith(".html") and not page.startswith("Services/"):
            page = f"{page.removesuffix('.html')}-handyman.html"
        if not (ROOT / page).is_file():
            page = "index.html"
        add(
            query,
            page=page,
            source="gsc",
            impressions=row["impressions"],
            location=query_locations(page),
        )

    return items


def fetch_serp(api_key: str, query: str, location: str) -> dict[str, Any]:
    import requests

    response = requests.post(
        SERPER_ENDPOINT,
        headers={"X-API-KEY": api_key, "Content-Type": "application/json"},
        json={
            "q": query,
            "gl": "us",
            "hl": "en",
            "num": 10,
            "location": location,
        },
        timeout=30,
    )
    response.raise_for_status()
    return response.json()


def summarize_organic(data: dict[str, Any]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for index, item in enumerate(data.get("organic") or [], start=1):
        if not isinstance(item, dict):
            continue
        link = str(item.get("link") or "")
        rows.append(
            {
                "position": index,
                "title": item.get("title"),
                "link": link,
                "domain": normalize_domain(link),
                "snippet": item.get("snippet"),
                "is_knightgroup": SITE_DOMAIN in normalize_domain(link),
            }
        )
    return rows


def summarize_places(data: dict[str, Any]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for item in data.get("places") or []:
        if not isinstance(item, dict):
            continue
        rows.append(
            {
                "title": item.get("title"),
                "address": item.get("address"),
                "rating": item.get("rating"),
                "ratingCount": item.get("ratingCount"),
                "phone": item.get("phoneNumber"),
                "website": item.get("website"),
            }
        )
    return rows


def infer_intent(query: str, organic: list[dict[str, Any]], places: list[dict[str, Any]]) -> str:
    q = query.lower()
    if places:
        return "local_service_map_pack"
    if any(token in q for token in ("price", "cost", "estimate", "quote")):
        return "pricing_estimate"
    if any(token in q for token in ("knight group", "knightgroup", "knight services")):
        return "brand_navigational"
    if any(
        token in q
        for token in (
            "near me",
            "pinellas",
            "clearwater",
            "safety harbor",
            "tampa",
            "hillsborough",
            "pasco",
            "holiday",
            "trinity",
        )
    ):
        return "local_service"
    domains = {row["domain"] for row in organic[:5]}
    if any("bbb.org" in d or "yelp." in d for d in domains):
        return "local_directory_mix"
    return "general_service"


def suggested_meta_description(row: dict[str, Any]) -> str:
    """Knight Group factual meta only. Competitor snippets are research input, never copy."""
    query = str(row.get("query") or "")
    page = str(row.get("target_page") or "")
    intent = str(row.get("intent") or "")

    locality = "Pinellas County"
    if "hillsborough" in query.lower() or "tampa" in query.lower():
        locality = "Hillsborough County"
    elif "pasco" in query.lower() or "holiday" in query.lower() or "trinity" in query.lower():
        locality = "Pasco County"

    if intent == "brand_navigational":
        return "Knight Group Handyman Services in Safety Harbor and Tampa Bay. Registered, insured repairs. Free written estimate."
    if intent == "pricing_estimate":
        return f"Handyman pricing in {locality}. $150 first hour, $75 after. No 2-hour minimum. Free written estimates."

    if page.startswith("Services/"):
        service = page.split("/")[-1].replace(".html", "").replace("-", " ")
        return (
            f"{service.title()} in {locality} from Knight Group in Safety Harbor. "
            "Registered and insured. Licensed trades referred when required. Free written estimate."
        )[:155].rsplit(" ", 1)[0]

    if page.endswith("-handyman.html"):
        city = page.replace("-handyman.html", "").replace("-", " ").title()
        return (
            f"{city} handyman from Safety Harbor: drywall, doors, caulk, screens, and punch-list repairs. "
            "Free written estimate."
        )

    if "sink repair" in query.lower():
        return "Sink diagnosis and finish repair in Clearwater and Pinellas County. Potable-water plumbing is referred. Free written estimate."
    return (
        f"Knight Group handyman help in {locality} from Safety Harbor. "
        "Registered and insured. Free written estimate."
    )


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run Serper.dev SERP meta research for Knight Group.")
    parser.add_argument(
        "--env-file",
        help="Path to a .env file containing SERPER_API_KEY (overrides SERPER_API_KEY / KG_SERPER_ENV_FILE).",
    )
    parser.add_argument(
        "--outreach-root",
        help="Path to OutreachEngine directory containing .env (overrides KG_OUTREACH_ROOT / auto-detection).",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    api_key = load_serper_key(
        cli_env_file=args.env_file,
        cli_outreach_root=args.outreach_root,
    )
    queries = collect_queries()
    generated_at = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
    results: list[dict[str, Any]] = []

    try:
        import requests

        request_errors: tuple[type[BaseException], ...] = (requests.RequestException,)
    except ImportError:
        request_errors = ()

    print(f"Running {len(queries)} Serper queries across {len(PAGE_QUERY_MAP)} pages...")
    for index, item in enumerate(queries):
        query = item["query"]
        location = item.get("location") or DEFAULT_LOCATION
        if index > 0:
            time.sleep(REQUEST_DELAY_SEC)
        try:
            data = fetch_serp(api_key, query, location)
        except request_errors as exc:
            results.append({**item, "error": str(exc)})
            print(f"ERROR {query} ({location}): {exc}")
            continue

        organic = summarize_organic(data)
        places = summarize_places(data)
        knight_hit = next((row for row in organic if row["is_knightgroup"]), None)
        top_competitors = [row for row in organic[:5] if not row["is_knightgroup"]]

        payload = {
            **item,
            "intent": infer_intent(query, organic, places),
            "knightgroup_rank": knight_hit["position"] if knight_hit else None,
            "knightgroup_result": knight_hit,
            "top_competitors": top_competitors,
            "competitor_title_angles": [row.get("title") for row in top_competitors[:3]],
            "competitor_snippet_angles": [row.get("snippet") for row in top_competitors[:3]],
            "map_pack": places[:3],
            "people_also_ask": [
                row.get("question")
                for row in (data.get("peopleAlsoAsk") or [])
                if isinstance(row, dict) and row.get("question")
            ][:3],
            "search_information": data.get("searchInformation"),
        }
        payload["suggested_meta_description"] = suggested_meta_description(payload)
        results.append(payload)
        rank = payload["knightgroup_rank"]
        print(f"OK   {query} @ {location} -> rank {rank if rank else 'not in top 10'}")

    report = {
        "generated_at": generated_at,
        "location_default": DEFAULT_LOCATION,
        "page_count": len(PAGE_QUERY_MAP),
        "query_count": len(results),
        "results": results,
    }
    json_path = SEO / "serp-meta-research.json"
    atomic_write_json(json_path, report, indent=2, ensure_ascii=False, trailing_newline=False)

    md_lines = [
        "# Knight Group Serper meta research",
        f"Generated: {generated_at}",
        f"Pages mapped: {len(PAGE_QUERY_MAP)}",
        f"Queries run: {len(results)}",
        "",
    ]
    for row in results:
        md_lines.append(f"## {row['query']}")
        md_lines.append(f"- Target page: `{row.get('target_page', '')}`")
        md_lines.append(f"- Location: {row.get('location', DEFAULT_LOCATION)}")
        md_lines.append(f"- GSC impressions: {row.get('gsc_impressions') or 'n/a'}")
        md_lines.append(f"- Intent: {row.get('intent', 'n/a')}")
        md_lines.append(f"- Knight Group rank: {row.get('knightgroup_rank') or 'not in top 10'}")
        if row.get("suggested_meta_description"):
            md_lines.append(f"- Suggested meta: {row['suggested_meta_description']}")
        if row.get("knightgroup_result"):
            hit = row["knightgroup_result"]
            md_lines.append(f"- Current title: {hit.get('title')}")
            md_lines.append(f"- Current snippet: {hit.get('snippet')}")
        if row.get("top_competitors"):
            md_lines.append("- Top competitors:")
            for comp in row["top_competitors"][:3]:
                md_lines.append(f"  - {comp.get('title')} | {comp.get('domain')}")
        if row.get("people_also_ask"):
            md_lines.append("- People also ask:")
            for question in row["people_also_ask"]:
                md_lines.append(f"  - {question}")
        if row.get("error"):
            md_lines.append(f"- Error: {row['error']}")
        md_lines.append("")

    md_path = SEO / "serp-meta-research.md"
    atomic_write_text(md_path, "\n".join(md_lines), encoding="utf-8")
    print(f"\nWrote {json_path.relative_to(ROOT)}")
    print(f"Wrote {md_path.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

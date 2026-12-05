# Post-Recrawl De-Cannibalization & Clearwater Gap Plan — `knightgroup.com`

- **Drafted:** 2026-12-05 (Neon / `[KG] Website - Knight Group`)
- **Sources:** `Website Audit\runs\knightgroup.com\2026-12-04\tier0-report.md`, `link-cannibal-audit.json`, `digest.json`, `modules\seo-engine\report.md`
- **Recrawl Gate Status:** **HOLD — ACTIVE (`18 STALE_CRAWL`, `0 7D_WAIT`, `0 ELIGIBLE`, `rewriteTitles=false`).**
- **Execution Gate:** Do **NOT** rewrite `<title>`, `<meta description>`, `<h1>`, or first-300-word intros on any of the URLs below until:
  1. `submit-indexing.mjs --site knightgroup.com --stale-crawl` has been run after the next live deploy,
  2. Google's `lastCrawlTime` is newer than live `Last-Modified` for the target URLs, and
  3. **7 complete GSC days** have elapsed post-recrawl so CTR / impression splits reflect the recrawled HTML.

---

## 1. UTM & Canonical Hygiene Audit (Verified Clean Today — 2026-12-05)

`link-cannibal-audit.json` flagged 2 parameter-bloat clusters (`4` variants on `/` with `1,097` wasted impr / `30` clicks; `26` variants on `/booking` with `104` wasted impr / `1` click).

- **Root Cause Confirmed:** 100% external **Google Business Profile** links (`?utm_source=google&utm_medium=gbp&utm_campaign=profile`, `?utm_source=google&utm_medium=gbp&utm_campaign=booking`, plus Reserve with Google `&gsas=1&ahbb=1&rwg_token=...`) and 2 legacy non-www hits (`http://knightgroup.com/`, `https://knightgroup.com/`).
- **On-Site Verification (`2026-12-05`):**
  - `index.html`: strict static `<link rel="canonical" href="https://www.knightgroup.com/">` and `<meta property="og:url" content="https://www.knightgroup.com/">`.
  - `booking.html`: strict static `<link rel="canonical" href="https://www.knightgroup.com/booking">` and `<meta property="og:url" content="https://www.knightgroup.com/booking">`.
  - **0 internal `utm_`, `fbclid`, or `gclid` hrefs** across all `360` HTML files.
  - **0 internal non-`www` (`http(s)://knightgroup.com`) hrefs** across all `360` HTML files.
  - `robots.txt`: does **not** disallow `?utm_*` (intentional — blocking query URLs in `robots.txt` prevents Googlebot from reading `<link rel="canonical">` and consolidating duplicates).
  - `JS/kg-form-guard.js` + `JS/kg-analytics.js`: capture `utm_source` / `utm_medium` / `utm_campaign` into `sessionStorage` and Formspree hidden inputs without altering canonical tags.
- **Next Action (after deploy):** Run `submit-indexing.mjs --site knightgroup.com --stale-crawl` so Google recrawls `/` and `/booking` and consolidates the 26 GBP parameter variants onto their canonical URLs.

---

## 2. Cluster A: `/pinellas-handyman` vs `/pricing`

### Evidence (`2026-12-04` GSC / `link-cannibal-audit.json`)
- Query **`handyman company pinellas`** (`905` impr, `0` clicks, pos `8.7`): splits between **`/pinellas-handyman`** (`177` impr, `20%` share, avg pos `8.51`) and **`/pricing`** (`147` impr, `16%` share).
- Query **`handyman plumber clearwater fl`** (`401` impr): splits between `/clearwater-handyman` (`61%`) and `/pricing` (`29%`).
- Query **`handyman quote`** (`429` impr): splits between `/pricing` (`57%`, pos `32.4`) and `/booking` (`43%`, pos `29.8`).
- **Structural cause:**
  - `/pricing` currently carries **`186` inbound internal links** vs `/pinellas-handyman`'s **`112`**.
  - Both share `$150 First Hour` + `Pinellas County` + `Handyman` in their primary tags:
    - `/pinellas-handyman` `<title>`: `Pinellas County Handyman | $150 First Hour` · `<h1>`: `Pinellas County handyman services`
    - `/pricing` `<title>`: `Handyman Pricing | $150 First Hour · No 2-Hr Min` · `<h1>`: `Handyman Pricing in Pinellas County, FL`

### Post-Recrawl Intent Split & Actions (HOLD Until Gate Clears)
| Role | Canonical Winner | Target Intent | Planned Post-Recrawl Changes |
| --- | --- | --- | --- |
| **Geo / "Company" Hub** | `/pinellas-handyman` | `handyman pinellas county`, `handyman company pinellas`, county-wide service coverage | Keep `Pinellas County Handyman` focus; update `<title>` post-recrawl to differentiate from pure rate queries (e.g., `Pinellas County Handyman Company | Registered & Insured | Knight Group`, keeping `$150/hr` in meta/body rather than cloning `/pricing`'s title prefix). Increase internal anchor text using `"Pinellas County handyman"` / `"Pinellas handyman company"` from service & gallery pages. |
| **Rates / Cost Hub** | `/pricing` | `handyman pricing`, `handyman rates`, `handyman by the hour`, `no 2-hour minimum` | Keep `/pricing` strictly focused on **rates, hourly vs. flat-rate comparison, and quote pricing**. Post-recrawl, shift `<h1>` from `"Handyman Pricing in Pinellas County, FL"` to `"Handyman Pricing & Hourly Rates ($150 First Hour)"` so it stops competing for `"handyman company pinellas"` while keeping `"Pinellas County"` in body copy and linking to `/pinellas-handyman` with anchor `"Pinellas County handyman routes"`. |
| **Quote / Intake** | `/booking` | `book a handyman`, `request handyman estimate` | Keep `/booking` strictly focused on the 4-field photo quote form; link `/pricing` -> `/booking` with `"book a free written estimate"` (not `"handyman pricing"`). |

---

## 3. Cluster B: `/clearwater-handyman` vs `/Services/home-repair-near-me`

### Evidence (`2026-12-04` GSC / `link-cannibal-audit.json`)
- Query **`home repair services clearwater fl`** (`437` impr, `0` clicks, pos `14.8`): **`/Services/home-repair-near-me`** captures **`60%`** (`261` impr, pos `12.21`) while **`/clearwater-handyman`** captures **`38%`** (`166` impr).
- **Structural cause:**
  - `/Services/home-repair-near-me` has **`43` inbound internal links** (`3×` more!) vs `/clearwater-handyman`'s **`14` inbound links**.
  - `/Services/home-repair-near-me` explicitly names Clearwater in its hero lead (`"across Safety Harbor, Clearwater, and Pinellas County"`), causing Google to rank the generic service page ahead of the dedicated Clearwater city landing page.

### Post-Recrawl Intent Split & Actions (HOLD Until Gate Clears)
| Role | Canonical Winner | Target Intent | Planned Post-Recrawl Changes |
| --- | --- | --- | --- |
| **Clearwater City Hub** | `/clearwater-handyman` | `handyman clearwater`, `home repair services clearwater fl`, `clearwater handyman` (`3,416` impr, pos `13.9`, `0` clicks) | 1) Raise inbound internal links to `/clearwater-handyman` from `14 -> 35+` (add contextual links from `/Services/home-repair-near-me`, `/Services/handyman`, `/Services/general-repairs`, `/clearwater-drywall-repair`, `/clearwater-sink-repair`, and Clearwater gallery pages using anchors `"Clearwater handyman"` / `"Clearwater home repair"`). 2) Post-recrawl, add `"Home Repair"` naturally to meta/H2s so `/clearwater-handyman` owns both `"handyman clearwater"` and `"home repair services clearwater fl"`. |
| **County-Wide "Near Me" Hub** | `/Services/home-repair-near-me` | `home repair near me`, `home repair services near me` | Post-recrawl, broaden hero lead away from singling out Clearwater (`"across Pinellas County from Safety Harbor"`) and add an explicit city-routing callout linking Clearwater searchers directly to `/clearwater-handyman` (`"Need Clearwater-specific scheduling and local jobs? Visit our Clearwater handyman page."`). |

---

## 4. `/clearwater-handyman` SERP Content Gap Closure (`storm damage` + `experience` + `nearby cities`)

### Evidence (`2026-12-04` `modules/seo-engine/report.md` & `tier0-report.md`)
- Query **`handyman clearwater`** (`340` impr, pos `16.7`, `0` clicks; page total `3,416` impr, pos `13.9`, `0` clicks).
- SEO Engine competitor gap analysis flagged:
  - **Missing topic:** `storm damage` (competitors cover post-storm / hurricane prep & water-damage follow-up in Clearwater).
  - **Trust / experience depth:** Highlighting Vince Knight's `15+` years journeyman plumbing background + `10+` years Florida property-management experience + `5.0` Google rating + registered & insured Florida LLC status (strictly license-safe — never claiming licensed plumber/electrician/GC/roofer).
  - **Nearby cities / local coverage clarity:** Explicit Clearwater neighborhoods (`Island Estates`, `Countryside`, `Coachman Ridge`, `North Clearwater`, `Clearwater Beach` / `Sand Key` corridor) + adjacent daily Pinellas routes linking directly to `/safety-harbor-handyman`, `/dunedin-handyman`, `/largo-handyman`, `/palm-harbor-handyman`, and `/pinellas-handyman`.

### Planned Post-Recrawl Additions (Into Durable `seo/geo-proof/clearwater-handyman.html` + `scripts/geo_faq_overrides.py`)
1. **Storm Damage & Post-Storm Clearwater Repairs Block** (durable inside `seo/geo-proof/clearwater-handyman.html`):
   - Practical pre-storm prep & post-storm punch lists inside handyman scope: lanai/window rescreening, soffit/fascia & loose trim touch-ups, fence/gate resetting, exterior caulking/weatherstripping, and interior drywall/ceiling stain repair once the moisture source is fixed.
   - Link to `/hurricane-repair-handyman-pinellas`, `/Services/water-damage-repair`, and `/clearwater-drywall-repair` (which now links 4 real Clearwater drywall gallery jobs).
   - Keep scope disclaimer explicit: roof replacement, structural framing, and permitted electrical/plumbing work are referred to licensed partners.
2. **Experience & Local Accountability Block:**
   - Surface Vince Knight's 15+ years journeyman plumbing background, 10+ years Florida property-management experience, registered & insured Safety Harbor dispatch, and 5.0 Google rating — linking `/plumber-background-handyman`, `/about#about-reviews`, and `/galleries`.
3. **Clearwater Neighborhoods & Nearby Cities Strip:**
   - Explicit route grid linking `/safety-harbor-handyman`, `/dunedin-handyman`, `/largo-handyman`, `/palm-harbor-handyman`, `/pinellas-park-handyman`, and `/st-petersburg-handyman` to strengthen Pinellas geo-mesh authority and eliminate cannibalization from Pasco/Hillsborough pages.
4. **Post-Recrawl Controlled Snippet Test (Only After 7D Wait Clears):**
   - Once `/clearwater-handyman` recrawls and 7 complete GSC days pass, test a single title/meta variant emphasizing `$150 First Hour · No 2-Hr Min · Registered & Insured` and measure 14-day CTR lift against baseline (`0.00%` CTR on `3,416` impr).

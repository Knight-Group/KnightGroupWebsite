# Knight Group SEO change log

Logged **2026-08-31** after Nick asked whether the “real leak” (CTR at positions 6–15, especially Clearwater) was already fixed, and whether we keep rewriting before Google recrawls.

**Decision: leave copy as-is.** Do not ship another title / meta / first-300-words pack until the freeze below lifts. **Allowed now:** GSC **Request indexing** on URLs whose `lastCrawlTime` is older than live `Last-Modified` — that can speed a recrawl; it does not change the site. CTR work can add customers only after one snippet is live **and** recrawled.

Canonical GSC control: `gsc-audit/2026-08-19/CONTROL-GROUP.md` (May 21–Aug 16: 119 clicks / 36,453 impressions / 0.33% CTR / position 21.1). Latest compare: `gsc-audit/2026-08-31/VS-CONTROL-GROUP.md`.

Live HTML ships from `E:\Handyman Ticket Manager\state\deploy\KnightGroupWebsite-production` only. Public rates stay **$150 / $75**, specialty **$200 / $100**.

---

## 2026-12-19 (LIVE DEPLOY — approved `"good push"` by Nick 09:06 ET): Visual Polish, Dark Theme Contrast, Floating Intent-Strip Seam Restoration, Top-Nav Update & JS/Form-Guard Wave (Neon / `[KG] Website - Knight Group`)

- **Scope:** Merged 6 recent `origin/main` gallery publishes (`0f051ee6..cbf40246`) cleanly alongside Dec 19 visual/contrast/nav/JS updates: `CSS/kg-redesign.css` + rebuilt `CSS/kg-redesign.min.css` (`55/55` valid `:not(` selectors, `0` `:not (` drops), `header.html` (`Home Watch` removed from top nav while preserving `/home-watch-pinellas` & footer/Services links; duplicate GTM script removed), `JS/includes.*` + `JS/kg-form-guard.js` anti-spam guard, `Images/KGHero_*.webp`, `pricing.html` unified dark theme, `index.html` floating `.kg-intent-strip` restored to live `height: 0` + `1px` rose-gold hairline + `top: calc(-1 * clamp(96px, 8vw, 118px))` + `+26–34px` clearance above `PREVIOUS JOBS` while keeping high-contrast white `h2` / `#fff5f5` pills / `#e2e8f0` copy, and minified JS/CSS cache-busters across tracked HTML pages.
- **Verification:** `validate-static-site.py` PASS across all HTML files, plus live Playwright Visual Triage Gate across `2560×1200`, `1440×900`, `1024×768`, and `390×844` on `/` and `/pricing`.

## 2026-12-05 (LIVE DEPLOY — approved `"push"` by Nick 18:10 ET): `/contact` Mobile CRO `100/100` + `/` & `/services` Hero LCP Wave 2 (Neon / `[KG] Website - Knight Group`)

- **Scope (4 files pushed to `origin/main` above `e2c7f26c`):** `contact.html`, `index.html`, `services.html`, `docs/SEO-CHANGE-LOG.md` (backups saved locally as `*.bak-20261205b-neon`). **Recrawl Gate strictly honored:** `0` diffs on `<title>`, `<meta description>`, `<h1>`, `<link rel="canonical">`, or parsed JSON-LD `@graph`.
- **`/contact` Mobile CRO (`99 -> 100/100`) & Speed:** Replaced the inline `59×20px` hero `<a href="booking">booking</a>` link with `>= 44×44px` `.kg-service-cta__actions` hero CTAs (`Send a quick message` -> `#contact-form-panel`, `Call or Text (813) 649-3341`, `Full estimate form` -> `/booking`, `Text photos` `sms:`), upgraded to minified/deferred `kg-redesign.min.css` (`id="kg-redesign-css"`), `kg-redesign.min.js`, `kg-analytics.min.js`, interaction+4s GTM, `includes.min.js?v=20261005-nav`, early preloads/CSS before JSON-LD, and `fetchpriority="low"` on mobile cutout `<img>`.
- **`/` Mobile Hero LCP & CLS (`3.04s` live PSI -> `2.41s` local gzip LH, `CLS 0.089 -> 0.000`, `0` render-blocking):** Moved preloads/CSS to top of `<head>` (`kg-redesign.min.css` discovery byte `49,454 -> 2,069`), inlined critical hero-panel & mobile grid CSS, switched mobile preload & `fetchpriority="high"` to the true LCP panel (`fixed-400w.webp`), fixed panel #4 `400w` srcset descriptor, and made `header.min.css` non-render-blocking.
- **`/services` Mobile Hero LCP (`2.86s` live PSI -> `2.03s` local gzip LH, Perf `99`, `CLS 0.000`):** Moved preloads/CSS/deferred scripts above JSON-LD (byte `21,004 -> 1,191`) and set mobile cutout `<img>` to `fetchpriority="low"`.
- **Verification:** `validate-static-site.py` PASS (`363/363` HTML), Recrawl Gate + JSON-LD parity `0` diffs, Playwright `6/6` mobile routes `smallTapTargets = 0` / `0px` overflow / `0` errors + `390px`/`1440px` visual checks clean, local gzip Lighthouse Mobile: `/` Perf `98` / LCP `2.41s` / CLS `0.000`, `/services` Perf `99` / LCP `2.03s` / CLS `0.000`, `/contact` Perf `97` / LCP `2.46s` / CLS `0.000`.

## 2026-12-05 (LIVE DEPLOY `e2c7f26c`): Tier 0 Speed/CRO/Canonical + Dec 3–4 Full-Funnel Growth Wave pushed to `origin/main` (Neon / `[KG] Website - Knight Group`)

- **Approved & Deployed:** Merged `origin/main` (`7c060f85`, preserving all 3 recent gallery publishes and our upgraded `property-manager-handyman.html`), rebuilt `sitemap.xml` (`363` URLs, `validate-static-site.py` PASS), fast-forwarded `main`, and pushed **`e2c7f26c`** (`7c060f85..e2c7f26c`) to `origin/main`.
- **GitHub Actions:** `static-site` PASS, `pages-build-deployment` PASS, `Submit IndexNow URLs` PASS.
- **Live Verification (100% PASS — zero rollback needed):**
  - **HTTP & `Last-Modified`:** `9/9` routes (`/`, `/services`, `/about`, `/pricing`, `/booking`, `/property-manager-handyman`, `/Services/handyman`, `/home-watch-pinellas`, `/clearwater-drywall-repair`) returned HTTP `200`, updated `Last-Modified: Sat, 05 Dec 2026 20:59:16–17 GMT`, and `0` frozen-tag (`<title>`, `<meta description>`, `<h1>`, `<link rel="canonical">`) diffs.
  - **Live Playwright (`390×844` & `1440×900`):** `18/18` checks PASS — `0px` horizontal overflow, `0` broken hero images, `0` console/page errors, `smallTapTargets = 0` on all 9 routes, `trustCueNearFold = true` on `/pricing`, and `0` critical/serious Axe violations.
  - **Live GA4 Key Events (Formspree & `/g/collect` intercepted — zero test leads sent):** Confirmed `phone_click`, `sms_click`, `form_submit`, and `generate_lead` fire cleanly on live `/`, `/pricing`, and `/Services/handyman`.
- **GSC Indexing (`submit-indexing.mjs --site knightgroup.com --stale-crawl`):** Sitemap re-submitted via API (`1/1`); GSC UI daily URL inspection quota was already exhausted today (`0` requested, `18` `STALE_CRAWL` URLs queued for next daily quota window).

## 2026-12-05: Tier 0 Speed (Pillar 7), Mobile CRO (Pillar 6), & UTM/Canonical Hygiene (Pillar 2) on local PR branch `feat/tier0-speed-cro-canonical-20261205` (Neon / `[KG] Website - Knight Group`)

**Staged & committed locally on branch `feat/tier0-speed-cro-canonical-20261205` — NOT pushed to `origin/main`.** Backups written beside every modified file as `*.bak-20261205-neon`. **Zero `<title>`, `<meta description>`, `<h1>`, `<link rel="canonical">`, or hero-lead edits** (Recrawl Gate strictly honored for all 18 `STALE_CRAWL` URLs).

1. **Mobile Speed (Pillar 7 — `/` & `/services` + core routes):**
   - Generated minified production bundles (`CSS/kg-redesign.min.css` `165.6KB -> 130.4KB`, `JS/kg-redesign.min.js` `24.9KB -> 18.9KB`, `JS/kg-analytics.min.js` `15.8KB -> 9.9KB`, `JS/kg-google-reviews.min.js` `6.3KB -> 4.2KB`) and re-minified `JS/includes.min.js` (`43.7KB -> 28.7KB`) while fixing a site-wide `prefetchPartial()` bug that double-fetched `header.html` (`40.3KB`) and `footer.html` (`15.3KB`) on every page.
   - Broke up `JS/kg-redesign.js` `DOMContentLoaded` long tasks via `requestIdleCallback` and eliminated duplicate re-init of body animations/mosaics on `kg-includes-ready`.
   - **`index.html` (`/`):** Preloaded the actual mobile LCP image `/Images/hero-panels/after-400w.webp?v=20261202-perf` (`fetchpriority="high"`, `media="(max-width: 1100px)"`), set `fetchpriority="high"` on its `<img>`, scoped desktop-only `knight-hero-cutout-680w.webp` preload to `media="(min-width: 1101px)"`, removed redundant CORS `<link rel="preload" as="fetch">` tags, and wired minified CSS/JS with `id="kg-redesign-css"` (prevents `includes.min.js` from re-injecting unminified CSS).
   - **`services.html` (`/services`):** Replaced 2000ms GTM loader with interaction + 4000ms fallback, deferred render-blocking `kg-analytics.min.js`, scoped desktop cutout preload to `media="(min-width: 761px)"` so `7.2KB` `/Images/Knight-Hammer.webp` gets full mobile priority, removed `data-kg-enter="left"` on hero CTAs, wired minified CSS/JS + `kg-form-guard.js` UTM attribution.
   - **Gzip Lighthouse Mobile Verification (5-route average: Perf `99.0/100`, Avg LCP `1.92s` — targets `>=92` & `<2.5s`):** `/` Perf `96`, LCP `2.26s`, TBT `0ms` (vs PSI `74` / `3.38s` / `613ms`); `/services` Perf `99`, LCP `1.81s`, TBT `110ms`, CLS `0` (vs PSI `83` / `2.88s` / `413ms`); `/about` `100` / `1.89s` / `0ms`; `/pricing` `100` / `1.82s` / `0ms`; `/booking` `100` / `1.81s` / `0ms`.
2. **Mobile CRO (Pillar 6 — Tap Targets `>= 44×44px` + `/pricing` Near-Fold Trust Cue):**
   - Updated `CSS/kg-redesign.css` (`CSS/kg-redesign.min.css`), `CSS/header.css` (`CSS/header.min.css`), and `index.html` inline critical CSS so all mobile above-fold primary CTAs (`.kg-btn`, `.pricing-hero__cta-primary`, and `.header-btn-primary.kg-header-call`) enforce `min-height: 44px; min-width: 44px` on mobile (`--kg-btn-min-height: 2.75rem`). Verified `smallTapTargets = 0` on `/`, `/about`, `/services`, `/pricing`, and `/booking` at `390×844` (`0` overflow, `0` critical/serious Axe).
   - Added high-contrast near-fold trust strip on `pricing.html` (`Registered & insured in Florida · 5.0 Google rating · 15+ years plumbing & property-management experience`) right under hero CTAs — verified `trustCueNearFold = true` on `390×844`.
3. **UTM / Canonical Hygiene & Post-Recrawl Plan (Pillar 2):**
   - Verified strict static self-referencing canonicals (`https://www.knightgroup.com/`, `https://www.knightgroup.com/booking`), `0` internal `utm_`/`fbclid`/`gclid` hrefs, and `0` internal non-`www` hrefs across all `360` HTML files (`validate-static-site.py` PASS, `0` frozen-tag diffs).
   - Drafted `docs/POST-RECRAWL-DECANNIBALIZATION-PLAN-2026-12-05.md` covering `/pinellas-handyman` vs `/pricing`, `/clearwater-handyman` vs `/Services/home-repair-near-me`, and `/clearwater-handyman` (`storm damage` + `experience` + `nearby cities`), gated strictly behind post-recrawl + 7D wait.

## 2026-12-04: `/goal` Full-Funnel Calls, Visibility, Clicks & Jobs Wave staged locally (Neon / `[KG] Website - Knight Group`)

**Staged locally only (combined with Dec 3 wave; NOT pushed to `origin/main`).** Backups written beside every modified file as `*.bak-20261204-neon`. **Zero title, meta description, H1, canonical, URL, or hero-lead rewrites** (Recrawl-Before-Rewrite enforced: fresh `2026-12-05` `verified-readonly` audit [14/14 modules `[ok]`, `0` Schema/Axe/Crawl defects] shows `STALE_CRAWL=18`, `ELIGIBLE=0`, `snippetPolicy.rewriteTitles=false`).

1. **`/Services/handyman` (`#1` query cluster: `14,200+` GSC impr, `28` GA4 sessions / `0` conv):** Added above-the-fold hero CTAs (`Get a free written quote` -> `#handyman-sidebar-heading`, `Call (813) 649-3341`, `Text photos` `sms:`), upfront published pricing (`$150/$75`, no 2-hour minimum, specialty `$200/$100`, payment options), fast Pinellas scheduling/triage & Florida handyman-vs-licensed-partner scope clarity, verified Pinellas gallery job-proof links, fixed L714 duplicate `"in Pinellas County, FL in Pinellas County"` typo, expanded FAQs `2 -> 7` (preserving live Q1–Q2 verbatim) + emitted 7-Q `FAQPage` JSON-LD, added `kg-site-config.js` + `kg-form-guard.js` (`defer`) for UTM attribution, deferred `canonical-redirect.js` & `kg-analytics.js`, moved GTM to interaction + 4s fallback, aligned `header.min.css?v=20261005-nav`, and added sidebar `sms:` link.
2. **Home Watch Funnel (`scripts/build-home-watch-pages.py` + all 5 Home Watch pages — `110` GA4 sessions on `/home-watch-pinellas` + `/home-watch-pricing`, `0` conv):** Replaced immediate `<head>` blocking GTM with interaction + 4s fallback, deferred `canonical-redirect.js` & `kg-analytics.js`, added `kg-site-config.js` + `kg-form-guard.js` (`defer`) for UTM attribution, upgraded hero cutout to responsive `400w/680w/960w` srcset without `data-kg-enter="right"`, aligned `header.min.css?v=20261005-nav`, added above-the-fold Hero CTAs (`Request Home Watch setup`, `Call (813) 649-3341`, `Text photos` `sms:`), and fixed serious Axe color-contrast bug (`1.17:1` -> `#9a2f2f` crimson on white) on `.kg-pricing-sidebar-form` links (`Sample visit report`). Published Home Watch rates (`$329/$189/$125`) untouched.
3. **Homepage (`index.html` — `#1` landing page: `441` GA4 sessions, `9` conv):** Wired `kg-site-config.js` + `kg-form-guard.js` (`defer`) + `data-kg-guard` on `#heroEstimateForm` so GBP (`utm_source=google&utm_medium=gbp&utm_campaign=profile`) & organic UTMs attach to Formspree leads; added high-contrast 1-tap `sms:` photo-text link under the hero form; added `""` to `FAQ_SCHEMA_SLUGS` to emit 7-Q `FAQPage` JSON-LD matching existing visible FAQs. Preserved all Dec 2 WebMCP + lazy-load optimizations untouched.
4. **Clearwater Drywall durable job proof (`seo/geo-proof/clearwater-drywall-repair.html`, `scripts/geo_faq_overrides.py`, `clearwater-drywall-repair.html` — #4 Pinellas Gap, `478+` impr, pos `14.7`):** Added regeneration-safe proof block linking all 4 verified Clearwater drywall/wall gallery jobs (Kevin & Vince; zero client names/addresses/prices), 4-step photo-quote process, `GEO_FAQ["clearwater-drywall-repair"]` (8 Qs keeping live Q1–Q5 verbatim), and 8-Q `FAQPage` JSON-LD.
5. **`/about` (`31` GA4 sessions, `61.3%` bounce, `0` conv) + Top Service Money Pages (`Services/home-repair-near-me.html`, `Services/cabinet-repair.html`, `Services/drywall-repair.html`, `Services/small-jobs.html`) + Durable Generators (`scripts/build-seo-pages.py`, `scripts/service_sidebar.py`, `scripts/schema_graph.py`):** Deferred blocking scripts & moved GTM to interaction+4s on `/about`, fixed stripped double-space punctuation, removed scroll-reveal delays, added hero Quote/Call/Text CTAs + 6-Q `FAQPage` JSON-LD. Upgraded shared generator/sidebar templates (responsive cutout, deferred `canonical-redirect.js`, `header.min.css?v=20261005-nav`, `kg-site-config.js` + `kg-form-guard.js`, hero Quote/Call/Text CTAs, sidebar `sms:` link) and selectively rebuilt ONLY those 5 targeted pages + emitted `FAQPage` JSON-LD (zero mass regeneration).
6. **Checks (100% PASS):** `compileall` exit 0; `validate-static-site.py` 360/360 HTML PASS; `verify-schema-graph.py` 16/16 modified pages OK; frozen-tag diff `0` mismatches across all 16 HTML pages; local Playwright `32/32` viewports (`390×844` & `1440×900`) PASS (`0` overflow, `0` broken images, `0` critical/serious Axe, `15/15` `utm_source=google` Formspree attribution, `16/16` `phone_click`/`sms_click`, `4/4` `form_submit`+`generate_lead` verified locally, screenshots visually inspected).

## 2026-12-03: Verified-readonly audit + Top 3 bottom-of-funnel call/lead fixes staged locally (Neon / `[KG] Website - Knight Group`)

**Staged locally only — NOT pushed to `origin/main`.** Backups written beside every modified file as `*.bak-20261203-neon`. **Zero title, meta description, H1, canonical, URL, or hero-lead rewrites** (Recrawl-Before-Rewrite enforced: after the Dec 2 20:22 ET deploy [`Last-Modified: Thu, 03 Dec 2026 03:19:55 GMT`], `STALE_CRAWL=18`, `ELIGIBLE=0`, `snippetPolicy.rewriteTitles=false`).

1. **`/booking` speed + mobile-first quote form + 1-tap `sms:` + `FAQPage` JSON-LD (`booking.html`, `CSS/kg-redesign.css`, `scripts/schema_graph.py`):** Deferred 3 render-blocking scripts (`canonical-redirect.js`, `kg-site-config.js`, `kg-analytics.js`), moved GTM boot to user-interaction + 4s fallback (matching `/pricing` PSI 99), aligned `header.min.css?v=20261005-nav`, removed scroll-reveal `data-kg-enter` on `.kg-contact-prose`/`.kg-contact-form-panel`, added `@media (max-width: 900px) { .kg-booking .kg-contact-form-panel { order: -1; } }` so phones see the 4-field form first below the hero, fixed stripped double-space punctuation in form/trust/FAQ copy, wired 1-tap `sms:` photo-text links, and emitted 4-question `FAQPage` JSON-LD. Evidence: PSI `/booking` mobile LCP `3.16s` (worst on site, Perf `81`, TBT `416ms`), GA4 #1 converting page (`5.71%` conv rate, `57.1%` bounce).
2. **`/property-manager-handyman` above-the-fold vendor CTAs + frictionless vendor form + `sms:` + `FAQPage` JSON-LD (`property-manager-handyman.html`, `scripts/schema_graph.py`):** Added hero CTAs (`Add us as your vendor`, `Download W-9 & COI (ZIP)`, `Call or Text (813) 649-3341`), clearly labeled `#vendor-form` photos as `(optional — skip for vendor setup)` with 1-tap `sms:` photo-text links in body & sidebar, wired `kg-site-config.js` + `kg-form-guard.js` (`defer`) for outreach UTM attribution, deferred `canonical-redirect.js`, aligned `header.min.css?v=20261005-nav`, and emitted 6-question `FAQPage` JSON-LD. Evidence: GA4 #4 real landing page (`49` sessions, `67.3%` bounce, `0` conversions) + `outreach / email` (`69` sessions, `0` conversions); GSC `commercial handyman near me` (`395+` impr, pos `30.4`).
3. **`/pricing` conversion + UTM attribution + 1-tap `sms:` + `FAQPage` JSON-LD (`pricing.html`, `scripts/schema_graph.py`):** Added hero anchor straight to inline quote form (`#pricing-sidebar-heading`) + 1-tap `Text photos` (`sms:`) in hero and sidebar, wired `kg-site-config.js` + `kg-form-guard.js` (`defer`) + `data-kg-guard` on the sidebar quote form for UTM/landing-page attribution, aligned `header.min.css?v=20261005-nav`, and emitted 6-question `FAQPage` JSON-LD matching existing visible FAQs. Public rates (`$150/$75`, `$200/$100`) untouched. Evidence: GSC #3 highest-impression page (`4,251` impr, `11` clicks, pos `13.9`), GA4 `42` sessions / `57.1%` bounce / `0` conversions.

## 2026-12-02: Verified-readonly audit + Top 3 call/lead changes staged locally (Neon / `[KG] Website - Knight Group`)

**Staged locally only — NOT pushed to `origin/main`.** Backups written beside every modified file as `*.bak-20261202-neon`. **Zero title, meta description, H1, canonical, URL, or first-300-word intro changes** (Recrawl-Before-Rewrite enforced: 2026-12-02 GSC inspection shows `STALE_CRAWL=9` vs live `Last-Modified: Fri, 27 Nov 2026 15:48:55 GMT`, `7D_WAIT=9` crawled Nov 27–Dec 1, `ELIGIBLE=0`, `snippetPolicy.rewriteTitles=false`).

1. **Site-wide `header.min.css` CLS 1.905 fix + `/services` conversion upgrade (`JS/includes.js`, `JS/includes.min.js`, `services.html`):** Fixed `ensureHeaderStyles()` so it never mutates an already-loaded `header.min.css` `<link>` href in-place (loads versioned sheet in parallel and swaps only on `load`), eliminating the unstyled mega-menu paint race behind PSI `/services` mobile CLS `1.905` (Perf `64`; GA4 `/services` 30 sessions, 80% bounce, 0 conv). Aligned `/services` header CSS to `?v=20261005-nav`, added a hero `Call or Text (813) 649-3341` button (`tel:+18136493341`), and added a 3-field inline quote form card + 1-tap photo-text `sms:` link in the closing section.
2. **Durable Pinellas local job-proof + `FAQPage` JSON-LD for `/st-petersburg-handyman` & `/safety-harbor-handyman` (`seo/geo-proof/st-petersburg-handyman.html`, `seo/geo-proof/safety-harbor-handyman.html`, `seo/geo-proof/README.md`, `scripts/geo_faq_overrides.py`, `scripts/schema_graph.py`, `st-petersburg-handyman.html`, `safety-harbor-handyman.html`):** Added regeneration-safe real before-and-after job proofs (11 St. Petersburg gallery jobs across 8 write-ups; 16 Safety Harbor gallery jobs across 9 write-ups with Vince attribution kept), nearby Pinellas city links, 4-step photo-quote process, `tel:` + `sms:` + `/booking` CTAs, and matching `FAQPage` JSON-LD (9 Q&A St. Pete, 10 Q&A Safety Harbor; live Q1–Q5 preserved verbatim). Evidence: GSC `/st-petersburg-handyman` 1,180 impr / 0 clicks / pos 17.0 (GA4 6 sessions, 0 conv) and `/safety-harbor-handyman` 903 impr / 1 click / pos 18.4 (GA4 10 sessions, 0 conv; KG home base & GBP city).
3. **`/contact` mojibake trust fix + mobile 390px form-grid unbreak + 1-tap `sms:` photo-text CTA + `FAQPage` JSON-LD (`contact.html`, `CSS/kg-redesign.css`):** Fixed all 9 visible broken `?` characters in hero eyebrow, form subtitle, textarea placeholder, submit button (`Sending…`), popular routes intro, and Business Hours (`Monday–Friday: 8:00 AM – 5:00 PM`); fixed a CSS cascade bug in `CSS/kg-redesign.css` where `.kg-contact-main-grid`, `.kg-contact-routes`, and `.kg-contact-hours-grid` were declared after the `@media (max-width: 760px)` collapse and clipped the mobile contact form off the right edge at 390 px; removed scroll-reveal `data-kg-enter` on `.kg-contact-prose`/`.kg-contact-form-panel` so the form renders immediately on mobile; upgraded the "Text photos" FAQ link from `tel:` to `sms:+18136493341?body=...` and added a 1-tap photo-text link under the Call button; aligned header CSS to `?v=20261005-nav`; emitted 4-question `FAQPage` JSON-LD matching visible FAQs. Evidence: GA4 #2 real landing page (136 sessions, 3 conv).

**GSC recrawl queue (not run yet — read-only audit only):** 9 inspected URLs remain stale vs Nov 27 `Last-Modified` (`/Services/handyman`, `/service-areas`, `/Services/electrical-work`, `/Services/plumbing-services`, `/home-watch-pinellas`, `/home-watch-pricing`, `/home-watch-checklist`, `/property-manager-handyman`, `/florida-snowbird-departure-checklist`) — run `node "C:\KnightApps\Website Audit\GSC\tools\submit-indexing.mjs" --site knightgroup.com --stale-crawl` when ready.

## 2026-11-27: Wave 1 UX, gallery hub 0-orphan sync, and PM/Pinellas body-only upgrades (Neon / kg-web)

Body copy, CSS, and generator fixes only. **Zero title, meta description, H1, canonical, or URL changes** (Recrawl-Before-Rewrite respected: `/clearwater-handyman`, `/largo-handyman`, `/tampa-handyman`, `/pricing` are held on stale-crawl recrawl only).

- **Homepage 390px mobile hero clipping (`CSS/kg-redesign.css`):** Added bounded `@media (max-width: 768px)` width/wrap constraints on `.kg-hero-copy`, `.kg-hero-copy__main`, `.kg-hero__lead`, `.kg-hero__actions`, and `.kg-hero-proof-aside` to prevent right-edge clipping at 390px.
- **Gallery 0-orphan hub sync (`scripts/sync-gallery-hub.py`, `galleries.html`, `package.json`):** Created deterministic, idempotent `scripts/sync-gallery-hub.py` (with `--check` CI mode) that preserves the `KGWG hand-added` block byte-for-byte, writes `<!-- GALLERY-INDEX:BEGIN/END -->` covering all 266 `gallery/*.html` pages (0 orphans, down from 205/266 unlinked), and sets a valid 1x1 transparent GIF `src` on `#gallery-lightbox-img` (fixing the broken-image audit finding on `/galleries`).
- **Property Manager / Commercial conversion (`property-manager-handyman.html`, `index.html`):** Upgraded `/property-manager-handyman` hero cutout to responsive WebP `srcset` + `fetchpriority="high"` (removing `data-kg-enter="right"`), added anonymous commercial kitchen/restroom & spa work-order proof (zero client names, zero PM rates, license-safe), and linked the homepage "Commercial and small business" card to `/property-manager-handyman`.
- **Pinellas County durable job proof & FAQPage (`seo/geo-proof/pinellas-handyman.html`, `scripts/build-seo-pages.py`, `scripts/geo_faq_overrides.py`, `scripts/schema_graph.py`, `pinellas-handyman.html`):** Wired `geo_proof_block(slug)` into county generation, added real photographed Safety Harbor / Pinellas Park / Clearwater / Largo jobs + 8 Pinellas FAQs + `FAQPage` JSON-LD schema.

## 2026-11-21 11:57 AM ET: homepage reposition, Pinellas first (KG Web Growth, local commit, not pushed)

- **What:** `index.html` body only. New hero H1 "Pinellas County repairs and punch lists, handled without the runaround.", Safety Harbor-based eyebrow, core team plus bench, PM/HOA/commercial scope section, permitted and licensed-trade work "through licensed partners", Pinellas city links (St. Petersburg, Clearwater, Safety Harbor, Largo, Pinellas Park, Dunedin, Palm Harbor, Oldsmar, Seminole, Tarpon Springs, Gulfport), and a small secondary Pasco/Hillsborough card. Removed the visible "shop at 1225 7th St S" line. Added a plain promise to reply within 24 hours (hero lead and process step 1). Commercial card no longer lists fixture or lighting swaps. Homepage sitemap lastmod updated by `scripts/build-sitemap.py`.
- **Unchanged:** title, meta description, canonical, URLs, JSON-LD (the LocalBusiness streetAddress is untouched), and the existing sitewide licensing wording (fan/fixture/switch/outlet service card, Journeyman Plumber mentions), which is a separate fix Nick has not approved.
- **Why:** Nick's Nov 20 Pinellas-first positioning; picks relayed by Grok Bot as approved Nov 21, 11:50 AM ET; Nick's own approval to be verified before push.
- **Checks:** `validate-static-site.py` pass, sitemap idempotent, compileall pass, JSON-LD parses, 91 homepage internal refs resolve, no horizontal overflow at 390x844 or 1440x900, Lighthouse mobile local 66/100/100/100 (origin/main baseline 64/100/100/100).
- **Undo:** `git revert <sha of this commit>`. Backup tag (local): `backup/pre-kgwg-reposition-ship-20261121` = 6f7f4358.

## 2026-10-22: materials wording on pricing and payment policy

Body copy only. Titles, meta descriptions, and H1s unchanged. Labor rates unchanged: $150/$75 standard, $200/$100 specialty.

- `/pricing` materials note and FAQ no longer say materials are billed at cost-plus. They say materials are priced separately and the charge is on the written estimate. No percentage.
- Payment policy section 7 no longer says "Material Markup" or "industry-standard markup." Purchased materials are charged as shown on the written estimate.
- The franchise comparison sentence on `/pricing` is unchanged. It describes other companies' markups.

## 2026-10-19: C3 answer page `/pre-listing-punch-list` (Grok Bot)

- **New URL:** `/pre-listing-punch-list` — checklist-style pre-sale punch list for Pinellas/Tampa Bay homeowners and realtors (doors, paint, drywall, hardware, screens, caulk, minor fixture work on existing connections). Free written quotes from photos; no free in-person estimates. Anonymous; no client names.
- **Not** a commercial realtor hub (deferred to avoid cannibalizing `/property-manager-handyman`).
- **Internal links (body only):** home Guides band → snowbird, rental turnover, hurricane, pre-listing; `/services` hub card; light link + related card on `/property-manager-handyman` realtor section.
- **No title / meta / H1 / canonical changes** on any existing page (60-day SEO tag rule).
- Sitemap regenerated via `scripts/build-sitemap.py` (page-manifest trust-guide entry).

## 2026-10-06: Home Watch discovery + Tampa/Pasco upgrades + orphan gallery links (Grok Bot)

- **Home Watch:** top-nav + mobile link to `/home-watch-pinellas`; footer adds Home Watch pricing. Pinellas city/hub pages get a "Leaving town? Schedule Pinellas Home Watch" CTA (pricing + sample report links). `geo_expansions.py` keeps the HW related-resources line for future regenerations. No title/meta/H1 changes.
- **Tampa / Pasco / Hillsborough:** body sections explaining Safety Harbor dispatch (no storefront), route-fit booking CTA, and cross-links between hubs/cities.
- **Orphans:** 12 gallery URLs with zero inbound HTML links (matches Ahrefs count) added to `/galleries` crawlable list.

## 2026-10-05: /join form_type + no Formspree file uploads (Grok Bot)

- Hidden `form_type` on `/join` is now `contractor_application` (was inferred as `homeowner` by `JS/includes*.js` / `kg-analytics.js`).
- File upload inputs stay removed; applicants email W-9, GL COI, and workers' comp/exemption to nknight@knightgroup.com. Form fields kept: confirm_1099, gl_carrier, workers_comp_status, email_docs, etc. Titles/meta/H1 unchanged.

## 2026-10-04 (evening): free written quotes restored in body copy (Grok Bot, Nick's clarification)

- A free WRITTEN quote from details and photos is accurate; only free IN-PERSON estimates are not offered. Body CTAs now say "Request a free written quote" / "Get a free written quote from photos". FAQ answers now say "Send details and photos for a free written quote. We don’t do free in-person estimates; phone quotes are usually close, get revised on site if the scope changes, and work starts once you sign." /booking FAQ is back to "Is the estimate really free?", answered "Yes, the written quote is free…". ReserveAction name: "Request a free written handyman quote". Generators updated. Titles, meta, and H1 unchanged (they already say "free written estimate", which is accurate).

## 2026-10-04 (midday): materials markup and estimates policy (Grok Bot, Nick's direction)

- **Materials:** removed the public materials markup percentage from `/pricing` (materials note and FAQ). The page then said materials are billed at cost-plus and itemized on the invoice. That cost-plus wording was replaced on 2026-10-22; see the entry above. Removed the same percentage from the `repair-meta-descriptions.py` template, which was not live. No percentages remain on the site, in llms.txt, or in the vendor packet. The PM page adds "Preferred materials pricing for repeat-work vendors" with no percentage.
- **Estimates policy:** there are no free in-person estimates. We quote by phone or from photos; a quote can be revised on site, and work starts with a signed agreement.
  - Body CTAs, sidebars, gallery CTAs, and FAQ answers were updated on index, about, booking, pricing, Services/handyman, payment policy, and about 280 generated pages, together with their generator sources.
  - The ReserveAction name is now "Request a handyman quote".
  - Titles, meta descriptions, and the booking H1 were NOT changed (freeze). About 231 meta descriptions, their JSON-LD description mirrors, and the booking title/H1 still say "free (written) estimate"; they need Nick's call under the 60-day tag rule.

## 2026-10-04 (later): Nick's answers applied (Grok Bot)

- **Property manager path (A1, follow-up):** `/property-manager-handyman` keeps its title, meta, H1, and existing sections. It adds "Portfolio pricing for multi-property clients" and "Priority care for repeat clients" (no percentages or rates published), plus a work-order/photo closeout list and one FAQ sentence. Footer gets a sitewide "Property manager or business? Add Knight Group as your vendor" CTA linking to `#vendor-form`. Vendor packet README and zip are refreshed with the same wording; the PDFs are unchanged. `scripts/sync-vendor-packet.py --readme-only` rebuilds them without Vendor Info.
- **NAP / Maps link (A6, site side only):** Sunbiz L24000528363 (ACTIVE), the site schema, and the live Google listing all read Knight Group, 1225 7th St S, Safety Harbor, FL 34695, (813) 649-3341. Schema `hasMap`/`sameAs`, `seo/business-facts.json`, `seo/knight-group-business-entity.json`, and `llms.txt` now point to cid 11011723676705284668. The old cid 10508624668428370015 resolved to no listing. GBP was not touched.
- **Expansion order:** Tampa first, Pasco later.
- No title/meta changes. Sitemap lastmod moved to 2026-10-04 on pages whose schema changed (a real content change).

## 2026-10-04: safe quick wins (Grok Bot, Nick's standing approval)

No title, meta description, or H1 changes on existing pages. No URL changes. Separate commits so each can be reverted.

- **Client names out of public files:** 5 unreferenced gallery images renamed to `before-after-rental-property-repair*`; client name removed from this log. Old names remain in git history (public repo). The Dispatch worker already sanitizes new asset slugs (since Oct 1).
- **Home page speed:** `build-homepage-job-carousel.py` now serves `-640w` carousel images with `loading="lazy"` and is idempotent. It was adding 2 blank lines to `index.html` on every run (2,360 blank lines, ~63 KB), which also made ~337 of 357 worker commits in 24 h whitespace-only deploys. index.html 181 KB -> ~118 KB.
- **Sitemap lastmod:** content-hash based (`seo/sitemap-lastmod.json`), seeded from git history. Unchanged pages keep their date instead of all reading "today".
- **Property manager / commercial path:** header link "Property Managers" (desktop + mobile), `/property-manager-handyman` body: who we serve (PMs/HOAs, realtors/investors, commercial facilities), anonymous vendor work, `#vendor-form` CTA, intake fields (client type, portfolio size, `form_type=property_manager`). Title/meta/H1 unchanged. No new response-time or NTE promises.
- **New page:** `/Services/tv-mounting` (specialty $200/$100, license-safe: no new outlets). Linked from small jobs and home repair (link only, words unchanged on the money page).
---

## Freeze (in effect 2026-08-31 — lifted for one title test 2026-09-12)

Do **not** rewrite titles, meta descriptions, H1s, or first-300-word intros on money pages (city URLs, `/`, `/pricing`, `/Services/handyman`, `/Services/home-repair-near-me`) until **both**:

1. Google’s last crawl of `/clearwater-handyman`, `/tampa-handyman`, `/temple-terrace-handyman`, and `/pricing` is **after** the live `Last-Modified` of **Fri, 28 Aug 2026 17:48:40 GMT**, and
2. There are **7 complete GSC days** after that recrawl.

Next scheduled **measure** (not rewrite): first business day of September, per `docs/MONTHLY-SEO-MONITOR.md`. Run the API audit. If Clearwater’s `lastCrawlTime` is still 2026-08-22, request indexing (`submit-indexing.mjs --stale-crawl`), log “still waiting,” and stop. Do not write new titles.

```powershell
node E:\Website Audit\GSC\tools\submit-indexing.mjs --site knightgroup.com --stale-crawl
```

**Still allowed during freeze:** GSC **Request indexing** / `--stale-crawl` on URLs Google has not fetched since the Aug 28 host `Last-Modified` (this can speed recrawl; it is not a content change); factual error fixes; Home Watch (do not score vs Aug 19); related-card image deploys (on-page UX, not SERP CTR); Dispatch/ops. **Not allowed:** a new CTR title pack, city URL adds/merges, Lutz GBP, `"North Tampa"` as Schema.org City.

The `$150 First Hour` snippet is **live** as of host `Last-Modified` **Sun, 13 Sep 2026 01:50:01 GMT** on `/pricing`, `/clearwater-handyman`, `/largo-handyman`, and `/tarpon-springs-handyman`. Freeze again until Google recrawls those URLs after that timestamp **and** 7 complete GSC days exist. Do not write another title pack. Do not request GSC indexing until the next day.

---

## What Google is actually seeing (2026-08-31)

Live public titles match **git HEAD** (`origin/main`), last hosted **2026-08-28 17:48 GMT**. They do **not** match the dirty working tree.

| URL | Live title (what the host serves) | Google last crawl (URL Inspection 2026-08-31) |
| --- | --- | --- |
| `/clearwater-handyman` | Clearwater Handyman \| Pinellas County \| Knight Group | **2026-08-22T19:12:16Z** — before Aug 23/25/28 ships |
| `/tampa-handyman` | Tampa Handyman \| Hillsborough County \| Knight Group | **2026-08-22T19:12:16Z** |
| `/temple-terrace-handyman` | Temple Terrace Handyman \| Hillsborough County \| Knight Group | **2026-08-22T19:16:31Z** |
| `/pricing` | Handyman Pricing \| $150 First Hour · $75 After \| Pinellas FL | **2026-08-22T19:13:17Z** |
| `/` | Pinellas Handyman \| No 2-Hour Minimum \| Knight Group | 2026-08-29T18:12:27Z (after Aug 28 host) |
| `/Services/handyman` | Handyman Pinellas County FL \| Knight Group | 2026-08-30T02:47:47Z (after Aug 28 host) |

Clearwater GSC (Jun 2–Aug 28 vs control): still **1 click / 3,962 impressions / ~0.03% CTR / position ~17**. That window mostly predates a recrawl of the current live HTML. Do not treat that as a failed experiment.

---

## Changes already made (do not redo)

| When | What | Shipped live? | Notes |
| --- | --- | --- | --- |
| 2026-07-08 | `0d477ed` GSC growth plan, metadata, crawl fixes | Yes (historical) | First systematic SEO pass |
| 2026-07-29 | `33d8089` “Fix CTR-killing metas…” (`scripts/fix-ctr-metas-20260729.py`) | Yes | Clearwater title then: `Clearwater Handyman Near You \| Free Estimate \| Knight Group` |
| 2026-08-19 | GSC **control group** (May 21–Aug 16) | Measure only | 119 / 36,453 / 0.33% / 21.1. Do not score Home Watch vs this. |
| 2026-08-21 | `d0770e4` gallery before/after | Yes | Not a SERP title change |
| 2026-08-22 | `ed64f81` Clearwater snippet + Temple Terrace graph; `ece3740` About/geography. Deploy + sitemap resubmit + indexing requests (`E:\Website Audit\GSC\runs\2026-08-22`) | Yes | Control file says titles/metas/OG/Home Watch/North Tampa signals ship on/after this date. **This is the crawl Google still has for Clearwater.** |
| 2026-08-23 | `fe0de43` “tighter money-page titles” | Briefly in git | Clearwater became `Clearwater Handyman \| $150 First Hour · $75 After`. Remediation doc said re-run GSC 7–14 days later. **Google never recrawled Clearwater after this.** |
| 2026-08-25 | `8f4bead` homepage photos, sticky booking, curated service photos | Yes (overwrote Aug 23 titles) | Clearwater title changed **away** from `$150` to `Pinellas County \| Knight Group`. CTR regression bundled into a photo ship. |
| 2026-08-26 | `[ctr-pack-20260826]` in `seo/meta-descriptions.json`; `scripts/apply-gsc-ctr-titles.py` | **No** | Script is untracked (`??`). Source-only. |
| 2026-08-28 | `2ca1047` gallery longform | Yes | Host `Last-Modified` Fri Aug 28 17:48 GMT. Titles still the Aug 25 geographic set. |
| 2026-08-29 | This chat: titles/metas/intros/links/schema CTR pack + related-card after-stills | **No** | Working tree dirty. Source Clearwater: `Clearwater Handyman \| $150 First Hour` + Island Estates / Countryside / Coachman meta. Related stills are on-page UX, not SERP CTR. |
| 2026-08-31 | Full GSC audit vs control | Measure only | Clicks +36, impressions +8,938, CTR +0.01 pp. Leak unchanged on Clearwater / `handyman near me`. Homepage recrawled Aug 29; handyman hub Aug 30. |
| 2026-08-31 | Recrawl-before-rewrite baked into Website Audit + GSC `--stale-crawl`. **Request indexing** on 10 URLs whose crawl was older than live Last-Modified (pricing, Clearwater, Tampa, Temple Terrace, service-areas, electrical, plumbing, three Home Watch pages). 10/10 requested, 0 errors. Snowbird + About were stale too but over the 10/day cap. | GSC only — **no site copy change** | `GSC/runs/2026-08-31/knightgroup.com/submit-indexing`. This can speed Google fetching the Aug 28 HTML. It does not guarantee a crawl date. |
| 2026-09-01 | Microsoft Clarity (`wgzcqjrxjd`) wired into `JS/kg-analytics.js` on production host only; city pages boot it from `canonical-redirect.js`. Ahrefs 99 left alone (IndexNow / title-changed notices are not a rewrite trigger). | JS in production deploy; **no title/meta/H1 pack** | Do not treat Ahrefs “148 IndexNow” or “title changed” as errors. |

Clearwater title history in git (same URL, four snippets in ~5 weeks):

1. Jul 29: `…Near You | Free Estimate | Knight Group`
2. Aug 22: snippet matched to impressions (geographic / Pinellas era leading into Aug 23)
3. Aug 23: `$150 First Hour · $75 After`
4. Aug 25–live: `Pinellas County | Knight Group`
5. Uncommitted Aug 29: `$150 First Hour` (not live)

---

## Will more CTR work increase customers?

**Yes, for this leak and similar ones** — city and “near me” queries already at positions **6–15** with almost no clicks (Clearwater 3,962 impressions / 1 click; `handyman near me` 3,735 / 3 clicks). Those people already see a Knight Group result. A better snippet (price, no 2-hour minimum, local proof) is how they become callers. That is the same play for Largo, home-repair-near-me, and other 6–15 clusters. It is **not** a reason to add city URLs or merge pages.

**No, not from another rewrite this week.** Google’s Clearwater snippet is still the **Aug 22** crawl. Rewriting source again does not change what searchers see. The Aug 23 `$150` title never got a recrawl test because Aug 25 replaced it before Google came back.

Do **not** expect CTR work to move queries at position 20+ into customers the same way. Those need rank, not only snippet.

---

## Lift the freeze when

- URL Inspection: Clearwater / Tampa / Temple Terrace / pricing `lastCrawlTime` > 2026-08-28T17:48:40Z, **and**
- 7 complete GSC days after that, then compare those URLs and the query clusters in `CONTROL-GROUP.md` (not Home Watch).

If CTR is still ~0.03% on Clearwater **after** that window, then it is fair to ship the **existing** uncommitted `$150` pack (or confirm live already has it) — not to invent new copy.

---

## 2026-09-08 — `/join` 1099 application (ops, not a snippet pack)

Shipped a quiet **independent contractor application** at `/join`. Collects contact, W-9, GL COI, and workers’ comp or Florida exemption. Linked from **footer + About only** — not homepage, not city/money pages, not the main nav. Title/meta say 1099/apply, not “handyman near me.” Sitemap priority **0.40**. Public retail stays **$150/$75**, specialty **$200/$100**. No Vince 75/25 or 1099 2/3 splits published. `/join` body (not title/meta) states typical **contractor pay** on general jobs: **$75 first hour / $50 each hour after per job**, variable on other scopes — labeled as contractor pay, not homeowner pricing.

GSC last-3-months looking weaker on average position is consistent with **niche expansion** (Home Watch, North Tampa signals, more query mix) plus crawls that still predate live HTML on several money URLs. **Do not** treat that chart as a reason to rewrite titles. Freeze above still holds.

**Gallery pipeline (same day, not a content pack):** auto job pages already get 750+ word unique copy, canonical, OG, JSON-LD (WebPage / ImageObject / HowTo / FAQ), and sitemap inclusion. “Scope & Routing” is the existing service hub (e.g. `/Services/plumbing-services`), not a second URL per image. “View Job Details” is `/gallery/{id}`. `clip_title` no longer chops the brand to `Knight G...`. `publish-before-after-gallery.py` now runs `build-seo-pages.py --gallery-only` so adding a composite does **not** rewrite city/money HTML. Existing gallery HTML was **not** mass-regenerated (avoids a lastmod storm during the freeze).

---

## 2026-09-11 — `/property-manager-handyman` vendor packet (not a money-page snippet pack)

Rebuilt the existing URL `https://www.knightgroup.com/property-manager-handyman` (it was a generated stub: one repeated sentence and homeowner FAQs). This is **not** a new URL, **not** a new GBP, and **not** a second company’s page.

**Vendor is Knight Group Handyman Services LLC only.** FEIN 33-2557284, Sunbiz L24000528363, Safety Harbor remit address, W-9 / GL COI / officer WC exemptions. Honest that the LLC does **not** yet have a company WC policy. No PM-client/vendor-network rates. No subcontractor LLCs named or listed.

**Keywords:** GSC (Jun 2–Aug 28) already has `commercial handyman near me` (645 imp / 0 clicks / pos 26.5) and `property maintenance handyman` (1 click). Google Trends explore 429’d during research; the page uses those GSC terms plus PM vendor language (work order, AppFolio/Buildium invite, certificate of insurance) instead of homeowner “near me” stuffing. Title: `Property Manager Handyman | Vendor Packet | Pinellas`. ~1,000 unique body words. Internal links to rental turnover, Home Watch, Florida scope, pricing, Pinellas, general repairs.

**Freeze unchanged.** Did not rewrite city / homepage / pricing / `/Services/handyman` titles, H1s, or intros. Sitemap lastmod bumped **only** for `/property-manager-handyman` (and rental-turnover if that page gained a vendor-page pointer).

**Public packet download (same day):** `/vendor/knight-group-vendor-packet.zip` plus individual PDFs (filled W-9 with EIN, GL COI, both officer WC exemptions, Sunbiz, services one-pager). **Not** in the zip: ACH, additional-insured endorsements, company WC policy, driver’s licenses. Nick’s personal Gmail is redacted on the public exemption copy. Refresh with `scripts/sync-vendor-packet.py`.

**Related-card images (same day):** unique Knight Group job stills per destination; About card uses a face-heavy Vince crop. Not a SERP title pack.

**Shipped live:** 2026-09-11 via `origin/main`. Did **not** ship the uncommitted `$150 First Hour` money-page title pack.

---

## 2026-09-12 — Fixture / fan / basic plumbing scope (factual, not a title pack)

Nick flagged `/handyman-scope-florida` for saying licensed trades are required for ceiling fans, fixtures, outlets, switches, and plumbing that connects to drinking water. That came from an over-strict DBPR consumer-guidance rewrite, not from how Knight Group actually works in Pinellas.

**Correct public scope:** ceiling fans, light fixtures, switches, like-for-like outlets, and basic plumbing that does **not** need a permit (faucets, toilets, sinks, shutoffs, traps — not opening walls, not sewers). Still not a licensed plumber, electrician, or GC. New circuits, panel work, in-wall plumbing, sewers, gas, roofing, structural, HVAC remain referred.

**Hillsborough:** same fixture/fan work when no permit is required; copy now says Hillsborough permit rules can be tighter than Pinellas and we confirm on the estimate.

Did **not** rewrite city / homepage / pricing / `/Services/handyman` titles or the uncommitted `$150` pack. Electrical/plumbing **service** titles went from “Assessment” back to the work they actually sell.

**Shipped live:** 2026-09-12 via `origin/main`. Fixture/fan/basic plumbing copy only. Money-page titles stay geographic on live.


---

## 2026-09-12 — Expansion gallery geography (factual, not a title pack)

Misspelled ticket city **Carolwood** did **not** block posting. `KG-20260716-DFC8` already had a composite plus `/galleries` + `/gallery/ceiling-drywall-patch-2f1127e-before-after`. The city map treated the typo as unknown → copy/schema said Pinellas. Ticket city corrected to Carrollwood. Catalog, hub JSON-LD, and detail page now say **Carrollwood / Hillsborough**. Image alts use catalog city/county instead of hardcoded Pinellas. Hub crawl list now includes the expansion job pages. **No Lutz URL, no fake Tampa/Lutz jobs.** Freeze unchanged.

**Real expansion jobs with photos (all already had composites + both gallery surfaces):**

| Place | Ticket | Surfaces |
| --- | --- | --- |
| Carrollwood | KG-20260716-DFC8 | `/gallery/ceiling-drywall-patch-2f1127e-before-after` |
| Trinity | KG-20260731-26A9 | toilets, ballast light, wall outlet |
| Port Richey | KG-20260816-809A | fence reset |

Zero completed Lutz jobs. Zero completed Tampa jobs (one cancelled PM work order, no photos). Future Lutz/Tampa jobs will publish the same two surfaces from Dispatch; Lutz copy will not get a `/lutz-handyman` slug.

---

## 2026-09-12 — Astra plan (distribution, tracking, one title test)

Astra’s read of the 2026-09-12 pack: organic traffic cannot fill several workers; Home Watch/PM have almost no search exposure; Clearwater/Largo/pricing have impressions without clicks; ticket app must be the lead authority. Implemented in that order. **Did not scale paid ads.**

**Phase 1 — PM outreach.** Knight Group vendor first-touch and follow-up now land on `/property-manager-handyman?utm_source=outreach&utm_medium=email&utm_campaign=pm-vendor` plus the public packet zip. Home Watch emails use `utm_campaign=home-watch`. Next OutreachEngine KG send uses those URLs. No Saturday blast; no brand mix.

**Phase 2 — Lead tracking.** `generate_lead` still fires only on `/thank-you` (`form_success`), not on `form_submit`. Events include `form_type` (`homeowner` / `property_manager` / `home_watch`). `sms_click` is tracked. Localhost / Electron / `utm_source=internal|test` do not send GTM/gtag. Formspree → tickets now store `landing_page`, `form_type`, and UTM columns. **Nick:** in GA4 Admin → Events, mark `generate_lead`, `phone_click`, and `sms_click` as key events. Do not mark `form_submit`. Do not run `kg-live-gbp-ga4.py`.

**Phase 3 — Money pages (freeze wait for the Aug 28 HTML is over).** URL Inspection 2026-09-12: Clearwater last crawl **2026-08-31T13:53:02Z**, pricing **2026-08-31T13:53:01Z** — after live Last-Modified **2026-08-28 17:48 GMT**, and more than 7 complete GSC days have passed. Applied the **existing** `$150 First Hour` snippet only on `/pricing`, `/clearwater-handyman`, `/largo-handyman`, `/tarpon-springs-handyman` — not a fourth invented pack. Homepage, Tampa, Temple Terrace, and other city URLs were restored to HEAD geographic titles after a leftover mass `$150` pack was found in the working tree. Also added documented Dispatch jobs (below the intro), rate-card call/photo-estimate actions, and Clearwater drywall patch/texture/finish copy (Carrollwood ceiling patch is not claimed as Clearwater). **Not live until Nick deploys.** Live host `Last-Modified` is still **Sat, 12 Sep 2026 18:50:38 GMT**; live Clearwater/Largo/Tarpon titles remain geographic. Restart the snippet freeze from the next deploy’s `Last-Modified`.

**Phase 4 — Indexing (checked).** Requested indexing on 10 URLs, 0 errors: pricing, Clearwater, Largo, Tarpon Springs, Clearwater drywall, PM, three Home Watch pages, `/Services/handyman`. Output: `GSC/runs/2026-09-12/knightgroup.com/submit-indexing`. Sitemap API resubmit reported already-processed. Daily quota is used; do not submit another 10 today. After the `$150` source pack deploys, request indexing again the **next** day.

GSC Pages URL lists (Sep 3 snapshot) are now mapped in `GSC/runs/2026-09-12/knightgroup.com/indexing-map/`:

- **74 discovered-not-indexed:** 58 gallery, 13 service, 2 city satellites (`/largo-toilet-repair`, `/dunedin-trim-repair`), 1 `/services` hub.
- **8 crawled-not-indexed:** mostly gallery/`http://` junk/noindex policy. Keep PolicyPages excluded.
- High-importance money/PM/Home Watch URLs already appear in GSC performance. Do **not** demand 100% indexing of galleries.
- Next indexing day: the 13 service URLs plus the documented job galleries now linked from pricing/Clearwater/Largo/drywall.

**Phase 5 — Home Watch first route.** Did **not** redesign Home Watch or change `$329/$189/$125`. CSV of existing KG customers: `E:\Handyman Ticket Manager\state\marketing-exports\home-watch-first-route-2026-09-12.csv` (Keith/Tina Slater and Jeanette first). Saturday: Nick reviews and emails; no Google Voice.

**Phase 6 — Paid ads.** Not launched. Gate before any spend: (1) Nick marks `generate_lead`, `phone_click`, and `sms_click` as GA4 key events; (2) a few real tickets show `form_type` + UTM; (3) the ticket app, not `form_submit`, is the lead count. Organic search cannot carry a five-worker schedule.

**External mentions:** relationship list at `E:\Handyman Ticket Manager\state\marketing-exports\kg-partner-mentions-2026-09-12.csv`. Keith Slater / JK Slater first. No directory spam. No extra social-platform engineering.

**Astra alignment pass (same day, before commit).** PM vendor and realtor emails now ask about vacant-house / snowbird inquiries they don’t service, with tracked Home Watch URLs. Clearwater cites Kevin Poe’s Google review and the GBP. Largo/Tarpon “related” copy now has real internal links. `/Services/handyman` links the 13 discovered-not-indexed service URLs that belong on that hub. Ticket page shows website attribution; `scripts/export-lead-outcomes.py` maps those tickets to booked / completed / lost / collected. Temple Terrace was left on the geographic title (examine for profitable coverage; not this sprint’s title test).

**Clearwater query inspection (Astra §2, GSC query.csv through Sep 9).** Page `/clearwater-handyman` is the local-handyman destination: `handyman clearwater` 858 imp / 2 clicks / pos 20.7; `clearwater handyman` 48 / 0 / 14.9; `clearwater handyman services` 209 / 1 / 22.4. `clearwater drywall repair` 57 / 0 / 17.1 belongs on `/clearwater-drywall-repair` (724 page impressions), not the city page. Sitewide `handyman near me` is still 4,006 / 3 / pos 14.4 — visibility plus wording, not a new city-page batch. Temple Terrace query `handyman temple terrace fl` averaged pos 6.2 with five clicks; coverage stays geographic unless Nick confirms profitable Hillsborough routing. Paid ads remain off. GBP Maps/call metrics are still a data gap and not a blocker.

---

## 2026-09-12 evening — Astra live-site correction (shipping via origin/main)

Astra verified the **live** host: main features were present, but Home Watch intake, PM proof, and copy cleanup were still incomplete. Pricing was left alone. **Did not request indexing** (quota already used). **Did not change** money-page titles/metas/H1s except Tampa’s on-page hero lead (factual routing). **Did not change** Home Watch `$329/$189/$125`. **Did not launch ads.**

**1. Home Watch intake + sample report (first).** Pinellas form is now **6 customer-facing fields, 5 required** (name, phone, email, city, plan + optional notes). Dropped property type, sqft, away frequency, interior/pool/gate, start date. Rates sit in the hero and in a table under the first paragraph. New page `/home-watch-sample-report` is a labeled **SAMPLE** (fictional Safety Harbor vacant house, not a real owner file, not a licensed inspection). Generator: `scripts/build-home-watch-pages.py` — edit that or a rebuild overwrites the HTML.

**2. Property-manager proof + trial work order.** `/property-manager-handyman` now has `#sample-closeout` (real Largo gate photos, SAMPLE-WO-1847 label), two documented jobs (Largo gate, Clearwater rodent-hole), and `#first-paid-work-order` — one **paid** ticket at published `$150/$75`, not a free trial. No invented PM company names. No PM-client rates.

**3. Sitewide copy/title cleanup.** Homepage tags no longer say “Local trust layer,” “Geo and route coverage,” or “Google reviews and map proof.” Clearwater opening no longer says “already showing up for Clearwater searches.” Tampa hero/body/FAQ now lead with northwest Tampa / Westchase / Town 'n' Country / Carrollwood; Hyde Park is confirm-first; duplicate kitchen/bath bullet removed. Related-card `Doors &amp;amp;amp; windows` collapsed to `Doors &amp; windows` (52 files); `service_related.py` unescapes before escaping once so a future related-card pass does not re-stack ampersands. Gallery ticket names **Bedroom** and **Attic Drywall - Return Visit** are now customer problem/result titles on those two job pages, related-card labels, catalog, and gallery-manifest. **Did not mass-regenerate galleries** (no lastmod storm).

**4. Text Photos.** Header Call is `tel:`. A separate **Text Photos** control uses `sms:+18136493341` (customer texts *to* 813-649-3341). Mobile menu has the same. Home Watch and PM sidebars match. `sms_click` tracking was already in `includes.js`. Never send Voice SMS from here.

**Review count.** Left **12**. `data/google-reviews.json` last fetched **2026-08-21**. Did not invent a new GBP total. Did not run `kg-live-gbp-ga4.py`.

**Still not confirmed by this pass:** form delivery, GA4 key events, ticket-app UTMs, or Google recrawl. Low Home Watch / PM traffic still cannot be blamed on page design alone. **Shipped live** 2026-09-12 evening via `origin/main` `471e7a1`. Host `Last-Modified` is **Sun, 13 Sep 2026 01:50:01 GMT**. Sitemap lastmod was bumped only on Home Watch, the sample report, PM, homepage, Clearwater, Largo, Tarpon, Tampa, pricing, and the two renamed gallery pages — not a city/gallery lastmod storm. Restart the snippet freeze from that `Last-Modified`. Request indexing the **next** day on the four `$150` title-test URLs first; do not resubmit tonight.

---

## 2026-09-13 — Astra 48-hour intake/reporting (no title pack)

Astra re-inspected after the Sep 12/13 ship. Website improvements are real; these were remaining conversion/reporting defects. **Did not rewrite titles/metas/H1s.** **Did not mass-regenerate galleries.** **Did not launch ads.** **Did not request GSC indexing in this pass.**

**Live site (this commit):** `toRootSitePath()` now preserves `sms:` / `smsto:` (header Text Photos was resolving to `https://www.knightgroup.com/sms:...`). Injected `/sms:` hrefs are restored. PM vendor form photos are optional; “Send a first paid work order” jumps to `#vendor-intake`. Sitemap lastmod bumped only on `/property-manager-handyman`. JS cache-buster on HTML pages was **not** mass-updated (avoids a lastmod storm); `includes.min.js` content change is the SMS fix.

**Dispatch (localhost):** Formspree parser accepts Home Watch / PM inquiries from request type + valid phone with blank notes; parses `property_city`, `plan_interest`, and `company` instead of appending them onto email. `invoiced` is no longer reported as `collected`. Review-contingent invoice credit is **off** unless `KG_REVIEW_INCENTIVE=1`. Review asks skip genuine opt-outs, not sentiment-only “unhappy” notes.

**Outreach scorecard:** does not divide business-wide receipts by first-touch sends. `closed_won` still counts as a genuine reply. `revenue_attributed` stays 0 until lead → ticket → collected payment is wired.

**Gallery generator:** removed the 750-word pad and the “what homeowners search” section. Do not rebuild existing gallery HTML until a later packet.

**DataForSEO / Serper:** audit engine already prefers DataForSEO when credentials exist, else Serper, with a **$5/month** estimated cap (`SEO_ENGINE_MONTHLY_BUDGET_USD`). Buying credits does not raise that cap. Do not spend on a 100-firm PM batch until Nick raises the cap and confirms DataForSEO login is present.

---

## 2026-09-17 — GSC re-auth + measure + stale-crawl (no title pack)

`invalid_grant` auto-refreshed via `auth-via-profile.mjs` (saved Chrome profile). Audits now do that on token failure instead of stopping. GSC OAuth CDP uses port **9335** so it does not attach to Google Voice on **9333**.

Fresh API **Jun 19–Sep 14:** **180 clicks / 53,746 impressions / 0.33% CTR / position 20.3**. Last 7 complete days **8 clicks / 2,727 impressions**. Last 28 vs prior 28: **57 vs 78 clicks**. Homepage recrawled **2026-09-14T03:02:35Z** (after Sep 13 live HTML). 17 other inspected URLs still stale vs `Last-Modified` Sun, 13 Sep 2026 05:00:46 GMT.

Requested indexing on 10/10 stale money URLs, 0 errors: pricing, `/Services/handyman`, Clearwater, Largo, Tarpon Springs, Tampa, Temple Terrace, Land O' Lakes, service-areas, electrical. Daily quota used. **Did not rewrite titles.** Freeze holds until those recrawls plus 7 complete GSC days.

---

## 2026-09-21 — GBP review count 12 → 14 (no title pack)

Homepage `#kg-review-summary` was still showing **5.0 · 12 reviews** because `data/google-reviews.json` last fetched **2026-08-21** and no Task Scheduler job refreshed it. Live GBP pull today: **5.0 / 14 reviews** (`locations/15551195498878135337`). Shipped the JSON feed plus homepage/about fallbacks. Registered **KnightGroupGbpReviewSync** daily 8:15 AM (`scripts/sync-google-reviews.js --feed-only --skip-hours`, then git-push only `data/google-reviews.json`). **Did not rewrite titles.** **Did not PATCH GBP hours.** **Did not mass-replace `reviewCount` in HTML schema.**

---

## 2026-09-21 — Tampa coverage is a dispatched technician, not a local office (no title pack)

Homepage hero said Lutz / North Tampa was “an expanding handyman route with no local office,” which reads like Knight Group has offices elsewhere. It does not. Visible copy on `/`, `/service-areas`, `/tampa-handyman`, `/hillsborough-handyman`, and About now says jobs are dispatched to the technician covering that area and that there are no storefronts. **Did not name Sergey** (or any 1099) on the public site. **Did not rewrite titles or metas.** **Did not add `/lutz-handyman` or a Lutz GBP.** **Did not mass-regenerate galleries.** Generator strings in `gallery_longform.py` / `geo_city_data.py` / `geo_seo_copy.py` updated so a later rebuild does not put “no Lutz office” back.

---

## 2026-09-21 — $150 snippet clock started Sep 17 (no title pack, no new indexing)

URL Inspection the same afternoon. The four money URLs Google had to recrawl after the Sep 13 `$150` ship (`Last-Modified` Sun, 13 Sep 2026 05:00:46 GMT) were crawled on **2026-09-17**:

| URL | lastCrawlTime |
|---|---|
| `/pricing` | 2026-09-17T13:45:31Z |
| `/largo-handyman` | 2026-09-17T13:47:51Z |
| `/tarpon-springs-handyman` | 2026-09-17T13:48:50Z |
| `/clearwater-handyman` | 2026-09-17T13:48:58Z |

Homepage was already crawled 2026-09-14. Today’s live `Last-Modified` (Mon, 21 Sep 2026 15:08 GMT) is the technician-copy deploy, not a new title test, so it does **not** reset this clock. **Did not run `--stale-crawl`.** **Did not rewrite titles, metas, or first-300-word intros.**

Seven complete GSC days after the Sep 17 recrawl are Sep 18–24. Measure on or after **2026-09-26** (GSC usually lags a couple of days). One title/meta test is allowed only after that measurement, then freeze again.







## 2026-10-05 (KG Web Growth weekly review)

- **GBP review feed:** review sync now runs from a fresh worktree off `origin/main` (the old run in the stale local checkout had failed daily since about Sep 26). Live count 14 -> 16 reviews (commit 7615d1e2). No tags changed.
- **Lead tracking (`JS/kg-analytics.js`):** `generate_lead` now fires once on a validated form submit instead of only on `/thank-you`. GA4 logged 67 `form_submit` and 0 `form_success` in the 90 days to Oct 5, which means Formspree isn't sending people back to `/thank-you`. The thank-you event is skipped if the submit was already counted; contractor applications are excluded. No tags changed.
- **`/property-manager-handyman` body:** "A local spa resort" -> "A local hospitality business" (anonymity). Title, meta, H1, and canonical unchanged.

## 2026-10-22 - Form spam guard v2 (JS only)
- Extended the KG spam guard in JS/includes.js + includes.min.js (shared on all pages): on top of the existing _gotcha/address_2 honeypot + 3s minimum fill (commit 76cec5b7), it now blocks Formspree submits whose name/message fields contain injection patterns (('", <script, ' OR, UNION SELECT) and caps each browser at 3 submits per 10 minutes (localStorage key kg_form_submits). Shows a short inline note when blocked.
- Reason: ~23 injection-style junk submissions to the by-the-hour form on 2026-10-21 ~10:50 PM ET (50% of Formspree's 50/mo free quota).
- No titles, meta, headings, URLs, form_type or generate_lead tracking changed. Rollback: git revert this commit.
- Note: npm run seo:all currently fails (scripts/sync-gallery-hub.py missing) and its earlier steps rewrite meta descriptions on ~316 pages; output was discarded, not shipped.


## 2026-10-31 - /tampa-handyman body content upgrade (KG Web Growth)
- Body only. Title, meta description, H1, canonical, URL unchanged (60-day rule respected).
- Added 'Recent Tampa handyman jobs' (4 real Tampa gallery jobs, tech first names, no client info), Tampa neighborhood links (Westchase, Town 'n' Country, Carrollwood, Citrus Park, Northdale, Egypt Lake-Leto, Temple Terrace, Hillsborough), 4-step quote process (free written quote from photos, no free in-person estimates, signed agreement first, on-site revision if scope changes), service internal links, call/quote CTAs.
- 3 new visible FAQs; FAQPage JSON-LD node (8 Q&A) added to the page graph, matching visible text.
- Why: biggest impression page (~9.6k impr/90d, pos 22.9, 0.23% CTR). Hand-added block marked kg-tampa-upgrade; geo_seo_copy.py regen would drop it (seo:all is broken anyway).

## 2026-10-31 ~10:30 PM ET - KG Web Growth
- galleries.html: hand-added 17 static links to orphan gallery pages (0 inbound links before) inside the existing crawl-hub list, between KGWG hand-added comment markers (same spot as the Oct 6 hand edit, which has survived Dispatch pushes). Skipped 6 thin titles (change-3, work-scope-33fc78f, handyman-repair-669cf03, front-need, replace-battery, remove-furniture) pending Nick. Wasp page linked; flagged to Nick. No title/meta/H1/URL change.
- scripts/verify-schema-graph.py: fixed crash on list-valued @type (commit 1bc1f358). Tooling only.



## 2026-11-02 - /clearwater-handyman body content upgrade (KG Web Growth)
- Body only. Title, meta description, H1, canonical, URL unchanged (60-day rule respected; next title window ~Nov 12).
- Added 'Recent Clearwater handyman jobs' (7 real Clearwater gallery jobs across 6 short write-ups, tech first names Vince and Gavin, no client info, no prices), nearby-area links (Safety Harbor, Dunedin, Largo, Palm Harbor, Oldsmar, Pinellas), 4-step quote process (free written quote from photos, no free in-person estimates, signed agreement first, on-site revision if scope changes), service internal links, call/quote CTAs.
- 3 new visible FAQs; FAQPage JSON-LD node (8 Q&A) added to the page graph, matching visible text.
- Why: ~3.95k impr/90d, 0 clicks, pos 15.3, and the page linked to none of its 12 local gallery proofs. Hand-added block marked kg-clearwater-upgrade; geo_seo_copy.py regen would drop it (seo:all still broken: scripts/sync-gallery-hub.py missing).
- Sitemap rebuilt: lastmod moved only for /clearwater-handyman, /tampa-handyman and /galleries (real content changes Oct 31 / Nov 2).


## 2026-11-16 - Restore Tampa + Clearwater job-proof blocks, regeneration-safe (KG Web Growth)
- Body only. Title, meta description, H1, canonical, URL, robots, sitemap and JSON-LD unchanged (sitemap not rebuilt by this commit).
- Cause: Dispatch gallery publish c4851841 (Nov 5) re-ran scripts/build-seo-pages.py, which regenerated /tampa-handyman and /clearwater-handyman and dropped the hand-added Oct 31 (176be8a6) and Nov 2 (25f592f6) blocks and their FAQPage nodes.
- Fix: blocks now live in seo/geo-proof/<slug>.html; build-seo-pages.py generate_city() injects them before the FAQ section on every build, so gallery publishes keep them. Verified: build-seo-pages.py + build-schema-graph.py on origin/main reproduce it byte-for-byte except these two page bodies.
- /tampa-handyman: Oct 31 block restored plus one new real Tampa job (Nov 2026, tech Kevin: window reglazing, two doorways, pass-through drywall, soffit/fascia) linked to its 4 gallery pages.
- /clearwater-handyman: Nov 2 block restored as-is.
- Not restored: the extra visible FAQs and FAQPage JSON-LD nodes (schema change; proposed to Nick separately).

## 2026-11-16 - FAQ restore, durable new pages, llms.txt additions (KG Web Growth)

- Backup: tag `backup/pre-durable-20261116-1041` at 5fa8e16c, zip `E:\Grok Bot\workspaces\KG Web Growth\backups\kg-20261116-1041-durable.zip`.
- Restored the 3 extra visible FAQs and FAQPage JSON-LD (8 Q&A matching visible text) on `/tampa-handyman` and `/clearwater-handyman`. Source is `scripts/geo_faq_overrides.py` plus an allowlist in `scripts/schema_graph.py`, so `build-seo-pages.py` and `build-schema-graph.py` keep them on gallery republishes. Questions use only previously shipped Knight Group facts. Title, meta, H1, and canonical unchanged on both pages.
- New `/pinellas-park-handyman` and `/tampa-drywall-repair` (neither existed on origin/main or the live site/sitemap). Built through the city/combo generators, with job-proof blocks in `seo/geo-proof/` and the same FAQ allowlist, so the Dispatch gallery publisher will not wipe them. Five real Pinellas Park jobs (Gavin, Vince) and three real Tampa drywall jobs (Sergey, Kevin, Gavin). No client names or job prices.
- Added `/pre-listing-punch-list` to `seo/page-manifest.json` via a hand-maintained hook in `build_manifest()` (the HTML already existed live but was missing from the sitemap). Sitemap now has 339 URLs.
- Durable internal links: service-areas (hand-maintained page), Pinellas/Hillsborough/Pasco county hubs now list every city page, nearby links on Largo, Seminole, and St. Petersburg, Tampa and drywall-repair service pages link the new Tampa drywall URL.
- `llms.txt`: added live, already-indexed Tampa, Temple Terrace, St. Petersburg, and TV mounting pages. Did not change the 1099 pay figures or any other pricing.
- Not shipped: Clearwater title/meta test (planned about Nov 24; today would break recrawl-before-rewrite because the body just went live at 10:16 AM ET). Homepage LCP skipped (Oct 26 tests of preload/deferral showed no clear gain; still optional/risky).
- Rollback: `git revert` the commit, then fetch, rebase, and push (never force).

## 2026-11-20 - /largo-handyman body content upgrade (KG Web Growth)
- Body only. Title, meta description, H1, canonical, and URL unchanged (60-day rule respected).
- Shipped after Nick's approval at 1:31 PM ET, Nov 20 2026: "Yes, ship the Largo page and publish the GBP posts." GBP posts are handled separately; this commit is the page only.
- Added "Recent Largo handyman jobs" (8 real Largo gallery jobs across 6 short write-ups; tech first names Vince and Gavin; no client info, no prices), nearby-area links (Safety Harbor, Clearwater, Pinellas Park, Seminole, St. Petersburg, Pinellas), and a 4-step quote process (free written quote from photos, no free in-person estimates, signed agreement first, on-site revision if scope changes).
- 9 visible FAQs; FAQPage JSON-LD node (9 Q&A) added to the page graph, matching visible text.
- Durable hook: `seo/geo-proof/largo-handyman.html`, FAQ overrides in `scripts/geo_faq_overrides.py`, and a FAQPage allowlist entry in `scripts/schema_graph.py`, so gallery publishes keep the upgrade.
- Why: GSC last 90 days, 1,788 impressions and 1 click, average position 11.6. Highest-impression Pinellas local service page just outside the top 10 that still had real local jobs to show and had not been given this body upgrade.
- Sitemap lastmod moved only for /largo-handyman (real content change Nov 20).
- Backup: tag `backup/pre-kgwg-largo-handyman-20261120` at f9554cf0 (the draft branch base) and tag `backup/pre-largo-ship-20261120` at a72e46f8 (origin/main at ship time, after 3 later gallery commits).
- Rollback: `git revert` the ship commit, then fetch and push (never force-push).

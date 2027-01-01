"""Full FAQ lists for selected geo pages. Used by geo_faq_for_city / geo_faq_for_combo.

These override the five default questions so gallery regenerations keep the
restored visible FAQs (and, with the schema allowlist, the FAQPage node).
Questions and answers are real Knight Group facts already shipped on Oct 31 /
Nov 2 / prepared on Nov 13. No client names or unpublished prices.
"""

from __future__ import annotations

GEO_FAQ: dict[str, list[tuple[str, str]]] = {
    "tampa-handyman": [
        (
            "Do you provide handyman services in Tampa?",
            "Yes. Knight Group serves Tampa as part of our regular Hillsborough County routes from Safety Harbor. Share photos or a short description and we will confirm fit before scheduling.",
        ),
        (
            "Which Tampa neighborhoods do you cover?",
            "We work throughout Tampa including Northwest Tampa, Westchase, Town 'n' Country, Carrollwood, then South Tampa and Hyde Park by confirmation. If you are near the city limits, mention your address when booking so we confirm the route.",
        ),
        (
            "How much does a typical handyman visit cost in Tampa?",
            "Standard visits are $150 for the first hour and $75 each additional hour, with no two-hour minimum. Defined Tampa scopes can be quoted as a flat rate after photos.",
        ),
        (
            "Does Knight Group perform licensed plumbing or electrical contracting in Tampa?",
            "No. Knight Group Handyman Services LLC is an experienced, registered, and insured Florida handyman company — not a licensed plumber, electrician, HVAC contractor, roofer, or general contractor. We handle non-permitted maintenance and finish work strictly under Florida's $2,500 handyman cap (drywall, paint, trim, doors, screens, cabinets, caulking, non-wire mounting, and finish closeout) and refer regulated plumbing, electrical, and permitted work to Florida-licensed contractors.",
        ),
        (
            "How soon can you reach Tampa?",
            "Most Tampa requests schedule within one to two business days on existing Hillsborough County routes. Active leaks should be called in at (813) 649-3341 so we can triage and involve a licensed plumber when needed.",
        ),
        (
            "Do you give free estimates in Tampa?",
            "Yes, from photos. Send a description and photos and we send a free written quote. We do not do free in-person estimate visits. If the scope changes once we are on site, we revise the quote with you before doing extra work.",
        ),
        (
            "Do you fix ceiling water stains and drywall in Tampa?",
            "Yes. We patch and texture-match ceiling and wall drywall after a leak once the source is fixed, and seal stains with primer before painting. Recent Tampa jobs include a kitchen ceiling patch and a master bath ceiling replaced after a roof vent leak.",
        ),
        (
            "Who will come to my Tampa home?",
            "A Knight Group tech such as Gavin, Sergey, Vince, or Nick. Each completed job is photographed and credited to the tech who did it on our before and after gallery.",
        ),
    ],
    "clearwater-handyman": [
        (
            "Do you provide handyman services in Clearwater?",
            "Yes. Knight Group serves Clearwater as part of our regular Pinellas County routes from Safety Harbor. Share photos or a short description and we will confirm fit before scheduling.",
        ),
        (
            "Which Clearwater neighborhoods do you cover?",
            "We work throughout Clearwater including Island Estates, Coachman Ridge, Countryside, North Clearwater, and Sand Key-adjacent neighborhoods. If you are near the city limits, mention your address when booking so we confirm the route.",
        ),
        (
            "How much does a typical handyman visit cost in Clearwater?",
            "Standard visits are $150 for the first hour and $75 each additional hour, with no two-hour minimum. Defined Clearwater scopes can be quoted as a flat rate after photos.",
        ),
        (
            "Does Knight Group perform licensed plumbing or electrical contracting in Clearwater?",
            "No. Knight Group Handyman Services LLC is an experienced, registered, and insured Florida handyman company — not a licensed plumber, electrician, HVAC contractor, roofer, or general contractor. We handle non-permitted maintenance and finish work strictly under Florida's $2,500 handyman cap (drywall, paint, trim, doors, screens, cabinets, caulking, non-wire mounting, and finish closeout) and refer regulated plumbing, electrical, and permitted work to Florida-licensed contractors.",
        ),
        (
            "How soon can you reach Clearwater?",
            "Most Clearwater requests schedule within one to two business days on existing Pinellas County routes. Active leaks should be called in at (813) 649-3341 so we can triage and involve a licensed plumber when needed.",
        ),
        (
            "Do you give free estimates in Clearwater?",
            "Yes, from photos. Send a description and photos and we send a free written quote. We do not do free in-person estimate visits. If the scope changes once we are on site, we revise the quote with you before doing extra work.",
        ),
        (
            "What kinds of jobs do you do in Clearwater?",
            "Non-permitted repairs and small projects strictly under Florida's $2,500 handyman scope: drywall patching and texture matching, interior doors and locksets, cabinet and trim fixes, caulking, window screens, flooring patches after leaks, gutter downspout clearing, and punch lists. Regulated plumbing and electrical jobs are referred to Florida-licensed contractors.",
        ),
        (
            "Who will come to my Clearwater home?",
            "A Knight Group tech such as Vince, Gavin, Sergey, or Nick. Each completed job is photographed and credited to the tech who did it on our before and after gallery.",
        ),
    ],
    "pinellas-park-handyman": [
        (
            "Do you provide handyman services in Pinellas Park?",
            "Yes. Knight Group serves Pinellas Park as part of our regular Pinellas County routes from Safety Harbor. Share photos or a short description and we will confirm fit before scheduling.",
        ),
        (
            "Which Pinellas Park neighborhoods do you cover?",
            "We work throughout Pinellas Park, including the Park Boulevard, 49th Street, and Ulmerton / Gateway corridors, and nearby addresses toward Largo, Seminole, and St. Petersburg. If you are near the city limits, mention your address when booking so we confirm the route.",
        ),
        (
            "How much does a typical handyman visit cost in Pinellas Park?",
            "Standard visits are $150 for the first hour and $75 each additional hour, with no two-hour minimum. Defined Pinellas Park scopes can be quoted as a flat rate after photos.",
        ),
        (
            "Does Knight Group perform licensed plumbing or electrical contracting in Pinellas Park?",
            "No. Knight Group Handyman Services LLC is an experienced, registered, and insured Florida handyman company — not a licensed plumber, electrician, HVAC contractor, roofer, or general contractor. We handle non-permitted maintenance and finish work strictly under Florida's $2,500 handyman cap (drywall, paint, trim, doors, screens, cabinets, caulking, non-wire mounting, and finish closeout) and refer regulated plumbing, electrical, and permitted work to Florida-licensed contractors.",
        ),
        (
            "How soon can you reach Pinellas Park?",
            "Most Pinellas Park requests schedule within one to two business days on existing Pinellas County routes. Active leaks should be called in at (813) 649-3341 so we can triage and involve a licensed plumber when needed.",
        ),
        (
            "Do you give free estimates in Pinellas Park?",
            "Yes, from photos. Send a description and photos and we send a free written quote. We do not do free in-person estimate visits. If the scope changes once we are on site, we revise the quote with you before doing extra work.",
        ),
        (
            "What kinds of Pinellas Park jobs have you actually completed?",
            "Recent photographed visits include an exterior gate remount, two drywall cutouts at a sliding door, seven window screens built and installed, a dishwasher replacement, and a bathroom pocket door put back on its track. Each is credited to the tech who did the work in our gallery.",
        ),
        (
            "Who will come to my Pinellas Park home?",
            "A Knight Group tech such as Vince, Gavin, Sergey, or Nick. Each completed job is photographed and credited to the tech who did it on our before and after gallery.",
        ),
    ],
    "largo-handyman": [
        (
            "Do you provide handyman services in Largo?",
            "Yes. Knight Group serves Largo as part of our regular Pinellas County routes from Safety Harbor. Share photos or a short description and we will confirm fit before scheduling.",
        ),
        (
            "Are you a handyman company serving Largo, FL?",
            "Yes. Knight Group Handyman Services LLC is a registered and insured Florida handyman company based in Safety Harbor. We run regular mid-county routes through Largo for repairs, fixtures, and punch-list work. We are not a licensed plumber or electrician.",
        ),
        (
            "Which Largo neighborhoods do you cover?",
            "We work throughout Largo, including Bardmoor, Ridgecrest, Southwest Largo, and the Ulmerton corridor, plus nearby addresses toward Clearwater, Pinellas Park, Seminole, and St. Petersburg. If you are near the city limits, mention your address when booking so we confirm the route.",
        ),
        (
            "Can you handle home repairs in Largo?",
            "Yes. Typical Largo home repairs under Florida's $2,500 handyman scope include drywall and ceiling patches, door and lock fixes, trim and cabinet repairs, caulking, window screens, and yard gate repairs. Send photos so we can confirm the scope. Work requiring a Florida-licensed plumber, electrician, or contractor is referred.",
        ),
        (
            "How much does a typical handyman visit cost in Largo?",
            "Standard visits are $150 for the first hour and $75 each additional hour, with no two-hour minimum. Defined Largo scopes can be quoted as a flat rate after photos.",
        ),
        (
            "Do you give free estimates in Largo?",
            "Yes, from photos. Send a description and photos and we send a free written quote. We do not do free in-person estimate visits. If the scope changes once we are on site, we revise the quote with you before doing extra work.",
        ),
        (
            "Do you repair drywall in Largo?",
            "Yes. We patch and paint-ready finish ceiling and wall drywall after a leak or impact, once the source is fixed. A recent Largo visit was a water-stained ceiling that Vince skimmed and painted. Larger water-damage closeout is quoted from photos.",
        ),
        (
            "Does Knight Group perform licensed plumbing or electrical contracting in Largo?",
            "No. Knight Group Handyman Services LLC is an experienced, registered, and insured Florida handyman company — not a licensed plumber, electrician, HVAC contractor, roofer, or general contractor. We handle non-permitted maintenance and finish work strictly under Florida's $2,500 handyman cap (drywall, paint, trim, doors, screens, cabinets, caulking, non-wire mounting, and finish closeout) and refer regulated plumbing, electrical, and permitted work to Florida-licensed contractors.",
        ),
        (
            "How soon can you reach Largo?",
            "Most Largo requests schedule within one to two business days on existing Pinellas County routes. Active leaks should be called in at (813) 649-3341 so we can triage and involve a licensed plumber when needed.",
        ),
    ],
    "tampa-drywall-repair": [
        (
            "Do you offer drywall repair in Tampa?",
            "Yes. Knight Group performs drywall repair in Tampa within handyman scope. Photos help us confirm access, parts, and whether a licensed trade referral is needed.",
        ),
        (
            "How much does drywall repair cost in Tampa?",
            "Pricing depends on access, parts, and finish work. Defined scopes can be flat-rate after photos; complex jobs may be hourly. See our pricing hub or request a written estimate.",
        ),
        (
            "Can you handle drywall or paint after the repair?",
            "Often yes — we sequence drying and finishing so patches do not flash under paint. Mention related rooms when you book.",
        ),
        (
            "Are you registered and insured?",
            "Yes. Knight Group Handyman Services LLC is experienced, registered, and insured in Florida for non-permitted handyman scope under $2,500, and refers Florida-licensed trades whenever regulated work or a permit is required.",
        ),
        (
            "How do I schedule?",
            "Book online with photos or call (813) 649-3341. Active leaks get priority routing.",
        ),
        (
            "Do you give free estimates for Tampa drywall work?",
            "Yes, from photos. Send a description and photos and we send a free written quote. We do not do free in-person estimate visits. If the scope changes once we are on site, we revise the quote with you before doing extra work.",
        ),
        (
            "What Tampa drywall jobs have you actually completed?",
            "Recent photographed Tampa visits include a kitchen ceiling water-stain patch by Sergey, drywall repair at a pass-through by Kevin, and a master bath ceiling replaced after moisture by Gavin. Each is linked from this page to the before and after gallery.",
        ),
        (
            "Who will do the Tampa drywall work?",
            "A Knight Group tech such as Sergey, Kevin, Gavin, Vince, or Nick. Each completed job is photographed and credited to the tech who did it on our before and after gallery.",
        ),
    ],
    "pinellas-handyman": [
        (
            "Do you serve all of Pinellas County?",
            "Yes. Knight Group dispatches from Safety Harbor on regular routes across Clearwater, Dunedin, Palm Harbor, Largo, Pinellas Park, Oldsmar, Tarpon Springs, Seminole, and St. Petersburg. Share your city and photos when booking so we confirm the route.",
        ),
        (
            "How much does a handyman visit cost in Pinellas County?",
            "Standard handyman visits are $150 for the first hour and $75 each additional hour, with no two-hour minimum. Specialty work is $200 for the first hour and $100 each additional hour. Defined scopes can be quoted as a flat rate in writing from your photos.",
        ),
        (
            "Do you give free estimates in Pinellas County?",
            "Yes, from photos and details. Send a short description and photos for a free written quote. We do not do free in-person estimate visits. Work starts after you sign the written estimate, and any on-site scope change is revised with you before extra work begins.",
        ),
        (
            "Does Knight Group perform licensed plumbing or electrical contracting in Pinellas County?",
            "No. Knight Group Handyman Services LLC is an experienced, registered, and insured Florida handyman company — not a licensed plumber, electrician, HVAC contractor, roofer, or general contractor. We perform non-permitted maintenance and finish work strictly under Florida's $2,500 handyman cap (drywall, paint, trim, doors, screens, cabinets, caulking, non-wire mounting, and finish closeout) and refer regulated plumbing, electrical, and permitted work to Florida-licensed contractors.",
        ),
        (
            "What kinds of Pinellas County jobs have you actually completed?",
            "Recent photographed visits across Safety Harbor, Pinellas Park, Clearwater, and Largo include bathroom door and window glass replacements, K-style gutter repair, exterior gate remounts, drywall cutouts and ceiling patches, seven custom window screens, cabinet touch-ups, and door lockset replacements. Each job is linked to before-and-after photos in our gallery.",
        ),
        (
            "Do you handle property-manager and commercial work orders in Pinellas County?",
            "Yes. Property managers, landlords, HOA boards, and small commercial desks send work orders by email, portal invite, or text photos. We provide a downloadable W-9 and ACORD 25 general liability COI ($1M/$2M) on our property manager page and close out each work order with before-and-after photos.",
        ),
        (
            "How soon can you schedule in Pinellas County?",
            "Most Pinellas County requests schedule within one to two business days on our standard arrival windows (8–10, 10–12, or 12–2). Active leaks or urgent property-damage triage should be called in directly at (813) 649-3341.",
        ),
        (
            "Who will come to my Pinellas County property?",
            "A Knight Group tech such as Vince, Gavin, Sergey, or Nick. Completed work is documented with before-and-after photos and credited to the tech on site.",
        ),
    ],
    "st-petersburg-handyman": [
        (
            "Do you provide handyman services in St. Petersburg?",
            "Yes. Knight Group serves St. Petersburg as part of our regular Pinellas County routes from Safety Harbor. Share photos or a short description and we will confirm fit before scheduling.",
        ),
        (
            "Which St. Petersburg neighborhoods do you cover?",
            "We work throughout St. Petersburg including Kenwood, Old Northeast, Shore Acres, Greater Pinellas Point, and western St. Pete near Tyrone, plus Gulfport and Tierra Verde on the same route days. If you are near the city limits, mention your address when booking so we confirm the route.",
        ),
        (
            "How much does a typical handyman visit cost in St. Petersburg?",
            "Standard visits are $150 for the first hour and $75 each additional hour, with no two-hour minimum. Defined St. Petersburg scopes can be quoted as a flat rate after photos.",
        ),
        (
            "Does Knight Group perform licensed plumbing or electrical contracting in St. Petersburg?",
            "No. Knight Group Handyman Services LLC is an experienced, registered, and insured Florida handyman company — not a licensed plumber, electrician, HVAC contractor, roofer, or general contractor. We handle non-permitted maintenance and finish work strictly under Florida's $2,500 handyman cap (drywall, paint, trim, doors, screens, cabinets, caulking, non-wire mounting, and finish closeout) and refer regulated plumbing, electrical, and permitted work to Florida-licensed contractors.",
        ),
        (
            "How soon can you reach St. Petersburg?",
            "Most St. Petersburg requests schedule within one to two business days on existing Pinellas County routes. Active leaks should be called in at (813) 649-3341 so we can triage and involve a licensed plumber when needed.",
        ),
        (
            "Are you a handyman company serving St. Petersburg, FL?",
            "Yes. Knight Group Handyman Services LLC is an experienced, registered, and insured Florida handyman company based in Safety Harbor, and St. Petersburg is one of our busiest Pinellas routes. Our core techs handle most visits, a crew bench covers larger punch lists and turnovers, and work that needs a licensed trade is coordinated through licensed partners.",
        ),
        (
            "What home repairs do you handle in St. Petersburg?",
            "Typical St. Pete jobs include drywall and ceiling patches, water-stain priming and interior painting, door rehangs and lockset replacement, fence post and gate repairs, cabinet and drawer repairs, window screens, and closet doors. Send photos so we can confirm the scope.",
        ),
        (
            "Do you work with property managers and rental owners in St. Petersburg?",
            "Yes. Many of our St. Pete visits are rental repairs and turnovers for property managers and owners. Every job is photographed before and after so you have a closeout to show the owner. HOA and commercial requests are quoted the same way, from photos and a written scope.",
        ),
        (
            "Do you give free estimates in St. Petersburg?",
            "Yes, from photos. Send a description and photos and we send a free written quote. We do not do free in-person estimate visits. If the scope changes once we are on site, we revise the quote with you before doing extra work, and you sign the agreement before work starts.",
        ),
    ],
    "safety-harbor-handyman": [
        (
            "Do you provide handyman services in Safety Harbor?",
            "Yes. Knight Group serves Safety Harbor as part of our regular Pinellas County routes from Safety Harbor. Share photos or a short description and we will confirm fit before scheduling.",
        ),
        (
            "Which Safety Harbor neighborhoods do you cover?",
            "We work throughout Safety Harbor including downtown, Philippe Park corridor, Garrard Avenue, and Harbor Oaks. If you are near the city limits, mention your address when booking so we confirm the route.",
        ),
        (
            "How much does a typical handyman visit cost in Safety Harbor?",
            "Standard visits are $150 for the first hour and $75 each additional hour, with no two-hour minimum. Defined Safety Harbor scopes can be quoted as a flat rate after photos.",
        ),
        (
            "Does Knight Group perform licensed plumbing or electrical contracting in Safety Harbor?",
            "No. Knight Group Handyman Services LLC is an experienced, registered, and insured Florida handyman company — not a licensed plumber, electrician, HVAC contractor, roofer, or general contractor. We handle non-permitted maintenance and finish work strictly under Florida's $2,500 handyman cap (drywall, paint, trim, doors, screens, cabinets, caulking, non-wire mounting, and finish closeout) and refer regulated plumbing, electrical, and permitted work to Florida-licensed contractors.",
        ),
        (
            "How soon can you reach Safety Harbor?",
            "Most Safety Harbor requests schedule within one to two business days on existing Pinellas County routes. Active leaks should be called in at (813) 649-3341 so we can triage and involve a licensed plumber when needed.",
        ),
        (
            "Are you a handyman company based in Safety Harbor?",
            "Yes. Knight Group Handyman Services LLC is an experienced, registered, and insured Florida handyman company based in Safety Harbor. Vince and our other core techs handle most visits, a crew bench covers larger punch lists and turnovers, and work that needs a licensed trade is coordinated through licensed partners.",
        ),
        (
            "Do you handle interior painting in Safety Harbor?",
            "Yes. Typical Safety Harbor painting work includes interior walls, trim, ceiling touch-ups, garage interiors, and enclosed lanais. Send photos for a free written quote. We are a handyman company, not a general remodeling contractor; larger renovations are scoped only when they fit a written handyman punch list.",
        ),
        (
            "Do you repair window screens and lanais in Safety Harbor?",
            "Yes. We rescreen window screens, rebuild damaged screen frames, and rescreen lanai panels. Share photos so we can confirm the frame condition and the scope.",
        ),
        (
            "Do you work with property managers and rental owners in Safety Harbor?",
            "Yes. Safety Harbor visits include rental repairs and turnovers for property managers and owners. Every job is photographed before and after so you have a closeout to show the owner. HOA and commercial requests are quoted the same way, from photos and a written scope.",
        ),
        (
            "Do you give free estimates in Safety Harbor?",
            "Yes, from photos. Send a description and photos and we send a free written quote. We do not do free in-person estimate visits. If the scope changes once we are on site, we revise the quote with you before doing extra work, and you sign the agreement before work starts.",
        ),
    ],
    "clearwater-drywall-repair": [
        (
            "Do you offer drywall repair in Clearwater?",
            "Yes. Knight Group performs drywall repair in Clearwater within handyman scope. Photos help us confirm access, parts, and whether a licensed trade referral is needed.",
        ),
        (
            "How much does drywall repair cost in Clearwater?",
            "Pricing depends on access, parts, and finish work. Defined scopes can be flat-rate after photos; complex jobs may be hourly. See our pricing hub or request a written estimate.",
        ),
        (
            "Can you handle drywall or paint after the repair?",
            "Often yes — we sequence drying and finishing so patches do not flash under paint. Mention related rooms when you book.",
        ),
        (
            "Are you registered and insured?",
            "Yes. Knight Group Handyman Services LLC is experienced, registered, and insured in Florida for non-permitted handyman scope under $2,500, and refers Florida-licensed trades whenever regulated work or a permit is required.",
        ),
        (
            "How do I schedule?",
            "Book online with photos or call (813) 649-3341. Active leaks get priority routing.",
        ),
        (
            "Do you give free estimates for Clearwater drywall work?",
            "Yes, from photos. Send a short description and photos and we send a free written quote. Standard published rates are $150 for the first hour and $75 each additional hour with no two-hour minimum, or flat-rate on defined scopes. We do not do free in-person estimate visits.",
        ),
        (
            "What Clearwater drywall jobs have you actually completed?",
            "Recent photographed Clearwater visits include ceiling sprinkler cuts and lower-wall drywall patches with skim coating by Kevin, corner drywall patches and closed wall openings by Kevin, and a kicked-in living room wall patched, texture-matched, and painted by Vince. Each job is linked from this page to the before and after gallery.",
        ),
        (
            "Who will do the Clearwater drywall work?",
            "A Knight Group technician such as Vince, Kevin, Gavin, Sergey, or Nick dispatched from Safety Harbor. Each completed job is photographed before and after and credited to the technician who ran the visit.",
        ),
    ],
}

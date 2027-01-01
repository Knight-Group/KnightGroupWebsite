"""Prose and FAQ copy for trust / guide landing pages."""

from __future__ import annotations


def prose_block(paragraphs: list[str]) -> str:
    return "".join(f"<p>{p}</p>\n" for p in paragraphs)


def build_trust_prose(defn: dict) -> str:
    slug = defn["slug"]
    if slug == "plumber-background-handyman":
        return prose_block(
            [
                defn["lead"],
                "Many repair ads blur the line between handyman maintenance and state-licensed trade contracting. Co-owner Vince Knight brings <strong>15+ years of residential repair and field-service experience</strong> plus a decade in Florida property management — helping homeowners spot quickly whether an issue fits Florida’s non-permitted handyman scope (under $2,500) or requires a Florida-licensed plumber or electrician.",
                "Knight Group Handyman Services LLC is <strong>experienced, registered, and insured</strong> in Florida (Sunbiz L24000528363). We are not a state-licensed plumbing, electrical, HVAC, roofing, or general contractor. We handle non-permitted finish and maintenance work — drywall patching, texture matching, painting, trim carpentry, interior doors, cabinets, caulking, screens, and non-wire mounting — and refer regulated plumbing and electrical connections to Florida-licensed contractors.",
                "That honesty matters in Pinellas County homes: older water lines, mixed DIY history, and Florida humidity create jobs that look simple until someone opens a wall. Practical field experience helps you get a straight answer before drywall is cut or the wrong trade is dispatched.",
                "See <a href=\"/Services/plumbing-services\">kitchen &amp; bath finish scope</a>, read <a href=\"/handyman-scope-florida\">what handyman scope includes in Florida</a>, or <a href=\"/booking\">get a free written estimate</a> with photos of the problem area.",
            ]
        )
    if slug == "rental-turnover-handyman":
        return prose_block(
            [
                defn["lead"],
                "Vince Knight managed Florida rental properties for roughly <strong>ten years</strong> before Knight Group — useful when you need move-in ready work on a deadline, not a homeowner-paced hobby project. One registered team can knock out mixed punch lists instead of coordinating four separate trades for small items.",
                "Typical turnover scopes include door and hardware adjustments, drywall patches and touch-up paint, caulk refresh, blind and screen repairs, cabinet hinge and drawer fixes, minor flooring transitions, and the “tenant broke it” items that stack up between leases.",
                "We work with individual landlords and small property managers across Safety Harbor, Clearwater, Dunedin, Palm Harbor, Largo, and nearby Pinellas communities. Share a unit address, photos, and your target ready date — we return a written estimate and confirm what fits handyman scope versus licensed trade work.",
                "Pricing can be hourly for mixed lists or flat-rate for defined scopes. There is <a href=\"/pricing-no-2-hour-minimum\">no 2-hour minimum</a> on small jobs. See <a href=\"/Services/general-repairs\">general repairs</a> and <a href=\"/Services/painting-finishing\">painting &amp; finishing</a>, or <a href=\"/contact\">contact us</a> for multi-unit schedules.",
                "To add <strong>Knight Group Handyman Services LLC</strong> as a recurring vendor — W-9, GL certificate, work-order photos — use the <a href=\"/property-manager-handyman\">property manager vendor page</a>. This page stays the vacant-unit punch list.",
            ]
        )
    if slug == "handyman-scope-florida":
        return prose_block(
            [
                defn["lead"],
                "Florida homeowners search “licensed handyman” constantly — but handyman businesses operate as <strong>experienced, registered, and insured</strong> LLCs, not state-licensed plumbers, electricians, HVAC contractors, roofers, or general contractors. Knight Group operates strictly within Florida’s casual, minor handyman exemption under <strong>F.S. &sect; 489.103(9)</strong> and <strong>&sect; 489.117(4)(a)1</strong> (combined labor and materials strictly under <strong>$2,500</strong>, zero building permits) and follows <a href=\"https://www2.myfloridalicense.com/services-requiring-a-dbpr-license/\">DBPR consumer guidance</a>.",
                "<strong>Knight Group handles</strong> drywall patching and texture matching, interior and exterior painting, trim and finish carpentry, interior door and hardware adjustments, small-area flooring and tile/grout repair, cabinet and shelving installation, caulking, window and door screen repair, non-wire wall mounting, furniture assembly, cover plates and bulbs, rental turnover punch lists, Pinellas Home Watch visual observation visits, and drywall/paint closeout after licensed trades finish.",
                "<strong>Florida-licensed contractors are required</strong> for all regulated electrical contracting (panels, circuits, wiring, outlets, switches, hardwired fixtures, troubleshooting), regulated plumbing contracting (potable-water supply/drain connections, water heaters, repipes, sewer mains, gas lines), HVAC/refrigerant, roofing, structural framing, new-window or permitted exterior-door installation, mold remediation over 10 square feet, and any work requiring a building permit. We decline or refer those items upfront.",
                "<strong>Aggregate cap &amp; county rules:</strong> Under F.S. &sect; 489.103(9), non-permitted handyman projects must remain strictly under $2,500 combined labor and materials, and larger projects are never split to evade limits. Pinellas, Hillsborough, and Pasco county rules are confirmed on every written estimate.",
                "Co-owner Vince Knight’s 15+ years of residential repair and property-management background helps with clear scope triage and honest referrals; it never replaces a state trade license. Read <a href=\"/plumber-background-handyman\">why field experience and clear scope matter</a>.",
            ]
        )
    if slug == "hurricane-repair-handyman-pinellas":
        return prose_block(
            [
                defn["lead"],
                "Pinellas County sits on the Gulf — every June through November, homeowners balance <strong>hurricane prep</strong> with the reality that tropical storms still cause leaks, blown screens, and drywall damage even when the house “survives.” Knight Group is a registered and insured handyman team based in Safety Harbor, not a licensed general contractor or restoration franchise.",
                "<strong>Before storm season</strong>, we help with practical prep inside handyman scope: refreshing exterior caulk at doors and windows, checking door sweeps and weatherstripping, tightening loose soffit panels where accessible, rescreening porch panels, and clearing small maintenance items that fail under wind-driven rain.",
                "<strong>After a storm</strong>, call <a href=\"tel:+18136493341\">(813) 649-3341</a> if water is still moving — see <a href=\"/Services/emergency-services\">emergency services</a>. Once leaks are stopped, we handle drywall patches, texture and paint touch-ups, door and hardware adjustments, and documented punch lists for landlords and insurers. We are not adjusters, but written scopes help your claim packet.",
                "Knight Group does not perform structural engineering, major tree removal, or permitted re-roofing. We coordinate honestly when a licensed roofer, plumber, or electrician is required. Compare <a href=\"/Services/water-damage-repair\">water damage repair</a>, <a href=\"/Services/general-repairs\">general repairs</a>, and <a href=\"/pinellas-handyman\">Pinellas County coverage</a>, or <a href=\"/booking\">book a prep walkthrough</a> with photos.",
            ]
        )
    if slug == "property-manager-handyman":
        return _property_manager_vendor_prose()
    return prose_block([defn["lead"]])


def _property_manager_vendor_prose() -> str:
    """Vendor-hire packet for PMs. Keep unique; do not repeat the hero lead."""
    return """
<h2>Add Knight Group as your Pinellas handyman vendor</h2>
<p>This page is the vendor file for <strong>Knight Group Handyman Services LLC</strong> — the company property managers, landlords, HOA boards, and small commercial desks add when they need a registered, insured handyman on work orders. It is not a homeowner “handyman near me” landing page, and it is not a second brand. You add this LLC. Overflow help is dispatched as Knight Group, not as a roster of other companies on this website.</p>
<p>Property managers searching <em>commercial handyman near me</em> or <em>property maintenance handyman</em> are usually looking for a vendor packet: legal name, FEIN, certificate of insurance, photo standards, and a written number — not another city page written for homeowners.</p>

<ul class="kg-proof-list kg-pm-proof" aria-label="What property managers get">
<li>Fast response on work orders during business hours</li>
<li>COI and filled W-9 ready to send today</li>
<li>Work orders by email, portal invite, or text photos</li>
<li>Before-and-after photo documentation on every job</li>
<li>One invoice per work order, materials listed separately</li>
<li>Portfolio pricing for multi-property clients</li>
<li>Priority care for repeat clients</li>
<li>Preferred materials pricing for repeat-work vendors</li>
</ul>
<p class="kg-vendor-download"><a class="kg-btn kg-btn--solid" href="#vendor-form">Add us as your vendor</a></p>
<p>Or <a href="/vendor/knight-group-vendor-packet.zip" download>download the vendor packet (ZIP)</a> first: W-9, certificate of insurance, WC officer exemptions, Sunbiz record, and services one-pager.</p>

<h2>Who adds Knight Group as a vendor</h2>
<h3>Property managers, landlords, and HOAs</h3>
<p>Scattered single-family rentals, small multifamily, and association common areas. Send work orders from your maintenance platform or by email; we coordinate access, document the job with photos, and invoice that work order on its own. Turnovers, rekeys, drywall and paint, doors and hardware, fixtures, caulk, smoke-detector batteries before move-in, and appliance checks within handyman scope.</p>
<h3>Realtors, investors, and flippers</h3>
<p>Pre-listing punch lists and inspection-report repair lists. Send the report or photos and get a written scope before anyone shows up. Drywall, doors, paint touch-ups, caulk, fixtures, and small flooring repairs, with before-and-after photos you can drop into the listing file.</p>
<h3>Offices, clinics, retail, and hospitality</h3>
<p>Commercial facilities that need repairs finished without shutting down. Work can be split into phases, room by room, so each area is finished before the next starts. Flooring repairs and transitions, baseboards, doors and closers, ceiling tiles, drywall and paint, and punch lists after a move-out or another vendor, documented per area.</p>

<h3>Work-order and photo documentation on every job</h3>
<p>Every work order is closed out with a record you can attach to the unit file, forward to an owner, or keep for a deposit dispute:</p>
<ul class="kg-pm-closeout" aria-label="What each closed work order includes">
<li>Your work-order or PO number and the unit or area on the invoice</li>
<li>Before-and-after photos of each repair</li>
<li>Plain-language notes: what we found, what we fixed, and anything that needs a licensed trade</li>
<li>Materials listed separately from labor</li>
</ul>

<h3>Recent vendor work (clients kept anonymous)</h3>
<p><strong>A regional property management firm.</strong> Ongoing work orders through the firm’s maintenance platform across Pinellas rentals: vacant-unit patch and paint, rekeys between tenants, move-in safety checks, appliance diagnostics, and fixture repairs. Each order is closed out with photos and its own invoice.</p>
<p><strong>A local hospitality business.</strong> A phased flooring project across a series of back-office rooms, including floor prep, new flooring, reinstalled baseboards, and a transition on a hallway ramp, completed room by room.</p>
<p>We do not name clients on this website. References are available to property managers on request, with the client’s permission.</p>

<h3>Vendor packet — copy these fields, or download the PDFs</h3>
<p>Use the same legal entity on AppFolio, Buildium, RentVine, Property Meld, or a paper vendor folder. The zip below is the packet we already send when a property manager adds Knight Group Handyman Services LLC: filled W-9 (EIN, not a Social Security number), GL certificate, both managers’ Florida workers’ compensation officer exemptions, Sunbiz LLC proof, and the services one-pager.</p>
<p class="kg-vendor-download">
    <a class="kg-btn kg-btn--solid" href="/vendor/knight-group-vendor-packet.zip" download>Download vendor packet (ZIP)</a>
</p>
<ul>
<li><a href="/vendor/knight-group-w9.pdf">Filled IRS W-9</a> (Knight Group Handyman Services LLC, EIN 33-2557284)</li>
<li><a href="/vendor/knight-group-gl-certificate.pdf">ACORD 25 general liability</a> ($1M / $2M; certificate holder is proof of coverage)</li>
<li><a href="/vendor/knight-group-wc-exemption-nicholas-knight.pdf">Florida WC officer exemption — Nicholas J. Knight</a></li>
<li><a href="/vendor/knight-group-wc-exemption-vincent-knight.pdf">Florida WC officer exemption — Vincent E. Knight</a></li>
<li><a href="/vendor/knight-group-sunbiz-llc.pdf">Sunbiz LLC annual report</a> (L24000528363)</li>
<li><a href="/vendor/knight-group-services-one-pager.pdf">Services one-pager</a></li>
</ul>
<ul>
<li><strong>Legal name:</strong> Knight Group Handyman Services LLC</li>
<li><strong>DBA:</strong> Knight Group</li>
<li><strong>FEIN:</strong> 33-2557284</li>
<li><strong>Florida LLC (Sunbiz document):</strong> L24000528363</li>
<li><strong>Managers:</strong> Nicholas J. Knight and Vincent E. Knight</li>
<li><strong>Vendor contact:</strong> Nicholas Knight · <a href="tel:+18136493341">(813) 649-3341</a> · <a href="mailto:nknight@knightgroup.com">nknight@knightgroup.com</a></li>
<li><strong>Remit and physical address:</strong> 1225 7th St S, Safety Harbor, FL 34695</li>
<li><strong>Hours:</strong> Monday–Friday 8:00 a.m.–5:00 p.m. After-hours callback when someone is available; this is not a 24/7 dispatch desk.</li>
</ul>
<p>The downloadable COI is proof of coverage. If your vendor file needs your management company as additional insured, email the exact legal name and we reissue. ACH and bank details are not in the zip — email <a href="mailto:nknight@knightgroup.com">nknight@knightgroup.com</a> after you approve the vendor.</p>

<h3>Insurance we can attach today</h3>
<p>Knight Group carries commercial general liability at <strong>$1 million per occurrence / $2 million aggregate</strong>. That certificate is what most Pinellas and Tampa Bay property managers ask for on day one. We are registered and insured as a handyman company. We are <strong>not</strong> a licensed plumber, electrician, HVAC contractor, roofer, or general contractor, and we will not sign your vendor form as if we were. Scope rules are on <a href="/handyman-scope-florida">handyman scope in Florida</a>.</p>
<p>Both managers hold Florida Division of Workers’ Compensation <strong>officer exemptions</strong>. The LLC does not currently have a company workers’ compensation policy, so the workers’ compensation block on the general-liability certificate is blank. Some management companies approve vendors on GL plus officer exemptions. Others will not. We will not tell your file that a company WC certificate exists until one is bound and in your inbox. If a bound company WC policy is a hard gate, say so in the first email.</p>

<h2>How property-maintenance work orders run</h2>
<p>Send the work order the way your desk already works: email, the form on this page, <a href="/booking">the booking form</a>, or a photo text to (813) 649-3341. We do not require you to change software. If you use AppFolio, Buildium, or another vendor portal, invite <strong>Knight Group Handyman Services LLC</strong> and we will upload completion photos and invoices there. We do not sell a native API integration and we do not need you to log into ours.</p>
<p>Typical cycle on a business day: acknowledge the ticket, confirm what is handyman-scope versus a licensed trade, return a written estimate, schedule an arrival window, complete the work, and send before-and-after photos with a unit-level invoice. Standard arrival windows are <strong>8–10, 10–12, and 12–2</strong>. We do not quote split windows such as 10:30–12:30. A 2–4 window is a first-hour exception when commute time is on the clock — ask before you promise an owner that slot.</p>
<p>Active water, an unsecured opening, or storm damage: call. Everything else can wait for a close-up and a wide shot. Lockbox codes, gate codes, and pet notes belong on the work order. Occupied units need a resident contact; vacant make-ready needs the ready date and whether paint is included.</p>
<p>Photo standard on closeout: one wide shot of the room or elevation, one close-up of the finished repair, and the work-order or unit number in the filename or the email subject. Invoices use the property address and unit, a short description a bookkeeper can bill an owner without calling us, and materials listed separately from labor. If your portal needs a specific cost-code, put it on the ticket before we start.</p>

<div class="kg-contact-methods" aria-label="How property managers send work orders">
    <div class="kg-contact-method">
        <span class="kg-contact-method__icon" aria-hidden="true">WO</span>
        <div>
            <h3>Work orders</h3>
            <p>Email, portal invite, or photos. We reply with a written number before tools come out.</p>
        </div>
    </div>
    <div class="kg-contact-method">
        <span class="kg-contact-method__icon" aria-hidden="true">COI</span>
        <div>
            <h3>Vendor PDFs</h3>
            <p><a href="/vendor/knight-group-vendor-packet.zip" download>Download the ZIP</a> — W-9, GL certificate, both WC exemptions, Sunbiz, one-pager.</p>
        </div>
    </div>
    <div class="kg-contact-method">
        <span class="kg-contact-method__icon" aria-hidden="true">$</span>
        <div>
            <h3>$150 first hour</h3>
            <p>$75 each hour after on standard handyman work. No two-hour minimum. Specialty $200/$100.</p>
        </div>
    </div>
</div>

<h2>Property maintenance a commercial handyman actually finishes</h2>
<p>Most vendor tickets are not a remodel. They are drywall, paint, doors, hardware, screens, caulk, trim, blinds, and closeout after a licensed plumber or electrician leaves. Vince Knight managed Florida rental property for about <strong>ten years</strong> before Knight Group, which is why estimates read like a manager’s file — unit, issue, photos, ready date — instead of a homeowner punch list that grows in the driveway.</p>
<ul>
<li>Occupied work orders and make-ready lists that fit handyman scope</li>
<li>Common-area doors, hardware, drywall, and paint (not elevators, fire systems, or roofing)</li>
<li>Photo documentation you can forward to an owner without rewriting our notes</li>
<li>Vacant-unit turnovers — the dedicated page is <a href="/rental-turnover-handyman">rental turnover handyman</a></li>
<li>Pinellas vacant-house walkthroughs on <a href="/home-watch-pinellas">Home Watch</a> (observation and photos, not a repair ticket)</li>
<li>Small commercial suites and offices when the work is the same handyman scope as a rental</li>
</ul>
<p>Related finish work: <a href="/Services/general-repairs">general repairs</a>, <a href="/Services/drywall-repair">drywall repair</a>, <a href="/Services/painting-finishing">painting and finishing</a>, <a href="/Services/doors-windows">doors and windows</a>. Scope boundaries and finish closeout: <a href="/plumber-background-handyman">field experience &amp; scope</a> and <a href="/Services/plumbing-services">fixture &amp; finish scope</a>.</p>

<h2>What this vendor will not sign</h2>
<p>In-wall plumbing, sewer mains, panel or new-circuit work, permitted additions, structural repairs, HVAC, and mold remediation over ten square feet are referred. Hillsborough permit rules can be tighter than Pinellas — we confirm on the estimate. We will tell you that instead of hoping the work order closes.</p>
<p>Knight Group Handyman Services LLC is the only vendor this site asks you to add. Other businesses are not advertised here, are not a second Google Business Profile, and are not a substitute legal name on your COI.</p>

<h2>Where property-manager routes actually run</h2>
<p>Pinellas County is the home board: Safety Harbor, Clearwater, Dunedin, Palm Harbor, Largo, Oldsmar, Tarpon Springs, Seminole, and St. Petersburg. Selected northwest Hillsborough and west Pasco tickets are accepted when the day’s route already exists — not as a promise that every Tampa ZIP is a same-day commercial handyman call. Recurring Home Watch stays Pinellas-focused. Confirm the address before you tell an owner we are “the Tampa vendor.” See <a href="/service-areas">service areas</a> and <a href="/pinellas-handyman">Pinellas coverage</a>.</p>

<h2>Published pricing on vendor work orders</h2>
<p>Public retail matches <a href="/pricing">published pricing</a>: <strong>$150 first hour / $75 each additional hour</strong> on standard handyman work, <strong>$200 / $100</strong> on specialty, with <a href="/pricing-no-2-hour-minimum">no two-hour minimum</a>. Mixed work orders are often hourly. A defined make-ready list can be a written flat rate after photos or a walkthrough. Private network or platform rates are not published on this site. Net terms and ACH instructions belong on your vendor file and the invoice — never in a public HTML table.</p>

<h2>Vacant unit versus the vendor relationship</h2>
<p>One empty apartment and a Friday ready date belongs on <a href="/rental-turnover-handyman">rental turnover</a>. Snowbirds and empty houses that need a walkthrough, not a punch list, belong on <a href="/home-watch-pinellas">Home Watch</a>. This page is the approved-vendor relationship: repeating work orders, COI, W-9, and photo standards under <strong>Knight Group Handyman Services LLC</strong>.</p>
<p>Email the questionnaire to <a href="mailto:nknight@knightgroup.com">nknight@knightgroup.com</a>, call <a href="tel:+18136493341">(813) 649-3341</a>, or use the form. Put the certificate-holder legal name in the first message so the ACORD 25 does not have to be reissued.</p>
"""


def trust_faqs(slug: str) -> list[tuple[str, str]]:
    if slug == "plumber-background-handyman":
        return [
            (
                "Is Knight Group a licensed plumbing company?",
                "No. Knight Group Handyman Services LLC is an experienced, registered, and insured Florida handyman business (Sunbiz L24000528363). We operate strictly within Florida's non-permitted handyman scope under $2,500 and never claim a state plumbing license.",
            ),
            (
                "What kitchen and bath tasks fit Florida handyman scope?",
                "Non-permitted cosmetic and finish work under $2,500: tub/shower/countertop caulking, cabinet and vanity repairs, towel bars, toilet seats/lids, and drywall, texture, and paint closeout. Regulated plumbing connections, supply/drain lines, water heaters, and repipes are referred to a Florida-licensed plumber.",
            ),
            (
                "Why does field experience matter if you refer licensed trades?",
                "It gives you an honest answer upfront — you know immediately whether your project is a cosmetic finish repair we can quote in writing or a regulated trade issue that belongs with a Florida-licensed plumber or electrician.",
            ),
            (
                "Do you serve Clearwater and Safety Harbor for finish repairs?",
                "Yes — Knight Group is based in Safety Harbor and serves Pinellas County communities including Clearwater, Dunedin, Palm Harbor, and Largo for non-permitted handyman repairs.",
            ),
        ]
    if slug == "rental-turnover-handyman":
        return [
            (
                "Do you work with property managers in Pinellas County?",
                "Yes — punch lists and unit turns are on this page. To add Knight Group Handyman Services LLC as a vendor (W-9, certificate of insurance, repeating work orders), use the property manager handyman page.",
            ),
            (
                "What is usually included in a rental turnover punch list?",
                "Common items include drywall patches, paint touch-ups, door hardware, caulk, blinds and screens, and minor floor or trim fixes — bundled into one visit when possible.",
            ),
            (
                "Can you bill hourly for mixed turnover tasks?",
                "Yes — mixed punch lists are often hourly from $75–$150 depending on work type, with no 2-hour minimum. Defined scopes can be flat-rate after photos or a walkthrough.",
            ),
            (
                "Are you licensed general contractors?",
                "No — we operate as registered and insured handyman services. Larger renovation or permit-heavy work is scoped separately or referred when a GC or licensed trade is required.",
            ),
        ]
    if slug == "handyman-scope-florida":
        return [
            (
                "What registration and insurance does Knight Group carry?",
                "Knight Group Handyman Services LLC is experienced, registered (Sunbiz L24000528363), and insured ($1M/$2M GL) in Florida as a handyman services company. We are not a state-licensed plumber, electrician, HVAC contractor, roofer, or general contractor, and we refer licensed trades whenever required.",
            ),
            (
                "What work does Knight Group quote as handyman scope?",
                "Knight Group quotes non-permitted repairs strictly under Florida's $2,500 handyman cap (F.S. 489.103(9)): drywall patching and texture matching, painting, trim carpentry, interior doors and hardware, screens, cabinets, shelving, caulking, non-wire wall mounting, furniture assembly, and finish closeout. Regulated electrical, plumbing, HVAC, roofing, structural, and permitted work are referred to Florida-licensed contractors.",
            ),
            (
                "When should I hire a licensed plumber or electrician instead of a handyman?",
                "Hire a Florida-licensed plumber for potable-water supply/drain connections, water heaters, repipes, sewer mains, or gas lines, and a Florida-licensed electrician for wiring, circuits, panels, breakers, outlets, switches, hardwired fixtures, or electrical troubleshooting. Knight Group handles non-permitted drywall, cabinet, caulk, and paint closeout afterward.",
            ),
            (
                "Does experience replace a state contractor license?",
                "No. Field experience helps with honest scope triage; it never replaces a license when Florida law or a building permit requires one. Knight Group declines or refers regulated trade work rather than overpromising.",
            ),
        ]
    if slug == "hurricane-repair-handyman-pinellas":
        return [
            (
                "Does Knight Group board up windows for hurricanes?",
                "We help with handyman-scope prep such as caulk refresh, weatherstripping, screen repair, and securing loose trim where accessible. Full structural boarding or permitted storm shutters may need a licensed contractor — we assess and explain during the estimate.",
            ),
            (
                "Can you repair drywall after hurricane water damage?",
                "Yes — after the moisture source is stopped, cavities are dry, and any required licensed mold remediation is complete, we patch drywall, retexture, and paint. Florida licenses mold remediation above 10 square feet. We do not advertise mold remediation as a Knight Group service.",
            ),
            (
                "Do you offer emergency handyman service after a storm?",
                "Call (813) 649-3341 for urgent water or security issues. We clarify same-day availability and whether you need a licensed emergency plumber instead of handyman-scope work.",
            ),
            (
                "Which Pinellas cities do you serve for storm repairs?",
                "Knight Group routes daily from Safety Harbor through Clearwater, Dunedin, Palm Harbor, Largo, Oldsmar, Seminole, and nearby Pinellas communities.",
            ),
        ]
    if slug == "property-manager-handyman":
        return [
            (
                "Where do I download the W-9 and insurance?",
                "Download the vendor packet ZIP from this page. It includes the filled IRS W-9 (EIN 33-2557284), the ACORD 25 GL certificate, both managers’ Florida workers’ compensation officer exemptions, Sunbiz LLC proof, and the services one-pager. ACH is not in the zip. Email nknight@knightgroup.com if you need your company named as additional insured.",
            ),
            (
                "Do you carry workers’ compensation?",
                "Both managers have Florida officer exemptions. The LLC does not currently have a company workers’ compensation policy, so that block on the GL certificate is blank. We will not claim a company WC certificate until one is bound. Ask if exemptions plus GL are enough for your vendor committee.",
            ),
            (
                "Do you take commercial handyman work orders and property maintenance tickets?",
                "Yes. Email, portal invite, or photos. We return a written estimate, schedule 8–10, 10–12, or 12–2, and send completion photos. We are not a licensed plumber, electrician, or general contractor.",
            ),
            (
                "What does a property manager pay?",
                "Published retail is $150 first hour and $75 each hour after on standard handyman work, $200 / $100 on specialty, with no two-hour minimum. Mixed work orders are often hourly; defined make-ready lists can be flat-rate after photos. Private vendor-network rates are not listed on this site. Portfolio pricing for multi-property clients and priority care for repeat clients are set up directly — ask when you send your first work orders.",
            ),
            (
                "Do you work with realtors, investors, and commercial facilities?",
                "Yes. Realtors and investors send inspection reports or photos for pre-listing repair lists and get a written scope first. Offices, clinics, retail, and hospitality facilities can have work phased room by room, documented per area, with the same W-9 and certificate of insurance on file.",
            ),
            (
                "Is this the same page as rental turnover?",
                "No. Rental turnover is the vacant-unit punch list. This page is the vendor relationship: W-9, COI, repeating work orders, and photo standards for Knight Group Handyman Services LLC.",
            ),
        ]
    return []


def trust_related_links(slug: str) -> list[tuple[str, str]]:
    common = [
        ("/about", "About Knight Group"),
        ("/booking", "Get a free written quote from photos"),
        ("/Services/handyman", "Handyman services"),
    ]
    if slug == "plumber-background-handyman":
        return [
            ("/Services/plumbing-services", "Fixture & finish scope"),
            ("/handyman-scope-florida", "Handyman scope in Florida"),
            *common,
        ]
    if slug == "rental-turnover-handyman":
        return [
            ("/property-manager-handyman", "Property manager vendor packet"),
            ("/Services/general-repairs", "General repairs"),
            ("/Services/painting-finishing", "Painting & finishing"),
            ("/pricing-no-2-hour-minimum", "No 2-hour minimum"),
            *common,
        ]
    if slug == "property-manager-handyman":
        return [
            ("/rental-turnover-handyman", "Rental turnover punch lists"),
            ("/handyman-scope-florida", "Handyman scope in Florida"),
            ("/home-watch-pinellas", "Home Watch for vacant houses"),
            ("/pricing-no-2-hour-minimum", "No 2-hour minimum"),
            ("/Services/general-repairs", "General repairs"),
            *common,
        ]
    if slug == "hurricane-repair-handyman-pinellas":
        return [
            ("/Services/emergency-services", "Emergency services"),
            ("/Services/water-damage-repair", "Water damage repair"),
            ("/Services/general-repairs", "General repairs"),
            *common,
        ]
    return [
        ("/plumber-background-handyman", "Field experience & scope"),
        ("/Services/plumbing-services", "Fixture & finish scope"),
        *common,
    ]

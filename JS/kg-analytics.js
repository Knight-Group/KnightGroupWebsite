/**
 * Knight Group site analytics.
 *
 * Why this file exists:
 * 1. header.html GTM is stripped by includes.js, so city pages only count if
 *    the page itself loads tags.
 * 2. Click-gated GTM dropped idle homepage sessions (Clarity saw Contact, not Home).
 * 3. The site already pushes form_start / form_submit / form_success / phone_click
 *    to dataLayer, but GTM-MNHVDBHG has no matching triggers. This file also
 *    sends those events to GA4 G-XWB08NGJWR via gtag so estimates and calls
 *    show up without a GTM container edit.
 * 4. Microsoft Clarity (wgzcqjrxjd) is loaded here on production only. Legacy
 *    pages left the tag in dead HTML; GTM was click-gated; localhost/Electron
 *    sessions were polluting the Clarity project.
 *
 * generate_lead is sent once per lead: on a validated form_submit, or on
 * /thank-you form_success if the submit was not already counted (Oct 5, 2026).
 *
 * Do not also add a GTM GA4 Event tag for generate_lead — the page already
 * sends it. Optional GTM triggers are only needed for ads / other non-GA4 tags.
 */
(function kgAnalytics(window, document) {
    if (window.__kgAnalyticsInitialized) return;
    window.__kgAnalyticsInitialized = true;

    var GTM_ID = 'GTM-MNHVDBHG';
    var GA4_ID = 'G-XWB08NGJWR';
    var CLARITY_ID = 'wgzcqjrxjd';
    var ATTR_KEY = 'kg:firstTouch';
    var ATTR_PERSIST_KEY = 'kg:firstTouchPersist';
    var ATTR_TTL_MS = 30 * 24 * 60 * 60 * 1000;
    var gtmRequested = false;
    var gtagFallbackRequested = false;
    var clarityRequested = false;

    window.dataLayer = window.dataLayer || [];
    if (typeof window.gtag !== 'function') {
        window.gtag = function () {
            window.dataLayer.push(arguments);
        };
    }

    function pageType() {
        var path = (window.location.pathname || '/').replace(/\.html$/i, '');
        if (path === '/' || path === '/index') return 'home';
        if (path.indexOf('home-watch') !== -1 || path.indexOf('snowbird') !== -1) return 'home_watch';
        if (path.indexOf('property-manager') !== -1 || path.indexOf('rental-turnover') !== -1) return 'property_manager';
        if (path.indexOf('/Services/') === 0) return 'service';
        if (path.indexOf('/gallery/') === 0) return 'gallery';
        if (/handyman$/.test(path)) return 'location';
        if (path.indexOf('pricing') !== -1) return 'pricing';
        if (path.indexOf('booking') !== -1) return 'booking';
        if (path.indexOf('contact') !== -1) return 'contact';
        if (path.indexOf('thank-you') !== -1) return 'thank-you';
        return 'content';
    }

    function debugAnalytics() {
        try {
            return readSearch().get('kg_debug_analytics') === '1';
        } catch (error) {
            return false;
        }
    }

    function shouldSendAnalytics() {
        return isProductionHost() || debugAnalytics();
    }

    function inferFormType(details) {
        var src = details || {};
        if (src.form_type) return String(src.form_type);
        var request = String(src.request_type || '').toLowerCase();
        var path = String((window.location.pathname || '') + ' ' + (src.service_page || '') + ' ' + (src.landing_page || '')).toLowerCase();
        if (request.indexOf('home watch') !== -1 || path.indexOf('home-watch') !== -1 || path.indexOf('snowbird') !== -1) {
            return 'home_watch';
        }
        if (request.indexOf('property manager') !== -1 || path.indexOf('property-manager') !== -1 || path.indexOf('rental-turnover') !== -1) {
            return 'property_manager';
        }
        if (request.indexOf('contractor') !== -1 || path.indexOf('/join') !== -1) {
            return 'contractor_application';
        }
        return 'homeowner';
    }

    function isInternalLead(details) {
        var src = details || {};
        var source = String(src.utm_source || '').toLowerCase();
        return source === 'internal' || source === 'test';
    }

    function readSearch() {
        try {
            return new URLSearchParams(window.location.search);
        } catch (error) {
            return new URLSearchParams();
        }
    }

    function aiReferral(referrer) {
        var host = '';
        try {
            host = new URL(referrer).hostname.toLowerCase();
        } catch (error) {
            return null;
        }
        if (host.indexOf('chatgpt.com') !== -1 || host.indexOf('chat.openai.com') !== -1) {
            return { source: 'chatgpt.com', medium: 'ai_referral' };
        }
        if (host.indexOf('perplexity.ai') !== -1) return { source: 'perplexity.ai', medium: 'ai_referral' };
        if (host.indexOf('claude.ai') !== -1) return { source: 'claude.ai', medium: 'ai_referral' };
        if (host.indexOf('gemini.google.com') !== -1) return { source: 'gemini.google.com', medium: 'ai_referral' };
        if (host.indexOf('copilot.microsoft.com') !== -1) return { source: 'copilot.microsoft.com', medium: 'ai_referral' };
        return null;
    }

    function readCookie(name) {
        try {
            var pairs = (document.cookie || '').split(';');
            for (var i = 0; i < pairs.length; i += 1) {
                var part = pairs[i].trim();
                if (part.indexOf(name + '=') === 0) {
                    return decodeURIComponent(part.slice(name.length + 1));
                }
            }
        } catch (error) {
            return '';
        }
        return '';
    }

    function createEventId(eventName) {
        var prefix = String(eventName || 'ev').toLowerCase().replace(/[^a-z0-9_]/g, '').slice(0, 24) || 'ev';
        try {
            if (window.crypto && typeof window.crypto.randomUUID === 'function') {
                return 'kg_' + prefix + '_' + window.crypto.randomUUID().replace(/-/g, '').slice(0, 16);
            }
        } catch (error) {}
        return 'kg_' + prefix + '_' + Date.now().toString(36) + '_' + Math.random().toString(36).slice(2, 10);
    }

    function leadCategory(formType) {
        if (formType === 'home_watch') return 'home_watch';
        if (formType === 'property_manager') return 'property_manager';
        if (formType === 'contractor_application') return 'contractor_application';
        return 'homeowner_service';
    }

    function readPersistedFirstTouch() {
        try {
            var saved = JSON.parse(window.localStorage.getItem(ATTR_PERSIST_KEY) || 'null');
            if (!saved || !saved.landing_page || !saved.captured_at) return null;
            var age = Date.now() - Date.parse(saved.captured_at);
            if (!isNaN(age) && age >= 0 && age < ATTR_TTL_MS) {
                return saved;
            }
        } catch (error) {
            return null;
        }
        return null;
    }

    function persistFirstTouch(rec) {
        try {
            window.sessionStorage.setItem(ATTR_KEY, JSON.stringify(rec));
        } catch (error) {
            // Private mode / blocked sessionStorage.
        }
        try {
            window.localStorage.setItem(ATTR_PERSIST_KEY, JSON.stringify(rec));
        } catch (error) {
            // Private mode / blocked localStorage.
        }
    }

    function captureFirstTouch() {
        var existing = null;
        try {
            existing = JSON.parse(window.sessionStorage.getItem(ATTR_KEY) || 'null');
        } catch (error) {
            existing = null;
        }
        if (!existing || !existing.landing_page) {
            existing = readPersistedFirstTouch();
        }

        var params = readSearch();
        var hasFreshPaidClick = !!(
            params.get('gclid') ||
            params.get('fbclid') ||
            params.get('wbraid') ||
            params.get('gbraid') ||
            params.get('utm_source') ||
            params.get('utm_medium')
        );

        if (existing && existing.landing_page) {
            var updated = false;
            if (hasFreshPaidClick) {
                ['utm_source', 'utm_medium', 'utm_campaign', 'utm_term', 'utm_content', 'source', 'thread_id', 'service', 'gclid', 'fbclid', 'wbraid', 'gbraid'].forEach(function (key) {
                    var val = params.get(key);
                    if (val && existing[key] !== val) {
                        existing[key] = val;
                        updated = true;
                    }
                });
                if (updated) {
                    existing.captured_at = new Date().toISOString();
                }
            }
            var hasSession = false;
            try {
                hasSession = !!window.sessionStorage.getItem(ATTR_KEY);
            } catch (error) {
                hasSession = false;
            }
            if (updated || !hasSession) {
                persistFirstTouch(existing);
            }
            return existing;
        }

        var referrer = document.referrer || '';
        var ai = (!params.get('utm_source') && referrer) ? aiReferral(referrer) : null;
        var rec = {
            landing_page: window.location.pathname || '/',
            referrer: referrer,
            utm_source: params.get('utm_source') || (ai && ai.source) || '',
            utm_medium: params.get('utm_medium') || (ai && ai.medium) || '',
            utm_campaign: params.get('utm_campaign') || '',
            utm_term: params.get('utm_term') || '',
            utm_content: params.get('utm_content') || '',
            source: params.get('source') || '',
            thread_id: params.get('thread_id') || '',
            service: params.get('service') || '',
            gclid: params.get('gclid') || '',
            fbclid: params.get('fbclid') || '',
            wbraid: params.get('wbraid') || '',
            gbraid: params.get('gbraid') || '',
            captured_at: new Date().toISOString()
        };
        persistFirstTouch(rec);
        return rec;
    }

    function attribution() {
        var first = captureFirstTouch() || {};
        var params = readSearch();
        return {
            landing_page: first.landing_page || (window.location.pathname || '/'),
            referrer: first.referrer || document.referrer || '',
            utm_source: params.get('utm_source') || first.utm_source || '',
            utm_medium: params.get('utm_medium') || first.utm_medium || '',
            utm_campaign: params.get('utm_campaign') || first.utm_campaign || '',
            utm_term: params.get('utm_term') || first.utm_term || '',
            utm_content: params.get('utm_content') || first.utm_content || '',
            source: params.get('source') || first.source || '',
            thread_id: params.get('thread_id') || first.thread_id || '',
            service: params.get('service') || first.service || '',
            gclid: params.get('gclid') || first.gclid || '',
            fbclid: params.get('fbclid') || first.fbclid || '',
            wbraid: params.get('wbraid') || first.wbraid || '',
            gbraid: params.get('gbraid') || first.gbraid || ''
        };
    }

    function isProductionHost() {
        var host = (window.location.hostname || '').toLowerCase();
        return host === 'www.knightgroup.com' || host === 'knightgroup.com';
    }

    function alreadyHasGtm() {
        if (window.google_tag_manager) return true;
        return !!document.querySelector('script[src*="googletagmanager.com/gtm.js"]');
    }

    function alreadyHasClarity() {
        if (typeof window.clarity === 'function') return true;
        return !!document.querySelector('script[src*="clarity.ms/tag/"]');
    }

    function loadClarity() {
        if (!shouldSendAnalytics()) return;
        if (clarityRequested || alreadyHasClarity()) {
            clarityRequested = true;
            return;
        }
        if (!isProductionHost()) return;
        clarityRequested = true;
        (function (c, l, a, r, i, t, y) {
            c[a] = c[a] || function () { (c[a].q = c[a].q || []).push(arguments); };
            t = l.createElement(r);
            t.async = 1;
            t.src = 'https://www.clarity.ms/tag/' + i;
            y = l.getElementsByTagName(r)[0];
            y.parentNode.insertBefore(t, y);
        })(window, document, 'clarity', 'script', CLARITY_ID);
    }

    function loadGtm() {
        if (!shouldSendAnalytics()) return;
        if (gtmRequested || alreadyHasGtm()) {
            gtmRequested = true;
            window._gtmLoaded = true;
            return;
        }
        gtmRequested = true;
        window._gtmLoaded = true;
        var script = document.createElement('script');
        script.async = true;
        script.src = 'https://www.googletagmanager.com/gtm.js?id=' + GTM_ID;
        document.head.appendChild(script);
        window.dataLayer.push({
            'gtm.start': new Date().getTime(),
            event: 'gtm.js'
        });
    }

    function loadGtagFallback() {
        if (!shouldSendAnalytics()) return;
        if (gtagFallbackRequested) return;
        if (document.querySelector('script[src*="googletagmanager.com/gtag/js?id=' + GA4_ID + '"]')) {
            gtagFallbackRequested = true;
            return;
        }
        gtagFallbackRequested = true;
        var script = document.createElement('script');
        script.async = true;
        script.src = 'https://www.googletagmanager.com/gtag/js?id=' + GA4_ID;
        script.onload = function () {
            window.gtag('js', new Date());
            window.gtag('config', GA4_ID, {
                send_page_view: !window.google_tag_manager
            });
        };
        document.head.appendChild(script);
    }

    function cleanDetails(details) {
        var out = {};
        var src = details || {};
        Object.keys(src).forEach(function (key) {
            if (/^(name|email|phone|message|description|address|street)$/i.test(key)) return;
            var value = src[key];
            if (value === undefined || value === null || value === '') return;
            out[key] = value;
        });
        return out;
    }

    function ga4Params(details, eventId) {
        var attr = attribution();
        var merged = Object.assign({}, attr, details || {});
        var formType = inferFormType(merged);
        var params = {
            send_to: GA4_ID,
            transport_type: 'beacon',
            event_id: eventId,
            page_path: window.location.pathname || '/',
            page_title: document.title || '',
            page_type: pageType(),
            landing_page: attr.landing_page,
            form_type: formType,
            lead_category: leadCategory(formType)
        };
        if (attr.referrer) params.page_referrer = attr.referrer;
        if (attr.utm_source) params.utm_source = attr.utm_source;
        if (attr.utm_medium) params.utm_medium = attr.utm_medium;
        if (attr.utm_campaign) params.utm_campaign = attr.utm_campaign;
        if (attr.utm_term) params.utm_term = attr.utm_term;
        if (attr.utm_content) params.utm_content = attr.utm_content;
        if (attr.gclid) params.gclid = attr.gclid;
        if (attr.fbclid) params.fbclid = attr.fbclid;
        if (attr.wbraid) params.wbraid = attr.wbraid;
        if (attr.gbraid) params.gbraid = attr.gbraid;
        return Object.assign(params, cleanDetails(details));
    }

    var LEAD_COUNTED_KEY = 'kg:leadCountedAt';

    function isNonLeadForm(details) {
        var src = details || {};
        var path = (window.location.pathname || '').toLowerCase();
        if (path.indexOf('/join') === 0) return true;
        var sourcePath = String(src.source_path || '').toLowerCase();
        if (sourcePath.indexOf('/join') === 0) return true;
        var formType = String(src.form_type || '').toLowerCase();
        if (formType === 'contractor_application' || /\b(?:contractor|join|career|applicant|application)\b/.test(formType)) {
            return true;
        }
        var formMeta = [src.form_id || '', src.form_class || ''].join(' ').toLowerCase();
        if (/\b(?:contractor|join|apply|application|career)\b/.test(formMeta)) {
            return true;
        }
        var reqType = String(src.request_type || '').toLowerCase();
        return /\b(?:contractor\s+application|1099\s+contractor|join\s+(?:our\s+)?team|career\s+application|subcontractor\s+application)\b/.test(reqType);
    }

    function leadAlreadyCounted(eventName) {
        try {
            var now = Date.now();
            var raw = window.sessionStorage.getItem(LEAD_COUNTED_KEY) || '';
            var prev = 0;
            if (raw) {
                if (raw.charAt(0) === '{') {
                    var parsed = JSON.parse(raw);
                    prev = parseInt((parsed && parsed.ts) || '0', 10) || 0;
                } else {
                    prev = parseInt(raw, 10) || 0;
                }
            }
            if (eventName === 'form_success' && prev && now - prev < 30 * 60 * 1000) return true;
            if (eventName === 'form_submit' && prev && now - prev < 10 * 1000) return true;
            window.sessionStorage.setItem(LEAD_COUNTED_KEY, String(now));
        } catch (error) {
            // Storage blocked: still count the lead.
        }
        return false;
    }

    function track(eventName, details) {
        var attr = attribution();
        var merged = Object.assign({}, attr, details || {});
        if (!shouldSendAnalytics() || isInternalLead(merged)) {
            captureFirstTouch();
            return;
        }
        loadGtm();
        loadGtagFallback();
        loadClarity();

        var formType = inferFormType(merged);
        var category = leadCategory(formType);
        var eventId = (details && details.event_id) ? String(details.event_id) : createEventId(eventName);
        var fbp = readCookie('_fbp');
        var fbc = readCookie('_fbc');
        var isLeadEligible = !isNonLeadForm(merged);

        var payload = Object.assign({
            event: eventName,
            event_id: eventId,
            page_path: window.location.pathname || '/',
            page_title: document.title || '',
            page_type: pageType(),
            landing_page: attr.landing_page,
            referrer: attr.referrer,
            utm_source: attr.utm_source,
            utm_medium: attr.utm_medium,
            utm_campaign: attr.utm_campaign,
            utm_term: attr.utm_term,
            utm_content: attr.utm_content,
            gclid: attr.gclid,
            fbclid: attr.fbclid,
            wbraid: attr.wbraid,
            gbraid: attr.gbraid,
            form_type: formType,
            lead_category: category
        }, fbp ? { fbp: fbp } : {}, fbc ? { fbc: fbc } : {}, cleanDetails(details));

        if (eventName === 'form_submit' || eventName === 'form_success') {
            payload.is_lead_eligible = isLeadEligible;
        }
        window.dataLayer.push(payload);

        var params = ga4Params(details, eventId);
        if (eventName === 'form_submit' || eventName === 'form_success') {
            params.is_lead_eligible = isLeadEligible;
        }
        window.gtag('event', eventName, params);

        // generate_lead fires once per eligible customer lead (never for /join contractor apps).
        // Keep the same event_id across form_submit, /thank-you form_success, and generate_lead
        // so GTM Meta Pixel + Google Ads (and future Worker Meta CAPI) deduplicate 1:1.
        var isLeadEvent = eventName === 'form_submit' || eventName === 'form_success';
        if (isLeadEvent && isLeadEligible && !leadAlreadyCounted(eventName)) {
            var leadSource = eventName === 'form_submit' ? 'form_submit' : 'form';
            var leadEventId = (details && details.lead_event_id) ? String(details.lead_event_id) : eventId;
            var leadPayload = Object.assign({}, payload, {
                event: 'generate_lead',
                event_id: leadEventId,
                lead_source: leadSource,
                is_lead_eligible: true
            });
            window.dataLayer.push(leadPayload);

            var leadParams = Object.assign({}, params, {
                event_id: leadEventId,
                lead_source: leadSource,
                form_type: formType,
                lead_category: category
            });
            window.gtag('event', 'generate_lead', leadParams);
        }
    }

    var PAID_MEDIUM_RE = /^(?:cpc|paid|paid_social)$/i;

    function hasPaidClickParams(params) {
        if (!params || typeof params.forEach !== 'function') return false;
        var found = false;
        params.forEach(function (val, key) {
            if (found) return;
            var k = String(key || '').toLowerCase();
            var v = String(val || '').trim();
            if (!v) return;
            if (k === 'gclid' || k === 'gbraid' || k === 'wbraid' || k === 'fbclid') {
                found = true;
            } else if (k === 'utm_medium' && PAID_MEDIUM_RE.test(v)) {
                found = true;
            }
        });
        return found;
    }

    function isPaidClick() {
        if (hasPaidClickParams(readSearch())) return true;
        var ref = document.referrer || '';
        if (ref) {
            try {
                if (hasPaidClickParams(new URL(ref).searchParams)) return true;
            } catch (error) {
                // Ignore malformed referrer URLs.
            }
        }
        return false;
    }

    var analyticsScheduled = false;
    var analyticsBooted = false;

    function ensureAnalytics() {
        captureFirstTouch();
        if (!shouldSendAnalytics()) return;
        analyticsBooted = true;
        loadGtm();
        loadClarity();
        window.setTimeout(function () {
            if (!document.querySelector('script[src*="googletagmanager.com/gtag/js?id=' + GA4_ID + '"]')) {
                loadGtagFallback();
            }
        }, 1500);
    }

    function scheduleAnalytics() {
        captureFirstTouch();
        if (!shouldSendAnalytics() || analyticsScheduled) return;
        analyticsScheduled = true;
        var events = ['pointerdown', 'keydown', 'touchstart', 'scroll'];
        function bootNow() {
            if (analyticsBooted) return;
            events.forEach(function (ev) {
                window.removeEventListener(ev, bootNow, false);
            });
            ensureAnalytics();
        }
        if (isPaidClick()) {
            if (document.readyState === 'loading' && typeof document.addEventListener === 'function') {
                document.addEventListener('DOMContentLoaded', bootNow, { once: true });
            } else {
                bootNow();
            }
            return;
        }
        events.forEach(function (ev) {
            window.addEventListener(ev, bootNow, { passive: true, once: true });
        });
        function afterLoad() {
            window.setTimeout(bootNow, 4000);
        }
        if (document.readyState === 'complete') {
            afterLoad();
        } else {
            window.addEventListener('load', afterLoad, { once: true });
        }
    }

    window.kgAnalyticsTrack = track;
    window.kgEnsureAnalytics = scheduleAnalytics;
    window.kgAttribution = attribution;
    window.kgCreateEventId = createEventId;
    window.kgIsPaidClick = isPaidClick;
    if (typeof window.kgTrackLeadEvent !== 'function') {
        window.kgTrackLeadEvent = track;
    }
    scheduleAnalytics();
})(window, document);

import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import test from 'node:test';
import vm from 'node:vm';
import { fileURLToPath } from 'node:url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const ANALYTICS_SRC = fs.readFileSync(path.join(ROOT, 'JS', 'kg-analytics.js'), 'utf8');
const ANALYTICS_MIN_SRC = fs.readFileSync(path.join(ROOT, 'JS', 'kg-analytics.min.js'), 'utf8');
const CANONICAL_SRC = fs.readFileSync(path.join(ROOT, 'JS', 'canonical-redirect.js'), 'utf8');
const INCLUDES_SRC = fs.readFileSync(path.join(ROOT, 'JS', 'includes.js'), 'utf8');
const INCLUDES_MIN_SRC = fs.readFileSync(path.join(ROOT, 'JS', 'includes.min.js'), 'utf8');

function createStorage(initial = {}) {
  const map = new Map(Object.entries(initial));
  return {
    getItem(k) { return map.has(k) ? map.get(k) : null; },
    setItem(k, v) { map.set(String(k), String(v)); },
    removeItem(k) { map.delete(k); },
    clear() { map.clear(); },
    _map: map
  };
}

function createSandbox({
  hostname = 'www.knightgroup.com',
  pathname = '/contact',
  search = '',
  referrer = 'https://www.google.com/',
  cookie = '_fbp=fb.1.1700000000.1234567890; _fbc=fb.1.1700000000.TESTFBCLID',
  readyState = 'complete',
  sessionStorage = createStorage(),
  localStorage = createStorage(),
  scriptsInDom = []
} = {}) {
  const appendedScripts = [];
  const listeners = new Map();
  const docListeners = new Map();
  const timeouts = [];
  const documentObj = {
    title: 'Contact | Knight Group',
    referrer,
    cookie,
    readyState,
    head: {
      appendChild(el) {
        appendedScripts.push(el);
        scriptsInDom.push(el);
        return el;
      }
    },
    getElementsByTagName() {
      return [{ parentNode: { insertBefore(el) { appendedScripts.push(el); } } }];
    },
    createElement(tag) {
      return { tagName: tag.toUpperCase(), src: '', async: false };
    },
    addEventListener(ev, fn) {
      if (!docListeners.has(ev)) docListeners.set(ev, []);
      docListeners.get(ev).push(fn);
    },
    removeEventListener(ev, fn) {
      if (!docListeners.has(ev)) return;
      docListeners.set(ev, docListeners.get(ev).filter((f) => f !== fn));
    },
    querySelector(sel) {
      if (sel.includes('kg-analytics.')) {
        return scriptsInDom.find((s) => (s.src || '').includes('kg-analytics.')) || null;
      }
      if (sel.includes('googletagmanager.com/gtm.js')) {
        return scriptsInDom.find((s) => (s.src || '').includes('googletagmanager.com/gtm.js')) || null;
      }
      if (sel.includes('googletagmanager.com/gtag/js')) {
        return scriptsInDom.find((s) => (s.src || '').includes('googletagmanager.com/gtag/js')) || null;
      }
      if (sel.includes('clarity.ms/tag/')) {
        return scriptsInDom.find((s) => (s.src || '').includes('clarity.ms/tag/')) || null;
      }
      return null;
    }
  };

  const windowObj = {
    location: {
      hostname,
      pathname,
      search,
      hash: '',
      origin: 'https://www.knightgroup.com',
      href: `https://${hostname}${pathname}${search}`,
      replace() {}
    },
    document: documentObj,
    sessionStorage,
    localStorage,
    dataLayer: [],
    crypto: { randomUUID: () => '11111111-2222-3333-4444-555555555555' },
    URL,
    URLSearchParams,
    setTimeout(fn, delay) {
      timeouts.push({ fn, delay });
      return timeouts.length;
    },
    clearTimeout() {},
    addEventListener(ev, fn) {
      if (!listeners.has(ev)) listeners.set(ev, []);
      listeners.get(ev).push(fn);
    },
    removeEventListener(ev, fn) {
      if (!listeners.has(ev)) return;
      listeners.set(ev, listeners.get(ev).filter((f) => f !== fn));
    }
  };
  windowObj.window = windowObj;

  const ctx = vm.createContext({
    window: windowObj,
    document: documentObj,
    URL,
    URLSearchParams,
    Date,
    Math,
    JSON,
    Object,
    Array,
    String,
    RegExp,
    parseInt,
    isNaN,
    decodeURIComponent,
    setTimeout: windowObj.setTimeout,
    clearTimeout: windowObj.clearTimeout
  });

  function dispatchDocEvent(ev) {
    const fns = (docListeners.get(ev) || []).slice();
    fns.forEach((fn) => fn());
  }

  return { ctx, windowObj, documentObj, appendedScripts, listeners, docListeners, timeouts, dispatchDocEvent, sessionStorage, localStorage };
}

test('canonical-redirect.js and includes.js do not duplicate-load when kg-analytics.min.js is already present', () => {
  const sb = createSandbox({
    scriptsInDom: [{ src: '/JS/kg-analytics.min.js?v=20261226-datalayer' }]
  });
  vm.runInContext(CANONICAL_SRC, sb.ctx);
  assert.equal(sb.appendedScripts.length, 0, 'canonical-redirect must not inject second kg-analytics script');
  assert.ok(INCLUDES_SRC.includes('script[src*="kg-analytics."]'));
  assert.ok(INCLUDES_MIN_SRC.includes('script[src*="kg-analytics."]'));
  for (const [label, src] of [
    ['JS/canonical-redirect.js', CANONICAL_SRC],
    ['JS/includes.js', INCLUDES_SRC],
    ['JS/includes.min.js', INCLUDES_MIN_SRC]
  ]) {
    assert.ok(src.includes('/JS/kg-analytics.min.js?v=20261226-datalayer'), `${label} must target canonical minified kg-analytics version`);
    assert.equal(src.includes('/JS/kg-analytics.js'), false, `${label} must not reference unminified /JS/kg-analytics.js`);
  }
});

test('kg-analytics.js is idempotent if loaded twice and captures wbraid/gbraid/gclid/fbclid with 30d persistence', () => {
  const localStorage = createStorage();
  const sb1 = createSandbox({
    pathname: '/clearwater-handyman',
    search: '?utm_source=meta&utm_medium=paid_social&utm_campaign=q1_pinellas&utm_term=drywall&utm_content=reel1&fbclid=FB123&gclid=GC123&wbraid=WB123&gbraid=GB123',
    localStorage
  });
  vm.runInContext(ANALYTICS_SRC, sb1.ctx);
  vm.runInContext(ANALYTICS_MIN_SRC, sb1.ctx); // second execution must no-op via __kgAnalyticsInitialized

  const attr1 = sb1.windowObj.kgAttribution();
  assert.equal(attr1.utm_source, 'meta');
  assert.equal(attr1.utm_term, 'drywall');
  assert.equal(attr1.fbclid, 'FB123');
  assert.equal(attr1.gclid, 'GC123');
  assert.equal(attr1.wbraid, 'WB123');
  assert.equal(attr1.gbraid, 'GB123');

  // Return visit in a fresh tab (empty sessionStorage, populated localStorage)
  const sb2 = createSandbox({
    pathname: '/contact',
    search: '',
    sessionStorage: createStorage(),
    localStorage
  });
  vm.runInContext(ANALYTICS_MIN_SRC, sb2.ctx);
  const attr2 = sb2.windowObj.kgAttribution();
  assert.equal(attr2.landing_page, '/clearwater-handyman');
  assert.equal(attr2.utm_campaign, 'q1_pinellas');
  assert.equal(attr2.wbraid, 'WB123');
  assert.equal(attr2.gbraid, 'GB123');
});

test('customer lead form_submit + /thank-you form_success share event_id, fire generate_lead once, and strip PII', () => {
  const sessionStorage = createStorage();
  const localStorage = createStorage();

  const sbSubmit = createSandbox({
    pathname: '/contact',
    search: '?utm_source=google&utm_medium=cpc&utm_campaign=handyman_clearwater&gclid=GCLID_999&wbraid=WB_999',
    sessionStorage,
    localStorage
  });
  vm.runInContext(ANALYTICS_MIN_SRC, sbSubmit.ctx);

  const sharedEventId = 'kg_lead_deadbeef12345678';
  sbSubmit.windowObj.kgAnalyticsTrack('form_submit', {
    event_id: sharedEventId,
    lead_event_id: sharedEventId,
    form_id: 'contactForm',
    form_type: 'homeowner',
    name: 'Jane Secret',
    email: 'jane@example.com',
    phone: '8135550199',
    message: 'Fix drywall',
    address: '123 Secret St'
  });

  const dl1 = sbSubmit.windowObj.dataLayer.filter((x) => x && typeof x === 'object' && !Array.isArray(x) && x.event);
  const submitEv = dl1.find((x) => x.event === 'form_submit');
  const leadEv = dl1.find((x) => x.event === 'generate_lead');

  assert.ok(submitEv, 'form_submit event should be pushed');
  assert.ok(leadEv, 'generate_lead event should be pushed');
  assert.equal(submitEv.event_id, sharedEventId);
  assert.equal(leadEv.event_id, sharedEventId);
  assert.equal(submitEv.is_lead_eligible, true);
  assert.equal(leadEv.is_lead_eligible, true);
  assert.equal(leadEv.utm_campaign, 'handyman_clearwater');
  assert.equal(leadEv.gclid, 'GCLID_999');
  assert.equal(leadEv.wbraid, 'WB_999');
  assert.equal(leadEv.fbp, 'fb.1.1700000000.1234567890');
  assert.equal(leadEv.fbc, 'fb.1.1700000000.TESTFBCLID');
  assert.equal(leadEv.lead_category, 'homeowner_service');
  for (const piiKey of ['name', 'email', 'phone', 'message', 'address']) {
    assert.equal(submitEv[piiKey], undefined, `form_submit must strip PII key ${piiKey}`);
    assert.equal(leadEv[piiKey], undefined, `generate_lead must strip PII key ${piiKey}`);
  }

  // Redirect to /thank-you with same sessionStorage
  const sbThankYou = createSandbox({
    pathname: '/thank-you',
    sessionStorage,
    localStorage
  });
  vm.runInContext(ANALYTICS_MIN_SRC, sbThankYou.ctx);
  sbThankYou.windowObj.kgAnalyticsTrack('form_success', {
    page_path: '/thank-you',
    page_type: 'thank-you',
    source_path: '/contact',
    event_id: sharedEventId,
    lead_event_id: sharedEventId,
    form_type: 'homeowner'
  });

  const dl2 = sbThankYou.windowObj.dataLayer.filter((x) => x && typeof x === 'object' && x.event);
  const successEv = dl2.find((x) => x.event === 'form_success');
  const dupLeads = dl2.filter((x) => x.event === 'generate_lead');
  assert.ok(successEv, 'form_success must fire on /thank-you');
  assert.equal(successEv.event_id, sharedEventId);
  assert.equal(successEv.is_lead_eligible, true);
  assert.equal(dupLeads.length, 0, 'generate_lead must NOT double-fire on /thank-you');
});

test('/join contractor application NEVER fires generate_lead on submit OR after /thank-you redirect', () => {
  const sessionStorage = createStorage();
  const localStorage = createStorage();

  const sbJoin = createSandbox({
    pathname: '/join',
    sessionStorage,
    localStorage
  });
  vm.runInContext(ANALYTICS_MIN_SRC, sbJoin.ctx);
  sbJoin.windowObj.kgAnalyticsTrack('form_submit', {
    event_id: 'kg_lead_join001',
    form_id: '',
    form_class: 'kg-contact-form',
    form_type: 'contractor_application',
    source_path: '/join'
  });

  const joinLeads = sbJoin.windowObj.dataLayer.filter((x) => x && x.event === 'generate_lead');
  const joinSubmit = sbJoin.windowObj.dataLayer.find((x) => x && x.event === 'form_submit');
  assert.equal(joinLeads.length, 0, '/join submit must never fire generate_lead');
  assert.equal(joinSubmit.is_lead_eligible, false);
  assert.equal(joinSubmit.lead_category, 'contractor_application');

  // Now simulate 303 redirect to /thank-you
  const sbThankYou = createSandbox({
    pathname: '/thank-you',
    sessionStorage,
    localStorage
  });
  vm.runInContext(ANALYTICS_MIN_SRC, sbThankYou.ctx);
  sbThankYou.windowObj.kgAnalyticsTrack('form_success', {
    page_path: '/thank-you',
    page_type: 'thank-you',
    event_id: 'kg_lead_join001',
    form_id: '',
    form_class: 'kg-contact-form',
    form_type: 'contractor_application',
    source_path: '/join'
  });

  const thankYouLeads = sbThankYou.windowObj.dataLayer.filter((x) => x && x.event === 'generate_lead');
  const thankYouSuccess = sbThankYou.windowObj.dataLayer.find((x) => x && x.event === 'form_success');
  assert.ok(thankYouSuccess, 'form_success still records contractor application telemetry');
  assert.equal(thankYouSuccess.is_lead_eligible, false);
  assert.equal(thankYouLeads.length, 0, '/thank-you after /join MUST NOT fire generate_lead');
});

test('legitimate customer forms mentioning joint/apply/contractor in request_type remain lead-eligible', () => {
  const sb = createSandbox({
    pathname: '/gallery/cracked-cross-joint-grout-replacement-292911e-before-after',
    sessionStorage: createStorage(),
    localStorage: createStorage()
  });
  vm.runInContext(ANALYTICS_MIN_SRC, sb.ctx);
  sb.windowObj.kgAnalyticsTrack('form_submit', {
    event_id: 'kg_lead_grout001',
    form_id: '',
    form_class: 'kg-contact-form',
    form_type: 'homeowner',
    request_type: 'Cracked cross-joint grout replacement — before & after'
  });

  const submitEv = sb.windowObj.dataLayer.find((x) => x && x.event === 'form_submit');
  const leadEv = sb.windowObj.dataLayer.find((x) => x && x.event === 'generate_lead');
  assert.ok(submitEv, 'form_submit must fire');
  assert.equal(submitEv.is_lead_eligible, true, 'cross-joint gallery form must remain lead-eligible');
  assert.ok(leadEv, 'cross-joint gallery form must fire generate_lead');
  assert.equal(leadEv.event_id, 'kg_lead_grout001');
});

test('includes.js does not inject Dispatch-unrecognized hidden POST fields (kg_event_id/fbp/fbc/wbraid/gbraid)', () => {
  for (const forbidden of ["ensureHidden(form, 'kg_event_id'", "ensureHidden(form, 'fbp'", "ensureHidden(form, 'fbc'", "ensureHidden(form, 'wbraid'", "ensureHidden(form, 'gbraid'", "setOrCreateHidden(form, 'kg_event_id'"]) {
    assert.equal(INCLUDES_SRC.includes(forbidden), false, `includes.js must not inject Dispatch-unrecognized hidden field: ${forbidden}`);
  }
});

test('internal/test traffic is suppressed from dataLayer', () => {
  const sb = createSandbox({
    pathname: '/contact',
    search: '?utm_source=internal'
  });
  vm.runInContext(ANALYTICS_MIN_SRC, sb.ctx);
  sb.windowObj.kgAnalyticsTrack('phone_click', { phone_href: 'tel:+18136493341' });
  const custom = sb.windowObj.dataLayer.filter((x) => x && x.event === 'phone_click');
  assert.equal(custom.length, 0);
});

test('paid clicks via URL params boot GTM immediately at DOMContentLoaded without 4000ms delay (both source and min)', () => {
  const paidQueries = [
    '?gclid=GCLID_TEST_1',
    '?gbraid=GBRAID_TEST_1',
    '?wbraid=WBRAID_TEST_1',
    '?fbclid=FBCLID_TEST_1',
    '?utm_source=google&utm_medium=cpc',
    '?utm_source=google&utm_medium=CPC',
    '?utm_source=meta&utm_medium=paid',
    '?utm_source=meta&utm_medium=paid_social'
  ];

  for (const [label, src] of [['kg-analytics.js', ANALYTICS_SRC], ['kg-analytics.min.js', ANALYTICS_MIN_SRC]]) {
    for (const search of paidQueries) {
      // Defer-script / interactive DOM state: boots immediately (0ms delay, no 4000ms timer)
      const sbInteractive = createSandbox({
        pathname: '/clearwater-handyman',
        search,
        referrer: 'https://www.google.com/',
        readyState: 'interactive'
      });
      vm.runInContext(src, sbInteractive.ctx);
      const gtmScripts = sbInteractive.appendedScripts.filter((s) => (s.src || '').includes('googletagmanager.com/gtm.js?id=GTM-MNHVDBHG'));
      assert.equal(gtmScripts.length, 1, `${label} ${search} must boot GTM immediately when interactive`);
      assert.equal(sbInteractive.windowObj._gtmLoaded, true, `${label} ${search} must set window._gtmLoaded to prevent inline double-load`);
      assert.equal(sbInteractive.timeouts.some((t) => t.delay === 4000), false, `${label} ${search} must NOT schedule 4000ms delay`);

      // Loading DOM state (non-defer head script): waits for DOMContentLoaded, then boots immediately
      const sbLoading = createSandbox({
        pathname: '/clearwater-handyman',
        search,
        referrer: '',
        readyState: 'loading'
      });
      vm.runInContext(src, sbLoading.ctx);
      assert.equal(sbLoading.appendedScripts.filter((s) => (s.src || '').includes('gtm.js')).length, 0, `${label} ${search} waits for DOMContentLoaded while loading`);
      assert.equal(sbLoading.timeouts.some((t) => t.delay === 4000), false, `${label} ${search} must NOT schedule 4000ms timer while loading`);
      sbLoading.documentObj.readyState = 'interactive';
      sbLoading.dispatchDocEvent('DOMContentLoaded');
      assert.equal(sbLoading.appendedScripts.filter((s) => (s.src || '').includes('googletagmanager.com/gtm.js?id=GTM-MNHVDBHG')).length, 1, `${label} ${search} must boot GTM immediately on DOMContentLoaded`);
    }
  }
});

test('paid clicks via document.referrer boot GTM immediately without 4000ms delay', () => {
  const paidReferrers = [
    'https://www.knightgroup.com/clearwater-handyman?gclid=REF_GC_1',
    'https://ads.example.com/click?gbraid=REF_GB_1',
    'https://ads.example.com/click?wbraid=REF_WB_1',
    'https://l.facebook.com/?fbclid=REF_FB_1',
    'https://www.knightgroup.com/pricing?utm_medium=cpc',
    'https://www.knightgroup.com/pricing?utm_medium=paid',
    'https://www.knightgroup.com/pricing?utm_medium=paid_social'
  ];

  for (const referrer of paidReferrers) {
    const sb = createSandbox({
      pathname: '/contact',
      search: '',
      referrer,
      readyState: 'interactive'
    });
    vm.runInContext(ANALYTICS_MIN_SRC, sb.ctx);
    const gtmScripts = sb.appendedScripts.filter((s) => (s.src || '').includes('googletagmanager.com/gtm.js?id=GTM-MNHVDBHG'));
    assert.equal(gtmScripts.length, 1, `referrer ${referrer} must trigger immediate GTM boot`);
    assert.equal(sb.timeouts.some((t) => t.delay === 4000), false, `referrer ${referrer} must bypass 4000ms timer`);
  }
});

test('organic and direct visitors preserve 4000ms lazy-load GTM performance', () => {
  const organicCases = [
    { search: '', referrer: '' },
    { search: '', referrer: 'https://www.google.com/search?q=clearwater+handyman' },
    { search: '?utm_source=google&utm_medium=organic', referrer: 'https://www.google.com/' },
    { search: '?utm_source=facebook&utm_medium=social', referrer: 'https://www.facebook.com/' },
    { search: '?gclid=', referrer: 'not-a-valid-url' }
  ];

  for (const { search, referrer } of organicCases) {
    const sb = createSandbox({
      pathname: '/clearwater-handyman',
      search,
      referrer,
      readyState: 'complete'
    });
    vm.runInContext(ANALYTICS_MIN_SRC, sb.ctx);
    const gtmScripts = sb.appendedScripts.filter((s) => (s.src || '').includes('googletagmanager.com/gtm.js'));
    assert.equal(gtmScripts.length, 0, `organic case (${search} | ${referrer}) must NOT eagerly inject GTM`);
    assert.equal(sb.timeouts.some((t) => t.delay === 4000), true, `organic case (${search} | ${referrer}) must preserve 4000ms lazy timer`);
    assert.ok((sb.listeners.get('pointerdown') || []).length >= 1, 'organic case must preserve user-interaction boot listeners');
  }
});

test('all public HTML forms use kg-contact-turnstile with zero legacy formspree.io endpoints', () => {
  const legacy7 = [
    'gallery/6-locksets-and-2-fake-3b657bc-before-after.html',
    'gallery/change-3-521baf7-before-after.html',
    'gallery/change-lock-set-on-2-with-4-matching-key-03d49fa-before-after.html',
    'gallery/handyman-repair-669cf03-before-after.html',
    'gallery/replace-air-filters-return-8a1a34c-before-after.html',
    'gallery/replace-battery-7750705-before-after.html',
    'gallery/work-scope-33fc78f-before-after.html'
  ];

  for (const rel of legacy7) {
    const html = fs.readFileSync(path.join(ROOT, rel), 'utf8');
    assert.equal(html.includes('formspree.io'), false, `${rel} must not contain formspree.io`);
    assert.ok(html.includes('action="https://kg-contact-turnstile.knightlogics.workers.dev"'), `${rel} must post to kg-contact-turnstile`);
    assert.ok(html.includes('/JS/kg-site-config.js?v=20261221-turnstile'), `${rel} must load kg-site-config.js`);
    assert.ok(html.includes('/JS/kg-form-guard.js?v=20261221-turnstile'), `${rel} must load kg-form-guard.js`);
    assert.ok(html.includes('autocomplete="new-password"'), `${rel} must harden honeypot autocomplete`);
  }

  function walk(dir) {
    for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
      const full = path.join(dir, entry.name);
      const rel = path.relative(ROOT, full).replace(/\\/g, '/');
      if (entry.isDirectory()) {
        if (['.git', '.github', 'scripts', 'Chess-Game-main', 'node_modules', 'workers', 'gsc-audit'].includes(entry.name)) continue;
        walk(full);
      } else if (entry.name.endsWith('.html')) {
        const html = fs.readFileSync(full, 'utf8');
        assert.equal(html.includes('formspree.io'), false, `Public HTML ${rel} still references formspree.io`);
      }
    }
  }
  walk(ROOT);
});

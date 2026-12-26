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
  sessionStorage = createStorage(),
  localStorage = createStorage(),
  scriptsInDom = []
} = {}) {
  const appendedScripts = [];
  const listeners = new Map();
  const documentObj = {
    title: 'Contact | Knight Group',
    referrer,
    cookie,
    readyState: 'complete',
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
    setTimeout() { return 1; },
    clearTimeout() {},
    addEventListener(ev, fn) {
      if (!listeners.has(ev)) listeners.set(ev, []);
      listeners.get(ev).push(fn);
    },
    removeEventListener() {}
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

  return { ctx, windowObj, documentObj, appendedScripts, sessionStorage, localStorage };
}

test('canonical-redirect.js and includes.js do not duplicate-load when kg-analytics.min.js is already present', () => {
  const sb = createSandbox({
    scriptsInDom: [{ src: '/JS/kg-analytics.min.js?v=20261205-tier0' }]
  });
  vm.runInContext(CANONICAL_SRC, sb.ctx);
  assert.equal(sb.appendedScripts.length, 0, 'canonical-redirect must not inject second kg-analytics script');
  assert.ok(INCLUDES_SRC.includes('script[src*="kg-analytics."]'));
  assert.ok(INCLUDES_MIN_SRC.includes('script[src*="kg-analytics."]'));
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

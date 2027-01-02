import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import test from 'node:test';
import vm from 'node:vm';
import { fileURLToPath } from 'node:url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const FORM_GUARD_SRC = fs.readFileSync(path.join(ROOT, 'JS', 'kg-form-guard.js'), 'utf8');
const CANONICAL_SRC = fs.readFileSync(path.join(ROOT, 'JS', 'canonical-redirect.js'), 'utf8');

function makeElement(tagName, attrs = {}) {
  const listeners = new Map();
  const children = [];
  const el = {
    tagName: tagName.toUpperCase(),
    className: attrs.class || '',
    id: attrs.id || '',
    type: attrs.type || '',
    name: attrs.name || '',
    value: attrs.value || '',
    disabled: false,
    hidden: false,
    textContent: attrs.textContent || '',
    style: { cssText: '' },
    dataset: {},
    parentNode: null,
    _attrs: { ...attrs },
    _children: children,
    setAttribute(k, v) {
      this._attrs[k] = String(v);
      if (k === 'class') this.className = String(v);
    },
    getAttribute(k) {
      return Object.prototype.hasOwnProperty.call(this._attrs, k) ? this._attrs[k] : null;
    },
    hasAttribute(k) {
      return Object.prototype.hasOwnProperty.call(this._attrs, k);
    },
    removeAttribute(k) {
      delete this._attrs[k];
    },
    appendChild(child) {
      child.parentNode = this;
      children.push(child);
      return child;
    },
    insertBefore(child, ref) {
      child.parentNode = this;
      const idx = children.indexOf(ref);
      if (idx >= 0) children.splice(idx, 0, child);
      else children.push(child);
      return child;
    },
    addEventListener(ev, fn) {
      if (!listeners.has(ev)) listeners.set(ev, []);
      listeners.get(ev).push(fn);
    },
    removeEventListener(ev, fn) {
      if (!listeners.has(ev)) return;
      listeners.set(ev, listeners.get(ev).filter((f) => f !== fn));
    },
    dispatch(ev, eventObj = {}) {
      const list = (listeners.get(ev) || []).slice();
      for (const fn of list) fn(eventObj);
    },
    closest(sel) {
      let cur = this;
      while (cur) {
        if (sel === 'form' && cur.tagName === 'FORM') return cur;
        cur = cur.parentNode;
      }
      return null;
    },
    querySelector(sel) {
      return this.querySelectorAll(sel)[0] || null;
    },
    querySelectorAll(sel) {
      const out = [];
      const walk = (node) => {
        for (const c of node._children) {
          let match = false;
          if (sel === '.kg-turnstile') match = (c.className || '').split(/\s+/).includes('kg-turnstile');
          else if (sel === '[type="submit"]') match = c.type === 'submit';
          else if (sel === '.kg-guard-note') match = (c.className || '').split(/\s+/).includes('kg-guard-note');
          else if (sel.startsWith('[name="') && sel.endsWith('"]')) {
            const nm = sel.slice(7, -2);
            match = c.name === nm;
          } else if (sel.includes('address_2')) {
            match = ['address_2', 'company_website', '_gotcha'].includes(c.name);
          } else if (sel.includes('textarea')) {
            match = c.tagName === 'TEXTAREA' || (c.tagName === 'INPUT' && (!c.type || c.type === 'text'));
          }
          if (match) out.push(c);
          walk(c);
        }
      };
      walk(this);
      return out;
    }
  };
  return el;
}

function bootFormGuard({ existingTurnstileWithoutRole = false } = {}) {
  const form = makeElement('form', { 'data-kg-guard': '' });
  const submitBtn = makeElement('button', { type: 'submit', textContent: 'Send' });
  let submittedCount = 0;
  form.requestSubmit = () => {
    const ev = { defaultPrevented: false, preventDefault() { this.defaultPrevented = true; } };
    form.dispatch('submit', ev);
    if (!ev.defaultPrevented) submittedCount += 1;
  };
  form.submit = () => { submittedCount += 1; };

  if (existingTurnstileWithoutRole) {
    const staticDiv = makeElement('div', { class: 'kg-turnstile', 'aria-label': 'Security check' });
    form.appendChild(staticDiv);
  }
  form.appendChild(submitBtn);

  const appendedHead = [];
  const docListeners = new Map();
  const doc = {
    referrer: '',
    head: {
      appendChild(el) {
        appendedHead.push(el);
        return el;
      }
    },
    createElement(tag) {
      return makeElement(tag);
    },
    addEventListener(ev, fn) {
      if (!docListeners.has(ev)) docListeners.set(ev, []);
      docListeners.get(ev).push(fn);
    },
    querySelector(sel) {
      if (sel.includes('challenges.cloudflare.com/turnstile/v0/api.js')) {
        return appendedHead.find((s) => (s.src || '').includes('challenges.cloudflare.com/turnstile/v0/api.js')) || null;
      }
      return null;
    },
    querySelectorAll(sel) {
      if (sel === 'form[data-kg-guard]') return [form];
      if (sel === '.kg-turnstile') return form.querySelectorAll('.kg-turnstile');
      if (sel === 'form[data-kg-guard] [type="submit"]') return [submitBtn];
      return [];
    }
  };

  const storage = { getItem: () => null, setItem: () => {} };
  const win = {
    KG_FORMS: { turnstileSiteKey: '0x4TEST_SITEKEY' },
    location: { hostname: 'www.knightgroup.com', pathname: '/booking', search: '', hash: '' },
    sessionStorage: storage,
    localStorage: storage,
    document: doc
  };
  win.window = win;

  const ctx = vm.createContext({
    window: win,
    document: doc,
    URL,
    URLSearchParams,
    Date: class extends Date {
      static now() { return 1_800_000_010_000; }
    },
    setTimeout: (fn) => { fn(); return 1; }
  });
  vm.runInContext(FORM_GUARD_SRC, ctx);
  for (const fn of (docListeners.get('DOMContentLoaded') || [])) fn();

  return { form, submitBtn, appendedHead, win, getSubmittedCount: () => submittedCount };
}

test('kg-form-guard sets role=region on injected and static .kg-turnstile containers', () => {
  const dynamicBoot = bootFormGuard({ existingTurnstileWithoutRole: false });
  const dynWidget = dynamicBoot.form.querySelector('.kg-turnstile');
  assert.ok(dynWidget);
  assert.equal(dynWidget.getAttribute('role'), 'region');
  assert.equal(dynWidget.getAttribute('aria-label'), 'Security check');

  const staticBoot = bootFormGuard({ existingTurnstileWithoutRole: true });
  const statWidget = staticBoot.form.querySelector('.kg-turnstile');
  assert.ok(statWidget);
  assert.equal(statWidget.getAttribute('role'), 'region');
  assert.equal(statWidget.getAttribute('aria-label'), 'Security check');
});

test('kg-form-guard lazy-loads Turnstile on first interaction and auto-submits after verification', () => {
  const { form, submitBtn, appendedHead, win, getSubmittedCount } = bootFormGuard();

  // Passive page load must NOT inject challenges.cloudflare.com or disable submit button.
  assert.equal(appendedHead.length, 0);
  assert.equal(submitBtn.disabled, false);

  // User submits directly (e.g. autofill): blocked until Turnstile verifies, script injected.
  let renderedCallback = null;
  win.turnstile = undefined;
  const submitEv = { defaultPrevented: false, preventDefault() { this.defaultPrevented = true; } };
  form.dispatch('submit', submitEv);
  assert.equal(submitEv.defaultPrevented, true);
  assert.equal(getSubmittedCount(), 0);
  assert.equal(appendedHead.length, 1);
  assert.match(appendedHead[0].src, /challenges\.cloudflare\.com\/turnstile\/v0\/api\.js\?render=explicit/);

  // Simulate Cloudflare Turnstile script loading and completing invisible verification.
  win.turnstile = {
    render(_el, opts) {
      renderedCallback = opts.callback;
      return 'widget-1';
    },
    reset() {}
  };
  appendedHead[0].onload();
  assert.equal(typeof renderedCallback, 'function');
  renderedCallback();

  // Pending submit completes automatically once Turnstile verifies.
  assert.equal(getSubmittedCount(), 1);
});

test('kg-form-guard loads Turnstile on focusin before user clicks submit', () => {
  const { form, appendedHead } = bootFormGuard();
  assert.equal(appendedHead.length, 0);
  form.dispatch('focusin', {});
  assert.equal(appendedHead.length, 1);
  assert.match(appendedHead[0].src, /challenges\.cloudflare\.com\/turnstile\/v0\/api\.js\?render=explicit/);
});

test('canonical-redirect enforces https://www.knightgroup.com while preserving query params', () => {
  const replaced = [];
  const doc = {
    head: { appendChild() {} },
    createElement: (t) => ({ tagName: t.toUpperCase() }),
    querySelector: () => ({ src: '/JS/kg-analytics.min.js' })
  };
  const win = {
    location: {
      protocol: 'http:',
      hostname: 'knightgroup.com',
      pathname: '/booking.html',
      search: '?utm_source=google&utm_medium=gbp',
      hash: '#form',
      href: 'http://knightgroup.com/booking.html?utm_source=google&utm_medium=gbp#form',
      replace(u) { replaced.push(u); }
    },
    document: doc
  };
  win.window = win;
  vm.runInContext(CANONICAL_SRC, vm.createContext({ window: win, document: doc, URL }));
  assert.deepEqual(replaced, ['https://www.knightgroup.com/booking?utm_source=google&utm_medium=gbp#form']);
});

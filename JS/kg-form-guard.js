(function () {
  var cfg = window.KG_FORMS || {};
  var siteKey = (cfg.turnstileSiteKey || '').trim();

  var CUSTOM_HONEYPOTS = ['address_2', 'company_website'];

  function setFormSubmitState(form, enabled) {
    if (!form) return;
    form.querySelectorAll('[type="submit"]').forEach(function (btn) {
      btn.disabled = !enabled;
      if (enabled) btn.removeAttribute('aria-disabled');
      else btn.setAttribute('aria-disabled', 'true');
    });
  }

  function markVerified(form) {
    if (form && form.querySelector) {
      var w = form.querySelector('.kg-turnstile');
      if (w) w.dataset.kgVerified = '1';
      setFormSubmitState(form, true);
      return;
    }
    document.querySelectorAll('.kg-turnstile').forEach(function (el) {
      el.dataset.kgVerified = '1';
    });
    document.querySelectorAll('form[data-kg-guard] [type="submit"]').forEach(function (btn) {
      btn.disabled = false;
      btn.removeAttribute('aria-disabled');
    });
  }

  window.kgTurnstileSuccess = function () { markVerified(); };

  var loadedAt = Date.now();
  var SPAM_URL_RE = /https?:\/\/|(?:^|\s)(?:t\.me|wa\.me|bit\.ly|tinyurl\.com)\//i;
  var SPAM_PITCH_RE = /\b(?:seo\s+services?|backlinks?|guest\s+post|link\s+building|domain\s+authority|crypto|bitcoin|forex|telegram|whatsapp\s+(?:me|us|group)|marketing\s+agency|rank\s+#?1\s+on\s+google)\b/i;

  function mirrorToGotcha(form, val) {
    var clean = String(val || '').trim();
    if (!form || !clean) return;
    var gotcha = form.querySelector('[name="_gotcha"]');
    if (!gotcha) {
      gotcha = document.createElement('input');
      gotcha.type = 'text';
      gotcha.name = '_gotcha';
      gotcha.className = 'kg-hp';
      gotcha.tabIndex = -1;
      gotcha.setAttribute('autocomplete', 'new-password');
      gotcha.setAttribute('aria-hidden', 'true');
      gotcha.setAttribute('data-lpignore', 'true');
      gotcha.setAttribute('data-1p-ignore', 'true');
      gotcha.style.cssText = 'display:none !important';
      form.appendChild(gotcha);
    }
    if (!gotcha.value) gotcha.value = clean;
  }

  function hardenHoneypots(form) {
    if (!form) return;
    form.querySelectorAll('[name="address_2"], [name="company_website"], [name="_gotcha"]').forEach(function (el) {
      el.setAttribute('autocomplete', 'new-password');
      el.setAttribute('data-lpignore', 'true');
      el.setAttribute('data-1p-ignore', 'true');
      var nm = (el.name || '').toLowerCase();
      if (CUSTOM_HONEYPOTS.indexOf(nm) !== -1 && el.dataset.kgHpBound !== '1') {
        el.dataset.kgHpBound = '1';
        var sync = function () {
          if (el.value && el.value.trim()) mirrorToGotcha(form, el.value);
        };
        el.addEventListener('input', sync);
        el.addEventListener('change', sync);
      }
    });
  }

  function honeypotTripped(form) {
    var tripped = false;
    for (var i = 0; i < CUSTOM_HONEYPOTS.length; i++) {
      var custom = form.querySelector('[name="' + CUSTOM_HONEYPOTS[i] + '"]');
      if (custom && custom.value && custom.value.trim()) {
        mirrorToGotcha(form, custom.value);
        tripped = true;
      }
    }
    var gotcha = form.querySelector('[name="_gotcha"]');
    if (gotcha && gotcha.value && gotcha.value.trim()) tripped = true;
    return tripped;
  }

  function hasBotSpamContent(form) {
    var fields = form.querySelectorAll('input[type="text"],input:not([type]),textarea');
    for (var i = 0; i < fields.length; i++) {
      var el = fields[i];
      var nm = (el.name || '').toLowerCase();
      if (!nm || nm.charAt(0) === '_' || CUSTOM_HONEYPOTS.indexOf(nm) !== -1) continue;
      if (el.tagName !== 'TEXTAREA' && !/name|message|detail|description|note|comment|project|scope/.test(nm)) continue;
      var val = el.value || '';
      if (SPAM_URL_RE.test(val) || SPAM_PITCH_RE.test(val)) return true;
    }
    return false;
  }

  function showGuardNote(form, message, isError) {
    var el = form.querySelector('.kg-guard-note');
    if (!el) {
      el = document.createElement('p');
      el.className = 'kg-guard-note';
      form.appendChild(el);
    }
    var errMode = isError !== false;
    el.setAttribute('role', errMode ? 'alert' : 'status');
    el.style.cssText = errMode
      ? 'color:#b00020;margin:.5em 0 0;font-size:.95em'
      : 'color:#444;margin:.5em 0 0;font-size:.95em';
    el.textContent = message;
  }

  function clearGuardNote(form) {
    if (!form) return;
    var el = form.querySelector('.kg-guard-note');
    if (el) el.textContent = '';
  }

  function ensureTimestampField(form) {
    if (!form || form.querySelector('[name="_kg_ts"]')) return;
    var inp = document.createElement('input');
    inp.type = 'hidden';
    inp.name = '_kg_ts';
    inp.value = String(loadedAt);
    form.appendChild(inp);
  }

  function turnstileReady(form) {
    if (!siteKey) return true;
    var widget = form.querySelector('.kg-turnstile');
    return widget && widget.dataset.kgVerified === '1';
  }

  var ATTR_KEYS = [
    'utm_source',
    'utm_medium',
    'utm_campaign',
    'utm_term',
    'utm_content',
    'source',
    'thread_id',
    'service',
    'gclid',
    'fbclid'
  ];

  function trackGuardError(form, reason) {
    if (typeof window.kgTrackLeadEvent !== 'function') return;
    try {
      window.kgTrackLeadEvent('form_error', {
        form_id: (form && form.id) || '',
        form_class: (form && form.className) || '',
        error_reason: reason
      });
    } catch (e) {}
  }

  function captureAttribution() {
    try {
      var params = new URLSearchParams(window.location.search || '');
      var stored = {};
      var firstTouch = {};
      try {
        stored = JSON.parse(window.sessionStorage.getItem('kg_attr') || '{}') || {};
      } catch (e) {
        stored = {};
      }
      try {
        firstTouch = JSON.parse(window.sessionStorage.getItem('kg:firstTouch') || '{}') || {};
      } catch (e) {
        firstTouch = {};
      }
      if (!firstTouch || !firstTouch.landing_page) {
        try {
          var persisted = JSON.parse(window.localStorage.getItem('kg:firstTouchPersist') || 'null');
          if (persisted && persisted.captured_at && (Date.now() - Date.parse(persisted.captured_at)) < (30 * 24 * 60 * 60 * 1000)) {
            firstTouch = persisted;
          }
        } catch (e) {}
      }
      var changed = false;
      ATTR_KEYS.forEach(function (k) {
        var v = params.get(k) || stored[k] || firstTouch[k];
        if (v) {
          var clean = String(v).trim().slice(0, 120);
          if (stored[k] !== clean) {
            stored[k] = clean;
            changed = true;
          }
        }
      });
      var lp = stored.landing_page || firstTouch.landing_page || (window.location && window.location.pathname) || '';
      if (lp && stored.landing_page !== String(lp).slice(0, 120)) {
        stored.landing_page = String(lp).slice(0, 120);
        changed = true;
      }
      var ref = stored.initial_referrer || firstTouch.referrer || document.referrer || '';
      if (!stored.initial_referrer && ref) {
        try {
          var refHost = new URL(ref).hostname.toLowerCase();
          var curHost = (window.location.hostname || '').toLowerCase();
          if (refHost && refHost !== curHost) {
            stored.initial_referrer = String(ref).slice(0, 200);
            changed = true;
          }
        } catch (e) {}
      }
      if (changed) {
        window.sessionStorage.setItem('kg_attr', JSON.stringify(stored));
      }
      return stored;
    } catch (e) {
      return {};
    }
  }

  function attachAttribution(form, data) {
    if (!form || !data) return;
    Object.keys(data).forEach(function (k) {
      var val = data[k];
      if (!val) return;
      var fieldName = k;
      if (form.querySelector('[name="' + k + '"]')) {
        if (k === 'service' && !form.querySelector('[name="attr_service"]')) {
          fieldName = 'attr_service';
        } else {
          return;
        }
      }
      var inp = document.createElement('input');
      inp.type = 'hidden';
      inp.name = fieldName;
      inp.value = val;
      form.appendChild(inp);
    });
  }

  function bindForm(form) {
    hardenHoneypots(form);
    ensureTimestampField(form);
    attachAttribution(form, captureAttribution());
    var submitBtn = form.querySelector('[type="submit"]');

    form.addEventListener('submit', function (e) {
      if (typeof window.kgPrepareEstimatePhotos === 'function' && !window.kgPrepareEstimatePhotos(form)) {
        form.dataset.kgSubmitBlocked = '1';
        e.preventDefault();
        return;
      }
      if (honeypotTripped(form)) {
        form.dataset.kgSubmitBlocked = '1';
        e.preventDefault();
        return;
      }
      if (!turnstileReady(form)) {
        form.dataset.kgSubmitBlocked = '1';
        e.preventDefault();
        form.dataset.kgPendingSubmit = '1';
        setFormSubmitState(form, false);
        showGuardNote(form, 'Completing quick security check…', false);
        if (turnstileActivated && turnstileActivatedAt && (Date.now() - turnstileActivatedAt) > 1500) {
          trackGuardError(form, 'turnstile_pending');
        }
        activateTurnstile(form, true);
        return;
      }
      if (hasBotSpamContent(form)) {
        form.dataset.kgSubmitBlocked = '1';
        e.preventDefault();
        showGuardNote(form, 'Links and promotional pitches are blocked. For a real project, call or text photos to (813) 649-3341.');
        trackGuardError(form, 'spam_content');
        return;
      }
      var minWait = 2500 - (Date.now() - loadedAt);
      if (minWait > 0 && form.dataset.kgTimed !== '1') {
        form.dataset.kgSubmitBlocked = '1';
        e.preventDefault();
        form.dataset.kgTimed = '1';
        setTimeout(function () {
          if (form.requestSubmit) { form.requestSubmit(); } else { form.submit(); }
        }, minWait);
        return;
      }
      form.dataset.kgSubmitBlocked = '0';
      if (!submitBtn) return;
      submitBtn.disabled = true;
      submitBtn.setAttribute('aria-disabled', 'true');
      var sending = submitBtn.getAttribute('data-kg-sending') || 'Sending…';
      if (submitBtn.tagName === 'BUTTON') {
        submitBtn.textContent = sending;
      } else {
        submitBtn.value = sending;
      }
    });
  }

  function inferTurnstileAction(form, widget) {
    var explicit = widget && widget.getAttribute('data-action');
    if (explicit) return explicit;
    var path = ((window.location && window.location.pathname) || '').toLowerCase();
    if (path.indexOf('/contact') !== -1) return 'kg_contact';
    if (path.indexOf('/booking') !== -1) return 'kg_booking';
    if (path.indexOf('/join') !== -1) return 'kg_join';
    return 'kg_lead_form';
  }

  function ensureTurnstileContainer(form) {
    var existing = form.querySelector('.kg-turnstile');
    if (existing) {
      if (existing.hasAttribute('aria-label') && !existing.getAttribute('role')) {
        existing.setAttribute('role', 'region');
      }
      existing.hidden = false;
      existing.style.minHeight = '0';
      return existing;
    }
    var div = document.createElement('div');
    div.className = 'kg-turnstile';
    div.setAttribute('role', 'region');
    div.setAttribute('data-theme', 'light');
    div.setAttribute('data-size', 'flexible');
    div.setAttribute('aria-label', 'Security check');
    div.style.minHeight = '0';
    var submitBtn = form.querySelector('[type="submit"]');
    if (submitBtn && submitBtn.parentNode) {
      submitBtn.parentNode.insertBefore(div, submitBtn);
    } else {
      form.appendChild(div);
    }
    return div;
  }

  var turnstileActivated = false;
  var turnstileActivatedAt = 0;

  function renderTurnstile() {
    if (!siteKey || !window.turnstile) return;
    document.querySelectorAll('.kg-turnstile').forEach(function (el) {
      if (el.dataset.kgRendered === '1') return;
      el.dataset.kgRendered = '1';
      el.dataset.kgNeedsReset = '0';
      el.style.minHeight = '0';
      var form = el.closest ? el.closest('form') : null;
      var action = inferTurnstileAction(form, el);
      var widgetId = window.turnstile.render(el, {
        sitekey: siteKey,
        action: action,
        theme: el.getAttribute('data-theme') || 'light',
        size: el.getAttribute('data-size') || 'flexible',
        callback: function () {
          el.dataset.kgVerified = '1';
          el.dataset.kgNeedsReset = '0';
          if (form) {
            clearGuardNote(form);
            setFormSubmitState(form, true);
            if (form.dataset.kgPendingSubmit === '1') {
              form.dataset.kgPendingSubmit = '0';
              if (form.requestSubmit) { form.requestSubmit(); } else { form.submit(); }
            }
          }
        },
        'expired-callback': function () {
          el.dataset.kgVerified = '0';
          el.dataset.kgNeedsReset = '1';
          if (form) {
            form.dataset.kgPendingSubmit = '0';
            setFormSubmitState(form, true);
          }
          if (window.turnstile && typeof window.turnstile.reset === 'function') {
            try {
              el.dataset.kgNeedsReset = '0';
              window.turnstile.reset(widgetId);
            } catch (e) {
              el.dataset.kgNeedsReset = '1';
            }
          }
        },
        'error-callback': function () {
          el.dataset.kgVerified = '0';
          el.dataset.kgNeedsReset = '1';
          if (el.dataset.kgRetried !== '1' && window.turnstile && typeof window.turnstile.reset === 'function') {
            el.dataset.kgRetried = '1';
            setTimeout(function () {
              try {
                el.dataset.kgNeedsReset = '0';
                window.turnstile.reset(widgetId);
              } catch (e) {
                el.dataset.kgNeedsReset = '1';
              }
            }, 1200);
            return;
          }
          if (form) {
            form.dataset.kgPendingSubmit = '0';
            setFormSubmitState(form, true);
            showGuardNote(form, 'Security check could not load. Please refresh the page, or call or text (813) 649-3341.');
            trackGuardError(form, 'turnstile_error');
          }
        }
      });
      if (widgetId !== undefined && widgetId !== null) {
        el.dataset.kgWidgetId = String(widgetId);
      }
    });
  }

  function activateTurnstile(form, resetOnRetry) {
    if (!siteKey) return;
    if (!turnstileActivated) {
      turnstileActivated = true;
      turnstileActivatedAt = Date.now();
    }
    if (window.turnstile) {
      renderTurnstile();
      if (resetOnRetry && form) {
        var el = form.querySelector('.kg-turnstile');
        if (
          el &&
          el.dataset.kgVerified !== '1' &&
          el.dataset.kgNeedsReset === '1' &&
          el.dataset.kgWidgetId &&
          typeof window.turnstile.reset === 'function'
        ) {
          try {
            el.dataset.kgNeedsReset = '0';
            window.turnstile.reset(el.dataset.kgWidgetId);
          } catch (e) {
            el.dataset.kgNeedsReset = '1';
          }
        }
      }
      return;
    }
    ensureTurnstileScript(renderTurnstile);
  }

  function bindLazyTurnstile(form) {
    if (!siteKey || !form || form.dataset.kgTurnstileBound === '1') return;
    form.dataset.kgTurnstileBound = '1';
    var events = ['focusin', 'pointerdown', 'touchstart', 'input', 'change', 'keydown'];
    function trigger() {
      events.forEach(function (ev) {
        form.removeEventListener(ev, trigger, false);
      });
      activateTurnstile(form, false);
    }
    events.forEach(function (ev) {
      form.addEventListener(ev, trigger, { passive: true, once: true });
    });
  }

  function init() {
    document.querySelectorAll('form[data-kg-guard]').forEach(function (form) {
      bindForm(form);
      if (siteKey) {
        ensureTurnstileContainer(form);
        bindLazyTurnstile(form);
      }
    });

    if (!siteKey) {
      document.querySelectorAll('.kg-turnstile').forEach(function (el) {
        el.hidden = true;
      });
    } else if (window.turnstile) {
      turnstileActivated = true;
      turnstileActivatedAt = Date.now();
      renderTurnstile();
    }
  }

  function handleTurnstileScriptFailure(scriptEl) {
    turnstileActivated = false;
    turnstileActivatedAt = 0;
    if (scriptEl) {
      if (scriptEl.dataset) scriptEl.dataset.kgFailed = '1';
      if (scriptEl.parentNode && typeof scriptEl.parentNode.removeChild === 'function') {
        try { scriptEl.parentNode.removeChild(scriptEl); } catch (e) {}
      }
    }
    document.querySelectorAll('form[data-kg-guard]').forEach(function (form) {
      form.dataset.kgPendingSubmit = '0';
      setFormSubmitState(form, true);
      showGuardNote(form, 'Security check could not load. Please refresh the page, or call or text (813) 649-3341.');
      trackGuardError(form, 'turnstile_load_error');
    });
  }

  function ensureTurnstileScript(cb) {
    if (!siteKey) return;
    if (window.turnstile) {
      cb();
      return;
    }
    var existing = document.querySelector('script[src*="challenges.cloudflare.com/turnstile/v0/api.js"]');
    if (existing) {
      if (existing.dataset && existing.dataset.kgFailed === '1') {
        if (existing.parentNode && typeof existing.parentNode.removeChild === 'function') {
          try { existing.parentNode.removeChild(existing); } catch (e) {}
        }
      } else {
        existing.addEventListener('load', function () {
          if (window.turnstile) cb();
          else handleTurnstileScriptFailure(existing);
        }, { once: true });
        return;
      }
    }
    var s = document.createElement('script');
    s.src = 'https://challenges.cloudflare.com/turnstile/v0/api.js?render=explicit';
    s.async = true;
    s.defer = true;
    s.onload = function () {
      if (window.turnstile) {
        cb();
      } else {
        handleTurnstileScriptFailure(s);
      }
    };
    s.onerror = function () {
      handleTurnstileScriptFailure(s);
    };
    document.head.appendChild(s);
  }

  document.addEventListener('DOMContentLoaded', function () {
    captureAttribution();
    init();
  });
})();

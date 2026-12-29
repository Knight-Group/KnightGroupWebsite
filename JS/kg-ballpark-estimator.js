/**
 * Knight Group Pinellas Instant Ballpark Estimator — Interactive UI Controller.
 * Connects the deterministic KGBallparkEngine to ballpark-estimator.html and syncs
 * generated scopes cleanly into the embedded Cloudflare Turnstile quote form.
 */
(function () {
  'use strict';

  var engine = window.KGBallparkEngine;
  if (!engine) return;

  var schema = engine.getServiceSchema();
  var config = schema['x-kg-config'];

  var CATEGORY_GROUPS = [
    { id: 'all', label: 'All (' + config.tasks.length + ')' },
    { id: 'Walls & Doors', label: 'Walls & Doors', match: ['Walls & Ceilings', 'Doors & Carpentry'] },
    { id: 'Kitchen & Bath', label: 'Kitchen & Bath', match: ['Kitchen & Bath'] },
    { id: 'Fixtures & Mounting', label: 'Fixtures & TV', match: ['Fixtures & Mounting', 'Home Organization'] },
    { id: 'Exterior & Coastal', label: 'Exterior & Coastal', match: ['Exterior & Coastal'] },
    {
      id: 'Specialty & Bundles',
      label: 'Specialty & Bundles',
      match: ['Specialty Finishes', 'Specialty Maintenance', 'Multi-Task Bundles']
    }
  ];

  var state = {
    zipCode: '34695',
    propertyType: 'single_family',
    dispatchTier: 'scheduled',
    materialsPreference: 'kg_supplied',
    activeCategory: 'all',
    selectedTasks: new Map([
      ['drywall_patch_texture', { taskId: 'drywall_patch_texture', quantity: 1, complexity: 'standard' }],
      ['tv_mount_shelving', { taskId: 'tv_mount_shelving', quantity: 1, complexity: 'standard' }]
    ]),
    licensedScopeFlags: new Set(),
    projectNotes: ''
  };

  var lastEstimate = null;
  var userEditedQuoteMessage = false;
  var userEditedQuoteLocation = false;

  var dom = {
    zipInput: document.getElementById('zipInput'),
    zipFeedback: document.getElementById('zipFeedback'),
    propertyTypeSelect: document.getElementById('propertyTypeSelect'),
    categoryTabs: document.getElementById('categoryTabs'),
    taskCatalogGrid: document.getElementById('taskCatalogGrid'),
    licensedTriggersGrid: document.getElementById('licensedTriggersGrid'),
    projectNotesInput: document.getElementById('projectNotesInput'),
    clearTasksBtn: document.getElementById('clearTasksBtn'),
    clearBlockedBtn: document.getElementById('clearBlockedBtn'),

    globalGuardrailBanner: document.getElementById('globalGuardrailBanner'),
    globalGuardrailTitle: document.getElementById('globalGuardrailTitle'),
    globalGuardrailText: document.getElementById('globalGuardrailText'),
    globalGuardrailList: document.getElementById('globalGuardrailList'),

    summaryStatusBar: document.getElementById('summaryStatusBar'),
    summaryStatusBadge: document.getElementById('summaryStatusBadge'),
    summaryStatusText: document.getElementById('summaryStatusText'),
    summaryHeadline: document.getElementById('summaryHeadline'),
    totalRangeDisplay: document.getElementById('totalRangeDisplay'),
    expectedDisplay: document.getElementById('expectedDisplay'),
    capMeterValue: document.getElementById('capMeterValue'),
    capMeterFill: document.getElementById('capMeterFill'),

    summaryBlockedPanel: document.getElementById('summaryBlockedPanel'),
    summaryBlockedReason: document.getElementById('summaryBlockedReason'),
    summaryBlockedList: document.getElementById('summaryBlockedList'),

    selectedItemsList: document.getElementById('selectedItemsList'),
    laborFormulaDetail: document.getElementById('laborFormulaDetail'),
    laborRangeCell: document.getElementById('laborRangeCell'),
    bundleSavingsRow: document.getElementById('bundleSavingsRow'),
    bundleSavingsCell: document.getElementById('bundleSavingsCell'),
    dispatchFeeRow: document.getElementById('dispatchFeeRow'),
    dispatchFeeLabel: document.getElementById('dispatchFeeLabel'),
    dispatchFeeCell: document.getElementById('dispatchFeeCell'),
    materialsRowLabel: document.getElementById('materialsRowLabel'),
    materialsRangeCell: document.getElementById('materialsRangeCell'),
    grandTotalCell: document.getElementById('grandTotalCell'),

    scopeSummaryPreview: document.getElementById('scopeSummaryPreview'),
    copySummaryBtn: document.getElementById('copySummaryBtn'),
    sendToQuoteFormBtn: document.getElementById('sendToQuoteFormBtn'),
    mobileStickyBar: document.getElementById('mobileStickyBar'),
    mobileBarLabel: document.getElementById('mobileBarLabel'),
    mobileBarValue: document.getElementById('mobileBarValue'),

    quoteFormSection: document.getElementById('estimator-quote-form'),
    quoteNameInput: document.getElementById('est-quote-name'),
    quoteLocationInput: document.getElementById('est-quote-location'),
    quoteMessageInput: document.getElementById('est-quote-message'),
    quoteEstimateRangeHidden: document.getElementById('est-quote-range-hidden'),
    quoteSyncStatus: document.getElementById('est-quote-sync-status'),
    resyncScopeBtn: document.getElementById('resyncScopeBtn')
  };

  if (!dom.taskCatalogGrid || !dom.zipInput) return;

  function escapeHtml(str) {
    return String(str)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#39;');
  }

  function trackEstimatorEvent(eventName, details) {
    if (typeof window.kgAnalyticsTrack === 'function') {
      try {
        window.kgAnalyticsTrack(eventName, Object.assign({ tool_name: 'pinellas_ballpark_estimator' }, details || {}));
      } catch (err) {
        // Never disrupt UX on analytics error
      }
    }
  }

  function renderCategoryTabs() {
    dom.categoryTabs.innerHTML = CATEGORY_GROUPS.map(function (grp) {
      var selected = state.activeCategory === grp.id;
      return (
        '<button type="button" class="kge-tab" role="tab" aria-selected="' +
        selected +
        '" data-category="' +
        escapeHtml(grp.id) +
        '">' +
        escapeHtml(grp.label) +
        '</button>'
      );
    }).join('');
  }

  function getVisibleTasks() {
    if (state.activeCategory === 'all') return config.tasks;
    var grp = CATEGORY_GROUPS.find(function (g) {
      return g.id === state.activeCategory;
    });
    if (!grp || !grp.match) return config.tasks;
    return config.tasks.filter(function (task) {
      return grp.match.indexOf(task.category) !== -1;
    });
  }

  function renderTaskCatalog() {
    var tasks = getVisibleTasks();
    dom.taskCatalogGrid.innerHTML = tasks
      .map(function (task) {
        var sel = state.selectedTasks.get(task.id);
        var isSelected = Boolean(sel);
        var isSpecialty = task.rateTier === 'specialty';
        var tierBadgeClass = isSpecialty ? 'kge-tier-badge--specialty' : 'kge-tier-badge--standard';
        var tierBadgeText = isSpecialty ? 'Specialty ($200 / $100)' : 'Standard ($150 / $75)';

        var controlsHtml = isSelected
          ? '<div class="kge-stepper" aria-label="Quantity for ' +
            escapeHtml(task.name) +
            '">' +
            '<button type="button" data-action="dec" data-task="' +
            escapeHtml(task.id) +
            '" aria-label="Decrease quantity">&minus;</button>' +
            '<span>' +
            sel.quantity +
            '</span>' +
            '<button type="button" data-action="inc" data-task="' +
            escapeHtml(task.id) +
            '" aria-label="Increase quantity">+</button>' +
            '</div>' +
            '<select class="kge-complexity-select" data-action="complexity" data-task="' +
            escapeHtml(task.id) +
            '" aria-label="Complexity for ' +
            escapeHtml(task.name) +
            '">' +
            '<option value="standard"' +
            (sel.complexity === 'standard' ? ' selected' : '') +
            '>Standard Access</option>' +
            '<option value="involved"' +
            (sel.complexity === 'involved' ? ' selected' : '') +
            '>Involved (+25% hrs)</option>' +
            '</select>'
          : '<button type="button" class="kge-add-btn" data-action="add" data-task="' +
            escapeHtml(task.id) +
            '">+ Add Task</button>';

        return (
          '<article class="kge-task-card' +
          (isSelected ? ' kge-task-card--selected' : '') +
          '" data-task-card="' +
          escapeHtml(task.id) +
          '">' +
          '<div class="kge-task-card__top">' +
          '<div class="kge-task-card__badges">' +
          '<span class="kge-tier-badge ' +
          tierBadgeClass +
          '">' +
          tierBadgeText +
          '</span>' +
          '<span class="kge-task-card__cat">' +
          escapeHtml(task.category) +
          '</span>' +
          '</div>' +
          '<h3 class="kge-task-card__title">' +
          escapeHtml(task.name) +
          '</h3>' +
          '<p class="kge-task-card__desc">' +
          escapeHtml(task.description) +
          '</p>' +
          '<div class="kge-task-card__meta">Est. ' +
          task.hours.low +
          '&ndash;' +
          task.hours.high +
          ' hrs / ' +
          escapeHtml(task.unitLabel) +
          ' &middot; Mat. ' +
          engine.formatCurrency(task.materialsUsd.low) +
          '&ndash;' +
          engine.formatCurrency(task.materialsUsd.high) +
          '</div>' +
          '</div>' +
          '<div class="kge-task-card__controls">' +
          controlsHtml +
          '</div>' +
          '</article>'
        );
      })
      .join('');
  }

  function renderLicensedTriggers() {
    dom.licensedTriggersGrid.innerHTML = config.licensedTriggers
      .map(function (trig) {
        var checked = state.licensedScopeFlags.has(trig.id);
        return (
          '<label class="kge-trigger-item">' +
          '<input type="checkbox" data-trigger="' +
          escapeHtml(trig.id) +
          '"' +
          (checked ? ' checked' : '') +
          '>' +
          '<span class="kge-trigger-item__body">' +
          '<span class="kge-trigger-item__title">' +
          escapeHtml(trig.label) +
          '</span>' +
          '<span class="kge-trigger-item__statute">' +
          escapeHtml(trig.statute) +
          '</span>' +
          '</span>' +
          '</label>'
        );
      })
      .join('');
  }

  function syncQuoteForm(estimate, forceSync) {
    if (!estimate) return;
    var zipInfo = estimate.zipInfo;
    if (dom.quoteLocationInput && (forceSync || !userEditedQuoteLocation)) {
      if (zipInfo.inPinellas) {
        dom.quoteLocationInput.value = zipInfo.city + ', FL ' + zipInfo.zip;
      } else if (zipInfo.zip) {
        dom.quoteLocationInput.value = 'ZIP ' + zipInfo.zip;
      }
    }
    if (dom.quoteMessageInput && (forceSync || !userEditedQuoteMessage)) {
      dom.quoteMessageInput.value = estimate.formScopeMessage;
    }
    if (dom.quoteEstimateRangeHidden) {
      dom.quoteEstimateRangeHidden.value = estimate.compliance.isBlocked
        ? 'GUARDRAIL_REVIEW (' + engine.formatCurrency(estimate.compliance.statutoryAggregateHighUsd) + ' high)'
        : engine.formatCurrency(estimate.totals.low) + ' - ' + engine.formatCurrency(estimate.totals.high);
    }
    if (dom.quoteSyncStatus) {
      dom.quoteSyncStatus.textContent = estimate.compliance.isBlocked
        ? 'Scope synced below (FL/PCCLB guardrail active — eligible handyman items or partner-coordination review only).'
        : 'Your current ballpark scope (' +
          (estimate.lineItems.length > 0
            ? engine.formatCurrency(estimate.totals.low) + ' – ' + engine.formatCurrency(estimate.totals.high)
            : 'select tasks above') +
          ') is pre-filled below — ready to send for a free written estimate.';
    }
  }

  function renderEstimate() {
    var estimate = engine.estimateProject({
      zipCode: state.zipCode,
      propertyType: state.propertyType,
      dispatchTier: state.dispatchTier,
      materialsPreference: state.materialsPreference,
      selectedTasks: Array.from(state.selectedTasks.values()),
      licensedScopeFlags: Array.from(state.licensedScopeFlags),
      projectNotes: state.projectNotes
    });
    lastEstimate = estimate;

    // 1. ZIP Feedback
    var zipInfo = estimate.zipInfo;
    dom.zipFeedback.className = 'kge-zip-feedback';
    if (zipInfo.status === 'in_service_area') {
      dom.zipFeedback.classList.add('kge-zip-feedback--ok');
      dom.zipFeedback.innerHTML =
        escapeHtml(zipInfo.message) +
        (zipInfo.coastalNote
          ? '<span class="kge-zip-feedback__coastal">' + escapeHtml(zipInfo.coastalNote) + '</span>'
          : '');
    } else if (zipInfo.status === 'out_of_county' || zipInfo.status === 'invalid_format') {
      dom.zipFeedback.classList.add('kge-zip-feedback--warn');
      dom.zipFeedback.textContent = zipInfo.message;
    } else {
      dom.zipFeedback.classList.add('kge-zip-feedback--neutral');
      dom.zipFeedback.textContent = zipInfo.message;
    }

    // 2. Compliance Guardrail Banner & Status Bar
    var compliance = estimate.compliance;
    var totals = estimate.totals;
    var labor = estimate.labor;
    var dispatch = estimate.dispatch;
    var materials = estimate.materials;
    var lineItems = estimate.lineItems;

    var pct = Math.min(100, Math.round((compliance.statutoryAggregateHighUsd / compliance.statutoryCapUsd) * 100));
    dom.capMeterValue.textContent =
      engine.formatCurrency(compliance.statutoryAggregateHighUsd) +
      ' / ' +
      engine.formatCurrency(compliance.statutoryCapUsd);
    dom.capMeterFill.style.width = pct + '%';
    dom.capMeterFill.className = 'kge-cap-meter__fill';

    if (compliance.isBlocked) {
      dom.capMeterFill.classList.add('kge-cap-meter__fill--blocked');
      dom.summaryStatusBar.className = 'kge-status-bar kge-status-bar--blocked';
      dom.summaryStatusBadge.textContent = 'FL / PCCLB Guardrail Triggered';
      dom.summaryStatusText.textContent = compliance.hasLicensedScopeTrigger
        ? 'Licensed contractor required'
        : 'Exceeds $2,500 F.S. § 489.103(9) cap';

      dom.globalGuardrailBanner.hidden = false;
      dom.globalGuardrailTitle.textContent = compliance.headline;
      dom.globalGuardrailText.textContent = compliance.positioningNotice + ' ' + compliance.statuteCapNotice;

      var bulletItems = [];
      for (var i = 0; i < compliance.triggeredLicensedScopes.length; i += 1) {
        var trig = compliance.triggeredLicensedScopes[i];
        bulletItems.push(
          '<li><strong>' +
            escapeHtml(trig.label) +
            ':</strong> Requires ' +
            escapeHtml(trig.requiredLicense) +
            ' (' +
            escapeHtml(trig.statute) +
            ').</li>'
        );
      }
      if (compliance.exceedsStatuteCap) {
        bulletItems.push(
          '<li><strong>Florida F.S. &sect; 489.103(9) Aggregate Cap:</strong> High-range aggregate estimate is <strong>' +
            engine.formatCurrency(compliance.statutoryAggregateHighUsd) +
            '</strong>, which meets or exceeds the $2,500 statutory ceiling for casual handyman work.</li>'
        );
      }
      dom.globalGuardrailList.innerHTML = bulletItems.join('');

      dom.summaryBlockedPanel.hidden = false;
      dom.summaryBlockedReason.textContent = compliance.notices.join(' ');
      dom.summaryBlockedList.innerHTML = bulletItems.join('');

      dom.summaryHeadline.textContent = 'Blocked — Out of Casual Handyman Scope';
      dom.totalRangeDisplay.textContent = 'Licensed Scope Review';
      dom.expectedDisplay.textContent =
        lineItems.length > 0
          ? 'Calculated non-permitted items alone: ' +
            engine.formatCurrency(totals.low) +
            ' – ' +
            engine.formatCurrency(totals.high) +
            ' (not approved as casual scope)'
          : 'Remove licensed-trade items to estimate eligible handyman work under $2,500.';

      if (dom.sendToQuoteFormBtn) {
        dom.sendToQuoteFormBtn.textContent = 'Request Eligible Scope Review ↓';
      }
      dom.mobileStickyBar.className = 'kge-mobile-bar kge-mobile-bar--blocked';
      dom.mobileBarLabel.textContent = 'FL / PCCLB Guardrail Active';
      dom.mobileBarValue.textContent = 'Licensed Scope Review';
    } else {
      dom.globalGuardrailBanner.hidden = true;
      dom.summaryBlockedPanel.hidden = true;

      if (compliance.capStatus === 'approaching') {
        dom.capMeterFill.classList.add('kge-cap-meter__fill--warn');
        dom.summaryStatusBar.className = 'kge-status-bar kge-status-bar--approaching';
        dom.summaryStatusBadge.textContent = 'Approaching FL $2,500 Cap';
        dom.summaryStatusText.textContent = engine.formatCurrency(compliance.remainingUnderCapUsd) + ' headroom left';
      } else {
        dom.summaryStatusBar.className = 'kge-status-bar kge-status-bar--clear';
        dom.summaryStatusBadge.textContent = 'F.S. § 489.103(9) In-Scope';
        dom.summaryStatusText.textContent = 'Under $2,500 casual handyman cap';
      }

      dom.summaryHeadline.textContent = 'Non-Binding Instant Ballpark Range';
      if (lineItems.length > 0) {
        dom.totalRangeDisplay.textContent =
          engine.formatCurrency(totals.low) + ' – ' + engine.formatCurrency(totals.high);
        dom.expectedDisplay.textContent =
          'Expected Midpoint: ' +
          engine.formatCurrency(totals.expected) +
          ' (' +
          estimate.hours.total.expected +
          ' est. hrs)';
      } else {
        dom.totalRangeDisplay.textContent = '$0';
        dom.expectedDisplay.textContent = 'Add one or more tasks on the left to calculate';
      }

      if (dom.sendToQuoteFormBtn) {
        dom.sendToQuoteFormBtn.textContent = 'Send Scope for Free Written Quote ↓';
      }
      dom.mobileStickyBar.className = 'kge-mobile-bar';
      dom.mobileBarLabel.textContent =
        compliance.capStatus === 'approaching' ? 'Approaching FL $2,500 Cap' : 'Non-Binding Ballpark';
      dom.mobileBarValue.textContent =
        lineItems.length > 0
          ? engine.formatCurrency(totals.low) + ' – ' + engine.formatCurrency(totals.high)
          : 'Select tasks';
    }

    // 3. Line Items & Breakdown
    if (lineItems.length === 0) {
      dom.selectedItemsList.innerHTML =
        '<li class="kge-line-item kge-line-item__empty">No handyman tasks selected yet.</li>';
    } else {
      dom.selectedItemsList.innerHTML = lineItems
        .map(function (item) {
          return (
            '<li class="kge-line-item">' +
            '<div>' +
            '<strong>' +
            escapeHtml(item.name) +
            '</strong> &times;' +
            item.quantity +
            '<span class="kge-line-item__meta">' +
            (item.rateTier === 'specialty' ? 'Specialty $200/$100' : 'Standard $150/$75') +
            ' &middot; ' +
            item.hours.low +
            '&ndash;' +
            item.hours.high +
            ' hrs' +
            (item.complexity === 'involved' ? ' &middot; Involved' : '') +
            '</span>' +
            '</div>' +
            '<button type="button" class="kge-line-item__remove" data-remove-task="' +
            escapeHtml(item.taskId) +
            '" aria-label="Remove ' +
            escapeHtml(item.name) +
            '">&times;</button>' +
            '</li>'
          );
        })
        .join('');
    }

    dom.laborFormulaDetail.textContent = labor.formulaSummaryExpected;
    dom.laborRangeCell.textContent =
      lineItems.length > 0
        ? engine.formatCurrency(labor.low) + ' – ' + engine.formatCurrency(labor.high)
        : '$0';

    if (labor.bundleSavingsExpected > 0) {
      dom.bundleSavingsRow.hidden = false;
      dom.bundleSavingsCell.textContent = '-' + engine.formatCurrency(labor.bundleSavingsExpected) + ' est.';
    } else {
      dom.bundleSavingsRow.hidden = true;
    }

    if (dispatch.feeUsd > 0) {
      dom.dispatchFeeRow.hidden = false;
      dom.dispatchFeeLabel.textContent = dispatch.label;
      dom.dispatchFeeCell.textContent = engine.formatCurrency(dispatch.feeUsd);
    } else {
      dom.dispatchFeeRow.hidden = true;
    }

    dom.materialsRowLabel.textContent =
      materials.preference === 'customer_supplied'
        ? 'Materials (Customer Supplied)'
        : 'Estimated Materials Allowance';
    dom.materialsRangeCell.textContent =
      materials.preference === 'customer_supplied' || lineItems.length === 0
        ? '$0'
        : engine.formatCurrency(materials.low) + ' – ' + engine.formatCurrency(materials.high);

    dom.grandTotalCell.textContent =
      lineItems.length > 0 || dispatch.feeUsd > 0
        ? engine.formatCurrency(totals.low) + ' – ' + engine.formatCurrency(totals.high)
        : '$0';

    // 4. Copy-ready scope summary & Turnstile quote form sync
    dom.scopeSummaryPreview.textContent = estimate.intakeSummary;
    syncQuoteForm(estimate, false);
  }

  function applyPreset(presetName) {
    state.licensedScopeFlags.clear();
    state.selectedTasks.clear();
    state.dispatchTier = 'scheduled';
    state.materialsPreference = 'kg_supplied';

    if (presetName === 'quick') {
      state.selectedTasks.set('locks_weatherstrip_seal', {
        taskId: 'locks_weatherstrip_seal',
        quantity: 1,
        complexity: 'standard'
      });
    } else if (presetName === 'punchlist') {
      state.selectedTasks.set('punch_list_bundle', {
        taskId: 'punch_list_bundle',
        quantity: 1,
        complexity: 'standard'
      });
      state.selectedTasks.set('caulk_grout_refresh', {
        taskId: 'caulk_grout_refresh',
        quantity: 1,
        complexity: 'standard'
      });
    } else if (presetName === 'specialty') {
      state.selectedTasks.set('tile_floor_transition', {
        taskId: 'tile_floor_transition',
        quantity: 1,
        complexity: 'standard'
      });
      state.selectedTasks.set('cabinet_hinge_drawer_carpentry', {
        taskId: 'cabinet_hinge_drawer_carpentry',
        quantity: 1,
        complexity: 'standard'
      });
    }

    var schedRadio = document.querySelector('input[name="dispatchTier"][value="scheduled"]');
    if (schedRadio) schedRadio.checked = true;
    var matRadio = document.querySelector('input[name="materialsPreference"][value="kg_supplied"]');
    if (matRadio) matRadio.checked = true;

    renderTaskCatalog();
    renderLicensedTriggers();
    renderEstimate();
  }

  function bindEvents() {
    dom.zipInput.addEventListener('input', function (e) {
      var cleaned = e.target.value.replace(/\D/g, '').slice(0, 5);
      e.target.value = cleaned;
      state.zipCode = cleaned;
      renderEstimate();
    });

    document.querySelectorAll('.kge-zip-pill').forEach(function (btn) {
      btn.addEventListener('click', function () {
        var zip = btn.getAttribute('data-zip');
        dom.zipInput.value = zip;
        state.zipCode = zip;
        renderEstimate();
      });
    });

    dom.propertyTypeSelect.addEventListener('change', function (e) {
      state.propertyType = e.target.value;
      renderEstimate();
    });

    document.querySelectorAll('input[name="dispatchTier"]').forEach(function (radio) {
      radio.addEventListener('change', function (e) {
        state.dispatchTier = e.target.value;
        renderEstimate();
      });
    });

    document.querySelectorAll('input[name="materialsPreference"]').forEach(function (radio) {
      radio.addEventListener('change', function (e) {
        state.materialsPreference = e.target.value;
        renderEstimate();
      });
    });

    document.querySelectorAll('[data-preset]').forEach(function (btn) {
      btn.addEventListener('click', function () {
        applyPreset(btn.getAttribute('data-preset'));
      });
    });

    dom.categoryTabs.addEventListener('click', function (e) {
      var tab = e.target.closest('[data-category]');
      if (!tab) return;
      state.activeCategory = tab.getAttribute('data-category');
      renderCategoryTabs();
      renderTaskCatalog();
    });

    dom.taskCatalogGrid.addEventListener('click', function (e) {
      var btn = e.target.closest('button[data-action]');
      if (!btn) return;
      var action = btn.getAttribute('data-action');
      var taskId = btn.getAttribute('data-task');
      var current = state.selectedTasks.get(taskId);

      if (action === 'add') {
        state.selectedTasks.set(taskId, { taskId: taskId, quantity: 1, complexity: 'standard' });
      } else if (action === 'inc' && current) {
        current.quantity = Math.min(25, current.quantity + 1);
      } else if (action === 'dec' && current) {
        if (current.quantity <= 1) {
          state.selectedTasks.delete(taskId);
        } else {
          current.quantity -= 1;
        }
      }

      renderTaskCatalog();
      renderEstimate();
    });

    dom.taskCatalogGrid.addEventListener('change', function (e) {
      var sel = e.target.closest('select[data-action="complexity"]');
      if (!sel) return;
      var taskId = sel.getAttribute('data-task');
      var current = state.selectedTasks.get(taskId);
      if (current) {
        current.complexity = sel.value === 'involved' ? 'involved' : 'standard';
        renderEstimate();
      }
    });

    dom.selectedItemsList.addEventListener('click', function (e) {
      var btn = e.target.closest('button[data-remove-task]');
      if (!btn) return;
      state.selectedTasks.delete(btn.getAttribute('data-remove-task'));
      renderTaskCatalog();
      renderEstimate();
    });

    dom.clearTasksBtn.addEventListener('click', function () {
      state.selectedTasks.clear();
      renderTaskCatalog();
      renderEstimate();
    });

    dom.licensedTriggersGrid.addEventListener('change', function (e) {
      var cb = e.target.closest('input[data-trigger]');
      if (!cb) return;
      var triggerId = cb.getAttribute('data-trigger');
      if (cb.checked) {
        state.licensedScopeFlags.add(triggerId);
      } else {
        state.licensedScopeFlags.delete(triggerId);
      }
      renderEstimate();
    });

    dom.clearBlockedBtn.addEventListener('click', function () {
      state.licensedScopeFlags.clear();
      var testEst = engine.estimateProject({
        zipCode: state.zipCode,
        propertyType: state.propertyType,
        dispatchTier: state.dispatchTier,
        materialsPreference: state.materialsPreference,
        selectedTasks: Array.from(state.selectedTasks.values()),
        licensedScopeFlags: []
      });
      if (testEst.compliance.exceedsStatuteCap) {
        state.selectedTasks.clear();
      }
      renderTaskCatalog();
      renderLicensedTriggers();
      renderEstimate();
    });

    dom.projectNotesInput.addEventListener('input', function (e) {
      state.projectNotes = e.target.value;
      renderEstimate();
    });

    dom.copySummaryBtn.addEventListener('click', function () {
      var text = dom.scopeSummaryPreview.textContent || '';
      trackEstimatorEvent('estimator_copy_scope', {
        task_count: state.selectedTasks.size,
        zip_code: state.zipCode,
        guardrail_blocked: lastEstimate ? lastEstimate.compliance.isBlocked : false
      });

      if (navigator.clipboard && typeof navigator.clipboard.writeText === 'function') {
        navigator.clipboard
          .writeText(text)
          .then(function () {
            dom.copySummaryBtn.textContent = 'Copied to Clipboard!';
          })
          .catch(function () {
            selectPreviewText();
          });
      } else {
        selectPreviewText();
      }

      window.setTimeout(function () {
        dom.copySummaryBtn.textContent = 'Copy Scope Summary';
      }, 2200);
    });

    function selectPreviewText() {
      var range = document.createRange();
      range.selectNodeContents(dom.scopeSummaryPreview);
      var sel = window.getSelection();
      if (sel) {
        sel.removeAllRanges();
        sel.addRange(range);
      }
      dom.copySummaryBtn.textContent = 'Selected — Press Ctrl+C';
    }

    if (dom.sendToQuoteFormBtn) {
      dom.sendToQuoteFormBtn.addEventListener('click', function (e) {
        e.preventDefault();
        userEditedQuoteMessage = false;
        userEditedQuoteLocation = false;
        syncQuoteForm(lastEstimate, true);
        trackEstimatorEvent('estimator_quote_cta_click', {
          task_count: state.selectedTasks.size,
          zip_code: state.zipCode,
          guardrail_blocked: lastEstimate ? lastEstimate.compliance.isBlocked : false
        });
        if (dom.quoteFormSection && typeof dom.quoteFormSection.scrollIntoView === 'function') {
          dom.quoteFormSection.scrollIntoView({ behavior: 'smooth', block: 'start' });
        }
        window.setTimeout(function () {
          if (dom.quoteNameInput) {
            try {
              dom.quoteNameInput.focus({ preventScroll: true });
            } catch (err) {
              dom.quoteNameInput.focus();
            }
          }
        }, 350);
      });
    }

    if (dom.resyncScopeBtn) {
      dom.resyncScopeBtn.addEventListener('click', function () {
        userEditedQuoteMessage = false;
        userEditedQuoteLocation = false;
        syncQuoteForm(lastEstimate, true);
        dom.resyncScopeBtn.textContent = 'Scope Refreshed!';
        window.setTimeout(function () {
          dom.resyncScopeBtn.textContent = 'Refresh from Estimator';
        }, 1800);
      });
    }

    if (dom.quoteMessageInput) {
      dom.quoteMessageInput.addEventListener('input', function () {
        userEditedQuoteMessage = true;
      });
    }

    if (dom.quoteLocationInput) {
      dom.quoteLocationInput.addEventListener('input', function () {
        userEditedQuoteLocation = true;
      });
    }
  }

  renderCategoryTabs();
  renderTaskCatalog();
  renderLicensedTriggers();
  bindEvents();
  renderEstimate();
})();

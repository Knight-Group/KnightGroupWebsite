/**
 * Knight Group Pinellas Instant Ballpark Estimator — Deterministic Calculation & FL/PCCLB Compliance Engine.
 * Zero-dependency exact fixed-point decimal math (BigInt scaled 10^6, ROUND_HALF_UP) matching mathjs BigNumber.
 * Public rate card ONLY: Standard $150 1st hr / $75 add'l hr; Specialty $200 1st hr / $100 add'l hr;
 * Emergency Dispatch $150 regular / $200 after-hours. Enforces FL F.S. § 489.103(9) (<$2,500) & Pinellas PCCLB.
 */
(function (root) {
  'use strict';

  var SERVICE_SCHEMA =
    (typeof module !== 'undefined' && module.exports && typeof require === 'function'
      ? require('./kg-ballpark-schema.js')
      : null) ||
    (root && root.KG_BALLPARK_SCHEMA);

  if (!SERVICE_SCHEMA || !SERVICE_SCHEMA['x-kg-config']) {
    throw new Error('KG_BALLPARK_SCHEMA must be loaded before kg-ballpark-engine.js.');
  }

  var CONFIG = SERVICE_SCHEMA['x-kg-config'];
  var TASK_MAP = new Map(CONFIG.tasks.map(function (task) { return [task.id, task]; }));
  var TRIGGER_MAP = new Map(CONFIG.licensedTriggers.map(function (trigger) { return [trigger.id, trigger]; }));
  var ZIP_MAP = new Map(CONFIG.pinellasZips.map(function (entry) { return [entry.zip, entry]; }));

  // Exact base-10 fixed-point arithmetic (scale = 10^6) to prevent IEEE-754 float drift
  var SCALE_DIGITS = 6;
  var SCALE = 1000000n;
  var ZERO = 0n;
  var ONE = SCALE;

  function divRoundHalfAway(num, den) {
    if (num === 0n) return 0n;
    var neg = (num < 0n) !== (den < 0n);
    var absNum = num < 0n ? -num : num;
    var absDen = den < 0n ? -den : den;
    var q = absNum / absDen;
    var r = absNum % absDen;
    var rounded = r * 2n >= absDen ? q + 1n : q;
    return neg ? -rounded : rounded;
  }

  function toScaled(val) {
    if (typeof val === 'bigint') return val;
    if (val === null || val === undefined || val === '') return ZERO;
    var num = typeof val === 'number' ? val : Number(val);
    if (!Number.isFinite(num)) return ZERO;
    var str = String(num);
    if (str.indexOf('e') !== -1 || str.indexOf('E') !== -1) {
      str = num.toFixed(12);
    }
    var neg = false;
    if (str.charAt(0) === '-') {
      neg = true;
      str = str.slice(1);
    } else if (str.charAt(0) === '+') {
      str = str.slice(1);
    }
    var parts = str.split('.');
    var intPart = parts[0] || '0';
    var fracPart = parts[1] || '';
    var scaled;
    if (fracPart.length <= SCALE_DIGITS) {
      var padded = fracPart + '0'.repeat(SCALE_DIGITS - fracPart.length);
      scaled = BigInt(intPart) * SCALE + BigInt(padded || '0');
    } else {
      var extraDigits = fracPart.length - SCALE_DIGITS;
      var fullInt = BigInt(intPart + fracPart);
      var divisor = 10n ** BigInt(extraDigits);
      scaled = divRoundHalfAway(fullInt, divisor);
    }
    return neg ? -scaled : scaled;
  }

  function mulScaled(a, b) {
    return divRoundHalfAway(a * b, SCALE);
  }

  function maxScaled(a, b) {
    return a >= b ? a : b;
  }

  function toRoundedNumber(scaledVal, decimals) {
    var d = typeof decimals === 'number' ? decimals : 2;
    var bn = toScaled(scaledVal);
    var step = 10n ** BigInt(SCALE_DIGITS - d);
    var units = divRoundHalfAway(bn, step);
    return Number(units) / Math.pow(10, d);
  }

  /**
   * Format USD currency cleanly ($150 or $187.50).
   * @param {number} amount
   * @returns {string}
   */
  function formatCurrency(amount) {
    var num = Number(amount) || 0;
    var hasCents = Math.abs(num - Math.round(num)) > 0.001;
    return new Intl.NumberFormat('en-US', {
      style: 'currency',
      currency: 'USD',
      minimumFractionDigits: hasCents ? 2 : 0,
      maximumFractionDigits: hasCents ? 2 : 0
    }).format(num);
  }

  /**
   * Return the full rjsf-compatible JSON Schema and x-kg-config metadata.
   */
  function getServiceSchema() {
    return SERVICE_SCHEMA;
  }

  /**
   * Validate a 5-digit ZIP code against the 46 official Pinellas County residential ZIP codes.
   * @param {string} rawZip
   */
  function validatePinellasZip(rawZip) {
    var cleaned = String(rawZip === null || rawZip === undefined ? '' : rawZip).trim();
    if (!cleaned) {
      return {
        status: 'empty',
        validFormat: false,
        inPinellas: false,
        zip: '',
        city: null,
        zone: null,
        areaLabel: null,
        isHomeBase: false,
        coastalNote: null,
        message: 'Enter your 5-digit Pinellas County ZIP code (e.g., 34695 for Safety Harbor).'
      };
    }

    if (!/^\d{5}$/.test(cleaned)) {
      return {
        status: 'invalid_format',
        validFormat: false,
        inPinellas: false,
        zip: cleaned,
        city: null,
        zone: null,
        areaLabel: null,
        isHomeBase: false,
        coastalNote: null,
        message: 'Enter a valid 5-digit numeric ZIP code.'
      };
    }

    var match = ZIP_MAP.get(cleaned);
    if (match) {
      var isHomeBase = match.zip === '34695';
      var coastalNote =
        match.zone === 'coastal'
          ? 'Coastal Pinellas ZIP detected — exterior/lanai work typically uses marine-grade stainless fasteners and humidity-rated sealants.'
          : null;

      return {
        status: 'in_service_area',
        validFormat: true,
        inPinellas: true,
        zip: match.zip,
        city: match.city,
        zone: match.zone,
        areaLabel: match.areaLabel,
        isHomeBase: isHomeBase,
        coastalNote: coastalNote,
        message: isHomeBase
          ? 'ZIP ' + match.zip + ' (' + match.areaLabel + ') — primary Pinellas service area.'
          : 'ZIP ' + match.zip + ' (' + match.areaLabel + ', ' + (match.zone === 'coastal' ? 'Coastal' : 'Inland') + " Pinellas County) — in Knight Group's Pinellas service area."
      };
    }

    return {
      status: 'out_of_county',
      validFormat: true,
      inPinellas: false,
      zip: cleaned,
      city: null,
      zone: 'out_of_county',
      areaLabel: 'Outside Pinellas County',
      isHomeBase: false,
      coastalNote: null,
      message:
        'ZIP ' +
        cleaned +
        ' is outside the 46 Pinellas County residential ZIP codes. Knight Group operates out of Safety Harbor serving Pinellas County — call ' +
        CONFIG.brand.publicPhone +
        ' or submit your scope at ' +
        CONFIG.brand.websiteUrl +
        ' to confirm availability for your area.'
    };
  }

  /**
   * Compute deterministic visit labor cost against Knight Group's public rate card:
   * - Standard: $150 first hour / $75 each additional hour (1 hr minimum)
   * - Specialty: $200 first hour / $100 each additional hour (1 hr minimum)
   * - Mixed visit: First hour billed once at Specialty ($200), remaining Specialty @ $100/hr, Standard @ $75/hr.
   */
  function calculateLaborCost(params) {
    var input = params || {};
    var stdHrs = maxScaled(ZERO, toScaled(input.standardHours || 0));
    var specHrs = maxScaled(ZERO, toScaled(input.specialtyHours || 0));

    var stdRate = CONFIG.rateCard.standard;
    var specRate = CONFIG.rateCard.specialty;

    if (stdHrs === ZERO && specHrs === ZERO) {
      return {
        costUsd: 0,
        billableStandardHours: 0,
        billableSpecialtyHours: 0,
        billableTotalHours: 0,
        formulaSummary: 'Select one or more handyman tasks to calculate public labor rates.'
      };
    }

    // Standard-only visit: $150 1st hr + $75/hr additional
    if (specHrs === ZERO) {
      var billableStd = maxScaled(ONE, stdHrs);
      var additionalStdHrs = billableStd - ONE;
      var stdCost =
        toScaled(stdRate.firstHourUsd) +
        mulScaled(additionalStdHrs, toScaled(stdRate.additionalHourUsd));
      var addlStdNum = toRoundedNumber(additionalStdHrs, 2);

      return {
        costUsd: toRoundedNumber(stdCost, 2),
        billableStandardHours: toRoundedNumber(billableStd, 2),
        billableSpecialtyHours: 0,
        billableTotalHours: toRoundedNumber(billableStd, 2),
        formulaSummary:
          addlStdNum > 0
            ? '1st hr @ ' + formatCurrency(stdRate.firstHourUsd) + ' + ' + addlStdNum + " add'l hr @ " + formatCurrency(stdRate.additionalHourUsd) + '/hr'
            : '1 hr minimum @ ' + formatCurrency(stdRate.firstHourUsd) + ' (no 2-hour minimum)'
      };
    }

    // Specialty-only visit: $200 1st hr + $100/hr additional
    if (stdHrs === ZERO) {
      var billableSpec = maxScaled(ONE, specHrs);
      var additionalSpecHrs = billableSpec - ONE;
      var specCost =
        toScaled(specRate.firstHourUsd) +
        mulScaled(additionalSpecHrs, toScaled(specRate.additionalHourUsd));
      var addlSpecNumOnly = toRoundedNumber(additionalSpecHrs, 2);

      return {
        costUsd: toRoundedNumber(specCost, 2),
        billableStandardHours: 0,
        billableSpecialtyHours: toRoundedNumber(billableSpec, 2),
        billableTotalHours: toRoundedNumber(billableSpec, 2),
        formulaSummary:
          addlSpecNumOnly > 0
            ? 'Specialty 1st hr @ ' + formatCurrency(specRate.firstHourUsd) + ' + ' + addlSpecNumOnly + " add'l hr @ " + formatCurrency(specRate.additionalHourUsd) + '/hr'
            : 'Specialty 1 hr minimum @ ' + formatCurrency(specRate.firstHourUsd)
      };
    }

    // Mixed visit (both Specialty and Standard tasks bundled in one trip):
    // Charge the first-hour visit premium ONCE at Specialty ($200).
    var totalRaw = specHrs + stdHrs;
    var billableTotal = maxScaled(ONE, totalRaw);

    var addlSpec = ZERO;
    var addlStd = ZERO;

    if (specHrs >= ONE) {
      addlSpec = specHrs - ONE;
      addlStd = stdHrs;
    } else {
      var remainingFirstHrSlot = ONE - specHrs;
      addlStd = maxScaled(ZERO, stdHrs - remainingFirstHrSlot);
    }

    var mixedCost =
      toScaled(specRate.firstHourUsd) +
      mulScaled(addlSpec, toScaled(specRate.additionalHourUsd)) +
      mulScaled(addlStd, toScaled(stdRate.additionalHourUsd));

    var addlSpecNum = toRoundedNumber(addlSpec, 2);
    var addlStdNum = toRoundedNumber(addlStd, 2);
    var parts = ['Combined visit 1st hr (Specialty) @ ' + formatCurrency(specRate.firstHourUsd)];
    if (addlSpecNum > 0) {
      parts.push(addlSpecNum + " add'l Specialty hr @ " + formatCurrency(specRate.additionalHourUsd) + '/hr');
    }
    if (addlStdNum > 0) {
      parts.push(addlStdNum + ' Standard hr @ ' + formatCurrency(stdRate.additionalHourUsd) + '/hr');
    }

    return {
      costUsd: toRoundedNumber(mixedCost, 2),
      billableStandardHours: toRoundedNumber(stdHrs, 2),
      billableSpecialtyHours: toRoundedNumber(specHrs, 2),
      billableTotalHours: toRoundedNumber(billableTotal, 2),
      formulaSummary: parts.join(' + ')
    };
  }

  /**
   * Run the full deterministic Pinellas ballpark quote & FL compliance evaluation.
   */
  function estimateProject(input) {
    var src = input || {};
    var safeInput = {
      zipCode: String(src.zipCode === null || src.zipCode === undefined ? '' : src.zipCode).trim(),
      propertyType: src.propertyType || 'single_family',
      dispatchTier: CONFIG.rateCard.emergencyDispatch[src.dispatchTier]
        ? src.dispatchTier
        : 'scheduled',
      materialsPreference:
        src.materialsPreference === 'customer_supplied' ? 'customer_supplied' : 'kg_supplied',
      selectedTasks: Array.isArray(src.selectedTasks) ? src.selectedTasks : [],
      licensedScopeFlags: Array.isArray(src.licensedScopeFlags) ? src.licensedScopeFlags : [],
      projectNotes: String(src.projectNotes === null || src.projectNotes === undefined ? '' : src.projectNotes).trim().slice(0, 500)
    };

    var zipInfo = validatePinellasZip(safeInput.zipCode);

    // Deduplicate and resolve licensed-trade compliance triggers
    var seenTriggers = new Set();
    var triggeredLicensedScopes = [];
    for (var ti = 0; ti < safeInput.licensedScopeFlags.length; ti += 1) {
      var tid = safeInput.licensedScopeFlags[ti];
      if (TRIGGER_MAP.has(tid) && !seenTriggers.has(tid)) {
        seenTriggers.add(tid);
        triggeredLicensedScopes.push(TRIGGER_MAP.get(tid));
      }
    }

    var stdLow = ZERO;
    var stdExp = ZERO;
    var stdHigh = ZERO;

    var specLow = ZERO;
    var specExp = ZERO;
    var specHigh = ZERO;

    var matLow = ZERO;
    var matExp = ZERO;
    var matHigh = ZERO;

    var standaloneLaborExpectedSum = ZERO;
    var lineItems = [];

    for (var i = 0; i < safeInput.selectedTasks.length; i += 1) {
      var selection = safeInput.selectedTasks[i];
      if (!selection || !TASK_MAP.has(selection.taskId)) continue;
      var task = TASK_MAP.get(selection.taskId);
      var rawQty = Number.parseInt(selection.quantity, 10);
      var quantity = Number.isFinite(rawQty) ? Math.min(25, Math.max(1, rawQty)) : 1;
      var complexity = selection.complexity === 'involved' ? 'involved' : 'standard';
      var mult = toScaled(CONFIG.rateCard.complexityMultipliers[complexity] || 1);
      var qtyBn = toScaled(quantity);

      var hLow = mulScaled(mulScaled(toScaled(task.hours.low), qtyBn), mult);
      var hExp = mulScaled(mulScaled(toScaled(task.hours.expected), qtyBn), mult);
      var hHigh = mulScaled(mulScaled(toScaled(task.hours.high), qtyBn), mult);

      var mLow = mulScaled(toScaled(task.materialsUsd.low), qtyBn);
      var mExp = mulScaled(toScaled(task.materialsUsd.expected), qtyBn);
      var mHigh = mulScaled(toScaled(task.materialsUsd.high), qtyBn);

      if (task.rateTier === 'specialty') {
        specLow += hLow;
        specExp += hExp;
        specHigh += hHigh;
      } else {
        stdLow += hLow;
        stdExp += hExp;
        stdHigh += hHigh;
      }

      matLow += mLow;
      matExp += mExp;
      matHigh += mHigh;

      var standaloneLabor = calculateLaborCost({
        standardHours: task.rateTier === 'standard' ? toRoundedNumber(hExp, 2) : 0,
        specialtyHours: task.rateTier === 'specialty' ? toRoundedNumber(hExp, 2) : 0
      });
      standaloneLaborExpectedSum += toScaled(standaloneLabor.costUsd);

      var includeMat = safeInput.materialsPreference === 'kg_supplied';
      lineItems.push({
        taskId: task.id,
        name: task.name,
        category: task.category,
        rateTier: task.rateTier,
        rateTierLabel: CONFIG.rateCard[task.rateTier].label,
        unitLabel: task.unitLabel,
        quantity: quantity,
        complexity: complexity,
        hours: {
          low: toRoundedNumber(hLow, 2),
          expected: toRoundedNumber(hExp, 2),
          high: toRoundedNumber(hHigh, 2)
        },
        materialsUsd: {
          low: includeMat ? toRoundedNumber(mLow, 2) : 0,
          expected: includeMat ? toRoundedNumber(mExp, 2) : 0,
          high: includeMat ? toRoundedNumber(mHigh, 2) : 0
        },
        standaloneLaborExpectedUsd: standaloneLabor.costUsd,
        scopeNote: task.scopeNote
      });
    }

    var laborLowCalc = calculateLaborCost({
      standardHours: toRoundedNumber(stdLow, 2),
      specialtyHours: toRoundedNumber(specLow, 2)
    });
    var laborExpCalc = calculateLaborCost({
      standardHours: toRoundedNumber(stdExp, 2),
      specialtyHours: toRoundedNumber(specExp, 2)
    });
    var laborHighCalc = calculateLaborCost({
      standardHours: toRoundedNumber(stdHigh, 2),
      specialtyHours: toRoundedNumber(specHigh, 2)
    });

    var bundleSavingsExpected =
      lineItems.length > 1
        ? Math.max(
            0,
            toRoundedNumber(standaloneLaborExpectedSum - toScaled(laborExpCalc.costUsd), 2)
          )
        : 0;

    var dispatchObj = CONFIG.rateCard.emergencyDispatch[safeInput.dispatchTier];
    var dispatchFeeUsd = lineItems.length > 0 || dispatchObj.feeUsd > 0 ? dispatchObj.feeUsd : 0;
    var dispatchFeeBn = toScaled(dispatchFeeUsd);

    var includeMaterials = safeInput.materialsPreference === 'kg_supplied';
    var appliedMatLow = includeMaterials ? matLow : ZERO;
    var appliedMatExp = includeMaterials ? matExp : ZERO;
    var appliedMatHigh = includeMaterials ? matHigh : ZERO;

    var totalLow = toRoundedNumber(toScaled(laborLowCalc.costUsd) + dispatchFeeBn + appliedMatLow, 2);
    var totalExp = toRoundedNumber(toScaled(laborExpCalc.costUsd) + dispatchFeeBn + appliedMatExp, 2);
    var totalHigh = toRoundedNumber(toScaled(laborHighCalc.costUsd) + dispatchFeeBn + appliedMatHigh, 2);

    // Florida F.S. § 489.103(9) evaluates aggregate labor + materials + all other items (< $2,500)
    var fullProjectHighWithMaterials = toRoundedNumber(
      toScaled(laborHighCalc.costUsd) + dispatchFeeBn + matHigh,
      2
    );
    var statutoryAggregateHighUsd = Math.max(totalHigh, fullProjectHighWithMaterials);
    var capUsd = CONFIG.compliance.statutoryAggregateCapUsd;
    var warningUsd = CONFIG.compliance.warningThresholdUsd;

    var exceedsStatuteCap =
      totalHigh >= capUsd || totalExp >= capUsd || statutoryAggregateHighUsd >= capUsd;
    var hasLicensedScopeTrigger = triggeredLicensedScopes.length > 0;
    var isBlocked = exceedsStatuteCap || hasLicensedScopeTrigger;

    var capStatus = 'clear';
    if (exceedsStatuteCap) {
      capStatus = 'blocked';
    } else if (statutoryAggregateHighUsd >= warningUsd) {
      capStatus = 'approaching';
    }

    var remainingUnderCapUsd = toRoundedNumber(
      maxScaled(ZERO, toScaled(capUsd) - toScaled(statutoryAggregateHighUsd)),
      2
    );

    var notices = [];
    if (hasLicensedScopeTrigger) {
      notices.push(
        'Licensed-trade scope selected (' +
          triggeredLicensedScopes.length +
          ' item' +
          (triggeredLicensedScopes.length === 1 ? '' : 's') +
          '). Under Florida law and ' +
          CONFIG.compliance.localBoard +
          ', Knight Group cannot perform permitted or licensed trade work.'
      );
    }
    if (exceedsStatuteCap) {
      var ownerSuppliedNote =
        !includeMaterials && totalHigh < capUsd && fullProjectHighWithMaterials >= capUsd
          ? ' Even with homeowner-supplied materials, estimated labor plus typical project materials reaches or exceeds the $2,500 Florida aggregate threshold.'
          : '';
      notices.push(
        'Estimated aggregate project value (' +
          formatCurrency(statutoryAggregateHighUsd) +
          ' high range) meets or exceeds the ' +
          formatCurrency(capUsd) +
          ' Florida ' +
          CONFIG.compliance.floridaStatute +
          ' casual handyman cap.' +
          ownerSuppliedNote
      );
    } else if (capStatus === 'approaching') {
      notices.push(
        'High-range aggregate estimate (' +
          formatCurrency(statutoryAggregateHighUsd) +
          ") is approaching Florida's " +
          formatCurrency(capUsd) +
          ' ' +
          CONFIG.compliance.floridaStatute +
          ' casual handyman limit (' +
          formatCurrency(remainingUnderCapUsd) +
          ' headroom remaining).'
      );
    }
    if (zipInfo.status === 'out_of_county') {
      notices.push(zipInfo.message);
    }

    var complianceHeadline = 'Eligible for Casual Handyman Written Estimate Review';
    if (hasLicensedScopeTrigger && exceedsStatuteCap) {
      complianceHeadline = 'Blocked: Licensed Trade Scope & Florida $2,500 Statutory Cap Exceeded';
    } else if (hasLicensedScopeTrigger) {
      complianceHeadline = 'Blocked: Selected Scope Requires a Florida / Pinellas Licensed Contractor';
    } else if (exceedsStatuteCap) {
      complianceHeadline = 'Blocked: Aggregate Estimate Meets or Exceeds Florida $2,500 Statutory Limit';
    } else if (lineItems.length === 0) {
      complianceHeadline = 'Select tasks to generate an instant Pinellas ballpark range';
    } else if (capStatus === 'approaching') {
      complianceHeadline = 'In-Scope Casual Handyman Ballpark (Approaching $2,500 FL Cap)';
    }

    var estimate = {
      input: safeInput,
      zipInfo: zipInfo,
      lineItems: lineItems,
      hours: {
        standard: {
          low: toRoundedNumber(stdLow, 2),
          expected: toRoundedNumber(stdExp, 2),
          high: toRoundedNumber(stdHigh, 2)
        },
        specialty: {
          low: toRoundedNumber(specLow, 2),
          expected: toRoundedNumber(specExp, 2),
          high: toRoundedNumber(specHigh, 2)
        },
        total: {
          low: toRoundedNumber(stdLow + specLow, 2),
          expected: toRoundedNumber(stdExp + specExp, 2),
          high: toRoundedNumber(stdHigh + specHigh, 2)
        }
      },
      labor: {
        low: laborLowCalc.costUsd,
        expected: laborExpCalc.costUsd,
        high: laborHighCalc.costUsd,
        formulaSummaryExpected: laborExpCalc.formulaSummary,
        formulaSummaryLow: laborLowCalc.formulaSummary,
        formulaSummaryHigh: laborHighCalc.formulaSummary,
        bundleSavingsExpected: bundleSavingsExpected
      },
      dispatch: {
        tier: dispatchObj.id,
        label: dispatchObj.label,
        feeUsd: dispatchFeeUsd,
        detail: dispatchObj.detail
      },
      materials: {
        preference: safeInput.materialsPreference,
        low: toRoundedNumber(appliedMatLow, 2),
        expected: toRoundedNumber(appliedMatExp, 2),
        high: toRoundedNumber(appliedMatHigh, 2),
        retailEstimateHighUsd: toRoundedNumber(matHigh, 2)
      },
      totals: {
        low: totalLow,
        expected: totalExp,
        high: totalHigh
      },
      compliance: {
        isBlocked: isBlocked,
        exceedsStatuteCap: exceedsStatuteCap,
        capStatus: capStatus,
        statutoryCapUsd: capUsd,
        warningThresholdUsd: warningUsd,
        statutoryAggregateHighUsd: statutoryAggregateHighUsd,
        remainingUnderCapUsd: remainingUnderCapUsd,
        hasLicensedScopeTrigger: hasLicensedScopeTrigger,
        triggeredLicensedScopes: triggeredLicensedScopes,
        headline: complianceHeadline,
        notices: notices,
        floridaStatute: CONFIG.compliance.floridaStatute,
        localBoard: CONFIG.compliance.localBoard,
        positioning: CONFIG.brand.positioning,
        positioningNotice: CONFIG.compliance.positioningNotice,
        nonBindingNotice: CONFIG.compliance.nonBindingNotice,
        statuteCapNotice: CONFIG.compliance.statuteCapNotice
      },
      brand: CONFIG.brand,
      intakeSummary: '',
      formScopeMessage: ''
    };

    estimate.intakeSummary = formatScopeSummary(estimate);
    estimate.formScopeMessage = formatFormScopeMessage(estimate);
    return estimate;
  }

  function _buildSummaryLines(estimate, includeUrls) {
    var input = estimate.input;
    var zipInfo = estimate.zipInfo;
    var lineItems = estimate.lineItems;
    var labor = estimate.labor;
    var dispatch = estimate.dispatch;
    var materials = estimate.materials;
    var totals = estimate.totals;
    var compliance = estimate.compliance;
    var brand = estimate.brand;

    var propLabels = {
      single_family: 'Single-Family Home',
      condo_townhome: 'Condo / Townhome (HOA)',
      vacation_home: 'Seasonal / Snowbird Residence'
    };

    var lines = [
      'KNIGHT GROUP PINELLAS BALLPARK INTAKE SUMMARY',
      brand.companyName + ' — ' + brand.positioning
    ];

    if (includeUrls) {
      lines.push('Public Contact: ' + brand.publicPhone + ' | ' + brand.websiteUrl);
    } else {
      lines.push('Public Contact: ' + brand.publicPhone);
    }

    lines.push('----------------------------------------');
    lines.push(
      'ZIP / Area: ' +
        (zipInfo.zip || 'Not provided') +
        ' — ' +
        (zipInfo.inPinellas
          ? zipInfo.areaLabel + ' (' + (zipInfo.zone === 'coastal' ? 'Coastal' : 'Inland') + ' Pinellas)'
          : zipInfo.status === 'out_of_county'
            ? 'Outside Pinellas County (confirm coverage)'
            : 'Pending valid Pinellas ZIP')
    );
    lines.push('Property Type: ' + (propLabels[input.propertyType] || 'Single-Family Home'));
    lines.push(
      'Dispatch Tier: ' +
        dispatch.label +
        (dispatch.feeUsd > 0 ? ' (' + formatCurrency(dispatch.feeUsd) + ')' : '')
    );
    lines.push(
      'Materials: ' +
        (materials.preference === 'kg_supplied'
          ? 'Include Estimated Materials Allowance'
          : 'Customer-Supplied Materials ($0 line item)')
    );

    lines.push('');
    lines.push('Selected Handyman Tasks:');
    if (lineItems.length === 0) {
      lines.push('- None selected yet');
    } else {
      for (var i = 0; i < lineItems.length; i += 1) {
        var item = lineItems[i];
        var compTag = item.complexity === 'involved' ? ' [Involved Access/Prep]' : '';
        lines.push(
          '- ' +
            item.name +
            ' x' +
            item.quantity +
            compTag +
            ' (' +
            (item.rateTier === 'specialty' ? 'Specialty $200/$100' : 'Standard $150/$75') +
            ', ~' +
            item.hours.expected +
            ' hrs)'
        );
      }
    }

    lines.push('');
    if (compliance.isBlocked) {
      lines.push('COMPLIANCE GUARDRAIL TRIGGERED (FL F.S. § 489.103(9) / Pinellas PCCLB):');
      if (compliance.hasLicensedScopeTrigger) {
        for (var j = 0; j < compliance.triggeredLicensedScopes.length; j += 1) {
          var trig = compliance.triggeredLicensedScopes[j];
          lines.push('- Out-of-Scope Licensed Trade: ' + trig.label + ' (' + trig.requiredLicense + ')');
        }
      }
      if (compliance.exceedsStatuteCap) {
        lines.push(
          '- Aggregate Estimate Cap Flag: Estimated high range (' +
            formatCurrency(compliance.statutoryAggregateHighUsd) +
            ') meets/exceeds the $2,500 Florida casual handyman cap.'
        );
      }
      lines.push(
        'Action Needed: Non-permitted handyman items must be scoped separately under $2,500, and licensed/permitted scopes must be referred to an appropriately licensed FL/PCCLB contractor.'
      );
    } else if (lineItems.length > 0) {
      lines.push('Non-Binding Ballpark Breakdown:');
      lines.push(
        '- Labor Range: ' +
          formatCurrency(labor.low) +
          ' – ' +
          formatCurrency(labor.high) +
          ' (Expected: ' +
          formatCurrency(labor.expected) +
          '; ' +
          labor.formulaSummaryExpected +
          ')'
      );
      if (dispatch.feeUsd > 0) {
        lines.push('- Emergency Dispatch Fee: ' + formatCurrency(dispatch.feeUsd));
      }
      lines.push(
        '- Materials Allowance: ' +
          formatCurrency(materials.low) +
          ' – ' +
          formatCurrency(materials.high) +
          ' (Expected: ' +
          formatCurrency(materials.expected) +
          ')'
      );
      lines.push(
        '- Estimated Aggregate Ballpark: ' +
          formatCurrency(totals.low) +
          ' – ' +
          formatCurrency(totals.high) +
          ' (Expected: ' +
          formatCurrency(totals.expected) +
          ')'
      );
      if (labor.bundleSavingsExpected > 0) {
        lines.push(
          '- Multi-Task Visit Savings: ~' +
            formatCurrency(labor.bundleSavingsExpected) +
            ' saved by sharing one 1st-hour visit charge.'
        );
      }
    }

    if (input.projectNotes) {
      lines.push('');
      lines.push('Customer Notes: ' + input.projectNotes);
    }

    lines.push('');
    if (includeUrls) {
      lines.push(
        'IMPORTANT: This ballpark range is non-binding. Scheduling begins only after photos/details are reviewed and a written estimate is approved. Send this summary with photos via https://www.knightgroup.com/booking or call/text (813) 649-3341.'
      );
    } else {
      lines.push(
        'NOTE: Non-binding ballpark range only. Final written estimate and signed approval are required before scheduling. Photos can also be texted to (813) 649-3341.'
      );
    }

    return lines.join('\n');
  }

  /**
   * Generate a copy-ready scope summary for clipboard / SMS / email intake.
   */
  function formatScopeSummary(estimate) {
    return _buildSummaryLines(estimate, true);
  }

  /**
   * Generate a clean URL-free scope summary safe for Turnstile form submission under kg-form-guard.js.
   */
  function formatFormScopeMessage(estimate) {
    return _buildSummaryLines(estimate, false);
  }

  var api = {
    formatCurrency: formatCurrency,
    getServiceSchema: getServiceSchema,
    validatePinellasZip: validatePinellasZip,
    calculateLaborCost: calculateLaborCost,
    estimateProject: estimateProject,
    formatScopeSummary: formatScopeSummary,
    formatFormScopeMessage: formatFormScopeMessage
  };

  if (typeof module !== 'undefined' && module.exports) {
    module.exports = api;
  }
  if (root) {
    root.KGBallparkEngine = api;
  }
})(typeof globalThis !== 'undefined' ? globalThis : typeof window !== 'undefined' ? window : this);

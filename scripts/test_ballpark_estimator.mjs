import { describe, it } from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';

const require = createRequire(import.meta.url);
const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const SITE_ROOT = path.resolve(__dirname, '..');

const {
  calculateLaborCost,
  estimateProject,
  formatCurrency,
  formatFormScopeMessage,
  formatScopeSummary,
  getServiceSchema,
  validatePinellasZip
} = require(path.join(SITE_ROOT, 'JS', 'kg-ballpark-engine.js'));

describe('JSON Schema & Catalog Integrity (rjsf-compatible)', () => {
  const schema = getServiceSchema();
  const cfg = schema['x-kg-config'];

  it('exposes valid Draft-07 JSON Schema with rjsf uiSchema metadata', () => {
    assert.equal(schema.$schema, 'http://json-schema.org/draft-07/schema#');
    assert.equal(schema.type, 'object');
    assert.ok(schema.properties.zipCode);
    assert.ok(schema.properties.selectedTasks);
    assert.ok(schema.properties.licensedScopeFlags);
    assert.ok(schema['x-rjsf-uiSchema']);
  });

  it('includes at least 12 real Pinellas residential handyman tasks synced with schema enum', () => {
    assert.ok(cfg.tasks.length >= 12, `Expected >=12 tasks, got ${cfg.tasks.length}`);
    const schemaTaskEnum = schema.properties.selectedTasks.items.properties.taskId.enum;
    const configTaskIds = cfg.tasks.map((t) => t.id);
    assert.deepEqual(schemaTaskEnum, configTaskIds);

    const standardTasks = cfg.tasks.filter((t) => t.rateTier === 'standard');
    const specialtyTasks = cfg.tasks.filter((t) => t.rateTier === 'specialty');
    assert.ok(standardTasks.length >= 9);
    assert.ok(specialtyTasks.length >= 3);
  });

  it('includes exactly 46 unique official Pinellas County ZIP codes (inland + coastal)', () => {
    assert.equal(cfg.pinellasZips.length, 46);
    const uniqueZips = new Set(cfg.pinellasZips.map((z) => z.zip));
    assert.equal(uniqueZips.size, 46);

    const inland = cfg.pinellasZips.filter((z) => z.zone === 'inland');
    const coastal = cfg.pinellasZips.filter((z) => z.zone === 'coastal');
    assert.ok(inland.length > 0, 'Must contain inland Pinellas ZIPs');
    assert.ok(coastal.length > 0, 'Must contain coastal Pinellas ZIPs');
  });

  it('locks public rate card constants to $150/$75 Standard, $200/$100 Specialty, $150/$200 Emergency', () => {
    assert.equal(cfg.rateCard.standard.firstHourUsd, 150);
    assert.equal(cfg.rateCard.standard.additionalHourUsd, 75);
    assert.equal(cfg.rateCard.specialty.firstHourUsd, 200);
    assert.equal(cfg.rateCard.specialty.additionalHourUsd, 100);
    assert.equal(cfg.rateCard.emergencyDispatch.scheduled.feeUsd, 0);
    assert.equal(cfg.rateCard.emergencyDispatch.emergency_regular.feeUsd, 150);
    assert.equal(cfg.rateCard.emergencyDispatch.emergency_after_hours.feeUsd, 200);
  });
});

describe('Public Rate Card Math (deterministic fixed-point precision)', () => {
  it('computes Standard rate accurately ($150 first hr / $75 addl hr, 1-hr min)', () => {
    assert.equal(calculateLaborCost({ standardHours: 0, specialtyHours: 0 }).costUsd, 0);
    assert.equal(calculateLaborCost({ standardHours: 0.5, specialtyHours: 0 }).costUsd, 150);
    assert.equal(calculateLaborCost({ standardHours: 1, specialtyHours: 0 }).costUsd, 150);
    assert.equal(calculateLaborCost({ standardHours: 1.5, specialtyHours: 0 }).costUsd, 187.5);
    assert.equal(calculateLaborCost({ standardHours: 2, specialtyHours: 0 }).costUsd, 225);
    assert.equal(calculateLaborCost({ standardHours: 4, specialtyHours: 0 }).costUsd, 375);
  });

  it('computes Specialty rate accurately ($200 first hr / $100 addl hr, 1-hr min)', () => {
    assert.equal(calculateLaborCost({ standardHours: 0, specialtyHours: 0.75 }).costUsd, 200);
    assert.equal(calculateLaborCost({ standardHours: 0, specialtyHours: 1 }).costUsd, 200);
    assert.equal(calculateLaborCost({ standardHours: 0, specialtyHours: 1.75 }).costUsd, 275);
    assert.equal(calculateLaborCost({ standardHours: 0, specialtyHours: 2.5 }).costUsd, 350);
  });

  it('combines Specialty + Standard in one visit charging first-hour premium only once', () => {
    const mixed = calculateLaborCost({ standardHours: 2, specialtyHours: 2 });
    assert.equal(mixed.costUsd, 450);

    const subHourSpec = calculateLaborCost({ standardHours: 2, specialtyHours: 0.5 });
    assert.equal(subHourSpec.costUsd, 312.5);
  });

  it('calculates bundled multi-task visit savings and emergency dispatch fees accurately', () => {
    const est = estimateProject({
      zipCode: '34695',
      dispatchTier: 'emergency_regular',
      materialsPreference: 'kg_supplied',
      selectedTasks: [
        { taskId: 'drywall_patch_texture', quantity: 1, complexity: 'standard' },
        { taskId: 'tv_mount_shelving', quantity: 1, complexity: 'standard' }
      ]
    });

    assert.equal(est.hours.total.expected, 3);
    assert.equal(est.labor.expected, 300);
    assert.equal(est.labor.bundleSavingsExpected, 75);
    assert.equal(est.dispatch.feeUsd, 150);
    assert.equal(est.materials.expected, 80);
    assert.equal(est.totals.expected, 530);
    assert.equal(est.compliance.isBlocked, false);
  });

  it('applies $200 after-hours emergency dispatch and involved complexity (+25% hours)', () => {
    const est = estimateProject({
      zipCode: '33767',
      dispatchTier: 'emergency_after_hours',
      materialsPreference: 'customer_supplied',
      selectedTasks: [
        { taskId: 'faucet_fixture_swap', quantity: 1, complexity: 'involved' }
      ]
    });

    assert.equal(est.dispatch.feeUsd, 200);
    assert.equal(est.materials.expected, 0);
    assert.equal(est.hours.standard.expected, 1.88);
    assert.equal(est.labor.expected, 216);
    assert.equal(est.totals.expected, 416);
  });
});

describe('Florida F.S. § 489.103(9) <$2,500 Cap & Pinellas PCCLB Guardrails', () => {
  it('stays clear well below $2,500 and flags approaching status between $2,100 and $2,499', () => {
    const approaching = estimateProject({
      zipCode: '33755',
      selectedTasks: [
        { taskId: 'punch_list_bundle', quantity: 4, complexity: 'standard' },
        { taskId: 'drywall_patch_texture', quantity: 1, complexity: 'standard' }
      ]
    });

    assert.equal(approaching.totals.high, 2238.75);
    assert.equal(approaching.compliance.exceedsStatuteCap, false);
    assert.equal(approaching.compliance.isBlocked, false);
    assert.equal(approaching.compliance.capStatus, 'approaching');
  });

  it('blocks immediately when aggregate total reaches exactly $2,500 or higher', () => {
    const exactCap = estimateProject({
      zipCode: '33755',
      selectedTasks: [{ taskId: 'punch_list_bundle', quantity: 5, complexity: 'standard' }]
    });

    assert.equal(exactCap.totals.high, 2500);
    assert.equal(exactCap.compliance.exceedsStatuteCap, true);
    assert.equal(exactCap.compliance.isBlocked, true);
    assert.equal(exactCap.compliance.capStatus, 'blocked');
    assert.match(exactCap.intakeSummary, /COMPLIANCE GUARDRAIL TRIGGERED/i);
    assert.match(exactCap.intakeSummary, /\$2,500/);
  });

  it('prevents customer-supplied materials toggle from bypassing Florida $2,500 aggregate threshold', () => {
    const evasionAttempt = estimateProject({
      zipCode: '33701',
      materialsPreference: 'customer_supplied',
      selectedTasks: [{ taskId: 'punch_list_bundle', quantity: 5, complexity: 'standard' }]
    });

    assert.equal(evasionAttempt.totals.high, 1950);
    assert.equal(evasionAttempt.compliance.statutoryAggregateHighUsd, 2500);
    assert.equal(evasionAttempt.compliance.exceedsStatuteCap, true);
    assert.equal(evasionAttempt.compliance.isBlocked, true);
  });

  it('triggers blocked compliance guardrail for EVERY FL / PCCLB licensed-trade scope', () => {
    const requiredTriggers = [
      'structural_framing',
      'electrical_panel_circuits',
      'permitted_plumbing_water_heater_sewer',
      'roofing_work',
      'hvac_refrigerant',
      'pcclb_fence_install'
    ];

    for (const triggerId of requiredTriggers) {
      const est = estimateProject({
        zipCode: '34695',
        selectedTasks: [{ taskId: 'drywall_patch_texture', quantity: 1 }],
        licensedScopeFlags: [triggerId]
      });

      assert.equal(est.compliance.isBlocked, true, `Trigger ${triggerId} must block`);
      assert.equal(est.compliance.hasLicensedScopeTrigger, true, `Trigger ${triggerId} must flag licensed scope`);
      assert.equal(est.compliance.triggeredLicensedScopes.length, 1);
      assert.equal(est.compliance.triggeredLicensedScopes[0].id, triggerId);
      assert.ok(est.compliance.triggeredLicensedScopes[0].requiredLicense.length > 5);
      assert.match(est.intakeSummary, /Out-of-Scope Licensed Trade:/);
    }
  });
});

describe('Pinellas County 46-ZIP Service Area Validator', () => {
  it('validates Safety Harbor 34695 as home base and coastal Pinellas ZIPs with coastal notice', () => {
    const sh = validatePinellasZip('34695');
    assert.equal(sh.status, 'in_service_area');
    assert.equal(sh.inPinellas, true);
    assert.equal(sh.isHomeBase, true);
    assert.equal(sh.city, 'Safety Harbor');

    const clwBeach = validatePinellasZip('33767');
    assert.equal(clwBeach.status, 'in_service_area');
    assert.equal(clwBeach.zone, 'coastal');
    assert.ok(clwBeach.coastalNote && clwBeach.coastalNote.includes('Coastal Pinellas'));

    const irb = validatePinellasZip('33785');
    assert.equal(irb.inPinellas, true);
    assert.equal(irb.zone, 'coastal');
  });

  it('accepts all 46 Pinellas ZIP codes from the canonical schema', () => {
    const zips = getServiceSchema()['x-kg-config'].pinellasZips;
    for (const entry of zips) {
      const res = validatePinellasZip(entry.zip);
      assert.equal(res.inPinellas, true, `Expected ${entry.zip} to validate in Pinellas`);
      assert.equal(res.status, 'in_service_area');
    }
  });

  it('flags out-of-county ZIP codes (Tampa, Pasco, out-of-state) and malformed ZIPs', () => {
    const tampa = validatePinellasZip('33602');
    assert.equal(tampa.status, 'out_of_county');
    assert.equal(tampa.inPinellas, false);
    assert.match(tampa.message, /outside the 46 Pinellas County/i);
    assert.match(tampa.message, /\(813\) 649-3341/);

    const pasco = validatePinellasZip('34652');
    assert.equal(pasco.status, 'out_of_county');

    const invalid = validatePinellasZip('3469');
    assert.equal(invalid.status, 'invalid_format');

    const empty = validatePinellasZip('');
    assert.equal(empty.status, 'empty');
  });
});

describe('Hard KG Compliance, Anti-Leakage & Embedded Site Integration', () => {
  const estimatorFiles = [
    path.join(SITE_ROOT, 'JS', 'kg-ballpark-schema.js'),
    path.join(SITE_ROOT, 'JS', 'kg-ballpark-engine.js'),
    path.join(SITE_ROOT, 'JS', 'kg-ballpark-estimator.js'),
    path.join(SITE_ROOT, 'CSS', 'kg-ballpark-estimator.css')
  ];
  const htmlText = fs.readFileSync(path.join(SITE_ROOT, 'ballpark-estimator.html'), 'utf8');
  const cssText = fs.readFileSync(path.join(SITE_ROOT, 'CSS', 'kg-ballpark-estimator.css'), 'utf8');
  const combinedEstimatorText = estimatorFiles
    .map((fp) => fs.readFileSync(fp, 'utf8'))
    .concat([htmlText.replace(/kg-contact-turnstile\.knightlogics\.workers\.dev/g, '[TURNSTILE_WORKER]')])
    .join('\n')
    .toLowerCase();

  it('asserts "experienced, registered, and insured" positioning and public contact only', () => {
    assert.ok(
      combinedEstimatorText.includes('experienced, registered, and insured'),
      'Must explicitly state "experienced, registered, and insured"'
    );
    assert.ok(combinedEstimatorText.includes('(813) 649-3341'), 'Must use public phone (813) 649-3341');
    assert.ok(combinedEstimatorText.includes('https://www.knightgroup.com'), 'Must link public knightgroup.com');
  });

  it('contains ZERO property-manager or vendor rate leaks or sibling-business mentions', () => {
    const forbiddenPatterns = [
      /property[- ]manager rate/i,
      /\bpm rate\b/i,
      /vendor rate/i,
      /materials markup/i,
      /copeland/i,
      /vendoroo/i,
      /knight\s*logics/i,
      /screen\s*team/i,
      /faith\s*works/i,
      /knight\s*jewelry/i,
      /net[- ]?30/i,
      /25%\s+on\s+labor/i
    ];

    for (const pattern of forbiddenPatterns) {
      assert.doesNotMatch(
        combinedEstimatorText,
        pattern,
        `Forbidden term matched compliance audit pattern: ${pattern}`
      );
    }
  });

  it('never claims Knight Group is a licensed contractor and enforces non-binding notice', () => {
    const forbiddenClaims = [
      /knight group[^.\n]{0,40}is a licensed/i,
      /we are (a )?licensed/i,
      /licensed handyman/i,
      /guaranteed booking/i,
      /instant booking/i,
      /licensed\s*&\s*insured/i
    ];
    for (const pattern of forbiddenClaims) {
      assert.doesNotMatch(combinedEstimatorText, pattern, `Forbidden claim matched: ${pattern}`);
    }

    const est = estimateProject({
      zipCode: '34695',
      selectedTasks: [{ taskId: 'drywall_patch_texture', quantity: 1 }]
    });
    assert.match(est.intakeSummary, /non-binding/i);
    assert.match(est.intakeSummary, /written estimate is approved/i);
    assert.match(est.intakeSummary, /experienced, registered, and insured/i);
  });

  it('contains zero external JS/CSS CDN dependencies in estimator assets', () => {
    const cdnPattern = /https?:\/\/(cdn\.|unpkg\.com|cdn\.jsdelivr\.net|cdnjs\.cloudflare\.com)/i;
    for (const fp of estimatorFiles) {
      const content = fs.readFileSync(fp, 'utf8');
      assert.doesNotMatch(content, cdnPattern, `${path.basename(fp)} must not load external CDN scripts or stylesheets`);
    }
    assert.doesNotMatch(cssText, /fonts\.googleapis\.com|fonts\.gstatic\.com/i);
  });

  it('formats currency cleanly for whole dollars and cents', () => {
    assert.equal(formatCurrency(150), '$150');
    assert.equal(formatCurrency(187.5), '$187.50');
    assert.equal(formatCurrency(2500), '$2,500');
  });

  it('produces Turnstile-guard-safe form scope messages with ZERO URLs that could trigger SPAM_URL_RE', () => {
    const spamUrlRe = /https?:\/\/|(?:^|\s)(?:t\.me|wa\.me|bit\.ly|tinyurl\.com)\//i;
    const spamPitchRe = /\b(?:seo\s+services?|backlinks?|guest\s+post|link\s+building|domain\s+authority|crypto|bitcoin|forex|telegram|whatsapp\s+(?:me|us|group)|marketing\s+agency|rank\s+#?1\s+on\s+google)\b/i;

    const normalEst = estimateProject({
      zipCode: '34695',
      selectedTasks: [
        { taskId: 'drywall_patch_texture', quantity: 1 },
        { taskId: 'tv_mount_shelving', quantity: 1 }
      ]
    });
    const blockedEst = estimateProject({
      zipCode: '33767',
      selectedTasks: [{ taskId: 'punch_list_bundle', quantity: 5 }],
      licensedScopeFlags: ['electrical_panel_circuits']
    });

    for (const est of [normalEst, blockedEst]) {
      const msg = formatFormScopeMessage(est);
      assert.doesNotMatch(msg, spamUrlRe, 'Turnstile form message must not contain http/https URLs');
      assert.doesNotMatch(msg, spamPitchRe, 'Turnstile form message must not match spam pitch regex');
      assert.match(msg, /non-binding/i);
      assert.match(msg, /written estimate/i);
      assert.match(formatScopeSummary(est), /https:\/\/www\.knightgroup\.com\/booking/);
    }
  });

  it('embeds cohesive Knight Group chrome, Turnstile form, GTM/GA4 analytics, and homepage CTA link', () => {
    assert.match(htmlText, /id="header-include"/);
    assert.match(htmlText, /id="footer-include"/);
    assert.match(htmlText, /\/CSS\/header\.min\.css\?v=20261226-header-sync/);
    assert.match(htmlText, /\/CSS\/kg-redesign\.min\.css\?v=20261226-header-sync/);
    assert.match(htmlText, /\/JS\/kg-redesign\.min\.js\?v=20261205-tier0/);
    assert.match(htmlText, /\/JS\/includes\.min\.js\?v=20261226-header-sync/);
    assert.match(htmlText, /\/JS\/kg-analytics\.min\.js/);
    assert.match(htmlText, /action="https:\/\/kg-contact-turnstile\.knightlogics\.workers\.dev"/);
    assert.match(htmlText, /data-kg-guard/);
    assert.match(htmlText, /class="kg-turnstile"/);

    const indexHtml = fs.readFileSync(path.join(SITE_ROOT, 'index.html'), 'utf8');
    assert.match(indexHtml, /href="\/ballpark-estimator"/);
  });
});

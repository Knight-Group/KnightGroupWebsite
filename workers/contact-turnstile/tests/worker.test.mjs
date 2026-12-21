import { describe, it, afterEach } from "node:test";
import assert from "node:assert/strict";
import worker, {
  scoreSubmission,
  verifyTurnstile,
  formatDispatchCompatibleEmail,
  matchesMagicBytes,
  safeRedirectUrl,
  signTimestamp,
  verifyTimestampSig,
} from "../src/index.js";

const ORIGIN = "https://www.knightgroup.com";
const TEST_SECRET = "dummy-turnstile-secret-for-tests";
const TEST_WEBHOOK_URL = "https://hooks.example.test/kg-lead";
const TEST_FORMSPREE_URL = "https://formspree.io/f/testformid";
const TEST_RECIPIENT = "ops@example.test";
const TEST_SENDER = "leads@leads.example.test";
const TEST_PHONE_VALID = "8135550142";
const TEST_EMAIL_VALID = "homeowner@example.test";
const TEST_TOKEN_SECRET = "dummy-hmac-token-secret-for-tests";

const originalFetch = globalThis.fetch;

afterEach(() => {
  globalThis.fetch = originalFetch;
});

function baseEnv(overrides = {}) {
  return {
    MAIL_MODE: "webhook",
    ALLOWED_ORIGINS: "https://www.knightgroup.com,https://knightgroup.com",
    TURNSTILE_HOSTNAMES: "www.knightgroup.com,knightgroup.com",
    TURNSTILE_ACTIONS: "kg_lead_form,kg_contact,kg_booking,kg_join",
    THANK_YOU_URL: "https://www.knightgroup.com/thank-you",
    CONTACT_URL: "https://www.knightgroup.com/contact",
    SENDER_NAME: "Knight Group Website",
    SENDER_EMAIL: TEST_SENDER,
    RECIPIENT_EMAIL: TEST_RECIPIENT,
    WEBHOOK_URL: TEST_WEBHOOK_URL,
    TURNSTILE_SECRET_KEY: TEST_SECRET,
    SUPPORT_PHONE: "",
    ...overrides,
  };
}

function makeLimiter(allowSequence) {
  let idx = 0;
  return {
    async limit() {
      const allowed = idx < allowSequence.length ? allowSequence[idx] : allowSequence.at(-1);
      idx += 1;
      return { success: allowed };
    },
  };
}

function makePostRequest(bodyObj, { origin = ORIGIN, accept = "application/json", ip = "203.0.113.10", contentType = "application/x-www-form-urlencoded" } = {}) {
  const headers = new Headers();
  if (origin !== null) headers.set("Origin", origin);
  if (accept) headers.set("Accept", accept);
  if (ip) headers.set("CF-Connecting-IP", ip);
  let body;
  if (contentType === "application/json") {
    headers.set("Content-Type", "application/json");
    body = JSON.stringify(bodyObj);
  } else {
    headers.set("Content-Type", "application/x-www-form-urlencoded");
    body = new URLSearchParams(bodyObj).toString();
  }
  return new Request("https://forms.example.test/", { method: "POST", headers, body });
}

function makePngBytes(extraLen = 16) {
  const header = [0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a];
  return new Uint8Array([...header, ...new Array(extraLen).fill(0x00)]);
}

function makePdfBytes() {
  return new TextEncoder().encode("%PDF-1.7\n%test\n");
}

function mockSiteverifyAndRelay({
  siteverify = { success: true, action: "kg_contact", hostname: "www.knightgroup.com" },
  siteverifyStatus = 200,
  relayStatus = 200,
  onRelay = null,
  onSiteverify = null,
} = {}) {
  const calls = [];
  globalThis.fetch = async (url, init) => {
    const urlStr = String(url);
    calls.push({ url: urlStr, init });
    if (urlStr.includes("challenges.cloudflare.com/turnstile/v0/siteverify")) {
      if (onSiteverify) onSiteverify(urlStr, init);
      return new Response(JSON.stringify(siteverify), {
        status: siteverifyStatus,
        headers: { "Content-Type": "application/json" },
      });
    }
    if (onRelay) onRelay(urlStr, init);
    return new Response(JSON.stringify({ id: "relay-ok" }), {
      status: relayStatus,
      headers: { "Content-Type": "application/json" },
    });
  };
  return calls;
}

describe("GET and OPTIONS routes", () => {
  it("returns 200 health JSON on GET /", async () => {
    const res = await worker.fetch(new Request("https://forms.example.test/"), baseEnv());
    assert.equal(res.status, 200);
    const data = await res.json();
    assert.equal(data.ok, true);
    assert.equal(data.service, "kg-contact-turnstile");
    assert.equal(data.mode, "webhook");
  });

  it("handles OPTIONS preflight for allowed Origin", async () => {
    const req = new Request("https://forms.example.test/", {
      method: "OPTIONS",
      headers: { Origin: ORIGIN },
    });
    const res = await worker.fetch(req, baseEnv());
    assert.equal(res.status, 204);
    assert.equal(res.headers.get("Access-Control-Allow-Origin"), ORIGIN);
    assert.equal(res.headers.get("Vary"), "Origin");
  });

  it("issues HMAC-signed timestamp on GET /ts when FORM_TOKEN_SECRET is set", async () => {
    const req = new Request("https://forms.example.test/ts", {
      headers: { Origin: ORIGIN },
    });
    const res = await worker.fetch(req, baseEnv({ FORM_TOKEN_SECRET: TEST_TOKEN_SECRET }));
    assert.equal(res.status, 200);
    const { ts, sig } = await res.json();
    assert.match(ts, /^\d{13}$/);
    assert.match(sig, /^[0-9a-f]{64}$/);
    assert.equal(await verifyTimestampSig(ts, sig, TEST_TOKEN_SECRET), true);
    assert.equal(await verifyTimestampSig(ts, sig, "wrong-secret"), false);
  });

  it("rejects GET /ts for unauthorized Origin", async () => {
    const req = new Request("https://forms.example.test/ts", {
      headers: { Origin: "https://evil.example" },
    });
    const res = await worker.fetch(req, baseEnv());
    assert.equal(res.status, 403);
  });

  it("rejects unsupported HTTP method with 405", async () => {
    const req = new Request("https://forms.example.test/", {
      method: "PUT",
      headers: { Accept: "application/json" },
    });
    const res = await worker.fetch(req, baseEnv());
    assert.equal(res.status, 405);
    const data = await res.json();
    assert.equal(data.code, "method_not_allowed");
  });
});

describe("Origin allowlist and rate limiting", () => {
  it("fails closed when Origin is missing or unauthorized", async () => {
    const calls = mockSiteverifyAndRelay();
    const resMissing = await worker.fetch(makePostRequest({ name: "Alex" }, { origin: null }), baseEnv());
    assert.equal(resMissing.status, 403);
    assert.equal((await resMissing.json()).code, "forbidden_origin");

    const resEvil = await worker.fetch(makePostRequest({ name: "Alex" }, { origin: "https://evil.example" }), baseEnv());
    assert.equal(resEvil.status, 403);
    assert.equal(calls.length, 0);
  });

  it("fails closed when ALLOWED_ORIGINS env binding is unset", async () => {
    const res = await worker.fetch(
      makePostRequest({ name: "Alex" }),
      baseEnv({ ALLOWED_ORIGINS: "" })
    );
    assert.equal(res.status, 403);
    assert.equal((await res.json()).code, "forbidden_origin");
  });

  it("returns 429 with Retry-After when burst or minute rate limiter triggers", async () => {
    const envBurst = baseEnv({ FORM_BURST_LIMIT: makeLimiter([true, false]) });
    const calls = mockSiteverifyAndRelay();
    const payload = {
      name: "Alex",
      phone: TEST_PHONE_VALID,
      message: "Need drywall repair in hallway",
      "cf-turnstile-response": "tok-1",
      _kg_ts: String(Date.now() - 10_000),
    };
    const r1 = await worker.fetch(makePostRequest(payload), envBurst);
    assert.equal(r1.status, 200);
    const r2 = await worker.fetch(makePostRequest(payload), envBurst);
    assert.equal(r2.status, 429);
    assert.equal(r2.headers.get("Retry-After"), "10");
    assert.equal((await r2.json()).code, "rate_limited");
    assert.equal(calls.length, 2);

    const envMinute = baseEnv({ FORM_RATE_LIMIT: makeLimiter([false]) });
    const r3 = await worker.fetch(makePostRequest(payload), envMinute);
    assert.equal(r3.status, 429);
    assert.equal(r3.headers.get("Retry-After"), "60");
  });
});

describe("Honeypot and weighted spam scorer", () => {
  it("silently drops honeypot, SQL/XSS injection, BBCode, and phone bot macros without calling Siteverify or relay", async () => {
    const calls = mockSiteverifyAndRelay();
    const cases = [
      { name: "Bot", _gotcha: "filled", phone: TEST_PHONE_VALID, message: "drywall repair" },
      { name: "Bot", address_2: "123", phone: TEST_PHONE_VALID, message: "faucet leak" },
      { name: "Bot", company_website: "https://spam.example", phone: TEST_PHONE_VALID, message: "paint" },
      { name: "Attacker", phone: TEST_PHONE_VALID, message: "' or 1=1-- union select password" },
      { name: "XSS", phone: TEST_PHONE_VALID, message: "<script>alert(1)</script>" },
      { name: "XRumer", phone: TEST_PHONE_VALID, message: "[url=https://spam.example]click[/url]" },
      { name: "Macro", phone: "55#radmon[0..9]417512", message: "need drywall help" },
    ];

    for (const c of cases) {
      const res = await worker.fetch(makePostRequest(c, { accept: "text/html" }), baseEnv());
      assert.equal(res.status, 303);
      assert.equal(res.headers.get("Location"), "https://www.knightgroup.com/thank-you");
    }
    assert.equal(calls.length, 0);
  });

  it("scores Cyrillic spam as drop", async () => {
    const res = await scoreSubmission({
      name: "Ivan",
      email: TEST_EMAIL_VALID,
      message: "Привет, предлагаем продвижение сайта и рекламу",
      _kg_ts: String(Date.now() - 8000),
    });
    assert.equal(res.verdict, "drop");
    assert.ok(res.reasons.includes("non_latin_script"));
  });

  it("allows valid Spanish repair request with diacritics", async () => {
    const res = await scoreSubmission({
      name: "Carlos Pérez",
      phone: TEST_PHONE_VALID,
      message: "Necesito reparar una fuga en el baño y pintar la puerta.",
      _kg_ts: String(Date.now() - 10_000),
    });
    assert.equal(res.verdict, "pass");
    assert.equal(res.score, 0);
    assert.ok(res.reasons.includes("repair_cue_offset"));
    assert.ok(res.reasons.includes("valid_us_phone_offset"));
  });

  it("allows 1 product link when paired with repair cues and valid US phone", async () => {
    const res = await scoreSubmission({
      name: "Taylor",
      phone: TEST_PHONE_VALID,
      message: "Install this faucet in Clearwater https://www.homedepot.com/p/example-faucet",
      _kg_ts: String(Date.now() - 12_000),
    });
    assert.equal(res.verdict, "pass");
    assert.equal(res.score, 0);
  });

  it("flags B2B solicitation as review or drop instead of silent clean pass", async () => {
    const res = await scoreSubmission({
      name: "Agency",
      email: TEST_EMAIL_VALID,
      message: "We provide local SEO and backlinks to rank #1 on Google plus AI chatbots for your business",
      _kg_ts: String(Date.now() - 10_000),
    });
    assert.ok(res.verdict === "review" || res.verdict === "drop");
    assert.ok(res.score >= 50);
  });

  it("penalizes invalid HMAC timestamp signature when FORM_TOKEN_SECRET is set", async () => {
    const ts = String(Date.now() - 10_000);
    const validSig = await signTimestamp(ts, TEST_TOKEN_SECRET);

    const good = await scoreSubmission(
      {
        name: "Taylor",
        phone: TEST_PHONE_VALID,
        message: "Drywall patch",
        _kg_ts: ts,
        _kg_ts_sig: validSig,
      },
      { FORM_TOKEN_SECRET: TEST_TOKEN_SECRET }
    );
    assert.equal(good.verdict, "pass");
    assert.ok(!good.reasons.includes("ts_sig_invalid"));

    const bad = await scoreSubmission(
      {
        name: "Taylor",
        phone: TEST_PHONE_VALID,
        message: "Drywall patch",
        _kg_ts: ts,
        _kg_ts_sig: "0".repeat(64),
      },
      { FORM_TOKEN_SECRET: TEST_TOKEN_SECRET }
    );
    assert.ok(bad.reasons.includes("ts_sig_invalid"));
  });
});

describe("Turnstile Siteverify (fail closed)", () => {
  it("fails closed on missing token, action mismatch, hostname mismatch, HTTP 500, and network error", async () => {
    const rMissing = await verifyTurnstile({
      token: "",
      secret: TEST_SECRET,
      remoteIp: "203.0.113.10",
      expectedActions: new Set(["kg_contact"]),
      expectedHostnames: new Set(["www.knightgroup.com"]),
    });
    assert.equal(rMissing.ok, false);

    const rAction = await verifyTurnstile({
      token: "tok",
      secret: TEST_SECRET,
      remoteIp: "203.0.113.10",
      expectedActions: new Set(["kg_contact"]),
      expectedHostnames: new Set(["www.knightgroup.com"]),
      fetchImpl: async () =>
        new Response(
          JSON.stringify({ success: true, action: "wrong_action", hostname: "www.knightgroup.com" }),
          { status: 200 }
        ),
    });
    assert.equal(rAction.ok, false);
    assert.deepEqual(rAction.codes, ["action-mismatch"]);

    const rHost = await verifyTurnstile({
      token: "tok",
      secret: TEST_SECRET,
      remoteIp: "203.0.113.10",
      expectedActions: new Set(["kg_contact"]),
      expectedHostnames: new Set(["www.knightgroup.com"]),
      fetchImpl: async () =>
        new Response(
          JSON.stringify({ success: true, action: "kg_contact", hostname: "localhost" }),
          { status: 200 }
        ),
    });
    assert.equal(rHost.ok, false);
    assert.deepEqual(rHost.codes, ["hostname-mismatch"]);

    let attempts500 = 0;
    const r500 = await verifyTurnstile({
      token: "tok",
      secret: TEST_SECRET,
      remoteIp: "203.0.113.10",
      expectedActions: new Set(["kg_contact"]),
      expectedHostnames: new Set(["www.knightgroup.com"]),
      fetchImpl: async () => {
        attempts500 += 1;
        return new Response("err", { status: 500 });
      },
    });
    assert.equal(r500.ok, false);
    assert.equal(attempts500, 2);
    assert.deepEqual(r500.codes, ["http-500"]);

    let netAttempts = 0;
    const rNet = await verifyTurnstile({
      token: "tok",
      secret: TEST_SECRET,
      remoteIp: "203.0.113.10",
      expectedActions: new Set(["kg_contact"]),
      expectedHostnames: new Set(["www.knightgroup.com"]),
      fetchImpl: async () => {
        netAttempts += 1;
        throw new Error("network down");
      },
    });
    assert.equal(rNet.ok, false);
    assert.equal(netAttempts, 2);
    assert.deepEqual(rNet.codes, ["siteverify-network-or-json-error"]);
  });

  it("retries once with identical idempotency_key on transient 502 then succeeds", async () => {
    const keys = [];
    let attempt = 0;
    const res = await verifyTurnstile({
      token: "valid-tok",
      secret: TEST_SECRET,
      remoteIp: "203.0.113.10",
      expectedActions: new Set(["kg_contact"]),
      expectedHostnames: new Set(["www.knightgroup.com"]),
      fetchImpl: async (_url, init) => {
        keys.push(init.body.get("idempotency_key"));
        attempt += 1;
        if (attempt === 1) return new Response("bad gateway", { status: 502 });
        return new Response(
          JSON.stringify({ success: true, action: "kg_contact", hostname: "www.knightgroup.com" }),
          { status: 200 }
        );
      },
    });
    assert.equal(res.ok, true);
    assert.equal(keys.length, 2);
    assert.equal(keys[0], keys[1]);
    assert.ok(keys[0].length > 10);
  });

  it("rejects replayed token with 403 and does not call relay", async () => {
    const calls = mockSiteverifyAndRelay({
      siteverify: { success: false, "error-codes": ["timeout-or-duplicate"] },
    });
    const res = await worker.fetch(
      makePostRequest({
        name: "Taylor",
        phone: TEST_PHONE_VALID,
        message: "Need faucet repair",
        "cf-turnstile-response": "replayed-tok",
        _kg_ts: String(Date.now() - 10_000),
      }),
      baseEnv()
    );
    assert.equal(res.status, 403);
    assert.equal((await res.json()).code, "verification_failed");
    assert.equal(calls.length, 1);
  });
});

describe("Relay modes, attachments, and security hardening", () => {
  it("delivers valid lead in webhook mode with Bearer auth and HMAC signature", async () => {
    let capturedRelay = null;
    mockSiteverifyAndRelay({
      onRelay: (_url, init) => {
        capturedRelay = init;
      },
    });

    const res = await worker.fetch(
      makePostRequest({
        name: "Taylor",
        phone: TEST_PHONE_VALID,
        email: TEST_EMAIL_VALID,
        message: "Need drywall repair\n---\nSubmitted 9:00 AM",
        "cf-turnstile-response": "fresh-tok",
        _kg_ts: String(Date.now() - 10_000),
        _next: "https://evil.example/phish",
      }),
      baseEnv({
        MAIL_MODE: "webhook",
        WEBHOOK_AUTH_TOKEN: "dummy-bearer",
        WEBHOOK_HMAC_SECRET: "dummy-hmac",
      })
    );

    assert.equal(res.status, 200);
    const data = await res.json();
    assert.equal(data.ok, true);
    assert.equal(data.redirect, "https://www.knightgroup.com/thank-you");

    assert.ok(capturedRelay);
    assert.equal(capturedRelay.headers.Authorization, "Bearer dummy-bearer");
    assert.match(capturedRelay.headers["X-KG-Signature-256"], /^sha256=[0-9a-f]{64}$/);
    const body = JSON.parse(capturedRelay.body);
    assert.equal(body.fields["cf-turnstile-response"], undefined);
    assert.equal(body.fields._next, undefined);
    assert.ok(body.mail.text.includes("New form submission via kg-contact-turnstile (Formspree-compatible format)"));
    assert.ok(body.mail.text.includes("- - -"));
    assert.ok(body.mail.text.includes("Sent 9:00"));
  });

  it("delivers valid lead in resend mode using env bindings only", async () => {
    let capturedResend = null;
    mockSiteverifyAndRelay({
      onRelay: (url, init) => {
        capturedResend = { url, init };
      },
    });

    const res = await worker.fetch(
      makePostRequest({
        name: "Jordan",
        phone: TEST_PHONE_VALID,
        email: TEST_EMAIL_VALID,
        message: "Fix loose cabinet door",
        "cf-turnstile-response": "tok",
        _kg_ts: String(Date.now() - 8000),
      }),
      baseEnv({ MAIL_MODE: "resend", RESEND_API_KEY: "dummy-resend-key" })
    );
    assert.equal(res.status, 200);
    assert.equal(capturedResend.url, "https://api.resend.com/emails");
    assert.equal(capturedResend.init.headers.Authorization, "Bearer dummy-resend-key");
    const payload = JSON.parse(capturedResend.init.body);
    assert.deepEqual(payload.to, [TEST_RECIPIENT]);
    assert.equal(payload.reply_to, TEST_EMAIL_VALID);
  });

  it("delivers valid lead in cloudflare send_email mode", async () => {
    mockSiteverifyAndRelay();
    const sent = [];
    const env = baseEnv({
      MAIL_MODE: "cloudflare",
      EMAIL: {
        async send(msg) {
          sent.push(msg);
        },
      },
    });
    const res = await worker.fetch(
      makePostRequest({
        name: "Casey",
        phone: TEST_PHONE_VALID,
        message: "Repair porch screen",
        "cf-turnstile-response": "tok",
        _kg_ts: String(Date.now() - 8000),
      }),
      env
    );
    assert.equal(res.status, 200);
    assert.equal(sent.length, 1);
    assert.equal(sent[0].to, TEST_RECIPIENT);
    assert.equal(sent[0].from.email, TEST_SENDER);
  });

  it("strips cf-turnstile-response and honeypots in formspree_proxy mode", async () => {
    let forwarded = null;
    mockSiteverifyAndRelay({
      onRelay: (url, init) => {
        forwarded = { url, body: init.body };
      },
    });
    const res = await worker.fetch(
      makePostRequest({
        name: "Morgan",
        phone: TEST_PHONE_VALID,
        message: "Replace bathroom faucet",
        "cf-turnstile-response": "single-use-token",
        _kg_ts: String(Date.now() - 8000),
        _subject: "Estimate\r\nBcc: evil@example.test",
      }),
      baseEnv({ MAIL_MODE: "formspree_proxy", FORMSPREE_ENDPOINT: TEST_FORMSPREE_URL })
    );
    assert.equal(res.status, 200);
    assert.equal(forwarded.url, TEST_FORMSPREE_URL);
    assert.equal(forwarded.body.get("cf-turnstile-response"), null);
    assert.equal(forwarded.body.get("_kg_ts"), null);
    assert.ok(!forwarded.body.get("_subject").includes("\r"));
    assert.ok(!forwarded.body.get("_subject").includes("\n"));
  });

  it("returns 503 when selected relay env bindings are missing", async () => {
    mockSiteverifyAndRelay();
    const res = await worker.fetch(
      makePostRequest({
        name: "Alex",
        phone: TEST_PHONE_VALID,
        message: "Need door hinge fixed",
        "cf-turnstile-response": "tok",
        _kg_ts: String(Date.now() - 8000),
      }),
      baseEnv({ MAIL_MODE: "webhook", WEBHOOK_URL: "" })
    );
    assert.equal(res.status, 503);
    assert.equal((await res.json()).code, "relay_unconfigured");
  });

  it("accepts valid PNG/PDF multipart uploads in webhook mode and rejects spoofed magic bytes", async () => {
    let capturedBody = null;
    mockSiteverifyAndRelay({
      onRelay: (_url, init) => {
        capturedBody = JSON.parse(init.body);
      },
    });

    const fdGood = new FormData();
    fdGood.set("name", "Jamie");
    fdGood.set("phone", TEST_PHONE_VALID);
    fdGood.set("message", "Photos of ceiling leak");
    fdGood.set("cf-turnstile-response", "tok");
    fdGood.set("_kg_ts", String(Date.now() - 8000));
    fdGood.set("photos", new File([makePngBytes()], "leak.png", { type: "image/png" }));
    fdGood.set("w9", new File([makePdfBytes()], "doc.pdf", { type: "application/pdf" }));

    const rGood = await worker.fetch(
      new Request("https://forms.example.test/", {
        method: "POST",
        headers: { Origin: ORIGIN, Accept: "application/json", "CF-Connecting-IP": "203.0.113.11" },
        body: fdGood,
      }),
      baseEnv({ MAIL_MODE: "webhook" })
    );
    assert.equal(rGood.status, 200);
    assert.equal(capturedBody.attachments.length, 2);
    assert.ok(capturedBody.mail.text.includes("attachments_list: leak.png"));

    const fdBad = new FormData();
    fdBad.set("name", "Mallory");
    fdBad.set("phone", TEST_PHONE_VALID);
    fdBad.set("message", "Fake image");
    fdBad.set("cf-turnstile-response", "tok");
    fdBad.set("photos", new File([new TextEncoder().encode("MZ-NOT-A-JPEG-BINARY")], "evil.jpg", { type: "image/jpeg" }));

    const rBad = await worker.fetch(
      new Request("https://forms.example.test/", {
        method: "POST",
        headers: { Origin: ORIGIN, Accept: "application/json", "CF-Connecting-IP": "203.0.113.12" },
        body: fdBad,
      }),
      baseEnv({ MAIL_MODE: "webhook" })
    );
    assert.equal(rBad.status, 415);
    assert.equal((await rBad.json()).code, "invalid_file_signature");
  });

  it("rejects oversized text JSON payloads via body cap (413)", async () => {
    const huge = "x".repeat(70 * 1024);
    const res = await worker.fetch(
      makePostRequest({ name: "Big", message: huge }, { contentType: "application/json" }),
      baseEnv()
    );
    assert.equal(res.status, 413);
    assert.equal((await res.json()).code, "payload_too_large");
  });

  it("rejects multipart attachments in formspree_proxy mode with clean 415", async () => {
    mockSiteverifyAndRelay();
    const fd = new FormData();
    fd.set("name", "Jamie");
    fd.set("phone", TEST_PHONE_VALID);
    fd.set("message", "Leak photo");
    fd.set("cf-turnstile-response", "tok");
    fd.set("_kg_ts", String(Date.now() - 8000));
    fd.set("photos", new File([makePngBytes()], "leak.png", { type: "image/png" }));

    const res = await worker.fetch(
      new Request("https://forms.example.test/", {
        method: "POST",
        headers: { Origin: ORIGIN, Accept: "application/json" },
        body: fd,
      }),
      baseEnv({ MAIL_MODE: "formspree_proxy", FORMSPREE_ENDPOINT: TEST_FORMSPREE_URL })
    );
    assert.equal(res.status, 415);
    assert.equal((await res.json()).code, "uploads_unavailable_in_proxy_mode");
  });

  it("validates safeRedirectUrl, magic bytes, and Dispatch format helpers", () => {
    const allowed = new Set(["https://www.knightgroup.com"]);
    assert.equal(
      safeRedirectUrl("https://www.knightgroup.com/thank-you", allowed, ""),
      "https://www.knightgroup.com/thank-you"
    );
    assert.equal(safeRedirectUrl("http://www.knightgroup.com/thank-you", allowed, "FALLBACK"), "FALLBACK");
    assert.equal(safeRedirectUrl("https://evil.example/thank-you", allowed, "FALLBACK"), "FALLBACK");

    assert.equal(matchesMagicBytes(makePngBytes(), "image/png"), true);
    assert.equal(matchesMagicBytes(makePdfBytes(), "application/pdf"), true);
    assert.equal(matchesMagicBytes(new Uint8Array([0xff, 0xd8, 0xff, 0xe0]), "image/jpeg"), true);
    assert.equal(matchesMagicBytes(new Uint8Array([0x00, 0x01, 0x02, 0x03]), "image/jpeg"), false);

    const formatted = formatDispatchCompatibleEmail({
      fields: {
        name: "Taylor",
        phone: TEST_PHONE_VALID,
        email: TEST_EMAIL_VALID,
        message: "Line 1\n---\nSubmitted 10:15",
      },
      spam: { score: 55, verdict: "review", reasons: ["urls_2"] },
      attachments: [],
      requestId: "req-123",
    });
    assert.ok(formatted.subject.startsWith("[REVIEW score=55] New form submission: "));
    assert.ok(formatted.text.includes("Here's what they had to say:"));
    assert.ok(formatted.text.includes("Relay: kg-contact-turnstile | Request: req-123"));
    assert.ok(formatted.text.split("\n---\n").length === 2);
  });
});

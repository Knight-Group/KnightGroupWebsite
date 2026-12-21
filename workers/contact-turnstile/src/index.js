/**
 * Knight Group Contact Form Turnstile Worker (`kg-contact-turnstile`)
 *
 * Self-contained ES module Cloudflare Worker with zero external dependencies.
 * Reads ALL operational configuration and secrets strictly from `env` bindings
 * (zero hardcoded secrets, phone numbers, email addresses, or form endpoints).
 *
 * Pipeline (POST /):
 *   1. Exact Origin allowlist (fail closed)
 *   2. Native Cloudflare edge rate limiting (burst + sustained per hashed IP)
 *   3. Streaming body byte cap (64 KiB text / 20 MiB multipart) + magic-byte file verification
 *   4. Honeypot + weighted multi-signal spam scorer (silent 303 on DROP; preserves Spanish diacritics)
 *   5. Canonical Cloudflare Turnstile server-side Siteverify (fail closed, action + hostname + idempotency_key)
 *   6. Dispatch-compatible email/webhook relay selected by `env.MAIL_MODE`:
 *        "webhook" | "resend" | "cloudflare" | "formspree_proxy"
 *   7. Zero-PII structured JSON logging (Workers Logs & Traces)
 *
 * Required Secrets (set via `wrangler secret put` — never commit values):
 *   - TURNSTILE_SECRET_KEY   (always required for POST submissions reaching Siteverify)
 *   - RESEND_API_KEY         (required when MAIL_MODE = "resend")
 *   - WEBHOOK_AUTH_TOKEN     (optional Bearer token when MAIL_MODE = "webhook")
 *   - WEBHOOK_HMAC_SECRET    (optional HMAC-SHA256 signing secret when MAIL_MODE = "webhook")
 *   - FORM_TOKEN_SECRET      (optional HMAC-SHA256 signing secret for GET /ts render tokens)
 */

const SITEVERIFY_URL = "https://challenges.cloudflare.com/turnstile/v0/siteverify";
const RESEND_API_URL = "https://api.resend.com/emails";

const MAX_TEXT_BODY_BYTES = 64 * 1024;
const MAX_MULTIPART_BODY_BYTES = 20 * 1024 * 1024;
const MAX_FILE_BYTES = 8 * 1024 * 1024;
const MAX_TOTAL_FILE_BYTES = 18 * 1024 * 1024;
const MAX_FILES = 5;
const MAX_FIELD_LEN = 2000;
const MAX_TOKEN_LEN = 2048;
const MIN_FILL_MS = 3000;
const MAX_FILL_MS = 24 * 60 * 60 * 1000;

const ALLOWED_FILE_FIELDS = new Set(["photos", "w9", "insurance_coi", "workers_comp"]);
const ALLOWED_MIME_TYPES = new Set([
  "image/jpeg",
  "image/png",
  "image/webp",
  "image/heic",
  "image/heif",
  "application/pdf",
]);
const HONEYPOT_FIELDS = ["_gotcha", "address_2", "company_website"];
const FORBIDDEN_KEYS = new Set(["__proto__", "constructor", "prototype"]);
const INTERNAL_FIELDS = new Set([
  "cf-turnstile-response",
  "_kg_ts",
  "_kg_ts_sig",
  "_next",
  "_subject",
  "_replyto",
  ...HONEYPOT_FIELDS,
]);

// Ordered to match Dispatch `formspree_leads.py` `_FIELD_NAMES`.
const ORDERED_LEAD_FIELDS = [
  "name",
  "business_name",
  "company",
  "management_company",
  "phone",
  "email",
  "address",
  "street",
  "city",
  "property_city",
  "state",
  "zip",
  "service",
  "service_areas",
  "plan_interest",
  "trade",
  "trades",
  "years_experience",
  "license_number",
  "gl_carrier",
  "workers_comp_status",
  "confirm_1099",
  "confirm_scope",
  "text_photos",
  "email_docs",
  "heard_from",
  "request_type",
  "form_type",
  "service_page",
  "landing_page",
  "page_title",
  "referrer",
  "initial_referrer",
  "utm_source",
  "utm_medium",
  "utm_campaign",
  "utm_term",
  "utm_content",
  "message",
];

// Hard-DROP regexes (aligned with intake_spam.py).
const INJECTION_RE = /\(\s*['"]\s*['"]|<\s*script|'\s+or\s+|union\s+(?:all\s+)?select|javascript\s*:|\bon(?:error|load|mouseover)\s*=/i;
const BOT_MARKUP_RE = /\[url\s*=|\[\/url\]|&lt;a\s+href\s*=/i;
const BOT_MACRO_PHONE_RE = /[#\[\]{}<>]|radmon|random|https?:\/\/|www\./i;
const VALID_PHONE_CHARS_RE = /^[\s\d()+\-./]+(?:\s*(?:ext\.?|extension|x)\s*\d{1,6})?\s*$/i;

// Non-Latin scripts (Spanish and Western European Latin diacritics are never matched).
const NON_LATIN_RE = /[\u0400-\u052F\u2DE0-\u2DFF\uA640-\uA69F\u0370-\u03FF\u1F00-\u1FFF\u0530-\u058F\u0590-\u05FF\u0600-\u06FF\u0750-\u077F\u08A0-\u08FF\uFB50-\uFDFF\uFE70-\uFEFF\u0900-\u0DFF\u0E00-\u109F\u1780-\u17FF\u10A0-\u10FF\u2D00-\u2D2F\u1200-\u137F\u3040-\u30FF\u3100-\u312F\u3400-\u4DBF\u4E00-\u9FFF\uAC00-\uD7AF\uF900-\uFAFF]/g;
const LATIN_LETTER_RE = /[A-Za-z\u00C0-\u00D6\u00D8-\u00F6\u00F8-\u024F\u1E00-\u1EFF]/g;

const SPUN_ESSAY_RE = /(?:(?:switch|change)\s+to\s+solar\s+(?:energy|technology)\b[\s\S]{0,260}\b(?:businesses|government\s+incentives|photovoltaic|traditional\s+sourced\s+elements))|\bphotovoltaic\s*\(pv\)\s*cells?\b|\bmatt\s+d'?agati\b|\bpower\s+brokerage\b/i;

const HARD_SOLICITATION_RE = /\bai\s+(?:automation|agents?|chatbots?|receptionists?|voice\s+agents?|assistants?|workflows?|solutions?|systems?|tools?|leads?|outreach|marketing|sales|calling|phone\s+system)\b|\bgood\s+enough\s+ai\b|\b(?:automation\s+(?:studio|agency|services?|solutions?|systems?|workflow)|workflow\s+automation|business\s+automation|marketing\s+automation|sales\s+automation|lead\s+automation)\b|\bbuild(?:ing)?\s+(?:small\s+)?(?:ai\s+)?automations?\s+for\b|\bautomate\s+(?:your|first[- ]stage|lead|customer|intake|follow[- ]?ups?|booking|scheduling|calls?|reviews?|outreach|operations?)\b|\bintegrate\s+ai\b|\bchatbots?\s+for\s+your\b|\b(?:boost|improve|increase|grow|skyrocket)\s+(?:your\s+)?(?:google\s+)?(?:rankings?|seo|search\s+rankings?|organic\s+traffic|online\s+visibility|website\s+traffic|google\s+business)\b|\b(?:first\s+page\s+of\s+google|page\s+1\s+of\s+google|top\s+of\s+google|rank\s+(?:higher|#1|number\s+one)\s+on\s+google|google\s+rankings?)\b|\b(?:backlinks?|link\s+building|guest\s+post(?:ing|s)?|off[- ]page\s+seo|on[- ]page\s+seo|local\s+seo|technical\s+seo|seo\s+(?:audit|services?|agency|package|expert|specialist|campaign|strategy|optimization)|handle\s+the\s+seo|search\s+console\s+data)\b|\b(?:web(?:site)?\s+(?:redesign|design\s+services?|development\s+services?|audit|optimization)|wordpress\s+development|shopify\s+development|app\s+development\s+services?)\b|\b(?:digital\s+marketing|social\s+media\s+(?:marketing|management)|marketing\s+(?:agency|services?|campaign|strategy)|ppc\s+(?:management|agency|campaigns?)|google\s+ads\s+(?:management|agency)|facebook\s+ads\s+(?:management|agency))\b|\b(?:lead\s+generation|qualified\s+leads?\s+for\s+your|guaranteed\s+leads?|more\s+(?:leads|clients|customers|traffic)\s+(?:for|to)\s+your|fill\s+your\s+calendar|book\s+more\s+appointments|cold\s+(?:email|outreach)\s+(?:campaigns?|services?)|appointment\s+set(?:ting|ter))\b|\b(?:virtual\s+assistants?|offshore\s+(?:team|staff|developers?|assistants?)|remote\s+staffing|bookkeeping\s+services?|merchant\s+cash\s+advance|business\s+(?:loan|loans|funding|line\s+of\s+credit)|working\s+capital\s+(?:loan|funding)|credit\s+card\s+processing\s+rates?)\b|\b(?:field\s+service\s+software|material\s+takeoffs?|quantity\s+takeoffs?|\brsmeans\b|estimating\s+(?:services?|capacity))\b|\b(?:crypto\s+trading|forex\s+signals?|bitcoin\s+investment|adaptive\s+npcs?|online\s+casino|betting\s+(?:tips|app|site))\b/i;

const SOFT_PITCH_RE = /\b(?:telegram|whatsapp\s+(?:me|us|group)|rank\s+#?1|free\s+(?:seo\s+)?audit|guaranteed\s+leads?|skyrocket\s+your|domain\s+authority|crypto|bitcoin|forex)\b/i;
const URL_RE = /https?:\/\/[^\s<>'"]+/gi;
const SHORTENER_RE = /(?:^|\s)(?:https?:\/\/)?(?:t\.me|wa\.me|bit\.ly|tinyurl\.com|rb\.gy|shorturl\.at)\//i;

const REPAIR_CUE_RE = /leak|drywall|paint|door|window|faucet|toilet|sink|shower|tile|fence|shelv|roof|gutter|ceiling|floor|cabinet|deck|plumb|electric|outlet|light|fan|handyman|water\s+heater|pressure\s+wash|screen|lanai|vanity|mount|assemble|caulk|grout|siding|soffit|hinge|lock|trim|baseboard|patio|garage|blind|curtain|mirror|sheetrock|porch|\b(?:fuga|gotera|baño|bano|cocina|puerta|ventana|grifo|llave|inodoro|ducha|regadera|pared|techo|piso|azulejo|cer[aá]mica|cerca|valla|pintar|pintura|reparar|reparaci[oó]n|arreglar|instalar|instalaci[oó]n|cambiar|reemplazar|plomer[ií]a|electricidad|enchufe|ventilador|gabinete|armario|presupuesto|cotizaci[oó]n|estimado|manitas|mantenimiento|yeso|calentador|mosquitero|canaleta|lavado\s+a\s+presi[oó]n)\b/i;

const EMAIL_RE = /^[^\s@,;<>]+@[^\s@,;<>]+\.[A-Za-z]{2,}$/;

// ---------------------------------------------------------------------------
// Utility Helpers
// ---------------------------------------------------------------------------

function createFieldMap() {
  return Object.create(null);
}

function parseCsvSet(value) {
  return new Set(
    String(value || "")
      .split(",")
      .map((s) => s.trim())
      .filter(Boolean)
  );
}

function logEvent(level, payload) {
  const line = JSON.stringify({ ts: new Date().toISOString(), ...payload });
  if (level === "error") console.error(line);
  else console.log(line);
}

async function hashIpPrefix(ip) {
  if (!ip) return "ip_missing";
  const digest = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(ip));
  const hex = [...new Uint8Array(digest)]
    .slice(0, 6)
    .map((b) => b.toString(16).padStart(2, "0"))
    .join("");
  return `ip_${hex}`;
}

function stripCrlf(value) {
  return String(value || "").replace(/[\r\n\u0000-\u001f]+/g, " ").trim();
}

function sanitizeFilename(name) {
  const base = String(name || "attachment").split(/[/\\]/).pop() || "attachment";
  return base.replace(/[^A-Za-z0-9._-]/g, "_").slice(0, 80) || "attachment";
}

function escapeHtml(s) {
  return String(s || "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
}

function isSafeHttpsUrl(candidate) {
  if (!candidate) return false;
  try {
    const parsed = new URL(candidate);
    return parsed.protocol === "https:";
  } catch {
    return false;
  }
}

export function safeRedirectUrl(candidate, allowedOrigins, fallback = "") {
  if (!candidate) return fallback;
  try {
    const parsed = new URL(candidate);
    if (parsed.protocol !== "https:") return fallback;
    if (!allowedOrigins.has(parsed.origin)) return fallback;
    return parsed.toString();
  } catch {
    return fallback;
  }
}

function corsHeaders(origin, allowedOrigins) {
  const headers = {
    Vary: "Origin",
    "Cache-Control": "no-store",
    "X-Content-Type-Options": "nosniff",
  };
  if (origin && allowedOrigins.has(origin)) {
    headers["Access-Control-Allow-Origin"] = origin;
    headers["Access-Control-Allow-Methods"] = "GET, POST, OPTIONS";
    headers["Access-Control-Allow-Headers"] = "Content-Type, Accept, X-Requested-With";
    headers["Access-Control-Max-Age"] = "600";
  }
  return headers;
}

function wantsJson(request) {
  const accept = (request.headers.get("Accept") || "").toLowerCase();
  const xrw = (request.headers.get("X-Requested-With") || "").toLowerCase();
  return accept.includes("application/json") || xrw === "fetch" || xrw === "xmlhttprequest";
}

function errorResponse(request, status, code, message, { supportPhone, contactUrl }, headers) {
  if (wantsJson(request)) {
    return new Response(JSON.stringify({ ok: false, code, error: message }), {
      status,
      headers: { ...headers, "Content-Type": "application/json; charset=utf-8" },
    });
  }
  const safeMsg = escapeHtml(message);
  const phoneLine = supportPhone
    ? `<p>Please go back and try again, or contact us at <strong>${escapeHtml(supportPhone)}</strong>.</p>`
    : `<p>Please go back and try again.</p>`;
  const backLink = contactUrl
    ? `<a class="btn" href="${escapeHtml(contactUrl)}">Back to contact form</a>`
    : "";
  const html = `<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width,initial-scale=1">
  <title>Submission could not be completed</title>
  <style>
    body{font-family:system-ui,-apple-system,sans-serif;background:#f8fafc;color:#111827;padding:2rem;line-height:1.5}
    main{max-width:34rem;margin:3rem auto;background:#fff;padding:2rem;border-radius:12px;border:1px solid #e5e7eb}
    a.btn{display:inline-block;margin-top:1rem;padding:.75rem 1.25rem;background:#1d4ed8;color:#fff;text-decoration:none;border-radius:8px;font-weight:600}
  </style>
</head>
<body>
  <main>
    <h1>We couldn&rsquo;t send that just yet</h1>
    <p>${safeMsg}</p>
    ${phoneLine}
    ${backLink}
  </main>
</body>
</html>`;
  return new Response(html, {
    status,
    headers: { ...headers, "Content-Type": "text/html; charset=utf-8" },
  });
}

function successResponse(request, redirectUrl, requestId, headers) {
  if (wantsJson(request)) {
    const body = { ok: true, id: requestId };
    if (redirectUrl) body.redirect = redirectUrl;
    return new Response(JSON.stringify(body), {
      status: 200,
      headers: { ...headers, "Content-Type": "application/json; charset=utf-8" },
    });
  }
  if (redirectUrl) {
    return new Response(null, {
      status: 303,
      headers: { ...headers, Location: redirectUrl },
    });
  }
  const html = `<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width,initial-scale=1">
  <title>Thank you</title>
  <style>
    body{font-family:system-ui,-apple-system,sans-serif;background:#f8fafc;color:#111827;padding:2rem;line-height:1.5}
    main{max-width:34rem;margin:3rem auto;background:#fff;padding:2rem;border-radius:12px;border:1px solid #e5e7eb}
  </style>
</head>
<body>
  <main>
    <h1>Thank you</h1>
    <p>Your message has been received.</p>
  </main>
</body>
</html>`;
  return new Response(html, {
    status: 200,
    headers: { ...headers, "Content-Type": "text/html; charset=utf-8" },
  });
}

function makeHttpError(message, code, status) {
  return Object.assign(new Error(message), { code, status });
}

// ---------------------------------------------------------------------------
// Streaming Body Cap (Anti-OOM — never buffer unbounded bodies)
// ---------------------------------------------------------------------------

async function readBodyWithCap(request, maxBytes) {
  const cl = request.headers.get("Content-Length");
  if (cl) {
    const parsed = Number(cl);
    if (Number.isFinite(parsed) && parsed > maxBytes) {
      throw makeHttpError("Request payload too large.", "payload_too_large", 413);
    }
  }
  if (!request.body) return new Uint8Array(0);
  const reader = request.body.getReader();
  const chunks = [];
  let total = 0;
  try {
    while (true) {
      const { done, value } = await reader.read();
      if (done) break;
      total += value.byteLength;
      if (total > maxBytes) {
        await reader.cancel();
        throw makeHttpError("Request payload too large.", "payload_too_large", 413);
      }
      chunks.push(value);
    }
  } finally {
    reader.releaseLock();
  }
  const out = new Uint8Array(total);
  let offset = 0;
  for (const chunk of chunks) {
    out.set(chunk, offset);
    offset += chunk.byteLength;
  }
  return out;
}

// ---------------------------------------------------------------------------
// Attachment Magic-Byte Verification
// ---------------------------------------------------------------------------

export function matchesMagicBytes(bytes, mime) {
  if (!(bytes instanceof Uint8Array)) return false;
  if (mime === "image/jpeg") {
    return bytes.length >= 3 && bytes[0] === 0xff && bytes[1] === 0xd8 && bytes[2] === 0xff;
  }
  if (mime === "image/png") {
    return (
      bytes.length >= 8 &&
      bytes[0] === 0x89 &&
      bytes[1] === 0x50 &&
      bytes[2] === 0x4e &&
      bytes[3] === 0x47 &&
      bytes[4] === 0x0d &&
      bytes[5] === 0x0a &&
      bytes[6] === 0x1a &&
      bytes[7] === 0x0a
    );
  }
  if (mime === "image/webp") {
    return (
      bytes.length >= 12 &&
      bytes[0] === 0x52 &&
      bytes[1] === 0x49 &&
      bytes[2] === 0x46 &&
      bytes[3] === 0x46 &&
      bytes[8] === 0x57 &&
      bytes[9] === 0x45 &&
      bytes[10] === 0x42 &&
      bytes[11] === 0x50
    );
  }
  if (mime === "image/heic" || mime === "image/heif") {
    return (
      bytes.length >= 12 &&
      bytes[4] === 0x66 &&
      bytes[5] === 0x74 &&
      bytes[6] === 0x79 &&
      bytes[7] === 0x70
    );
  }
  if (mime === "application/pdf") {
    return (
      bytes.length >= 5 &&
      bytes[0] === 0x25 &&
      bytes[1] === 0x50 &&
      bytes[2] === 0x44 &&
      bytes[3] === 0x46 &&
      bytes[4] === 0x2d
    );
  }
  return false;
}

function uint8ToBase64(bytes) {
  const CHUNK = 0x8000;
  let binary = "";
  for (let i = 0; i < bytes.length; i += CHUNK) {
    binary += String.fromCharCode(...bytes.subarray(i, i + CHUNK));
  }
  return btoa(binary);
}

// ---------------------------------------------------------------------------
// HMAC-SHA256 Helpers (Web Crypto — constant-time verify)
// ---------------------------------------------------------------------------

async function hmacKey(secret) {
  return crypto.subtle.importKey(
    "raw",
    new TextEncoder().encode(secret),
    { name: "HMAC", hash: "SHA-256" },
    false,
    ["sign", "verify"]
  );
}

async function hmacSha256Hex(payload, secret) {
  const key = await hmacKey(secret);
  const sig = new Uint8Array(await crypto.subtle.sign("HMAC", key, new TextEncoder().encode(payload)));
  return [...sig].map((b) => b.toString(16).padStart(2, "0")).join("");
}

export async function signTimestamp(tsStr, secret) {
  return hmacSha256Hex(tsStr, secret);
}

export async function verifyTimestampSig(tsStr, sigHex, secret) {
  if (!secret || !/^\d{10,16}$/.test(tsStr) || !/^[0-9a-f]{64}$/i.test(sigHex)) {
    return false;
  }
  const key = await hmacKey(secret);
  const sigBytes = new Uint8Array(sigHex.match(/.{2}/g).map((h) => parseInt(h, 16)));
  return crypto.subtle.verify("HMAC", key, sigBytes, new TextEncoder().encode(tsStr));
}

// ---------------------------------------------------------------------------
// Request Parsing (`multipart/form-data`, `urlencoded`, `json`)
// ---------------------------------------------------------------------------

function appendField(fields, rawKey, rawVal) {
  const k = String(rawKey).trim().slice(0, 64);
  if (!k || FORBIDDEN_KEYS.has(k)) return;
  const cleanVal = String(rawVal).replaceAll("\u0000", "").trim().slice(0, MAX_FIELD_LEN);
  fields[k] = fields[k] ? `${fields[k]}, ${cleanVal}`.slice(0, MAX_FIELD_LEN) : cleanVal;
}

async function parseSubmission(request) {
  const ct = (request.headers.get("Content-Type") || "").toLowerCase();
  const fields = createFieldMap();
  const attachments = [];

  if (ct.includes("multipart/form-data")) {
    const raw = await readBodyWithCap(request, MAX_MULTIPART_BODY_BYTES);
    const replayReq = new Request(request.url, {
      method: "POST",
      headers: { "Content-Type": request.headers.get("Content-Type") },
      body: raw,
    });
    let formData;
    try {
      formData = await replayReq.formData();
    } catch {
      throw makeHttpError("Invalid multipart form body.", "invalid_multipart", 400);
    }
    let totalFileBytes = 0;

    for (const [key, value] of formData.entries()) {
      const k = String(key).trim().slice(0, 64);
      if (!k || FORBIDDEN_KEYS.has(k)) continue;

      if (typeof value === "string") {
        appendField(fields, k, value);
        continue;
      }

      if (value && typeof value.arrayBuffer === "function" && value.size > 0) {
        if (!ALLOWED_FILE_FIELDS.has(k)) {
          throw makeHttpError("Unexpected file upload field.", "bad_file_field", 415);
        }
        if (attachments.length >= MAX_FILES) {
          throw makeHttpError(`Please attach at most ${MAX_FILES} files.`, "too_many_files", 413);
        }
        if (value.size > MAX_FILE_BYTES) {
          throw makeHttpError("Each attached file must be under 8 MB.", "file_too_large", 413);
        }
        totalFileBytes += value.size;
        if (totalFileBytes > MAX_TOTAL_FILE_BYTES) {
          throw makeHttpError("Combined attachments must be under 18 MB.", "total_files_too_large", 413);
        }
        const mime = (value.type || "").split(";")[0].trim().toLowerCase();
        if (!ALLOWED_MIME_TYPES.has(mime)) {
          throw makeHttpError(
            "Only JPG, PNG, WebP, HEIC images or PDF files are allowed.",
            "unsupported_file_type",
            415
          );
        }
        const bytes = new Uint8Array(await value.arrayBuffer());
        if (!matchesMagicBytes(bytes, mime)) {
          throw makeHttpError(
            "Uploaded file contents do not match its file type.",
            "invalid_file_signature",
            415
          );
        }
        attachments.push({
          field: k,
          filename: sanitizeFilename(value.name),
          mime,
          bytes,
        });
      }
    }
    return { fields, attachments };
  }

  if (ct.includes("application/json")) {
    const raw = await readBodyWithCap(request, MAX_TEXT_BODY_BYTES);
    let obj;
    try {
      obj = JSON.parse(new TextDecoder().decode(raw));
    } catch {
      throw makeHttpError("Invalid JSON request body.", "invalid_json", 400);
    }
    if (!obj || typeof obj !== "object" || Array.isArray(obj)) {
      throw makeHttpError("JSON body must be an object.", "invalid_json", 400);
    }
    for (const [k, v] of Object.entries(obj)) {
      if (typeof v === "string" || typeof v === "number" || typeof v === "boolean") {
        appendField(fields, k, String(v));
      }
    }
    return { fields, attachments };
  }

  if (ct.includes("application/x-www-form-urlencoded")) {
    const raw = await readBodyWithCap(request, MAX_TEXT_BODY_BYTES);
    const params = new URLSearchParams(new TextDecoder().decode(raw));
    for (const [k, v] of params.entries()) {
      appendField(fields, k, v);
    }
    return { fields, attachments };
  }

  throw makeHttpError("Unsupported form encoding.", "unsupported_media_type", 415);
}

// ---------------------------------------------------------------------------
// Weighted Multi-Signal Spam Scorer
// ---------------------------------------------------------------------------

function normalizePhone(raw) {
  const value = String(raw || "").trim();
  if (!value) return { digits: "", validChars: true, botMacro: false, us10: false, fake: false };
  if (BOT_MACRO_PHONE_RE.test(value)) {
    return { digits: "", validChars: false, botMacro: true, us10: false, fake: false };
  }
  const validChars = VALID_PHONE_CHARS_RE.test(value);
  let digits = value.replace(/\D/g, "");
  if (digits.length === 11 && digits.startsWith("1")) digits = digits.slice(1);
  const us10 = digits.length === 10;
  const fake =
    us10 &&
    (/^(\d)\1{9}$/.test(digits) ||
      digits === "1234567890" ||
      digits.endsWith("5551212") ||
      digits.startsWith("000"));
  return { digits, validChars, botMacro: false, us10, fake };
}

export async function scoreSubmission(fields, env = {}, nowMs = Date.now()) {
  let score = 0;
  const reasons = [];
  let hardDrop = false;

  // 1. Honeypots -> instant silent DROP
  for (const hp of HONEYPOT_FIELDS) {
    if (fields[hp]) {
      return { score: 100, verdict: "drop", reasons: [`honeypot:${hp}`] };
    }
  }

  const name = fields.name || "";
  const message = fields.message || fields.description || fields.details || "";
  const phoneRaw = fields.phone || "";
  const email = fields.email || "";
  const combined = `${name} ${fields.business_name || ""} ${fields.address || ""} ${message}`;

  // 2. Hard security / bot signatures -> instant silent DROP
  if (INJECTION_RE.test(combined)) {
    return { score: 100, verdict: "drop", reasons: ["injection"] };
  }
  if (BOT_MARKUP_RE.test(combined)) {
    return { score: 100, verdict: "drop", reasons: ["bot_markup"] };
  }

  const phone = normalizePhone(phoneRaw);
  if (phone.botMacro) {
    return { score: 100, verdict: "drop", reasons: ["phone_bot_macro"] };
  }

  // 3. Non-Latin script detection (Spanish / Western European Latin explicitly allowed)
  const nonLatinMatches = combined.match(NON_LATIN_RE) || [];
  if (nonLatinMatches.length >= 3) {
    score += 95;
    reasons.push("non_latin_script");
    hardDrop = true;
  } else if (nonLatinMatches.length > 0) {
    const latinCount = (combined.match(LATIN_LETTER_RE) || []).length;
    if (nonLatinMatches.length >= latinCount) {
      score += 95;
      reasons.push("non_latin_dominant");
      hardDrop = true;
    } else {
      score += 40;
      reasons.push("non_latin_minor");
    }
  }

  // 4. Content spam signatures
  if (SPUN_ESSAY_RE.test(combined)) {
    score += 90;
    reasons.push("spun_essay");
    hardDrop = true;
  }
  if (HARD_SOLICITATION_RE.test(combined)) {
    score += 75;
    reasons.push("hard_solicitation");
  }
  if (SOFT_PITCH_RE.test(combined)) {
    score += 40;
    reasons.push("soft_pitch");
  }

  // 5. URL count weighting (1 legit link allowed if rest is clean)
  const urls = combined.match(URL_RE) || [];
  if (urls.length >= 3) {
    score += 90;
    reasons.push("urls_3plus");
  } else if (urls.length === 2) {
    score += 55;
    reasons.push("urls_2");
  } else if (urls.length === 1) {
    score += 20;
    reasons.push("urls_1");
  }
  if (SHORTENER_RE.test(combined)) {
    score += 60;
    reasons.push("url_shortener");
  }

  // 6. Contact & name hygiene
  const usableEmail = EMAIL_RE.test(email);
  if (phoneRaw && (!phone.validChars || !phone.us10)) {
    score += 35;
    reasons.push("phone_anomaly");
  }
  if (phone.fake) {
    score += 45;
    reasons.push("phone_fake");
  }
  if (!phone.us10 && !usableEmail) {
    score += 40;
    reasons.push("no_usable_contact");
  }
  if (
    name &&
    (/^\d+$/.test(name) ||
      name.length > 80 ||
      (message && name.toLowerCase() === message.toLowerCase()))
  ) {
    score += 35;
    reasons.push("name_anomaly");
  }

  // 7. Fill-time check (optional HMAC verification when FORM_TOKEN_SECRET is bound)
  const tsRaw = fields._kg_ts || "";
  const tsSig = fields._kg_ts_sig || "";
  if (tsRaw) {
    const tsNum = Number(tsRaw);
    if (env.FORM_TOKEN_SECRET) {
      const sigOk = await verifyTimestampSig(tsRaw, tsSig, env.FORM_TOKEN_SECRET);
      if (!sigOk) {
        score += 40;
        reasons.push("ts_sig_invalid");
      }
    }
    if (!Number.isFinite(tsNum)) {
      score += 15;
      reasons.push("ts_nan");
    } else {
      const elapsed = nowMs - tsNum;
      if (elapsed >= 0 && elapsed < MIN_FILL_MS) {
        score += 45;
        reasons.push("too_fast");
      } else if (elapsed > MAX_FILL_MS || elapsed < -60_000) {
        score += 10;
        reasons.push("ts_stale");
      }
    }
  } else {
    score += 15;
    reasons.push("ts_missing");
  }

  // 8. Protective offsets for genuine repair leads (never overrides hard-DROP triggers)
  if (!hardDrop) {
    if (REPAIR_CUE_RE.test(combined)) {
      score -= 35;
      reasons.push("repair_cue_offset");
    }
    if (phone.us10 && !phone.fake && phone.validChars) {
      score -= 10;
      reasons.push("valid_us_phone_offset");
    }
  }

  score = Math.max(0, score);
  const verdict = score >= 90 ? "drop" : score >= 50 ? "review" : "pass";
  return { score, verdict, reasons };
}

// ---------------------------------------------------------------------------
// Canonical Turnstile Server-Side Siteverify (Fail Closed)
// ---------------------------------------------------------------------------

export async function verifyTurnstile({
  token,
  secret,
  remoteIp,
  expectedActions,
  expectedHostnames,
  fetchImpl = fetch,
}) {
  if (!secret || typeof token !== "string" || token.length === 0 || token.length > MAX_TOKEN_LEN) {
    return { ok: false, codes: ["missing-or-invalid-input"] };
  }
  if (expectedHostnames.size === 0 || expectedActions.size === 0) {
    return { ok: false, codes: ["misconfigured-allowlist"] };
  }

  const idempotencyKey = crypto.randomUUID();
  const body = new URLSearchParams({
    secret,
    response: token,
    idempotency_key: idempotencyKey,
  });
  if (remoteIp) body.set("remoteip", remoteIp);

  let result = null;
  for (let attempt = 0; attempt < 2; attempt += 1) {
    try {
      const resp = await fetchImpl(SITEVERIFY_URL, {
        method: "POST",
        headers: { "Content-Type": "application/x-www-form-urlencoded" },
        body,
        signal: AbortSignal.timeout(10_000),
      });
      if (!resp.ok) {
        if (attempt === 0 && resp.status >= 500) continue;
        return { ok: false, codes: [`http-${resp.status}`] };
      }
      result = await resp.json();
      break;
    } catch {
      if (attempt === 0) continue;
      return { ok: false, codes: ["siteverify-network-or-json-error"] };
    }
  }

  if (!result || result.success !== true) {
    const codes = Array.isArray(result && result["error-codes"])
      ? result["error-codes"]
      : ["verify-failed"];
    return { ok: false, codes };
  }
  if (!expectedActions.has(String(result.action || ""))) {
    return { ok: false, codes: ["action-mismatch"] };
  }
  if (!expectedHostnames.has(String(result.hostname || ""))) {
    return { ok: false, codes: ["hostname-mismatch"] };
  }
  return { ok: true, codes: [] };
}

// ---------------------------------------------------------------------------
// Dispatch-Compatible Email Formatting (`formspree_leads.py`)
// ---------------------------------------------------------------------------

function neutralizeParserDelimiters(value) {
  return String(value || "")
    .replace(/\r\n/g, "\n")
    .replace(/^\s*---+\s*$/gm, "- - -")
    .replace(/\bSubmitted (\d{1,2}:\d{2})/gi, "Sent $1");
}

export function formatDispatchCompatibleEmail({ fields, spam, attachments, requestId }) {
  const lines = [];
  const seen = new Set();
  for (const key of ORDERED_LEAD_FIELDS) {
    if (fields[key]) {
      const safeVal =
        key === "message"
          ? neutralizeParserDelimiters(fields[key])
          : stripCrlf(neutralizeParserDelimiters(fields[key]));
      lines.push(`${key}: ${safeVal}`);
      seen.add(key);
    }
  }
  for (const [key, val] of Object.entries(fields)) {
    if (seen.has(key) || INTERNAL_FIELDS.has(key) || key.startsWith("_") || !val) continue;
    lines.push(`${stripCrlf(key)}: ${stripCrlf(neutralizeParserDelimiters(val))}`);
  }
  if (attachments.length > 0) {
    lines.push(
      `attachments_list: ${attachments
        .map((a) => `${a.filename} (${Math.round(a.bytes.byteLength / 1024)} KB)`)
        .join(", ")}`
    );
  }

  const tsEt = new Date().toLocaleString("en-US", {
    timeZone: "America/New_York",
    hour: "numeric",
    minute: "2-digit",
    hour12: true,
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
  });

  const text = [
    "New form submission via kg-contact-turnstile (Formspree-compatible format)",
    "",
    "Here's what they had to say:",
    "",
    ...lines,
    "",
    "---",
    `Submitted ${tsEt} ET`,
    `Relay: kg-contact-turnstile | Request: ${requestId} | Score: ${spam.score} (${spam.verdict}) | Turnstile: ok | Attachments: ${attachments.length}`,
  ].join("\n");

  const rawSubject = fields._subject || `Knight Group Website Inquiry - ${fields.name || "Visitor"}`;
  const cleanSubject = stripCrlf(rawSubject).slice(0, 140);
  const subjectPrefix = spam.verdict === "review" ? `[REVIEW score=${spam.score}] ` : "";
  const subject = `${subjectPrefix}New form submission: ${cleanSubject}`.slice(0, 200);

  const html = `<pre style="font-family:ui-monospace,Consolas,monospace;white-space:pre-wrap;line-height:1.45">${escapeHtml(text)}</pre>`;
  const replyTo = EMAIL_RE.test(fields.email || "") ? stripCrlf(fields.email) : undefined;

  return { subject, text, html, replyTo };
}

// ---------------------------------------------------------------------------
// Mail & Webhook Relay Adapters (ALL destinations & secrets from `env` ONLY)
// ---------------------------------------------------------------------------

async function sendViaWebhook({ env, fields, mail, attachments, spam, requestId }) {
  const webhookUrl = stripCrlf(env.WEBHOOK_URL);
  if (!isSafeHttpsUrl(webhookUrl)) {
    throw makeHttpError("Webhook relay endpoint not configured.", "relay_unconfigured", 503);
  }

  const sanitizedFields = createFieldMap();
  for (const [k, v] of Object.entries(fields)) {
    if (INTERNAL_FIELDS.has(k) || k.startsWith("_") || !v) continue;
    sanitizedFields[k] = v;
  }

  const bodyText = JSON.stringify({
    requestId,
    submittedAt: new Date().toISOString(),
    spam: {
      score: spam.score,
      verdict: spam.verdict,
      reasons: spam.reasons,
    },
    mail: {
      subject: mail.subject,
      text: mail.text,
      replyTo: mail.replyTo || null,
    },
    fields: sanitizedFields,
    attachments: attachments.map((a) => ({
      field: a.field,
      filename: a.filename,
      mime: a.mime,
      sizeBytes: a.bytes.byteLength,
      contentBase64: uint8ToBase64(a.bytes),
    })),
  });

  const headers = {
    "Content-Type": "application/json; charset=utf-8",
    "Idempotency-Key": requestId,
    "X-KG-Request-Id": requestId,
    "X-KG-Spam-Verdict": spam.verdict,
    "X-KG-Spam-Score": String(spam.score),
  };
  if (env.WEBHOOK_AUTH_TOKEN) {
    headers.Authorization = `Bearer ${env.WEBHOOK_AUTH_TOKEN}`;
  }
  if (env.WEBHOOK_HMAC_SECRET) {
    const sigHex = await hmacSha256Hex(bodyText, env.WEBHOOK_HMAC_SECRET);
    headers["X-KG-Signature-256"] = `sha256=${sigHex}`;
  }

  const resp = await fetch(webhookUrl, {
    method: "POST",
    headers,
    body: bodyText,
    signal: AbortSignal.timeout(15_000),
  });
  if (!resp.ok) {
    throw makeHttpError("Upstream webhook delivery failed.", `webhook_${resp.status}`, 502);
  }
}

async function sendViaResend({ env, mail, attachments, spam, requestId }) {
  const apiKey = env.RESEND_API_KEY;
  const recipient = stripCrlf(env.RECIPIENT_EMAIL);
  const senderEmail = stripCrlf(env.SENDER_EMAIL);
  const senderName = stripCrlf(env.SENDER_NAME || "Knight Group Website");

  if (!apiKey || !EMAIL_RE.test(recipient) || !EMAIL_RE.test(senderEmail)) {
    throw makeHttpError("Email relay bindings not configured.", "relay_unconfigured", 503);
  }

  const payload = {
    from: `${senderName} <${senderEmail}>`,
    to: [recipient],
    subject: mail.subject,
    text: mail.text,
    html: mail.html,
    headers: {
      "X-KG-Request-Id": requestId,
      "X-KG-Spam-Verdict": spam.verdict,
      "X-KG-Spam-Score": String(spam.score),
    },
  };
  if (mail.replyTo) payload.reply_to = mail.replyTo;
  if (attachments.length > 0) {
    payload.attachments = attachments.map((a) => ({
      filename: a.filename,
      content: uint8ToBase64(a.bytes),
    }));
  }

  const resp = await fetch(RESEND_API_URL, {
    method: "POST",
    headers: {
      Authorization: `Bearer ${apiKey}`,
      "Content-Type": "application/json",
      "Idempotency-Key": requestId,
    },
    body: JSON.stringify(payload),
    signal: AbortSignal.timeout(15_000),
  });
  if (!resp.ok) {
    throw makeHttpError("Upstream email delivery failed.", `resend_${resp.status}`, 502);
  }
}

async function sendViaCloudflareEmail({ env, mail, attachments, spam, requestId }) {
  const recipient = stripCrlf(env.RECIPIENT_EMAIL);
  const senderEmail = stripCrlf(env.SENDER_EMAIL);
  const senderName = stripCrlf(env.SENDER_NAME || "Knight Group Website");

  if (
    !env.EMAIL ||
    typeof env.EMAIL.send !== "function" ||
    !EMAIL_RE.test(recipient) ||
    !EMAIL_RE.test(senderEmail)
  ) {
    throw makeHttpError("Cloudflare send_email binding not configured.", "relay_unconfigured", 503);
  }

  const message = {
    from: {
      email: senderEmail,
      name: senderName,
    },
    to: recipient,
    subject: mail.subject,
    text: mail.text,
    html: mail.html,
    headers: {
      "X-KG-Request-Id": requestId,
      "X-KG-Spam-Verdict": spam.verdict,
      "X-KG-Spam-Score": String(spam.score),
    },
  };
  if (mail.replyTo) message.replyTo = mail.replyTo;
  if (attachments.length > 0) {
    message.attachments = attachments.map((a) => ({
      filename: a.filename,
      type: a.mime,
      content: uint8ToBase64(a.bytes),
      disposition: "attachment",
    }));
  }
  await env.EMAIL.send(message);
}

async function sendViaFormspreeProxy({ env, fields, spam }) {
  const endpoint = stripCrlf(env.FORMSPREE_ENDPOINT);
  if (!isSafeHttpsUrl(endpoint)) {
    throw makeHttpError("Formspree proxy endpoint not configured.", "relay_unconfigured", 503);
  }

  const body = new URLSearchParams();
  for (const [k, v] of Object.entries(fields)) {
    if (INTERNAL_FIELDS.has(k) || !v) continue;
    body.set(k, v);
  }
  if (fields._subject) {
    const prefix = spam.verdict === "review" ? `[REVIEW score=${spam.score}] ` : "";
    body.set("_subject", `${prefix}${stripCrlf(fields._subject)}`);
  }
  body.set("_kg_spam_score", String(spam.score));
  body.set("_kg_spam_verdict", spam.verdict);

  const resp = await fetch(endpoint, {
    method: "POST",
    headers: {
      "Content-Type": "application/x-www-form-urlencoded",
      Accept: "application/json",
    },
    body,
    signal: AbortSignal.timeout(12_000),
  });
  if (!resp.ok) {
    throw makeHttpError("Upstream form relay failed.", `formspree_${resp.status}`, 502);
  }
}

// ---------------------------------------------------------------------------
// Main Worker Entrypoint
// ---------------------------------------------------------------------------

export default {
  async fetch(request, env = {}) {
    const requestId = crypto.randomUUID();
    const url = new URL(request.url);
    const origin = request.headers.get("Origin") || "";
    const allowedOrigins = parseCsvSet(env.ALLOWED_ORIGINS);
    const expectedHostnames = parseCsvSet(env.TURNSTILE_HOSTNAMES);
    const expectedActions = parseCsvSet(env.TURNSTILE_ACTIONS);
    const thankYouFallback = safeRedirectUrl(env.THANK_YOU_URL, allowedOrigins, "");
    const contactUrl = safeRedirectUrl(env.CONTACT_URL, allowedOrigins, "");
    const supportPhone = stripCrlf(env.SUPPORT_PHONE);
    const errMeta = { supportPhone, contactUrl };
    const baseHeaders = corsHeaders(origin, allowedOrigins);

    try {
      if (request.method === "OPTIONS") {
        return new Response(null, { status: 204, headers: baseHeaders });
      }

      if (request.method === "GET") {
        if (url.pathname === "/ts") {
          if (origin && !allowedOrigins.has(origin)) {
            return new Response("Forbidden", { status: 403, headers: baseHeaders });
          }
          const ts = String(Date.now());
          const sig = env.FORM_TOKEN_SECRET ? await signTimestamp(ts, env.FORM_TOKEN_SECRET) : "";
          return new Response(JSON.stringify({ ts, sig }), {
            status: 200,
            headers: { ...baseHeaders, "Content-Type": "application/json; charset=utf-8" },
          });
        }
        return new Response(
          JSON.stringify({
            ok: true,
            service: "kg-contact-turnstile",
            mode: String(env.MAIL_MODE || "unconfigured").toLowerCase(),
          }),
          {
            status: 200,
            headers: { ...baseHeaders, "Content-Type": "application/json; charset=utf-8" },
          }
        );
      }

      if (request.method !== "POST") {
        return errorResponse(request, 405, "method_not_allowed", "Method not allowed.", errMeta, baseHeaders);
      }

      // 1. Origin allowlist (fail closed against cross-site forged POSTs and missing config)
      if (allowedOrigins.size === 0 || !allowedOrigins.has(origin)) {
        logEvent("log", { event: "blocked_origin", requestId, hasOrigin: Boolean(origin) });
        return errorResponse(
          request,
          403,
          "forbidden_origin",
          "This form must be submitted from an authorized origin.",
          errMeta,
          baseHeaders
        );
      }

      const clientIp = request.headers.get("CF-Connecting-IP") || "";
      const ipHash = await hashIpPrefix(clientIp);

      // 2. Native edge rate limiting (per-IP burst + sustained)
      try {
        if (env.FORM_BURST_LIMIT && typeof env.FORM_BURST_LIMIT.limit === "function") {
          const burst = await env.FORM_BURST_LIMIT.limit({ key: ipHash });
          if (!burst.success) {
            logEvent("log", { event: "rate_limited", scope: "burst", requestId, ipHash });
            return errorResponse(
              request,
              429,
              "rate_limited",
              "Please wait a few seconds before submitting again.",
              errMeta,
              { ...baseHeaders, "Retry-After": "10" }
            );
          }
        }
        if (env.FORM_RATE_LIMIT && typeof env.FORM_RATE_LIMIT.limit === "function") {
          const sustained = await env.FORM_RATE_LIMIT.limit({ key: ipHash });
          if (!sustained.success) {
            logEvent("log", { event: "rate_limited", scope: "minute", requestId, ipHash });
            return errorResponse(
              request,
              429,
              "rate_limited",
              "Too many requests in a short time. Please wait a minute and try again.",
              errMeta,
              { ...baseHeaders, "Retry-After": "60" }
            );
          }
        }
      } catch (err) {
        logEvent("error", {
          event: "rate_limit_error",
          requestId,
          error: err instanceof Error ? err.message : String(err),
        });
      }

      // 3. Parse request with streaming byte cap + magic-byte file verification
      let parsed;
      try {
        parsed = await parseSubmission(request);
      } catch (err) {
        const status = err && err.status ? err.status : 400;
        const code = err && err.code ? err.code : "parse_error";
        logEvent("log", { event: "parse_rejected", requestId, ipHash, code, status });
        return errorResponse(
          request,
          status,
          code,
          err instanceof Error ? err.message : "Invalid form data.",
          errMeta,
          baseHeaders
        );
      }

      const { fields, attachments } = parsed;
      const redirectUrl = safeRedirectUrl(fields._next, allowedOrigins, thankYouFallback);

      // 4. Honeypot & weighted spam scoring (silent success on DROP so bots cannot probe rules)
      const spam = await scoreSubmission(fields, env);
      if (spam.verdict === "drop") {
        logEvent("log", {
          event: "spam_dropped",
          requestId,
          ipHash,
          score: spam.score,
          reasons: spam.reasons,
          formType: fields.form_type || "unknown",
        });
        return successResponse(request, redirectUrl, requestId, baseHeaders);
      }

      // 5. Canonical Turnstile Siteverify (strictly fail closed)
      const ts = await verifyTurnstile({
        token: fields["cf-turnstile-response"] || "",
        secret: env.TURNSTILE_SECRET_KEY || "",
        remoteIp: clientIp,
        expectedActions,
        expectedHostnames,
      });
      if (!ts.ok) {
        logEvent("log", {
          event: "turnstile_failed",
          requestId,
          ipHash,
          codes: ts.codes,
          score: spam.score,
        });
        return errorResponse(
          request,
          403,
          "verification_failed",
          "Security check could not be verified. Please refresh the page and complete the check again.",
          errMeta,
          baseHeaders
        );
      }

      // 6. Deliver via configured relay mode (strictly reading env bindings)
      const mode = String(env.MAIL_MODE || "").toLowerCase();
      try {
        if (mode === "webhook") {
          const mail = formatDispatchCompatibleEmail({ fields, spam, attachments, requestId });
          await sendViaWebhook({ env, fields, mail, attachments, spam, requestId });
        } else if (mode === "resend") {
          const mail = formatDispatchCompatibleEmail({ fields, spam, attachments, requestId });
          await sendViaResend({ env, mail, attachments, spam, requestId });
        } else if (mode === "cloudflare") {
          const mail = formatDispatchCompatibleEmail({ fields, spam, attachments, requestId });
          await sendViaCloudflareEmail({ env, mail, attachments, spam, requestId });
        } else if (mode === "formspree_proxy") {
          if (attachments.length > 0) {
            return errorResponse(
              request,
              415,
              "uploads_unavailable_in_proxy_mode",
              "Photo/file uploads are not enabled on this endpoint yet. Please submit without attachments.",
              errMeta,
              baseHeaders
            );
          }
          await sendViaFormspreeProxy({ env, fields, spam });
        } else {
          throw makeHttpError("Relay mode is not configured.", "bad_mail_mode", 503);
        }
      } catch (err) {
        const status = err && err.status ? err.status : 502;
        const code = err && err.code ? err.code : "delivery_failed";
        logEvent("error", { event: "delivery_failed", requestId, ipHash, mode, code, status });
        return errorResponse(
          request,
          status,
          code,
          "We could not deliver your message right now.",
          errMeta,
          baseHeaders
        );
      }

      logEvent("log", {
        event: "lead_delivered",
        requestId,
        ipHash,
        mode,
        verdict: spam.verdict,
        score: spam.score,
        reasons: spam.reasons,
        formType: fields.form_type || "unknown",
        attachmentCount: attachments.length,
      });

      return successResponse(request, redirectUrl, requestId, baseHeaders);
    } catch (err) {
      logEvent("error", {
        event: "unhandled_error",
        requestId,
        error: err instanceof Error ? err.message : String(err),
      });
      return errorResponse(request, 500, "internal_error", "Internal server error.", errMeta, baseHeaders);
    }
  },
};

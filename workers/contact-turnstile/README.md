# Knight Group Contact Turnstile Worker (`kg-contact-turnstile`)

Standalone, zero-dependency Cloudflare Worker implementing server-side Cloudflare Turnstile verification, edge rate limiting, streaming payload caps, honeypot + weighted multi-signal spam scoring, attachment magic-byte checks, and selectable email/webhook relay modes strictly driven by `env` bindings.

> **Status:** Local code and unit tests only. Zero HTML/CSS/JS files modified, zero DNS/MX changes, zero secrets written, zero live deploys performed.

## Files

- `src/index.js` — Worker entrypoint and exported unit-testable helpers (`scoreSubmission`, `verifyTurnstile`, `formatDispatchCompatibleEmail`, `matchesMagicBytes`, `safeRedirectUrl`, `signTimestamp`, `verifyTimestampSig`).
- `wrangler.jsonc` — Wrangler config (`compatibility_date: 2026-12-19`, `nodejs_compat`, `observability.enabled` + `traces.enabled`, native `ratelimits` bindings, non-secret `vars` only).
- `tests/worker.test.mjs` — Node built-in test suite (`node:test`) covering routes, CORS/Origin enforcement, rate limiting, honeypot/spam scoring (including Spanish diacritics and single product links), Turnstile Siteverify fail-closed behavior and `idempotency_key` retries, multipart magic-byte validation, all 4 relay modes, and Dispatch delimiter neutralization.

## Security Guarantees

- **Zero hardcoded secrets, PII, phone numbers, email addresses, or Formspree form IDs** anywhere in source or config.
- **Fail-closed defaults:** Missing/unauthorized `Origin`, missing `ALLOWED_ORIGINS`, missing `TURNSTILE_HOSTNAMES`/`TURNSTILE_ACTIONS`, invalid/replayed/errored Siteverify responses, and unconfigured relay bindings all reject cleanly.
- **Single-use token hygiene:** Strips `cf-turnstile-response` before forwarding in `formspree_proxy` and `webhook` modes. Do **not** enable Turnstile inside Formspree's dashboard when proxying through this Worker.
- **Streaming anti-OOM cap:** Enforces `64 KiB` max for JSON/URL-encoded bodies and `20 MiB` max for multipart bodies (`8 MiB`/file, `18 MiB` combined, max `5` files, allowlisted field names + MIME + magic-byte checks).
- **Zero-PII structured logs:** Logs hashed IP prefix (`ip_<12 hex>`), `requestId`, verdict, score, rule reasons, attachment count, and Turnstile error codes only.
- **Header & parser safety:** Strips `\r\n` control characters from headers/subjects and neutralizes `\n---\n` and `Submitted HH:MM` markers in user message bodies to preserve Dispatch parser integrity.
- **Prototype-pollution guard:** Uses `Object.create(null)` field maps and ignores `__proto__`, `constructor`, and `prototype`.

## Required `env` Bindings

### Non-Secret `vars` (in `wrangler.jsonc` or dashboard)

| Variable | Purpose |
| --- | --- |
| `MAIL_MODE` | `"webhook"`, `"resend"`, `"cloudflare"`, or `"formspree_proxy"` |
| `ALLOWED_ORIGINS` | Comma-separated exact HTTPS origins allowed for CORS and `POST` |
| `TURNSTILE_HOSTNAMES` | Comma-separated exact hostnames accepted from Siteverify (never include `localhost`/`127.0.0.1` in production) |
| `TURNSTILE_ACTIONS` | Comma-separated Turnstile widget `action` names |
| `THANK_YOU_URL` | Fallback HTTPS redirect URL (must match `ALLOWED_ORIGINS`) |
| `CONTACT_URL` | Back-link HTTPS URL shown on HTML error responses (must match `ALLOWED_ORIGINS`) |
| `SENDER_NAME` | Display name for outbound email modes |
| `SENDER_EMAIL` | Verified outbound sender address (`resend` / `cloudflare` modes) |
| `RECIPIENT_EMAIL` | Destination inbox (`resend` / `cloudflare` modes) |
| `FORMSPREE_ENDPOINT` | HTTPS Formspree endpoint (`formspree_proxy` mode only) |
| `WEBHOOK_URL` | HTTPS relay webhook URL (`webhook` mode only) |
| `SUPPORT_PHONE` | Optional public phone string rendered on HTML error pages |

### Secrets (set ONLY via `wrangler secret put`)

| Secret | Required When |
| --- | --- |
| `TURNSTILE_SECRET_KEY` | Always (for Turnstile Siteverify) |
| `RESEND_API_KEY` | `MAIL_MODE = "resend"` |
| `WEBHOOK_AUTH_TOKEN` | Optional Bearer token for `MAIL_MODE = "webhook"` |
| `WEBHOOK_HMAC_SECRET` | Optional HMAC-SHA256 signing secret (`X-KG-Signature-256`) for `MAIL_MODE = "webhook"` |
| `FORM_TOKEN_SECRET` | Optional HMAC-SHA256 secret for `GET /ts` render timestamps |

## DNS / Microsoft 365 Safety Note

Never replace root `knightgroup.com` MX records (Microsoft 365 / Microsoft Graph) with Cloudflare Email Routing MX or Resend Receiving. Use a dedicated outbound subdomain when enabling `resend` or `cloudflare` `send_email` modes. Before enabling `MAIL_MODE = "cloudflare"`, run `wrangler types` and confirm the exact `env.EMAIL.send()` attachment contract against current Cloudflare Email Service docs.

## Local Verification

```powershell
node --check src/index.js
node --test tests/worker.test.mjs
```

## Notes Before Production Cutover

1. Obtain explicit owner approval before creating Turnstile widgets, running `wrangler secret put`, deploying, changing DNS, or updating HTML form `action` URLs.
2. Verify `ratelimits` `namespace_id` values (`2001`, `2002`) do not collide with other Workers in the Cloudflare account.
3. Run `wrangler types` whenever bindings change in `wrangler.jsonc`.
4. Do not modify `KnightGroupWebsite` HTML/CSS/JS until staged canary approval.

import { createHmac, timingSafeEqual } from 'crypto';
import { env } from '@/lib/config/env';
import type { Lead } from '@/types';

/**
 * Booking link issuance is complete. Webhook signature verification
 * (below) is used by the direct Next.js Calendly webhook route and can
 * also be mirrored by the n8n Calendly trigger. Both converge on the
 * same CRM patch logic.
 */

export interface BookingLinkResult {
  url: string;
  leadId: string;
}

/**
 * Builds a Calendly link with lead info passed as URL params where the
 * event type supports prefill (name/email). Calendly's prefill query params
 * are `name` and `email`; anything else (company, score) is carried via
 * the `a1`/`a2` custom question params if the event type defines them, or simply
 * omitted — Calendly does not support arbitrary metadata in the URL itself.
 */
export function buildBookingLink(lead: Pick<Lead, 'id' | 'name' | 'email'>): BookingLinkResult {
  const base = env.NEXT_PUBLIC_CALENDLY_BOOKING_URL;
  const url = new URL(base);
  url.searchParams.set('name', lead.name);
  url.searchParams.set('email', lead.email);
  // Carries our lead id through Calendly's UTM passthrough so the webhook
  // payload can be matched back to a CRM record.
  url.searchParams.set('utm_content', lead.id);

  return { url: url.toString(), leadId: lead.id };
}

export class CalendlyError extends Error {
  constructor(message: string, public readonly cause?: unknown) {
    super(message);
    this.name = 'CalendlyError';
  }
}

/**
 * Verifies Calendly's webhook signature (same pattern as Stripe's): the
 * `calendly-webhook-signature` header is `t=<unix_seconds>,v1=<hex_hmac>`,
 * where the signed payload is `${t}.${rawBody}` HMAC-SHA256'd with the
 * subscription's signing key.
 *
 * The signing key is mandatory. Failing closed prevents unsigned requests
 * from changing CRM booking records when the deployment is misconfigured.
 * `rawBody` must be the exact, unparsed request body string.
 *
 * Returns `true` on success; throws `CalendlyError` on every failure.
 */
export function verifyCalendlyWebhookSignature(rawBody: string, signatureHeader: string | null): true {
  const signingKey = env.CALENDLY_WEBHOOK_SIGNING_KEY;
  if (!signingKey || signingKey === 'placeholder') {
    throw new CalendlyError(
      'CALENDLY_WEBHOOK_SIGNING_KEY is required; refusing to accept an unsigned webhook',
    );
  }

  if (!signatureHeader) {
    throw new CalendlyError('Missing calendly-webhook-signature header');
  }

  const parts = new Map<string, string>();
  for (const segment of signatureHeader.split(',')) {
    const separatorIndex = segment.indexOf('=');
    if (separatorIndex === -1) continue;
    parts.set(segment.slice(0, separatorIndex).trim(), segment.slice(separatorIndex + 1).trim());
  }

  const timestamp = parts.get('t');
  const signature = parts.get('v1');

  if (!timestamp || !signature) {
    throw new CalendlyError(
      'Malformed calendly-webhook-signature header (expected "t=...,v1=...")',
    );
  }

  const timestampSeconds = Number(timestamp);
  if (!Number.isFinite(timestampSeconds)) {
    throw new CalendlyError('Malformed timestamp in calendly-webhook-signature header');
  }

  const ageSeconds = Math.abs(Date.now() / 1000 - timestampSeconds);
  if (ageSeconds > 300) {
    throw new CalendlyError(
      `Webhook timestamp is too old (${Math.round(ageSeconds)}s) — possible replay attack`,
    );
  }

  const signedPayload = `${timestamp}.${rawBody}`;
  const expectedSignature = createHmac('sha256', signingKey)
    .update(signedPayload)
    .digest('hex');

  const expectedBuffer = Buffer.from(expectedSignature, 'hex');
  const providedBuffer = Buffer.from(signature, 'hex');
  if (expectedBuffer.length !== providedBuffer.length || !timingSafeEqual(expectedBuffer, providedBuffer)) {
    throw new CalendlyError('Webhook signature does not match — payload may have been tampered with');
  }

  return true;
}

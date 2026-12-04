# RelayOps — AI Lead Qualification & Appointment Booking System

Reference implementation for a lead-intake and qualification workflow. It
captures inbound leads, validates their details, asks Gemini to score and
route them, stores a CRM record, sends email notifications, and can issue a
Calendly booking link.

## Demo

A prospect submits the structured lead form → the server validates the
submission → Gemini returns a schema-validated qualification result → the
app writes the lead to Google Sheets and sends the configured lead/founder
emails. Qualified leads receive a Calendly booking link.

The optional n8n workflow is an extension point for downstream task,
nurture, review-queue and booking-status automation. Its export currently
contains placeholder integrations and is inactive by default. Those
integrations must be configured and tested in a real n8n instance before
they are described to a customer as operational.

- [Loom walkthrough script](docs/loom-script.md)
- [Architecture](docs/architecture.md)
- [n8n workflow setup and limitations](n8n/README.md)

## Implementation status

**The application code is implemented; production readiness is not yet
verified.** A successful local build or static workflow validation does not
prove that external credentials, webhooks, email delivery, or the n8n
deployment work end to end.

| Layer | Current status |
|---|---|
| Project structure, types, config | Implemented |
| Lead validation (Zod) | Implemented |
| Google Sheets CRM adapter | Implemented; requires a configured service account and live test |
| Gemini qualification | Implemented; requires a configured API key and live test |
| `/api/leads` and `/api/qualify` | Implemented; requires end-to-end verification |
| Email providers and templates | Implemented; delivery and sender-domain configuration require verification |
| Lead capture UI | Implemented |
| Calendly booking-link generation | Implemented |
| Direct Calendly webhook | Implemented; signing key is mandatory and signature handling requires live verification |
| n8n workflow export | Importable design; inactive and contains placeholder endpoints |
| Founder notifications | Implemented; delivery requires configured email credentials |

## Getting started

```bash
npm install
cp .env.example .env.local
# Fill in .env.local with development credentials.
npm run dev
```

### Required configuration for the application flow

- `GEMINI_API_KEY` — used by the qualification service.
- `GOOGLE_SHEETS_SPREADSHEET_ID`, `GOOGLE_SERVICE_ACCOUNT_EMAIL`,
  `GOOGLE_SERVICE_ACCOUNT_PRIVATE_KEY` — the service account needs Editor
  access to the spreadsheet.
- `NEXT_PUBLIC_CALENDLY_BOOKING_URL` — a valid Calendly event URL.
- `FOUNDER_NOTIFICATION_EMAIL` — destination for founder notifications.
- `GMAIL_SMTP_USER` and `GMAIL_SMTP_APP_PASSWORD` when using Gmail SMTP.

For the direct `/api/webhooks/calendly` endpoint, configure
`CALENDLY_WEBHOOK_SIGNING_KEY` with the signing key for the Calendly webhook
subscription. The endpoint fails closed with HTTP 401 if the key is missing,
the signature is missing or invalid, or the timestamp is outside the
five-minute replay window. Do not disable signature verification to make a
webhook test pass.

`N8N_WEBHOOK_URL` is optional. If configured, the application sends the
lead event to n8n. See [n8n/README.md](n8n/README.md) before importing or
activating the workflow.

## Testing

Install dependencies and run:

```bash
npm run typecheck
npm run lint
npm run build
python3 n8n/validate_workflow.py
```

These checks cover static application correctness and workflow-export
structure. They do not replace a live integration test with real test
credentials in a non-production environment.

## Tech stack

Next.js 14.2.35 · TypeScript · Tailwind CSS · React Hook Form · Zod ·
Google Gemini · Google Sheets · Calendly · n8n · Gmail SMTP · Vercel.

## Demo assets

The repository includes architecture diagrams and a walkthrough script.
Screenshots and a recorded live walkthrough should only be added after a
real test deployment has been captured. No client results, testimonials or
production metrics are claimed by this reference project.

Project documentation distinguishes implemented code from external integrations that still require configuration and live end-to-end verification. Workflow validation and successful builds do not establish that a customer deployment is operational.

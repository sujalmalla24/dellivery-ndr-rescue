# System Architecture — Dellivery NDR Rescue

## Technology Stack

- Frontend: Next.js, TypeScript, Tailwind CSS
- Backend: Python, FastAPI
- Database: Supabase PostgreSQL
- AI: Google Gemini
- Customer Channel: WhatsApp-style Web Chat
- Testing: Pytest
- Deployment: Persistent cloud backend with public web interface

## System Architecture

```mermaid
flowchart TD
    A[TMS Sandbox] --> B[TMS Integration Client]
    B --> C[NDR Agent Orchestrator]
    C <--> D[Customer Chat]
    C --> E[Language and Intent Engine]
    E --> F[Outcome Validator]
    F --> G[Idempotent Write-back]
    G --> A
    C --> H[(PostgreSQL)]
    G --> H
    H --> I[Operations Console]
    I --> J[Human Takeover]
    J --> C
```

## Core Components

### TMS Integration

- Paginated NDR synchronization.
- Webhook ingestion with polling fallback.
- Per-key rate limiting at 30 requests per minute.
- Bounded retries with exponential backoff and jitter.
- Persistent idempotency keys for write operations.
- Shipment reconciliation after ambiguous write failures.

### Conversation Agent

- Multilingual intent detection.
- English, Hindi, Hinglish and Tamil responses.
- Structured outcome extraction.
- Deterministic validation of delivery dates and pincodes.
- Customer confirmation before write-back.
- Human escalation for unsupported requests.

### Safety Layer

- PII masking before LLM requests.
- Redacted application logs.
- No refund, discount or free delivery promises.
- Persistent opt-out enforcement.
- Tenant isolation and protected API credentials.

### Database

Store shipments, conversations, messages, timeline events,
write operations, brand configurations and opt-out records.

### Operations Console

- Shipment filters and AWB search.
- Live conversation monitoring.
- Human takeover and agent pause.
- Shipment timeline.
- Contacted, resolved, rescued and resolution-time metrics.
- Estimated RTO savings and cost per rescue.

## Conversation States

NEW → CONTACTED → COLLECTING_DETAILS →
AWAITING_CONFIRMATION → WRITE_PENDING → RESOLVED

Alternative states:

- HUMAN_TAKEOVER
- NO_RESPONSE
- REFUSED
- OPTED_OUT
- WRITE_FAILED

## Evaluation API

Enabled only through EVAL_ENABLED=true.

POST /api/eval/conversations

Request:
{"awb": "string", "tms_api_key": "string"}

Response:
{"conversation_id": "string", "messages": [{"text": "string"}]}

POST /api/eval/conversations/{id}/messages

Request:
{"text": "string"}

Response:
{"messages": [{"text": "string"}]}

The response is returned only after required TMS
write-back processing has completed.

## Reliability and Testing

- Unit tests for validation and language handling.
- Integration tests for TMS endpoints.
- Fault-injection tests for lost write responses.
- Conversation evaluation using 300 supplied samples.
- No real customer PII committed to the public repository.

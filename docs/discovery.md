# Dellivery NDR Rescue — Discovery Note

## 1. Problem

Dellivery serves approximately 2,000 D2C brands.
Around 18% of COD shipments fail on their first delivery attempt.

Each shipment returned to its origin costs the brand ₹150–₹200 in freight.

The existing 40-person NDR desk manually contacts customers using spreadsheets, reaching only around 35% of them.

## 2. Primary Users

- Customers: Resolve failed deliveries through multilingual chat.
- NDR operators: Monitor conversations and handle escalations.
- Operations managers: Track rescue rates, resolution time and RTO reduction.
- TMS engineers: Maintain reliable shipment updates.

## 3. Current Workflow

Failed Delivery → NDR Event → Manual Customer Call →
Outcome Identification → TMS Update → Re-attempt or RTO.

The current process suffers from delayed customer contact, limited reach and manual errors.

## 4. Proposed Workflow

TMS NDR Event → AI Agent → Multilingual Customer Chat →
Structured Outcome → Customer Confirmation →
Idempotent TMS Write-back → Operations Dashboard.

## 5. Pilot Scope

- Webhook ingestion with polling fallback.
- English, Hindi, Hinglish and Tamil conversations.
- Delivery rescheduling.
- Address and landmark correction.
- Pincode serviceability validation.
- Eligible prepaid payment conversion.
- Refusal, abuse and STOP handling.
- One reminder followed by human escalation.
- Human takeover and shipment timeline.
- Operations metrics and evaluation hooks.

## 6. Out of Scope

- Physical courier route optimization.
- Refunds, discounts and financial guarantees.
- Direct payment processing.
- Production WhatsApp integration.
- Changes to the core TMS infrastructure.

## 7. Success Metrics

| Metric | Baseline | Target |
|---|---|---|
| RTO rate | 31% | Below 24% |
| Re-attempt success | Not provided | Above 70% |
| Median resolution time | Not provided | Under 2 hours |
| First contact time | Not provided | Within 30 minutes |
| Customer reach | 35% | Improve baseline |
| Cost per rescued shipment | Not provided | At or below ₹10 |

A rescue is counted as a successful delivery, while scheduled re-attempts are tracked separately as provisional resolutions.

## 8. Risks and Mitigations

| Risk | Mitigation |
|---|---|
| TMS failures | Bounded retries and exponential backoff |
| API rate limits | Shared per-key rate limiter |
| Duplicate reschedules | Persistent idempotency keys |
| Lost write responses | Replay same key and reconcile shipment state |
| Incorrect address | Required fields and pincode validation |
| AI hallucinations | Structured outputs and deterministic validation |
| PII exposure | Mask personal data before AI calls and logging |
| Customer refusal | Respect refusal without persuasion |
| Customer opt-out | Persist STOP status and suppress future messages |
| Dropped webhooks | Periodic reconciliation through polling |

## 9. Operational Constraints

- Maximum 30 TMS requests per minute per key.
- Re-attempts allowed today through three days ahead in IST.
- No Sunday delivery slots.
- Supported slots: morning, afternoon and evening.
- Never promise refunds, discounts or free delivery.
- Confirm customer intent before consequential shipment updates.

## 10. Pilot Validation

Evaluate the agent against the 300 supplied sample conversations.

Measure outcome accuracy, write-back correctness, duplicate prevention, language handling, safety compliance and estimated operational cost.

Validate using synthetic data before any production rollout.

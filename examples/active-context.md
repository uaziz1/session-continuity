---
name: Active Context
description: Current state of play. Updated at session close. Read first at session start.
type: project
---

## Last Updated
2026-04-06 evening

## In Flight

**API v2 Migration**
- 17 of 18 endpoints migrated to v2
- Webhooks PR approved (pending CI), billing endpoint complete with PaymentProvider interface
- Only notifications endpoint remaining; blocked on event bus refactor (next sprint)
- Streaming export shipped with chunked error recovery
- Dropped 2 deprecated webhook event types (org.seat_added/removed, zero usage in 90 days)

**Event Bus Refactor**
- Planned for next sprint (starts Tuesday)
- Adapter pattern proposed: notifications work with both old and new event bus during transition
- Design doc needed before sprint planning (doc/event-bus-adapter.md)
- Team lead aligned on pairing notifications migration with event bus work

**Performance Dashboard**
- Grafana board built, connected to staging
- Not yet deployed to production (waiting for v2 migration to stabilize)
- 3 key metrics tracked: p95 latency, error rate by endpoint, webhook delivery success rate

## Recent Decisions (last 14 days)

- [2026-04-06] PaymentProvider interface for billing (Stripe + LemonSqueezy), not if/else branching
- [2026-04-06] HMAC-SHA256 for webhook signatures with 30-day backward compat window for SHA1
- [2026-04-06] DLQ payloads encrypted with AES-256-GCM
- [2026-04-05] Streaming response for /users/export (prevents OOM on large orgs)
- [2026-04-05] Dropped deprecated webhook events (org.seat_added/removed)
- [2026-04-05] Notifications migration paired with event bus refactor (not done separately)
- [2026-04-03] v2 uses content negotiation, not URL versioning

## Blockers

- Notifications endpoint: blocked on event bus refactor (next sprint)
- Production dashboard deploy: waiting for v2 migration stability

## Open Threads

- Event bus adapter design doc: needs to be written before Tuesday sprint planning
- Webhooks PR: approved, waiting for CI to pass, then merge
- LemonSqueezy integration: adapter written but no production testing yet (no LemonSqueezy customers until Q3)

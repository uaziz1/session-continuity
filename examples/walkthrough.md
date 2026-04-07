# Walkthrough: Session Continuity in Action

This walkthrough shows how the protocol works across 3 sessions over 2 days. Two instances: a CLI on a laptop and a mobile interface on a phone. The user is migrating an API from v1 to v2.

## Session 1: Laptop, Monday afternoon

The user opens Claude Code on their laptop. It's a fresh session.

**What the AI reads at startup (Session Start Protocol):**
1. `active-context.md` - sees that 12 of 18 API endpoints have been migrated, with notes about which ones are done and which are remaining
2. `sessions/2026-04-04.md` (yesterday) - sees that the last session ended mid-way through the users endpoint group
3. User profile - knows this developer prefers explicit error handling and dislikes magic/implicit behavior

**The AI now knows:** Where the project stands, what was done yesterday, and what the user's preferences are. No re-explanation needed.

The user says: "Let's keep going with the migration."

The AI picks up from yesterday's `**Next:**` item and starts on the next endpoint group. They work for 2 hours, migrating 3 endpoints. During this time, the AI writes 2 checkpoints:

**Checkpoint 1** (after completing the first two endpoints):
```markdown
## 14:00 | CLI | API v2 Migration - Users Preferences and Notifications
Session: 9e2f7a83

- Migrated /users/preferences and /users/notifications to v2
- Found that notifications depends on legacy event bus
- Updated migration tracker: 14 of 18 complete
- **Next:** Continue with /users/export endpoint
```

**Checkpoint 2** (after completing the export endpoint with a design decision):
```markdown
## 15:30 | CLI | Users Export - Streaming Response Decision
Session: 9e2f7a83

- Migrated /users/export; switched from buffered to streaming response
- Decision: streaming prevents OOM on large orgs (v1 was buffered, caused crashes)
- 15 of 18 endpoints complete
- **Next:** Start webhooks endpoint group tomorrow
```

The user closes their laptop. No goodbye, no session close. The session just ends.

**What was saved:** Both checkpoints are in `sessions/2026-04-05.md`. The streaming decision is recorded. The exact resumption point ("start webhooks") is documented. Nothing was lost because the AI logged as it went.

## Session 2: Phone, Monday evening

The user opens their mobile Claude interface (e.g., Telegram bot) from the couch. Different instance, same project directory.

**What the AI reads at startup:**
1. `active-context.md` - same as before (hasn't been updated yet since session close didn't fire)
2. `sessions/2026-04-05.md` - **this is the key moment.** The AI sees the 2 checkpoints from the laptop session that just happened. It now knows: 15 endpoints done, streaming export decision was made, webhooks are next.

The user asks: "How's the migration looking? Did we decide anything about the export endpoint?"

The AI responds with full context, even though this is a completely different instance: "15 of 18 endpoints migrated today. We switched /users/export to streaming to avoid OOM issues on large orgs. Webhooks group is next, planned for tomorrow."

The user has a quick thought: "Actually, for webhooks, let's make sure we use HMAC-SHA256 for signatures, not SHA1."

**Checkpoint 3:**
```markdown
## 20:15 | Mobile | Webhook Signing Decision
Session: 1d5e8f2a

- Pre-decision for webhooks migration: use HMAC-SHA256 for signatures (not SHA1)
- User wants backward compat during transition
- **Next:** Apply HMAC-SHA256 decision when starting webhooks migration tomorrow
```

The user puts their phone down. Session ends without notice. The decision is already checkpointed.

## Session 3: Laptop, Tuesday morning

The user opens Claude Code on their laptop again. New day, fresh session.

**What the AI reads at startup:**
1. `active-context.md` - active context from before
2. `sessions/2026-04-06.md` (today) - empty, nothing happened yet today
3. `sessions/2026-04-05.md` (yesterday) - sees all 3 checkpoints: the migration work from the laptop, AND the webhook signing decision from the phone

**The AI now knows:** 15 endpoints done, webhooks are next, and the user decided on HMAC-SHA256 last night from their phone. Cross-instance context is fully preserved.

The user says: "Let's start on webhooks."

The AI immediately begins the webhooks migration with HMAC-SHA256 signing, without the user needing to re-state the decision. It references the decision naturally: "Starting webhooks v2. Using HMAC-SHA256 for signatures as we discussed last night, with backward compat for SHA1 during the transition."

## What made this work

1. **Continuous checkpoints** saved context even when the laptop session ended without warning (Session 1).
2. **Shared daily files** let the phone session (Session 2) see what the laptop did, and vice versa.
3. **Session start protocol** ensured every new session loaded yesterday's + today's logs, giving full cross-instance awareness.
4. **The `**Next:**` convention** gave clear resumption points. No ambiguity about where to pick up.
5. **Summaries, not verbatim.** The 3 checkpoints total ~20 lines. Reading them at session start took 2 seconds. Verbatim transcripts of the 2-hour laptop session would have been hundreds of lines.

## The alternative (without this protocol)

Session 3 would have started like this:

> User: "Let's work on the API migration."
> AI: "I'd be happy to help with an API migration. Could you tell me what you're migrating, what progress has been made, and what's next?"
> User: "We're migrating from v1 to v2. We've done 15 of 18 endpoints. Export uses streaming now. Oh, and last night I decided we should use HMAC-SHA256 for webhook signatures."
> AI: "Got it. Let me know which endpoint to start with."
> User: "Webhooks. And make sure to add backward compat for SHA1."

That's 2 minutes of re-explanation that the protocol eliminates entirely. Multiply by 10-20 sessions per day and it's 20-40 minutes of daily friction removed.

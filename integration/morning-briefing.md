# Morning Briefing Integration

How to build a morning command that reads session logs and surfaces unresolved work. This is the primary consumer of session log data.

## The Pattern

A morning briefing command (e.g., `/gm`) reads session logs from yesterday and today, extracts unresolved `**Next:**` items, and presents them as nudges alongside whatever other data sources you use (calendar, tasks, messages).

## CLAUDE.md Command Snippet

Add this to your commands directory (e.g., `.claude/commands/gm.md`):

```markdown
# Morning Briefing

## Step 1: Load Context
1. Read `active-context.md` for the current state of play
2. Read yesterday's session log from `sessions/YYYY-MM-DD.md`
3. Read today's session log (if anything ran overnight or early morning)

## Step 2: Extract Nudges
Scan all session log entries from the last 48 hours. For each entry that has a
`**Next:**` line, check if a subsequent entry addresses that work. If not, it's
an unresolved thread. Collect these as NUDGES.

Cap nudges at 5 (oldest first). If there are more than 5 unresolved threads,
show the 5 oldest and note "X more unresolved items in session logs."

## Step 3: Build Briefing
Present the briefing in this order:
1. **Schedule** - what's on the calendar today
2. **Nudges** - unresolved **Next:** items from session logs (this is the new part)
3. **Tasks** - open items from your task system
4. **Messages** - anything waiting for attention

## Step 4: Output
Write the briefing to a daily output file and present it to the user.
```

## How Nudges Work

The session log might look like this:

```markdown
## 16:00 | CLI | Auth Middleware Refactor
Session: a1b2c3d4
- Extracted JWT validation into middleware
- **Next:** Write integration tests for the new middleware (test/auth.test.ts)

## 18:00 | CLI | Webhook Retry Logic
Session: c3a9b7d4
- Implemented exponential backoff retry
- **Next:** Add dead letter queue for exhausted retries
```

The morning briefing scans these entries. Neither `**Next:**` was addressed in a subsequent checkpoint. So the briefing says:

```
NUDGES (from session logs):
- [ ] Write integration tests for auth middleware (test/auth.test.ts) [from yesterday 16:00]
- [ ] Add dead letter queue for webhook retries [from yesterday 18:00]
```

If the user had addressed the auth tests in a later checkpoint (e.g., "Wrote auth middleware tests, all passing"), that nudge would be resolved and wouldn't appear.

## Resolution Heuristic

How does the AI know if a `**Next:**` item was addressed? Simple keyword matching:

1. Extract the key action from the **Next:** line ("write integration tests", "auth middleware")
2. Scan subsequent checkpoints for mentions of those terms
3. If a later checkpoint mentions the topic with completion language ("completed", "finished", "done", "merged", "shipped"), consider it resolved
4. If no match found, it's still open

This doesn't need to be perfect. False positives (showing a nudge for something already done) are low-cost, because the user simply ignores it. False negatives (not showing a nudge for something still open) are what you want to avoid, so err on the side of surfacing.

## Aging

Nudges older than 7 days should be flagged differently:

```
NUDGES:
- [ ] Add dead letter queue for webhook retries [from yesterday]
- [ ] Write event bus adapter design doc [from 3 days ago]
- [!] Update deployment docs for v2 endpoints [from 8 days ago - aging]
```

Items aging beyond 7 days often indicate something that should either be done, explicitly deprioritized, or removed. The morning briefing surfaces this so the user can make a conscious decision.

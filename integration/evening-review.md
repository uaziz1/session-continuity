# Evening Review Integration

How to build an evening review command that closes the loop: synthesizes the day's work, updates active context, and sets carry-forward flags for tomorrow.

## The Pattern

An evening review command (e.g., `/reflect`) reads today's session log, compares it against what was planned, updates active context automatically, and asks the user two questions: what carries forward and how their energy level is.

## CLAUDE.md Command Snippet

```markdown
# Evening Review

## Step 1: Read Today's Data
1. Read today's session log from `sessions/YYYY-MM-DD.md`
2. Read today's daily plan (if you use one)
3. Read current `active-context.md`

## Step 2: Automated Sweep (no user interaction needed)
Update `active-context.md` based on today's session log:
- Add new in-flight items that appeared in today's sessions
- Update existing items with new progress or decisions
- Move resolved items out of "In Flight"
- Add new decisions to "Recent Decisions" (with today's date)
- Remove decisions older than 14 days
- Update blockers (resolved ones removed, new ones added)
- Update open threads

## Step 3: Present Summary
Show the user:
- **Sessions today:** count and topics
- **Decisions made:** list with brief context
- **Unresolved threads:** **Next:** items still open
- **Plan vs. actual:** what was planned vs. what happened (if you track plans)

## Step 4: User Input (2 questions)
1. "What's worth carrying into tomorrow?"
   → Save as carry-forward flags (used by morning briefing as priority nudges)
2. "Energy level?" (high / medium / low)
   → Saves as context for tomorrow's planning

## Step 5: Close Daily Record
Write the review to today's daily note or output file. Include the flags and
energy level for morning briefing to pick up.
```

## The Automated Sweep

The key innovation is Step 2: the AI updates active context **without asking the user anything**. This happens silently and correctly because the session log has all the information needed:

**Before (active context from this morning):**
```markdown
**API Migration**
- 15 of 18 endpoints migrated
- Webhooks group is next
```

**After automated sweep (from today's session log):**
```markdown
**API Migration**
- 17 of 18 endpoints migrated (webhooks + billing done today)
- Webhooks PR approved, pending merge
- PaymentProvider interface implemented for billing (Stripe + LemonSqueezy)
- Only notifications remaining; blocked on event bus refactor
```

The user didn't have to tell the AI to update this. The session log entries contained all the information.

## Carry-Forward Flags

When the user answers "What's worth carrying into tomorrow?", the response gets saved in a way the morning briefing can read:

```markdown
flags:
  - "Merge webhooks PR first thing (CI should have passed overnight)"
  - "Write event bus adapter doc before sprint planning at 2pm"
```

Tomorrow's morning briefing surfaces these as priority nudges, above the regular session-log-derived nudges.

## Closing the Loop

The evening review completes the daily cycle:

```
Morning (/gm)
  │ Reads: yesterday's session log, carry-forward flags, active context
  │ Produces: briefing with nudges
  │
  ├── Day's work happens (continuous checkpoints to session log)
  │
Evening (/reflect)
  │ Reads: today's session log, active context
  │ Produces: updated active context, carry-forward flags
  │
  └── Tomorrow's /gm picks up where /reflect left off
```

Without the evening review, active context drifts stale and carry-forward flags don't exist. The morning briefing still works (it reads session logs directly), but it loses the synthesized state and the user's priority signal.

## Frequency

Run the evening review once per day, at whatever time the user typically finishes work. It should be the last structured interaction of the day. If it doesn't run (the user closes without triggering it), active context doesn't get updated, but all the detail is still in session logs. The next morning briefing will still surface unresolved items. The system degrades gracefully.

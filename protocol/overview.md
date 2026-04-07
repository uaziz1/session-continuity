# Protocol Overview

## The Problem

AI coding assistants have no memory across sessions. Every new conversation starts from zero. You re-explain what you're working on, re-describe decisions you already made, and re-establish the state of the project. The AI can't answer "where were we on X?" because it doesn't know there was a previous session.

If you use multiple instances (e.g., CLI on your laptop and a mobile interface), neither instance knows what the other did. Work done on your phone is invisible from your desktop.

This compounds over time. The more sessions you have, the more context you lose. The AI never gets smarter about your project, your preferences, or your work patterns.

## Core Principle

**Log as you go, not at the end.**

Sessions end without warning. You close the terminal, your laptop sleeps, the connection drops, you get interrupted. If the AI only saves context at session close, most context is lost because session close never happens.

The fix: continuous checkpoints during the session are the primary persistence mechanism. After every significant milestone (a decision, an artifact, a completed step), the AI writes a checkpoint to a session log. If the session ends abruptly, everything important was already saved.

Session close sweeps (updating active context, cleaning up memory files) are a nice-to-have bonus, not something you rely on.

## Three Persistence Layers

The system uses three layers, each at a different granularity:

### Layer 1: Session Logs

**What:** Daily files with timestamped checkpoint entries. Each entry records what was done, decisions made, artifacts produced, and an exact resumption point.

**Path:** `sessions/YYYY-MM-DD.md` (or wherever you configure your session log directory)

**Format:**
```markdown
---
date: 2026-04-05
type: session-log
---

## 14:30 | CLI | Refactored authentication module
Session: a1b2c3d4

- Extracted JWT validation into middleware
- Decided to use RS256 over HS256 for key rotation support
- Updated 3 route handlers to use new middleware
- **Next:** Write integration tests for the new middleware (test/auth.test.ts)

## 16:15 | Mobile | Reviewed PR feedback on auth changes
Session: e5f6g7h8

- Reviewer asked about token refresh flow
- Decided to add refresh token rotation (not just reissue)
- Sketched the flow but didn't implement
- **Next:** Implement refresh token rotation in auth/refresh.ts, then address remaining PR comments
```

**Key properties:**
- One file per calendar day (not per session)
- All instances append to the same daily file
- Append-only (never edit or overwrite past entries)
- The `Session:` line is the first 8 characters of the session's transcript filename, creating a traceable link back to the full conversation

**What triggers a checkpoint:**
- A decision was made
- A draft or artifact was produced
- Configuration or setup work was completed
- Research completed that changes understanding of a problem
- Significant progress on a multi-step task

**What does NOT trigger a checkpoint:**
- Quick lookups or single-question answers
- Casual conversation
- Reading files without acting on them
- Automated/cron jobs (these have their own output mechanisms)

### Layer 2: Active Context

**What:** A single file that holds the current high-level state of play. The "shift handoff" between sessions.

**Path:** Your memory directory (e.g., `memory/active-context.md`)

**Format:**
```markdown
---
name: Active Context
description: Current state of play. Updated at session close.
type: project
---

## Last Updated
2026-04-05 evening

## In Flight
- **Auth Refactor:** JWT middleware extracted, RS256 chosen, refresh token rotation designed but not implemented. PR open, 2 comments unresolved.
- **API v2 Migration:** 12 of 18 endpoints migrated. Blocked on deprecation notice for /legacy/users.
- **Performance Dashboard:** Grafana board built, connected to staging. Not yet deployed to production.

## Recent Decisions (last 14 days)
- [2026-04-05] RS256 over HS256 for JWT signing (key rotation support)
- [2026-04-03] API v2 uses content negotiation, not URL versioning
- [2026-04-01] Dashboard uses Grafana over custom React charts (maintenance cost)

## Blockers
- /legacy/users deprecation needs stakeholder sign-off before migration
- CI pipeline flaky on integration tests (timeout on DB setup)

## Open Threads
- Refresh token rotation: designed, not implemented
- API rate limiting: discussed but no decision yet
```

**Key properties:**
- Living document, updated in place (not append-only like session logs)
- Represents current state, not history
- ~100-150 lines maximum (reads in 2-3 seconds at session start)
- Updated at session close (when it happens) and by evening review commands

### Layer 3: Memory Files

**What:** Persistent synthesis about the user, project, and learned behaviors. These accumulate over time and serve as durable reference material.

**Path:** Your memory directory (e.g., `memory/`)

**Format:**
```markdown
---
name: User Profile
description: Who the user is, their role, expertise, preferences
type: user
---

Senior backend engineer, 8 years experience. Prefers explicit error handling
over try/catch blocks. Uses Neovim. Runs Arch Linux. Cares deeply about
API backwards compatibility.
```

**Types:**
- `user` - Role, preferences, expertise, working style
- `feedback` - Corrections and validated approaches (what to do and what to avoid)
- `project` - Ongoing work, goals, team structure, decisions
- `reference` - Pointers to external systems (where to find things)

**Key properties:**
- Indexed by a `MEMORY.md` file (one-line entries pointing to individual files)
- Updated deliberately (on decision or correction), not continuously
- Different from session logs: memory files are persistent synthesis, session logs are timestamped work detail

## Session Start Protocol

At the start of every new conversation:

1. **Read active context** (`active-context.md`). This is the high-level state of play. (~2 seconds)
2. **Read today's session log** (`sessions/YYYY-MM-DD.md`). If empty or missing, also read yesterday's. This surfaces what happened across all instances since the last interaction. (~3 seconds)
3. **Read user profile** (if you maintain one). How to work with this user, their preferences. (~1 second)
4. **For domain-specific work**, load relevant project context from memory files. (~2-5 seconds)
5. **Check for staleness.** If active context hasn't been updated in 3+ days, flag it.

Total cold-start time: 5-10 seconds. The AI now knows what's happening across all instances without any re-explanation.

## Work Resumption Protocol

When the user references prior work ("where were we on X," "pull up what we had," "continue the auth refactor"), this is a **resumption request**, not a general question. Don't search broadly. Follow this sequence:

1. **Check session logs first.** Scan recent session logs for a checkpoint matching the topic. The session log has the summary and the state reached.

2. **If the session log has a Session UUID and the summary alone isn't enough** (the user wants the actual code, draft, or detailed options that were discussed), do a **targeted search** on the source transcript:
   - The session log summary tells you what to search for. If it says "designed refresh token flow" then search the transcript for "refresh", "rotation", "token flow."
   - One targeted search, extract the relevant text, present to the user.
   - Do NOT read the entire transcript file. Use the session log as an index to build search terms.

3. **Only if session logs have no match**, fall back to memory files, task outputs, and broader search.

**The principle:** Session logs are the index (what happened). Transcripts are the archive (what was produced). Read the index first. Use the index to build targeted search terms for the archive. Never read the archive broadly.

## Progressive Context Loading

Not every session needs full context. Load in tiers:

| Tier | Budget | Content | When |
|------|--------|---------|------|
| L0 | ~200 tokens | Active context + user profile | Every session |
| L1 | ~1-2K tokens | Session logs (today + yesterday) | Any session touching prior work |
| L2 | ~3-5K tokens | Project-specific context + related memory files | Working on a specific project area |
| L3 | ~5-20K tokens | Full transcripts, deep analysis, raw sources | Deep synthesis or investigation |

**Never jump to L3 without checking L1 first.** Most sessions need only L0 + L1. Load deeper context on demand, not by default.

## Daily Lifecycle Integration

The protocol is most powerful when integrated into daily workflow commands:

### Morning (load)
- Read yesterday's session log + today's (if anything ran overnight)
- Surface unresolved `**Next:**` items as nudges
- Read active context for the state of play
- Flag anything that's been open for too long

### Throughout the day (checkpoint)
- Continuous checkpoints to session log after every milestone
- Immediate memory file updates when decisions are made or feedback is given

### Evening (close the loop)
- Read today's session log
- Update active context from session data (automated, no user interaction needed)
- Ask the user: "What's worth carrying into tomorrow?" (set carry-forward flags)
- Compare what was planned vs. what happened

### Nightly (consolidate)
- Cross-reference session logs with task outputs
- Update project context files with new decisions
- Archive/rotate long-lived files to prevent unbounded growth

This creates a flywheel: morning loads what evening saved, evening synthesizes what the day produced, overnight consolidates it all. Each cycle makes the system smarter.

## Session Close Protocol (Best Effort)

If a natural session ending occurs (user says goodbye, work is done), do a final sweep:

1. Capture any unsaved decisions or corrections to memory files.
2. Update active context with new in-flight items, decisions, resolved blockers, and open threads.
3. Update project context if the conversation revealed new information.

This sweep is a nice-to-have. If the user closes without warning, no context is lost because checkpoints already captured everything important.

## What Would Break This

- **Removing session log reads from session start.** This is what makes cross-session (and cross-instance) awareness work.
- **Switching to session-close-only persistence.** Users close without warning. Continuous checkpoints are non-negotiable.
- **Making session logs verbose/verbatim.** Summaries keep reads fast. Verbatim logs bloat daily files and slow session starts.
- **Using per-session files instead of daily files.** Daily files mean 2 reads at session start. Per-session files mean 10-20 reads (or a glob + sort).
- **Loading full context every session.** Token waste. Progressive loading exists for a reason.
- **Writing session logs but never reading them.** If no command or protocol reads the logs, they accumulate without benefit. The value is in the read path, not the write path.

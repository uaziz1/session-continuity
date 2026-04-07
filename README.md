# Session Continuity Protocol

**Make AI assistants remember across conversations.**

Every new Claude Code session starts from zero. You re-explain context, re-describe decisions, re-establish where you left off. If you use multiple instances (laptop + phone), neither knows what the other did. This protocol fixes that.

It's a set of conventions you add to your `CLAUDE.md` that make the AI checkpoint its own progress as it works, bridge context between sessions, and pick up exactly where it left off. No database, no infrastructure, just markdown files and a system prompt.

Production-tested across 500+ sessions over 30 days, running an AI Chief of Staff across 4 companies with two instances (CLI + Telegram).

## The core insight

Sessions end without warning. You close the terminal, your laptop sleeps, the connection drops. If the AI only saves context at session close, most context is lost. The fix: **log as you go, not at the end.** Continuous checkpoints during the session are the primary persistence mechanism. Session close is a nice-to-have cleanup, not the thing you rely on.

## How it works

Three layers, each at a different granularity:

```
┌─────────────────────────────────────────────────────────────┐
│                    SESSION CONTINUITY                         │
│                                                              │
│  ┌───────────────────────────────────────────────────────┐  │
│  │  Layer 1: Session Logs (work-in-progress detail)      │  │
│  │                                                       │  │
│  │  Daily files (YYYY-MM-DD.md) with timestamped         │  │
│  │  checkpoints. What was done, decisions made,          │  │
│  │  artifacts produced, exact resumption points.          │  │
│  │  Append-only. All instances write to the same file.    │  │
│  └───────────────────────────────────────────────────────┘  │
│                          │                                   │
│  ┌───────────────────────▼───────────────────────────────┐  │
│  │  Layer 2: Active Context (project-level state)        │  │
│  │                                                       │  │
│  │  Single file: what's in flight, recent decisions,     │  │
│  │  blockers, open threads. The "shift handoff"          │  │
│  │  between sessions. ~100 lines, reads in 2 seconds.    │  │
│  └───────────────────────────────────────────────────────┘  │
│                          │                                   │
│  ┌───────────────────────▼───────────────────────────────┐  │
│  │  Layer 3: Memory Files (persistent synthesis)         │  │
│  │                                                       │  │
│  │  Durable facts: user profile, project state,          │  │
│  │  feedback/corrections, references. Updated            │  │
│  │  deliberately, not continuously. Indexed by           │  │
│  │  MEMORY.md.                                           │  │
│  └───────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────┘
```

**Session logs** capture the work as it happens. Every significant milestone gets a checkpoint: what was done, what was decided, and a `**Next:**` line with the exact resumption point. One file per day, all instances append to the same file.

**Active context** is the high-level "state of play." What's in flight, recent decisions, blockers, open threads. Updated at session close (when it happens) and by evening review commands. This is what you read first when starting a new session.

**Memory files** are persistent synthesis: user preferences, project state, feedback, references to external systems. They accumulate over time and don't change as frequently as session logs.

## Quick start (5 minutes)

Copy the contents of [`quick-start/CLAUDE.md.example`](quick-start/CLAUDE.md.example) into your project's `CLAUDE.md`. Replace the placeholder paths with your actual directories. That's it.

The snippet includes:
- **Session Continuity Protocol** (checkpoint format, what triggers a checkpoint)
- **Session Start Protocol** (what to read when a new session begins)
- **Work Resumption Protocol** (how to pick up prior work without re-explaining)
- **Progressive Context Loading** (load the minimum context needed, scale up on demand)

For starter templates:
- [`quick-start/active-context.example.md`](quick-start/active-context.example.md) - Active context template
- [`quick-start/session-log.example.md`](quick-start/session-log.example.md) - Session log template

## Deeper reading

| Document | What it covers |
|----------|---------------|
| [Protocol Overview](protocol/overview.md) | Full specification of all components, data flow, and integration patterns |
| [Design Decisions](protocol/design-decisions.md) | Why each decision was made, with production data. The most shareable file in this repo. |
| [Anti-Patterns](protocol/anti-patterns.md) | What breaks the system and why |

## Examples

All examples are anonymized from production data (real sessions, real workflows, fake names/projects):

| Example | What it shows |
|---------|--------------|
| [Session Log: Day 1](examples/session-log-day1.md) | 5 checkpoints across 2 instances in one day |
| [Session Log: Day 2](examples/session-log-day2.md) | Morning session resuming from Day 1's open threads |
| [Active Context](examples/active-context.md) | What a mature active context looks like with 3 projects in flight |
| [Walkthrough](examples/walkthrough.md) | Narrated story: 3 sessions across 2 days, showing the full lifecycle |

## Integration guides

For power users who want the full daily lifecycle:

| Guide | What it covers |
|-------|---------------|
| [Morning Briefing](integration/morning-briefing.md) | Building a `/gm` command that reads session logs and surfaces unresolved work |
| [Evening Review](integration/evening-review.md) | Building a `/reflect` command that closes the loop and sets carry-forward flags |
| [Multi-Instance Setup](integration/multi-instance.md) | Running CLI + mobile (Telegram) with shared context |

## Backfill tool

Already have conversation history? The [`tools/backfill.py`](tools/backfill.py) script extracts session data from Claude Code's JSONL transcript files and structures it for review. It doesn't write session logs directly (you'd still need to summarize), but it gives you the raw material to backfill from.

## FAQ

**Does this work with tools other than Claude Code?**
The protocol is tool-agnostic. The principles (continuous checkpoints, active context bridging, progressive loading) apply to any AI assistant that reads a system prompt. The specific implementation (CLAUDE.md, JSONL transcripts, memory files) is Claude Code native.

**How much overhead does it add?**
Checkpoints take 5-10 seconds each. Session start reads add 2-5 seconds. In production, the overhead is invisible compared to the time saved re-establishing context.

**What about Anthropic's built-in memory?**
Claude Code has a built-in memory system (auto-memory in `MEMORY.md`). This protocol complements it. Built-in memory captures facts and preferences. Session continuity captures *work state*: what you were doing, where you stopped, what comes next. They solve different problems.

**How much context budget does this use?**
The progressive loading system keeps it minimal. L0 (active context + user profile) is ~200 tokens. L1 (session logs) is ~1-2K tokens. You only load deeper context when the work requires it.

**What if I only use one instance?**
Still useful. The core problem (sessions ending without warning, context lost between conversations) exists even with a single instance. Multi-instance support is a bonus, not a requirement.

## Architecture

```
Data Flow:

Interactive Session (any instance)
  │
  ├──▶ [continuous] Checkpoint → session log (10-sessions/YYYY-MM-DD.md)
  │
  ├──▶ [on decision] Memory file update (immediate)
  │
  └──▶ [session close, best effort] active_context.md update
         │
         ▼
Evening Review (/reflect)
  │
  ├──▶ Reads today's session log
  ├──▶ Updates active_context.md from session data
  └──▶ Sets carry-forward flags for tomorrow
         │
         ▼
Morning Briefing (/gm)
  │
  ├──▶ Reads yesterday's session log + flags
  └──▶ Surfaces unresolved **Next:** items as nudges
```

## Credit

Built by [Umair Aziz](https://x.com/Umair_Aziz) ([GitHub](https://github.com/uaziz1)). Born out of running an AI Chief of Staff across multiple companies, where cross-instance context loss was the single biggest friction point in daily work. Production-tested across 500+ sessions before being extracted into this protocol.

## License

MIT. See [LICENSE](LICENSE).

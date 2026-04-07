# Design Decisions

Every decision here was made after hitting the wrong answer first in production. This isn't theory. These are the choices that survived 500+ sessions across 30 days.

## 1. Daily files, not per-session files

**The decision:** One session log file per calendar day (`2026-04-05.md`), with all sessions appending to it.

**What we tried first:** The obvious structure is one file per session. Each conversation gets its own log. Clean, isolated, easy to reason about.

**Why we switched:** At session start, the AI needs to read recent session logs to know what happened. With per-session files, that's a glob to find recent files, sort by date, then read 10-20 files from the last day or two. With daily files, it's exactly 2 reads: today's file and yesterday's file. O(2) vs O(n).

The read path matters more than the write path. You write once, you read at every session start. Optimizing for reads means daily files.

**What would break if you changed it:** Session start time increases from 2-3 seconds to 10-15 seconds. Context budget gets consumed by file reads instead of actual context.

## 2. Summaries, not verbatim transcripts

**The decision:** Session log entries are human-readable summaries (5-10 lines per entry), not verbatim conversation transcripts.

**What we measured:** Verbatim entries are 5-8x larger than summaries. A typical interactive session produces 200-400 messages. The summary captures the signal in 5-10 lines.

**Why this works:** The user's messages and decisions are the signal. The AI's responses are re-derivable (give it the same context and it'll produce similar output). Operational noise (tool calls, file reads, intermediate attempts) adds bulk without adding meaning.

**The escape hatch:** Session entries include a `Session:` UUID that traces back to the full transcript. If someone needs the actual code or draft text that was produced, one targeted grep on the transcript retrieves it. The session log tells you *what* to search for; the transcript has the *actual artifact*.

**What would break if you changed it:** Daily files balloon from ~150 lines to ~1500 lines. Session start reads become slow. Context budget is consumed by noise.

## 3. Continuous checkpoints as primary mechanism

**The decision:** The AI writes a checkpoint to the session log after every significant milestone, during the session, not at the end.

**Why this is non-negotiable:** In production, fewer than 30% of sessions end with a natural goodbye. The rest end because the user closes the terminal, the laptop sleeps, the connection drops, or they just walk away. If persistence only happens at session close, 70% of context is lost.

**What triggers a checkpoint:**
- A decision was made
- An artifact was produced (code, draft, config)
- Research changed understanding of the problem
- Significant progress on a multi-step task

**What doesn't trigger a checkpoint:**
- Quick lookups, casual questions
- Reading files without acting
- Automated jobs with their own output

**What would break if you changed it:** You'd lose most of your session context. The whole system depends on checkpoints happening during the session, not after.

## 4. Session close as best-effort cleanup

**The decision:** Session close sweeps (updating active context, cleaning up memory files) are a bonus, not the primary mechanism.

**The distinction:** Checkpoints capture work detail (what happened, what comes next). Session close captures state synthesis (what's the overall picture now). If checkpoints run but session close doesn't, you lose the synthesis but keep all the detail. If session close runs but checkpoints don't, you get a stale synthesis with no supporting detail.

**In practice:** This means every checkpoint must be self-contained. It can't assume that a session close sweep will come along later to fill in gaps. Each checkpoint entry should have enough context to be useful on its own.

**What would break if you changed it:** If you make session close the primary mechanism and it doesn't fire (which happens 70% of the time), you lose everything from that session.

## 5. Session UUIDs as archive pointers

**The decision:** Session log entries include the first 8 characters of the JSONL transcript filename. This creates a traceable link from the summary back to the full conversation.

**Why not inline the artifacts:** Inlining work products (code blocks, draft variants, analysis) into session logs would bloat the daily files. A single session might produce 5 code files and 3 draft variants. Inlining all of that makes the session log unreadable and expensive to load.

**How the pointer works:** The session log says "Implemented auth middleware, chose RS256." If a future session needs the actual code, the UUID tells it which transcript to search. The summary tells it what keywords to use ("RS256", "middleware", "auth"). One targeted grep retrieves the artifact.

**What would break if you changed it:** Either session logs become bloated (if you inline) or you lose traceability (if you drop the UUID). The pointer is the bridge between lean summaries and full artifacts.

## 6. Shared working directory for multi-instance

**The decision:** All instances (desktop CLI, mobile interface, cron jobs) point to the same project directory. This means they all read the same `CLAUDE.md`, the same session logs, the same memory files.

**Why this matters:** Cross-instance awareness depends on shared state. If your phone instance writes to `sessions/2026-04-05.md` and your laptop instance reads from `sessions/2026-04-05.md`, they're reading each other's checkpoints. If they have different working directories, they're blind to each other.

**Implementation:** Configure both instances to use the same project root. For Claude Code, this means both the CLI and any bridge/bot point to the same directory. The session logs, CLAUDE.md, and memory files are all relative to this root.

**What would break if you changed it:** Cross-instance awareness. The phone wouldn't know what the laptop did. This is the architectural constraint that makes the whole system work across instances.

## 7. Progressive loading tiers

**The decision:** Context is loaded in four tiers (L0 through L3), from ultra-light to deep. Never jump to L3 without checking L1 first.

| Tier | Budget | What you get |
|------|--------|-------------|
| L0 | ~200 tokens | Active context + user profile |
| L1 | ~1-2K tokens | Session logs (today + yesterday) |
| L2 | ~3-5K tokens | Project-specific context + related files |
| L3 | ~5-20K tokens | Full transcripts, deep analysis |

**Why not load everything:** Claude Code has a large context window, but it's not infinite, and loading more context doesn't always help. Irrelevant context can actually degrade performance (the AI spends attention on information that doesn't matter for the current task). Progressive loading keeps the signal-to-noise ratio high.

**How it works in practice:** Most sessions need only L0 + L1 (active context + session logs). That's ~1.5K tokens, loaded in 3-5 seconds. If the user asks about a specific project, load L2 (project context). If they need deep analysis or synthesis, load L3. The session log content from L1 often tells you which L2 files to load.

**What would break if you changed it:** Loading L3 every session would burn 5-20K tokens on context that's irrelevant 80% of the time. Session starts would be slower and the AI would have less room for actual work.

## 8. Append-only session logs

**The decision:** Session logs are append-only. You never edit or delete past entries. You never rewrite an entry to update its status.

**Why append-only:**
- **No conflicts.** Two instances can write to the same daily file without coordination. Each appends its own entries.
- **Audit trail.** The session log is a faithful record of what happened. If a decision changed, a new entry captures the change. You don't lose the history.
- **Simplicity.** The AI doesn't need to find and update past entries. It just appends. This is easier to implement reliably and harder to get wrong.

**How status updates work:** If work referenced in a `**Next:**` line gets completed in a later session, the new session's checkpoint says "Completed auth middleware tests (from yesterday's session)." The old entry stays as-is. The reader sees both entries and knows the thread is closed.

**What would break if you changed it:** Editing past entries creates merge conflicts in multi-instance setups (two instances try to update the same entry). It also makes the log unreliable as a historical record.

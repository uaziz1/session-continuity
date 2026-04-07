# Multi-Instance Setup

How to run the session continuity protocol across multiple instances (e.g., CLI on your laptop and a mobile interface on your phone) so both share context.

## The Core Requirement

All instances must point to the same project directory. This means they read the same:
- `CLAUDE.md` (same protocol, same instructions)
- Session logs (same daily files, all instances append to the same file)
- Memory files (same active context, same user profile)

If instances have different working directories, they're blind to each other. This is the architectural constraint that makes cross-instance awareness work.

## Common Setup: CLI + Telegram Bot

The most tested configuration uses Claude Code CLI on a laptop and a Telegram bot bridge on a phone.

**Requirements:**
1. Both instances configured with the same project root directory
2. Both instances use the same AI model (behavioral parity matters; a weaker model may skip checkpoints or write them poorly)
3. The session log directory is accessible to both instances (local filesystem, shared via the same working directory)

**How it works:**
- You work on your laptop via CLI. The AI writes checkpoints to `sessions/2026-04-05.md`.
- You switch to your phone (Telegram). The AI reads `sessions/2026-04-05.md` at session start and sees everything the laptop did.
- You make a decision on your phone. The AI appends a checkpoint to the same file.
- You switch back to your laptop. The AI reads the file again and sees the phone's checkpoint.

Both instances are reading and writing to the same daily file. That's the entire mechanism.

## Instance Identification

Each checkpoint includes an instance identifier in the header:

```markdown
## 14:30 | CLI | Topic here
## 20:15 | Mobile | Topic here
## 06:30 | Cron | Topic here
```

This lets readers (both human and AI) distinguish where work happened. Useful for:
- Understanding the flow of a day ("they started on laptop, made a quick decision from phone, then finished on laptop")
- Debugging ("this checkpoint looks weird; oh, it was from the mobile instance which has less context")

Choose whatever labels make sense for your setup. Common ones: `CLI`, `Mobile`, `Cron`, `Desktop`, `Laptop`, `Phone`.

## Model Parity

If your desktop uses Claude Opus and your mobile uses Claude Sonnet, you'll get inconsistent behavior. The weaker model may:
- Skip checkpoints when it should write them
- Write lower-quality summaries (missing decisions, vague `**Next:**` lines)
- Not follow the session start protocol reliably

**Recommendation:** Use the same model (or same capability tier) for all instances that write session logs. If cost is a concern, a read-only mobile instance (that reads session logs but doesn't write them) works fine with a lighter model.

## Conflict Handling

Since session logs are append-only and each entry is independent, write conflicts are rare. Two instances would need to write to the same file at the exact same second to conflict. If it happens:

- **Git-managed session logs:** The merge is trivial because both entries are new additions (no overlapping edits). A simple `git merge` resolves it.
- **Local-only session logs:** The OS handles concurrent appends to the same file. In practice, this hasn't caused issues because sessions on different instances don't overlap by more than a few seconds.

If you're concerned about conflicts, each instance can write to a temporary file and a cron job can merge them. But in production, this hasn't been necessary.

## Cron Jobs as a Third Instance

If you have scheduled jobs (cron, launchd, etc.) that run AI commands automatically, they're effectively a third instance. Handle them like this:

- Cron jobs that produce their own output files (e.g., email triage, sales reports) don't need to write session logs. Their output is their record.
- Cron jobs that make decisions or change state (rare, but possible) should write session log entries labeled as `Cron` so interactive sessions know what happened.
- The morning briefing command should read both session logs AND cron output files to build a complete picture.

## Troubleshooting

**Problem: Phone session doesn't see laptop's work.**
Check that both instances point to the same project directory. Read the session log file path from each instance's config and verify they match.

**Problem: Checkpoints from phone are low quality.**
Likely a model parity issue. Ensure both instances use the same model. If the mobile instance uses a lighter model, it may not follow the protocol as reliably.

**Problem: Active context is stale.**
Active context is updated at session close (best effort) and by evening review commands. If neither fires, it drifts. Session logs are the source of truth for recent work; active context is a convenience cache. If it's stale, the AI should flag this at session start (step 5 of the Session Start Protocol: "Check for staleness").

**Problem: Too many unresolved `**Next:**` items.**
Items accumulate if they're never explicitly resolved. Options:
1. Run an evening review command that synthesizes and asks the user which threads to carry forward
2. Set a manual review cadence (weekly) to prune old `**Next:**` items
3. Accept that some items will age out naturally; the morning briefing caps nudges at 5 to prevent overwhelm

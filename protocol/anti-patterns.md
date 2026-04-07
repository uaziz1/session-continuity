# Anti-Patterns

Things that break the system. Each one was either tried and abandoned, or is a failure mode we've seen in similar setups.

## 1. Saving only at session close

**The trap:** "I'll update context when the session ends."

**Why it fails:** Sessions don't end. The user closes the terminal, the laptop sleeps, the WiFi drops. In production, fewer than 30% of sessions have a natural ending. If you defer all persistence to session close, 70% of your sessions leave no trace.

**The fix:** Continuous checkpoints during the session. Session close is a bonus cleanup, not the mechanism you rely on.

## 2. Verbatim transcripts in session logs

**The trap:** "More detail is always better. Log everything."

**Why it fails:** A typical interactive session has 200-400 messages. Most of those are tool calls, file reads, intermediate attempts, and operational back-and-forth. Logging all of it produces daily files of 1000+ lines. Session start reads become slow, context budget gets consumed by noise, and the AI can't find the signal.

**The fix:** Session log entries are summaries: what happened, what was decided, what comes next. 5-10 lines per entry. Use session UUIDs as pointers back to the full transcript for when you need the actual artifact.

## 3. Per-session files instead of daily files

**The trap:** "One file per session is cleaner."

**Why it fails:** At session start, you need to read recent sessions. With per-session files, that's a glob, sort, and 10-20 file reads. With daily files, it's exactly 2 reads (today + yesterday). The read path is the hot path. Optimize for it.

**The fix:** One file per calendar day. All instances append to the same file.

## 4. Loading full context every session

**The trap:** "Context is cheap. Load everything at startup so we're always prepared."

**Why it fails:** Even with large context windows, loading 20K tokens of project history, meeting notes, and decision logs at the start of every session is wasteful. Most sessions only need to know what's in flight and what happened recently. Irrelevant context can actually hurt performance by diluting attention.

**The fix:** Progressive loading (L0 through L3). Start with active context + session logs (~1.5K tokens). Load deeper context only when the work requires it.

## 5. Searching transcripts broadly

**The trap:** "The user wants to resume work on X. Let me scan all recent transcripts."

**Why it fails:** JSONL transcript files are large (often 1-10MB each). Reading them sequentially burns tokens and time. Even with a text search, you don't know what you're looking for without context about what happened.

**The fix:** Session logs are the index. They tell you which session to look at and what keywords to search for. Use the session log to build targeted search terms, then do one grep on the specific transcript. The index makes the archive useful.

## 6. Writing logs that nothing reads

**The trap:** "I'm logging everything! The data is there when we need it."

**Why it fails:** Session logs have no value if they're not integrated into the workflow. If your session start protocol doesn't read them, if your morning briefing doesn't surface unresolved items, if your evening review doesn't synthesize them, they're just files on disk.

**The fix:** Every session log entry should be consumed by at least one workflow:
- Session start reads today's + yesterday's logs
- Morning briefing surfaces unresolved `**Next:**` items
- Evening review updates active context from session data
- The read path is where the value is created

## 7. Editing past session log entries

**The trap:** "The auth work is done now. Let me update yesterday's entry to mark it complete."

**Why it fails:** In a multi-instance setup, two instances might try to update the same entry simultaneously. Even in single-instance setups, editing past entries makes the log unreliable as a historical record. You lose the timeline of how work actually progressed.

**The fix:** Session logs are append-only. If work from a previous `**Next:**` item is completed, the new session's checkpoint mentions it: "Completed auth middleware tests (from yesterday)." The old entry stays unchanged.

## 8. Active context as a changelog

**The trap:** "I'll append every decision and status change to active context."

**Why it fails:** Active context is meant to be read in 2-3 seconds at session start. If it grows into a 500-line changelog, it loses its purpose. The AI spends its context budget on history instead of current state.

**The fix:** Active context is a living document updated in place. It represents *current state*, not *history*. When something is resolved, remove it. When something changes, update it. Session logs capture the history. Active context captures the now.

## 9. Memory files as a dumping ground

**The trap:** "I'll save everything to memory. Better safe than sorry."

**Why it fails:** Memory files with 50+ entries become noise. The AI reads them all at session start and can't distinguish important patterns from one-off observations. Signal-to-noise drops.

**The fix:** Memory files should be curated. Each file covers one topic. Update existing files rather than creating new ones. Remove entries that are no longer true. The memory index (`MEMORY.md`) should fit on one screen.

## 10. Skipping the resumption protocol

**The trap:** User says "where were we on X?" and the AI does a broad vault/file search instead of checking session logs.

**Why it fails:** Broad search returns everything loosely related to X. The user doesn't want a research report, they want to pick up exactly where they left off. The session log has the checkpoint with the exact state and the exact `**Next:` step. Broad search buries this in noise.

**The fix:** Always check session logs first for resumption requests. They have the checkpoint, the state, the resumption point, and the UUID for tracing back to detail. Only fall back to broader search if session logs have no match.

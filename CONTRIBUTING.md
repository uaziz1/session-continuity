# Contributing

This protocol was built in production, not in theory. Contributions that come from real usage are the most valuable.

## What's helpful

**Production reports.** If you've adopted the protocol and found something that works differently than described, or discovered an edge case, open an issue. Real-world data points improve the protocol for everyone.

**Adaptations for other tools.** The protocol is designed for Claude Code but the principles are tool-agnostic. If you've adapted it for Cursor, Copilot, Windsurf, or another AI assistant, share your configuration as a PR to the `integration/` directory.

**Better examples.** The examples in `examples/` are anonymized from one production system. If you have session logs from a different type of work (solo dev, team lead, DevOps, data science), anonymized examples from your usage would help others see how the protocol adapts.

**Corrections and clarifications.** If something in the protocol docs is unclear, wrong, or missing a nuance, a PR or issue fixes it for everyone.

## What's not helpful

**Theoretical improvements without production testing.** "What if we also tracked X?" is less useful than "I tried tracking X for 2 weeks and here's what happened." The protocol is deliberately minimal. Every addition needs to earn its place through real use.

**Feature creep.** The protocol solves one problem: context continuity across sessions. Proposals that expand it into task management, code review, or other domains are out of scope. Those are separate tools that can build on top of this protocol.

## How to contribute

1. Fork the repo
2. Create a branch for your change
3. Make the change
4. Open a PR with a clear description of what changed and why

For protocol changes (`protocol/` directory), include evidence from real usage: how many sessions, what you observed, what improved.

For new integration guides, include the tool/platform, your configuration, and what worked vs. what needed adjustment.

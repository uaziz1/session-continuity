#!/usr/bin/env python3
"""
Extract session data from Claude Code JSONL transcript files.

Groups conversations by date, filters out automated/cron sessions,
and outputs structured JSON that you can review and convert into
session log files.

This script does NOT write session logs directly. It extracts the
raw material (user messages, timestamps, session IDs, titles) so
you can review what's worth capturing. Summarizing sessions into
checkpoint entries is a separate step (manual or AI-assisted).

Usage:
    python3 backfill.py [sessions_dir] [output_path]

    sessions_dir: Path to Claude Code session JSONL files
                  Default: ~/.claude/projects/ (searches recursively)
    output_path:  Where to write the extracted JSON
                  Default: /tmp/session-extraction.json

The output JSON has this structure:
{
    "extracted_at": "2026-04-05T10:00:00",
    "total_processed": 150,
    "total_skipped": 50,
    "dates": {
        "2026-04-05": [
            {
                "session_id": "a1b2c3d4-...",
                "title": "Auth middleware refactor",
                "instance": "CLI",
                "date": "2026-04-05",
                "time": "14:30",
                "user_msg_count": 25,
                "user_messages": ["first message...", "second message..."]
            }
        ]
    }
}
"""
import json
import os
import sys
from collections import defaultdict
from datetime import datetime
from pathlib import Path

# Map Claude Code entrypoint values to human-readable instance names.
# Adjust these based on your setup.
ENTRYPOINT_LABELS = {
    "claude-vscode": "CLI",
    "cli": "CLI",
    "sdk-ts": "Bridge",
    "sdk-cli": "Cron",
}

# Default session directory (Claude Code stores sessions here)
DEFAULT_SESSIONS_DIR = os.path.expanduser("~/.claude/projects")
DEFAULT_OUTPUT_PATH = "/tmp/session-extraction.json"


def find_jsonl_files(base_dir):
    """Recursively find all .jsonl files under base_dir."""
    for root, dirs, files in os.walk(base_dir):
        for f in sorted(files):
            if f.endswith(".jsonl"):
                yield os.path.join(root, f)


def extract_session(filepath):
    """Extract user messages and metadata from a single JSONL session file."""
    title = "(no title)"
    user_msgs = []
    entrypoint = "?"
    timestamp = None

    with open(filepath) as f:
        for line in f:
            try:
                d = json.loads(line)
            except (json.JSONDecodeError, UnicodeDecodeError):
                continue

            # Session title (set by Claude Code)
            if d.get("type") == "ai-title":
                title = d.get("aiTitle", title)

            # Entrypoint (CLI, VSCode, SDK, etc.)
            if d.get("entrypoint") and entrypoint == "?":
                entrypoint = d["entrypoint"]

            # First timestamp in the file
            if d.get("timestamp") and not timestamp:
                timestamp = d["timestamp"]

            # User messages (skip system injections)
            if d.get("type") == "user" and d.get("message", {}).get("content"):
                texts = []
                for block in d["message"]["content"]:
                    if not isinstance(block, dict):
                        continue
                    if block.get("type") != "text":
                        continue
                    text = block["text"]
                    # Skip system-injected content
                    if text.startswith("<system-reminder>"):
                        continue
                    if text.startswith("<ide_"):
                        continue
                    if text.startswith("<command-name>"):
                        continue
                    texts.append(text.strip())
                combined = " ".join(texts).strip()
                if combined:
                    user_msgs.append(combined)

    if not timestamp:
        return None

    date_str = timestamp[:10]
    time_str = timestamp[11:16]

    return {
        "session_id": os.path.basename(filepath).replace(".jsonl", ""),
        "title": title,
        "entrypoint": entrypoint,
        "instance": ENTRYPOINT_LABELS.get(entrypoint, entrypoint),
        "date": date_str,
        "time": time_str,
        "user_msg_count": len(user_msgs),
        "user_messages": user_msgs,
    }


def main():
    sessions_dir = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_SESSIONS_DIR
    output_path = sys.argv[2] if len(sys.argv) > 2 else DEFAULT_OUTPUT_PATH

    if not os.path.isdir(sessions_dir):
        print(f"Error: {sessions_dir} is not a directory")
        sys.exit(1)

    by_date = defaultdict(list)
    skipped = 0
    processed = 0

    for filepath in find_jsonl_files(sessions_dir):
        result = extract_session(filepath)
        if not result:
            skipped += 1
            continue
        if result["user_msg_count"] == 0:
            skipped += 1
            continue
        by_date[result["date"]].append(result)
        processed += 1

    # Sort sessions within each date by time
    for date in by_date:
        by_date[date].sort(key=lambda s: s["time"])

    output = {
        "extracted_at": datetime.now().isoformat(),
        "total_processed": processed,
        "total_skipped": skipped,
        "dates": dict(sorted(by_date.items())),
    }

    with open(output_path, "w") as f:
        json.dump(output, f, indent=2)

    print(f"Extracted {processed} interactive sessions across {len(by_date)} days")
    print(f"Skipped {skipped} automated/empty sessions")
    print(f"Output: {output_path}")
    print()

    # Print summary by date (most recent first)
    for date in sorted(by_date.keys(), reverse=True)[:14]:
        sessions = by_date[date]
        total_msgs = sum(s["user_msg_count"] for s in sessions)
        instances = set(s["instance"] for s in sessions)
        print(
            f"  {date}: {len(sessions)} sessions, "
            f"{total_msgs} user messages, "
            f"instances: {', '.join(sorted(instances))}"
        )

    if len(by_date) > 14:
        print(f"  ... and {len(by_date) - 14} more days")

    print()
    print("Next steps:")
    print(f"  1. Review {output_path} to identify substantive sessions")
    print("  2. For each day with meaningful work, create a session log file")
    print("  3. Summarize each session into a checkpoint entry (manually or with AI)")
    print("  4. Place session logs in your configured SESSION_LOG_DIR")


if __name__ == "__main__":
    main()

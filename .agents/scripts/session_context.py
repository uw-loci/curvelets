#!/usr/bin/env python3
"""Cross-agent SessionStart hook: injects git + development-notes.md resume context.

Supports:
  --format antigravity  -> Antigravity hooks.json SessionStart JSON payload
  --format claude       -> Claude Code settings.json SessionStart JSON payload
  --format plain        -> Human-readable plain text (for manual / Copilot use)

Also records the session's initial HEAD commit in a temp state file so
check_dev_notes.py can detect commits created during this session without
creating untracked files in the repository.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
DEV_NOTES_PATH = REPO_ROOT / "development-notes.md"
MAX_ACTIVE_CHARS = 3500
MAX_LOG_CHARS = 1800
MAX_STATUS_LINES = 20


def _run_git(args: list[str]) -> str:
    try:
        proc = subprocess.run(
            ["git", *args],
            cwd=str(REPO_ROOT),
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            text=True,
            timeout=5,
            check=False,
        )
        return proc.stdout.strip()
    except Exception:
        return ""


def _read_stdin_json() -> dict:
    try:
        if sys.stdin is None or sys.stdin.isatty():
            return {}
        raw = sys.stdin.read().strip()
        if not raw:
            return {}
        data = json.loads(raw)
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def _session_state_path(session_id: str) -> Path:
    repo_hash = hashlib.sha256(str(REPO_ROOT).lower().encode("utf-8")).hexdigest()[:12]
    safe_id = re.sub(r"[^A-Za-z0-9_.-]+", "_", session_id or "default")[:64]
    state_dir = Path(tempfile.gettempdir()) / "curvelets_agent_hooks" / repo_hash
    state_dir.mkdir(parents=True, exist_ok=True)
    return state_dir / f"{safe_id}.json"


def _save_baseline_head(session_id: str, head_sha: str) -> None:
    if not head_sha:
        return
    try:
        state_file = _session_state_path(session_id)
        if not state_file.exists():
            state_file.write_text(
                json.dumps({"baseline_head": head_sha, "session_id": session_id}),
                encoding="utf-8",
            )
    except Exception:
        pass


def _extract_section(markdown: str, heading: str) -> str:
    pattern = rf"^##\s+{re.escape(heading)}\s*$"
    lines = markdown.splitlines()
    start_idx = None
    for idx, line in enumerate(lines):
        if re.match(pattern, line.strip()):
            start_idx = idx + 1
            break
    if start_idx is None:
        return ""
    collected = []
    for line in lines[start_idx:]:
        if line.startswith("## "):
            break
        collected.append(line)
    return "\n".join(collected).strip()


def _truncate(text: str, limit: int) -> str:
    if len(text) <= limit:
        return text
    return text[:limit].rstrip() + "\n... (truncated; read development-notes.md for full details)"


def build_context_text() -> tuple[str, str]:
    branch = _run_git(["branch", "--show-current"]) or "(detached)"
    head_sha = _run_git(["rev-parse", "HEAD"])
    recent_commits = _run_git(["log", "-n", "5", "--oneline"])
    status_raw = _run_git(["status", "--short"])
    status_lines = status_raw.splitlines() if status_raw else []
    if len(status_lines) > MAX_STATUS_LINES:
        status_summary = (
            "\n".join(status_lines[:MAX_STATUS_LINES])
            + f"\n... (+{len(status_lines) - MAX_STATUS_LINES} more)"
        )
    else:
        status_summary = "\n".join(status_lines) if status_lines else "(clean)"

    active_tasks = "(development-notes.md not found)"
    recent_log = ""
    if DEV_NOTES_PATH.is_file():
        notes_text = DEV_NOTES_PATH.read_text(encoding="utf-8", errors="replace")
        active_tasks = _extract_section(notes_text, "Active / Unfinished Tasks") or "(none)"
        recent_log = _extract_section(notes_text, "Committed Changes Log")
        # Keep only the first 3 logged entries (### headings)
        entry_chunks = re.split(r"(?=^###\s+)", recent_log, flags=re.MULTILINE)
        logged_entries = [c.strip() for c in entry_chunks if c.strip().startswith("### ")]
        recent_log = "\n\n".join(logged_entries[:3]) if logged_entries else "(no committed entries logged yet)"

    parts = [
        "[Session Resume Context — AGENTS.md & development-notes.md]",
        f"Branch: {branch}",
        f"Recent commits:\n{recent_commits or '(none)'}",
        f"Working tree (`git status --short`):\n{status_summary}",
        f"Active / Unfinished Tasks (from development-notes.md):\n{_truncate(active_tasks, MAX_ACTIVE_CHARS)}",
        f"Latest Development Notes Entries:\n{_truncate(recent_log, MAX_LOG_CHARS)}",
        (
            "Reminders (AGENTS.md): "
            "(1) One issue/task per commit. "
            "(2) Log every committed bug fix or feature in development-notes.md. "
            "(3) Update 'Active / Unfinished Tasks' in development-notes.md before ending/pausing an unfinished task."
        ),
    ]
    return "\n\n".join(parts), head_sha


def main() -> int:
    parser = argparse.ArgumentParser(description="Emit session resume context for agent hooks.")
    parser.add_argument(
        "--format",
        choices=("antigravity", "claude", "plain"),
        default="plain",
    )
    args = parser.parse_args()

    payload = _read_stdin_json()
    session_id = str(
        payload.get("conversationId")
        or payload.get("session_id")
        or payload.get("sessionId")
        or "default"
    )
    context_text, head_sha = build_context_text()
    _save_baseline_head(session_id, head_sha)

    if args.format == "antigravity":
        out = {
            "injectSteps": [
                {
                    "systemMessage": {
                        "systemMessage": context_text,
                    }
                }
            ]
        }
        sys.stdout.write(json.dumps(out))
    elif args.format == "claude":
        out = {
            "hookSpecificOutput": {
                "hookEventName": "SessionStart",
                "additionalContext": context_text,
            }
        }
        sys.stdout.write(json.dumps(out))
    else:
        sys.stdout.write(context_text + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

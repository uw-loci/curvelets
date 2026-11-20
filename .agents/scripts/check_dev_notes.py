#!/usr/bin/env python3
"""Cross-agent Stop hook: reminds agent if new session commits are missing from development-notes.md.

Single-shot safe:
- Never loops (honors Antigravity `continuationActive` and Claude Code `stop_hook_active`).
- Only triggers when code/feature commits were created during THIS session (since
  SessionStart recorded baseline HEAD) and their short SHA is not yet present in
  development-notes.md.
- Read-only / discussion chats pass through immediately with zero noise.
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
    return Path(tempfile.gettempdir()) / "curvelets_agent_hooks" / repo_hash / f"{safe_id}.json"


def _load_baseline_head(session_id: str) -> str:
    try:
        state_file = _session_state_path(session_id)
        if not state_file.is_file():
            return ""
        data = json.loads(state_file.read_text(encoding="utf-8"))
        return str(data.get("baseline_head") or "")
    except Exception:
        return ""


def _commit_touches_only_dev_notes(sha: str) -> bool:
    files = _run_git(["diff-tree", "--no-commit-id", "--name-only", "-r", sha]).splitlines()
    files = [f.strip().replace("\\", "/") for f in files if f.strip()]
    return bool(files) and all(f == "development-notes.md" for f in files)


def find_unlogged_session_commits(session_id: str) -> list[str]:
    baseline = _load_baseline_head(session_id)
    if not baseline:
        return []
    head_sha = _run_git(["rev-parse", "HEAD"])
    if not head_sha or head_sha == baseline:
        return []

    raw = _run_git(["rev-list", "--no-merges", f"{baseline}..HEAD", "--format=%h\t%s"])
    if not raw:
        return []

    notes_text = (
        DEV_NOTES_PATH.read_text(encoding="utf-8", errors="replace")
        if DEV_NOTES_PATH.is_file()
        else ""
    )

    missing = []
    for line in raw.splitlines():
        if line.startswith("commit ") or "\t" not in line:
            continue
        short_sha, subject = line.split("\t", 1)
        short_sha = short_sha.strip()
        if not short_sha:
            continue
        if _commit_touches_only_dev_notes(short_sha):
            continue
        if short_sha not in notes_text:
            missing.append(f"{short_sha} ({subject.strip()})")
    return missing


def main() -> int:
    parser = argparse.ArgumentParser(description="Check that session commits are logged in development-notes.md.")
    parser.add_argument(
        "--format",
        choices=("antigravity", "claude"),
        default="antigravity",
    )
    args = parser.parse_args()
    payload = _read_stdin_json()

    session_id = str(
        payload.get("conversationId")
        or payload.get("session_id")
        or payload.get("sessionId")
        or "default"
    )

    if args.format == "antigravity":
        if payload.get("continuationActive") or payload.get("terminationReason") not in (None, "", "NO_TOOL_CALL"):
            sys.stdout.write(json.dumps({"decision": "allow"}))
            return 0
        missing = find_unlogged_session_commits(session_id)
        if missing:
            reason = (
                "AGENTS.md check: The following commit(s) created in this session are not yet "
                f"logged in development-notes.md: {', '.join(missing)}. "
                "Please add a summary entry to development-notes.md (and update 'Active / Unfinished Tasks' "
                "if work remains) before stopping."
            )
            sys.stdout.write(json.dumps({"decision": "continue", "reason": reason}))
        else:
            sys.stdout.write(json.dumps({"decision": "allow"}))
        return 0

    # Claude Code Stop hook format
    if payload.get("stop_hook_active"):
        sys.stdout.write("{}")
        return 0
    missing = find_unlogged_session_commits(session_id)
    if missing:
        reason = (
            "AGENTS.md check: The following commit(s) created in this session are not yet "
            f"logged in development-notes.md: {', '.join(missing)}. "
            "Please add a summary entry to development-notes.md (and update 'Active / Unfinished Tasks' "
            "if work remains) before finishing."
        )
        sys.stdout.write(json.dumps({"decision": "block", "reason": reason}))
    else:
        sys.stdout.write("{}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

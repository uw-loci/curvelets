# GitHub Copilot Instructions

Follow all rules in [`AGENTS.md`](../AGENTS.md) (the single source of truth for all agents in this repository).

## Core Rules Summary

1. **One issue/task per commit**: Every commit must handle a single, scoped bug fix or feature task. Never bundle unrelated changes.
2. **Log every committed change in `development-notes.md`**: After committing a bug fix or feature addition, record its commit hash, issue/task, summary of changes, and verification results in [`development-notes.md`](../development-notes.md).
3. **Resume & handoff via `development-notes.md`**:
   - At the start of a new chat, read `## Active / Unfinished Tasks` and recent entries in `development-notes.md` (or run `python .agents/scripts/session_context.py --format plain`) to restore context.
   - Before ending or pausing an unfinished task, update `## Active / Unfinished Tasks` in `development-notes.md` with current status, modified files, open questions, and exact next steps.
4. **Subproject rules**: When working inside `src/CurveAlign_CT-FIRE/3Dfibertracking/SyntheticFiberGen/3DSynFiberGen`, also read its local `AGENTS.md` and `CLAUDE_EXTRACTOR.md`.

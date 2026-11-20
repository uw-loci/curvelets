# Repository Agent Instructions (`AGENTS.md`)

These instructions apply to **all AI coding agents** working in this repository — including Antigravity, GitHub Copilot, Claude Code, Codex, Cursor, and any other assistant. Follow them strictly.

---

## 1. Atomic Commits — One Issue or Task per Commit

- **Each commit must address exactly one issue, bug fix, or feature task.**
- Do **not** bundle unrelated bug fixes, cleanups, or features into a single commit.
- Keep diffs tightly scoped to the issue/task at hand.
- Use clear, descriptive commit messages that identify the area and change (e.g., `3dsynfibergen(raster): eliminate single-fiber segment intensity beading`).
- Run relevant unit/smoke tests and verify checks pass before committing.

---

## 2. Mandatory Development Log (`development-notes.md`)

After **every** committed bug fix or feature addition, record a concise entry in [`development-notes.md`](./development-notes.md) at the repository root:

1. Commit the bug fix or feature first (atomic commit for that single issue/task).
2. Retrieve its short commit hash (`git rev-parse --short HEAD`).
3. Add a new entry under `## Committed Changes Log` in `development-notes.md` with:
   - **Date & Branch**
   - **Commit**: `<short-sha>` — `<commit subject>`
   - **Issue / Task**: what problem or feature was addressed
   - **Summary**: key code changes and affected files
   - **Verification**: tests or checks executed and their result
   - **Next / Follow-up**: any remaining work or newly discovered issues
4. Commit the `development-notes.md` update (e.g., `docs(notes): log <short-sha> <brief topic>`), keeping the code commit cleanly separated from the log entry (or include it in your handoff commit if pausing mid-epic).

Never overwrite or delete previous log entries — always append/prepend cleanly.

---

## 3. Session Start, Handoff & Context Resumption

To make it effortless for a **new chat** (in any agent tool) to resume an unfinished task or start a new task without losing context:

### At the Start of Every New Chat
1. Read `## Active / Unfinished Tasks` and the most recent entries in [`development-notes.md`](./development-notes.md).
   - In **Antigravity** (`.agents/hooks.json`) and **Claude Code** (`.claude/settings.json`), a `SessionStart` hook automatically injects this context together with the current git branch, dirty files, and recent commits.
   - In tools without `SessionStart` hooks (e.g., GitHub Copilot), read `development-notes.md` directly or run:
     ```bash
     python .agents/scripts/session_context.py --format plain
     ```
2. Check `git status -s` and `git log -n 5 --oneline` if not already provided by the hook.
3. Confirm whether the user wants to **resume** an active/unfinished task or **start a new task**.

### Before Pausing or Ending a Session
- If any task is **in progress, blocked, or awaiting user decisions**, update `## Active / Unfinished Tasks` in `development-notes.md` with:
  - Task ID / title and status (`in-progress`, `awaiting-decision`, `blocked`)
  - Scope / plan reference and decisions already made
  - Open questions (if any)
  - Files modified so far (or `none yet`)
  - **Exact next step** so the next chat can pick up immediately
- When a task is completed and committed, remove it from `## Active / Unfinished Tasks` and record it in `## Committed Changes Log`.

---

## 4. Subproject-Specific Rules

When working inside a subproject, also read its local instruction files:

- **`3DSynFiberGen`**:
  - [`src/CurveAlign_CT-FIRE/3Dfibertracking/SyntheticFiberGen/3DSynFiberGen/AGENTS.md`](src/CurveAlign_CT-FIRE/3Dfibertracking/SyntheticFiberGen/3DSynFiberGen/AGENTS.md)
  - [`src/CurveAlign_CT-FIRE/3Dfibertracking/SyntheticFiberGen/3DSynFiberGen/CLAUDE_EXTRACTOR.md`](src/CurveAlign_CT-FIRE/3Dfibertracking/SyntheticFiberGen/3DSynFiberGen/CLAUDE_EXTRACTOR.md) (mandatory before modifying Match Real Data / CT-FIRE extractor code)

---

## 5. Automation & Lifecycle Hooks

Cross-agent hook scripts live in `.agents/scripts/`:

- `.agents/scripts/session_context.py` — Generates startup resume context from git + `development-notes.md` (wired to Antigravity `.agents/hooks.json` and Claude Code `.claude/settings.json` `SessionStart` hooks).
- `.agents/scripts/check_dev_notes.py` — Runs on `Stop` to verify that any new code commits made during the current session have been logged in `development-notes.md` (single-shot guard; never loops).

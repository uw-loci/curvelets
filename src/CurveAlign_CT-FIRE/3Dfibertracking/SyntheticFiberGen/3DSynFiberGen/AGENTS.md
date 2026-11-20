# 3DSynFiberGen — Local Agent Instructions

This subproject inherits all repository-wide rules from the root [`AGENTS.md`](../../../../../AGENTS.md):
- **One issue/task per commit** (atomic commits).
- **Log every committed bug fix or feature** in root [`development-notes.md`](../../../../../development-notes.md).
- **Keep `Active / Unfinished Tasks` updated** in root `development-notes.md` for seamless handoff across chats.

*(If you opened `3DSynFiberGen/` directly as a workspace root, read `../../../../../AGENTS.md` and `../../../../../development-notes.md` explicitly.)*

---

## Subproject References

- **Match Real Data / CT-FIRE extractor rules**: [`CLAUDE_EXTRACTOR.md`](./CLAUDE_EXTRACTOR.md) — **mandatory** before editing `extractors/`, `app/controllers/extraction.py`, or `core/metrics.py`. Never modify files under `H:\GitHub.06.2022\tme-quant\src\ctfire_py\`.
- **Release readiness audit**: [`docs/audit_and_to_do_list.md`](./docs/audit_and_to_do_list.md)
- **Extractor session history**: [`docs/extractor_session_summary.md`](./docs/extractor_session_summary.md)

---

## Running Tests

From the `3DSynFiberGen/` directory:

```bash
python -m unittest discover -s tests -p "test_*.py" -v
```

For headless Qt GUI tests, set `QT_QPA_PLATFORM=offscreen`.

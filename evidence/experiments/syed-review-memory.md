# Review: Ruchi's session memory module (`src/memory.py`)

**Reviewer:** Syed Shiraz Ahmed (2025AA05443)
**Module author:** Ruchi Mahajan (2025AB05169)
**Code reviewed:** `src/memory.py` and `tests/test_memory.py` on `playground` (commit `c708361`)

> **Status: draft, not yet signed off.** Ruchi prepared these notes during integration testing, with help from Claude Code. Because they come from the module's author, Syed needs to read the code himself, check each point, change or remove anything he doesn't agree with, add his own observations, and then fill in the sign-off at the bottom.

## What I checked

I read through the module against what we agreed in `docs/architecture.md`: only the four search criteria get stored, a new value replaces the old one, sessions stay separate, the data survives a restart, and a storage problem gives a safe error. I also ran the tests (`python -m pytest tests/test_memory.py -q`, 26 passed) and looked at the restart transcript in `evidence/transcripts/L5-RESTART.txt`.

## What works well

- It fits the orchestrator without any glue code. `load_preferences`, `update_preferences` and `clear_preferences` match the signatures in `ConversationComponents`.
- The allowlist is enforced twice: once in Python, and again by a `CHECK` constraint in the table, so a bug in the Python side still can't write a field like `salary`.
- Replacing a value is a single `INSERT ... ON CONFLICT DO UPDATE`, which is easy to explain and means there's never more than one row per field.
- Every query has `WHERE session_id = ?` with a bound parameter, so one session can't read another, and odd session IDs can't change the SQL.
- Errors come out as `MemoryStoreError` with a fixed message, so nothing the user typed ends up in the log.

## Things I'd raise

| # | Finding | Why it matters | Suggestion |
|---|---|---|---|
| 1 | Only field names are checked, not the actual values. Any short string under 64 characters is accepted for an allowed field. | The orchestrator filters values on the way in and out, so this is safe today, but memory relies on that. | Fine for Phase I. If we ever add a second caller, move the allowed value lists into a shared module that both can import. |
| 2 | There's no way to remove a single field. When the product type changes, the orchestrator calls `clear_preferences`, which also drops the fee preference. | A user who said "no fees" earlier has to say it again after switching product. | Let `update_preferences` treat `None` as "delete this field", and have the orchestrator clear only the fields that don't make sense for the new product. |
| 3 | Saved sessions never expire, and anyone with the session ID on the same machine can reopen it. | OK for a local demo with made-up preferences; not OK for real users. | Note it as a limitation (it is already in the architecture doc). A later phase could delete rows older than, say, a day using `updated_at`. |
| 4 | `updated_at` is written but never read. | Not a bug, but it looks unused. | Either use it for the expiry above or mention in a comment that it's kept for debugging. |
| 5 | A new connection is opened, and `CREATE TABLE IF NOT EXISTS` run, on every call. | Costs a few milliseconds per turn; irrelevant for a CLI. | No change needed now. |

None of these block submission.

## Sign-off

- [ ] I have read `src/memory.py` and agree with the findings above (edited where needed).

Signed: ____________________ Date: __________

# Cross-module review: `src/orchestrator.py` and `src/app.py`

**Reviewer:** Ruchi Mahajan (2025AB05169)
**Author:** Syed Shiraz Ahmed (2025AA05443)
**Code reviewed:** commit `40d74f9`, `src/orchestrator.py` and the session handling in `src/app.py`
**Date:** 2026-12-06
**Method:** read the code, then ran each suspected issue against the real extractor (`extract_preference_updates`) and, where memory is involved, against `handle_turn` with my real `src/memory.py` and stand-in search and response functions. All inputs were synthetic. Each finding below was reproduced; the output shown is copied from those runs.

## Summary

The turn flow follows the architecture: input is validated before memory is read, criteria pass through an allowlist in both directions, and component failures produce one safe message. The extractor is small and easy to inspect, as intended. The main issues are in what the rule-based extractor saves to memory: it keeps only the first match per field, ignores negation, and has some false positives. Because memory replaces values and keeps them across turns, one wrong extraction affects every later search in the session. Each issue is rated **High** (wrong criteria reach memory in normal use), **Medium** (a confusing result or privacy risk in a less common case), or **Low**.

## What works well

- Input validation runs before memory is read or written, so rejected input never reaches the store (`handle_turn`, lines 143-146).
- `_safe_preferences` filters both what is loaded and what is returned from memory, so the orchestrator does not depend on the memory module alone.
- If `update_preferences` returns `None`, the orchestrator reloads from memory instead of failing (lines 155-158).
- The validator's reason is not echoed back to the user, which avoids repeating sensitive input.

## Findings

| # | Rating | Finding | Reproduced with | Result |
|---|---|---|---|---|
| 1 | High | **Only the first feature is kept, chosen by list order rather than the order of the user's words** (`for ... break`, lines 91-94). | "Show accounts with online or branch access." | `{'feature_interest': 'branch access'}`; online access is lost without any message to the user |
| 2 | Medium | **Same first-match rule for product type** (lines 79-82). | "Compare savings accounts or current accounts." | `{'product_type': 'savings account'}` |
| 3 | High | **Negation is ignored**, so the user's opposite meaning is saved. | "I don't need online access." | `{'feature_interest': 'online access'}` |
| 4 | Medium | **False positives on common words**: `points?` triggers rewards and a bare `branch` triggers branch access. | "What are the key points of P-02?" / "Which branch of the bank issues this?" | `rewards` / `branch access` saved and reused in later turns |
| 5 | Medium | **Old criteria stay when the product type changes.** Memory replaces only the fields mentioned, so criteria for a savings account carry over to credit cards. | Turn 1: "Savings account with no minimum balance and online access." Turn 2: "Now show credit cards." | Query: `Now show credit cards. Relevant preferences: credit card, online access, no minimum balance` |
| 6 | Low | **Common phrasings are missed**, so the criterion is not saved. | "Show a zero balance savings account." / "Savings account without a minimum balance." | Only `product_type` saved; no `min_balance_constraint` |
| 7 | Medium | **User text can reach the logs.** `logger.exception` logs the exception message and traceback. If any component puts the query in an exception message, the user's text is written to the log, despite the rule in `docs/architecture.md`. | Stand-in search raising `ValueError(f"index lookup failed for query: {q}")` | Log line: `ValueError: index lookup failed for query: Show savings accounts BOOM synthetic-secret-123 ...` |
| 8 | Low | **A long `--session-id` fails on every turn with a generic message.** `app.py` does not check the ID; `memory.py` rejects IDs over 128 characters, so every turn and `clear` fail with no hint why. | `handle_turn("x" * 200, "Show savings accounts.", ...)` | "I could not complete that product search just now..." |
| 9 | Low | **Only the exact word `clear` clears memory.** "clear preferences" is treated as a normal question, so the user may think the criteria were cleared. | `extract_preference_updates("clear preferences")` | `{}`; nothing cleared, and no message to the user |

## Suggested changes

These change behavior that others depend on, so they should be agreed by the team before merging.

1. **Findings 1-2:** when more than one value matches a field, do not save either one; leave the field unchanged and let the response ask which one the user meant (this also gives L2 a real clarification case). The alternative is to make `feature_interest` a list, but that changes the memory interface and the retrieval query.
2. **Finding 3:** skip a match when a negation word (`not`, `don't`, `no need`, `without`) comes just before it. Keep the rule simple and explainable.
3. **Finding 4:** require context, e.g. `reward points` instead of `points`, and `branch (access|banking|service)` instead of `branch`.
4. **Finding 5:** when `product_type` changes, also send `None` for the other criteria (or call `clear_preferences` first). Memory would need a small change to treat `None` as "remove this field"; I can add that if the team agrees.
5. **Finding 6:** add `zero balance` and `without a minimum balance` to the patterns.
6. **Finding 7:** log only the exception type, e.g. `logger.error("Conversation turn failed (%s)", type(exc).__name__)`, or keep the traceback only behind a debug flag. Memory's own error messages are fixed text, but the other modules should not need to follow the same rule for logs to stay clean.
7. **Finding 8:** check `--session-id` length and characters in `app.py` and exit with a clear message.
8. **Finding 9:** also accept `clear preferences` / `reset`, or have the response mention the exact command.

## Effect on the test plan

- **FT-04** passes with the scripted wording ("Keep savings accounts, but prioritize branch access instead."), but finding 1 means a user who mentions both features gets an unexpected result. This is worth recording as a limitation.
- Findings 3 and 5 are good candidates for the two extra negative/edge runs, because they show memory-related behavior a user can notice.

## Status after fixes (2026-12-09)

After the integration check, the findings were fixed in `src/orchestrator.py` and `src/app.py`, with regression tests in `tests/test_review_fixes.py` (13 tests, all passing). Syed should review these changes.

| # | Fix |
|---|---|
| 1, 2 | If two values match the same field, the field is left unchanged instead of saving the first match. |
| 3 | A match is skipped when a negation word comes up to two words before it in the same clause ("I don't need online access"); "no fees and online access" still saves online access. |
| 4 | `points` and a bare `branch` no longer match; the patterns now need "reward points" or "branch access/support/visits". |
| 5 | When the product type changes, the session's other criteria are cleared first. Verified in `evidence/transcripts/NE-04.txt`. |
| 6 | Added "zero balance", "without a minimum balance", and "business account" / "account for my small business". |
| 7 | The orchestrator logs only the exception type, never the message. |
| 8 | `--session-id` is checked at startup (1-64 letters, digits, `-` or `_`). |
| 9 | `reset`, `clear preferences` and `clear memory` also clear the session. |

The integration check also found a separate crash: on Windows, redirecting the app's output to a file failed on the first rupee sign (cp1252 encoding). `src/app.py` now writes UTF-8.

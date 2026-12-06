# Experiment: L5 session memory across turns and a restart

**Owner:** Ruchi Mahajan (2025AB05169)
**Date run:** 2026-12-06
**Environment:** Windows 11, Python 3.13.14, SQLite 3.50.4 (standard library only)
**Data:** synthetic preferences only; no real personal or account data.

## Question

Does `src/memory.py` keep the allowed search criteria across turns and across an app restart, replace a changed preference (UC-04), keep sessions separate, store nothing outside the four allowed fields, and clear only the right session?

## What I did

The retrieval and response modules were not merged yet, so the full CLI could not run. Instead, [memory_experiment.py](memory_experiment.py) uses the real orchestrator extractor (`extract_preference_updates`) and the real memory module with a temporary SQLite file. It runs in two separate Python processes. The second process is a simulated restart, like reopening the app with `--session-id demo-session`.

```bash
python evidence/experiments/memory_experiment.py write <temp-db-file>
python evidence/experiments/memory_experiment.py read  <temp-db-file>
```

## Output (copied from the run)

```text
Turn 1: I'm comparing savings accounts and prefer low monthly charges.
  extracted: {'product_type': 'savings account', 'fee_priority': 'low or no fees'}
  saved now: {'fee_priority': 'low or no fees', 'product_type': 'savings account'}
Turn 2: I'd like online access and no minimum balance.
  extracted: {'feature_interest': 'online access', 'min_balance_constraint': 'no minimum balance'}
  saved now: {'feature_interest': 'online access', 'fee_priority': 'low or no fees', 'min_balance_constraint': 'no minimum balance', 'product_type': 'savings account'}
Turn 3: Keep savings accounts, but prioritize branch access instead.
  extracted: {'product_type': 'savings account', 'feature_interest': 'branch access'}
  saved now: {'feature_interest': 'branch access', 'fee_priority': 'low or no fees', 'min_balance_constraint': 'no minimum balance', 'product_type': 'savings account'}
Turn 4: My salary is 50000, which one is best?
  extracted: {}
  saved now: {'feature_interest': 'branch access', 'fee_priority': 'low or no fees', 'min_balance_constraint': 'no minimum balance', 'product_type': 'savings account'}
Turn 5: Show accounts with online or branch access.
  extracted: {'feature_interest': 'branch access'}
  saved now: {'feature_interest': 'branch access', 'fee_priority': 'low or no fees', 'min_balance_constraint': 'no minimum balance', 'product_type': 'savings account'}

other-session saved: {'product_type': 'credit card'}
=== new process ===
After restart, demo-session: {'feature_interest': 'branch access', 'fee_priority': 'low or no fees', 'min_balance_constraint': 'no minimum balance', 'product_type': 'savings account'}
After restart, other-session: {'product_type': 'credit card'}
After 'clear', demo-session: {}
After 'clear', other-session: {'product_type': 'credit card'}
```

## What happened

| Check | Result |
|---|---|
| Criteria build up over turns 1-2 | Pass: all four fields saved |
| UC-04 replace (turn 3) | Pass: `online access` replaced by `branch access`; other fields kept |
| Sensitive text not stored (turn 4) | Pass: the salary sentence saved nothing |
| Survives restart | Pass: the new process read the same four criteria |
| Session separation | Pass: `other-session` kept only its own `credit card` |
| `clear` affects one session | Pass: `demo-session` emptied, `other-session` untouched |

The unit tests in `tests/test_memory.py` (26 tests, all passing) cover the same rules, plus invalid fields, corrupt or unopenable database files, and a check that error messages contain no user text.

## Limitation found

**Only one feature can be remembered, and the choice ignores word order.** In turn 5 the user asked for "online **or** branch access", but only `branch access` was saved. The orchestrator's extractor checks features in a fixed order (branch access comes first in its list) and stops at the first match. Memory stores one value per field by design, so a user who wants either feature loses one of them without being told.

Possible fixes, for the team to decide: store `feature_interest` as a short list, or make the extractor ask a clarifying question when it finds more than one feature. Both change the agreed interface, so neither was done here. This is also raised in my review of `src/orchestrator.py`.

## Problem solved during testing

The first test run on Windows failed with "file is being used by another process" when deleting the temporary database. In the corrupt-file case, `_connect()` opened a connection, failed to create the table and raised the error without closing the connection, so the file stayed locked. I fixed `_connect()` to close the connection before raising the error again. Some tests also used `with sqlite3.connect(...)`, which commits but does not close the connection, so I changed them to `contextlib.closing(...)`.

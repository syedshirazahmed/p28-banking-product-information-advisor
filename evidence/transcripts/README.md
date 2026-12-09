# Conversation transcripts

One transcript per test in `docs/TEST_PLAN.md`, produced by `python evidence/run_test_plan.py` on the integrated app. Each file records the inputs, the app's unedited answers, and `[log]` lines (saved memory after each turn and the turn time) that the script adds as evidence; the CLI user does not see the `[log]` lines.

| File | Test |
|---|---|
| `FT-01.txt` to `FT-05.txt` | One functional run per use case (UC-01 to UC-05) |
| `NE-01.txt`, `NE-02.txt` | Required edge runs: blank input; no matching product |
| `NE-03.txt`, `NE-04.txt` | Extra edge runs: sensitive input; product type changes |
| `L5-RESTART.txt` | Memory survives an app restart; `clear` works |

Re-running the script overwrites these files.

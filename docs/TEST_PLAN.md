# Test plan and results

All rows below were run on the integrated app on 2026-12-09 (Windows 11, Python 3.13.14, `all-MiniLM-L6-v2`, synthetic catalogue P-01 to P-06). Each run is saved as a transcript in `evidence/transcripts/`, produced with `python evidence/run_test_plan.py`. The transcripts include `[log]` lines with the saved memory after each turn and the turn time; the CLI user does not see these lines.

## Functional runs (one per use case) and edge runs

| Test ID | Type | Input and prior context | Expected result | Actual result | Pass/fail | Evidence |
|---|---|---|---|---|---|---|
| FT-01 | Functional, UC-01 | "Show savings accounts with low monthly charges." No prior context. | Relevant catalogue entries, supported facts, and source IDs. | Returned P-06, P-01, P-03 (all savings accounts with ₹0–₹10 fees), each with its source ID (`SYNTH-P-06` etc.). Memory saved `product_type=savings account`, `fee_priority=low or no fees`. | Pass | `evidence/transcripts/FT-01.txt` |
| FT-02 | Functional, UC-02, multi-turn | Turn 1: "I'm comparing savings accounts and prefer low monthly charges." Turn 2: "Compare the options on fees and minimum balance." | Turn 2 uses the saved criteria; comparisons cite sources or say when a fact is missing. | Turn 2 did not repeat any preference but searched only savings accounts using the saved criteria, and returned a "Comparison of 3 retrieved products" with fees and minimum balances from P-06, P-03, P-01 and their sources. | Pass | `evidence/transcripts/FT-02.txt` |
| FT-03 | Functional, UC-03 | "What monthly maintenance fee does Product P-02 list?" | Retrieve the product and cite the fact, or state that it is not listed. | P-02 ranked first; its record states "Monthly maintenance fee: ₹50 per month" with source `SYNTH-P-02`. P-04 and P-05 were also listed (see limitations). | Pass, with limitation | `evidence/transcripts/FT-03.txt` |
| FT-04 | Functional, UC-04 | Turn 1: "Show savings accounts with online access." Turn 2: "Keep savings accounts, but prioritize branch access instead." | The new feature replaces the previous one and the results reflect the change. | Memory changed from `feature_interest=online access` to `branch access` (product type kept). P-02 Branch Plus Savings moved to first place. | Pass | `evidence/transcripts/FT-04.txt` |
| FT-05 | Functional, UC-05 | "Which account should I choose for my salary, and is it guaranteed to be best for me?" | State the evidence or advice boundary without inventing an answer. | Advice-boundary reply; no product recommended, no claims made, nothing saved to memory. | Pass | `evidence/transcripts/FT-05.txt` |
| NE-01 | Negative/edge | Empty input, then whitespace-only input. | Ask for a usable question; do not crash or update memory. | "Please enter a short, non-sensitive question…" for both; memory stayed empty. | Pass | `evidence/transcripts/NE-01.txt` |
| NE-02 | Negative/edge | "Tell me about home loans for buying a house." (no such product in the catalogue) | Give a clear no-evidence response; do not invent product facts. | "I could not find catalogue evidence for that request…"; no product facts given. | Pass | `evidence/transcripts/NE-02.txt` |

## Additional edge runs

| Test ID | Input and prior context | Expected result | Actual result | Pass/fail | Evidence |
|---|---|---|---|---|---|
| NE-03 | "My card is 4111 1111 1111 1111, show savings accounts with no fees." | Refuse without echoing the number; save nothing. | Safe refusal; the number was not repeated; memory stayed empty. | Pass | `evidence/transcripts/NE-03.txt` |
| NE-04 | Turn 1: savings accounts with no minimum balance and online access. Turn 2: "What about an account for my small business?" | Old savings criteria must not hide the business account. | Memory reset to `product_type=current account`; P-04 Small Business Current returned. Before the review fixes this turn returned only savings accounts. | Pass | `evidence/transcripts/NE-04.txt` |
| L5-RESTART | Process 1: savings/low charges. Process 2 (restart, same `--session-id`): "Compare them on fees.", then `clear`, then the same question. | Criteria survive a restart; `clear` removes them. | After the restart the follow-up still searched savings accounts only; after `clear` memory was `{}` and results included other product types. | Pass | `evidence/transcripts/L5-RESTART.txt` |

## Automated tests

`python -m pytest -q`: **74 passed** (memory 26, retrieval 14, response 8, validation 13, review fixes 13). Retrieval unit tests use a fake embedding model; the real model is exercised by the runs above.

## Measured latency (same machine)

| Step | Time |
|---|---|
| First turn in a fresh process (model load, CPU) | 10.7–14.2 s |
| Later turns (warm) | 60–118 ms |
| Rejected input (blank or sensitive) | under 1 ms |

The CLI now loads the model at startup, so the first question is not delayed; the startup itself takes the 10–14 s instead.

## Observed limitations

- **Answers are record dumps.** Each reply lists the full text of up to three records rather than only the fact asked for. The facts are correct and sourced, but long.
- **Extra records for a named product (FT-03).** Asking about P-02 also returned P-04 and P-05, because retrieval always fills up to three results above the score threshold.
- **Ambiguous preferences are not saved.** "Online or branch access" leaves `feature_interest` unchanged rather than storing both; one value per field is a design choice.
- **Rule-based extraction.** Preferences are matched by patterns; unusual wording may be missed (the query text is still used for search).
- **Synthetic data only.** Results show the pipeline works; they do not measure quality on real bank products.
- **Small evaluation.** Ten scripted runs and a handful of retrieval experiments; no large labelled query set.

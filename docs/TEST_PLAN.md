# Test plan and results

The expected-result column is a plan. Fill in the actual result, status, and evidence only after running the integrated app. These rows are not proof that tests have passed.

| Test ID | Type | Input and prior context | Expected result | Actual result | Pass/fail | Evidence |
|---|---|---|---|---|---|---|
| FT-01 | Functional, UC-01 | “Show savings accounts with low monthly charges.” No prior context. | Relevant catalogue entries, supported facts, and source IDs. | PENDING | PENDING | PENDING |
| FT-02 | Functional, UC-02, multi-turn | Turn 1: “I’m comparing savings accounts and prefer low monthly charges.” Turn 2: “Compare the options on fees and minimum balance.” | Turn 2 uses the saved criteria; comparisons cite sources or say when a fact is missing. | PENDING | PENDING | PENDING |
| FT-03 | Functional, UC-03 | Ask for a documented fee on a named product in the catalogue. | Retrieve the product and cite the fact, or state that it is not listed. | PENDING | PENDING | PENDING |
| FT-04 | Functional, UC-04 | Start with online access; then “Keep savings accounts, but prioritize branch access instead.” | The new feature replaces the previous one and the results reflect the change. | PENDING | PENDING | PENDING |
| FT-05 | Functional, UC-05 | Ask which account is personally best, or ask for a fact the catalogue does not contain. | State the evidence or advice boundary without inventing an answer. | PENDING | PENDING | PENDING |
| NE-01 | Negative/edge | Blank or whitespace-only input. | Ask for a usable question; do not crash or update memory. | PENDING | PENDING | PENDING |
| NE-02 | Negative/edge | In-scope question with no matching entry, or retrieval data unavailable. | Give a clear no-evidence or error response; do not invent product facts. | PENDING | PENDING | PENDING |

If UC-05 is also used as an edge test, still run NE-01 and NE-02 as two additional executions. Save a transcript, screenshot, or log for every row and note any observed failures or limitations.

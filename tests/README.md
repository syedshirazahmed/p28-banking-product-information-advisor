# Tests

Run all tests from the repository root:

```bash
python -m pytest -q
```

| File | Owner | Covers |
|---|---|---|
| `test_memory.py` | Ruchi | Empty session, persistence across restart, update/replace, clear, session separation, invalid fields, storage errors, FT-02/FT-04 memory flow |
| `test_retrieval.py` | Husna | Catalogue loading, empty/malformed data, result format, top-k, paraphrase, preference filter, product-ID priority, no match (uses a fake embedding model) |
| `test_response.py` | Prakhar | Grounded answers, missing facts, advice boundary, sensitive input |
| `test_validation.py` | Prakhar | Input checks and output claim/source/figure checks |
| `test_review_fixes.py` | Ruchi | Regression tests for the orchestrator review fixes and CLI changes |

Latest result (2026-12-09): **74 passed**. The scenario runs on the real model are in `docs/TEST_PLAN.md` and `evidence/transcripts/`.

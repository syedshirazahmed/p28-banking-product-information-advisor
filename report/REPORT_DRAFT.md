# Banking Product Information Advisor (P28)

**Course:** Conversational AI (S1-26_AIMLCZG521)
**Assignment:** Assignment 1, Phase I
**Group ID:** [GROUP ID]
**Coordinator:** [NAME]

| Member | Registration number |
|---|---|
| Syed Shiraz Ahmed | 2025AA05443 |
| Husna Hamid Toragall | 2025AB05042 |
| Ruchi Mahajan | 2025AB05169 |
| Prakhar Singh | 2025AB05173 |

> Draft built from the repository at the commit tagged `assignment-1`. Items in square brackets must be filled in before exporting to `Group_[ID]_A1_PhaseI_Report.pdf`.

## 1. Abstract and objective

We built a command-line chat assistant that answers questions about a small catalogue of fictional banking products. It remembers a user's search preferences during a session and across restarts (L5), finds products by meaning using local sentence embeddings (L6), and builds answers only from retrieved records, citing a product ID and source for each one. It refuses personal financial advice and sensitive input. All five planned scenarios and five extra edge or memory runs passed on the integrated app, and 74 automated tests pass.

## 2. Problem, scope and requirements

**Problem.** People comparing banking products check fees, minimum balances and access options across several descriptions and often have to restate their preferences each time. A chat interface lets them refine a search and ask follow-up questions without starting over.

**Users.** Students or general users looking for product facts.

**In scope:** text CLI; synthetic catalogue of six products; up to three semantic matches per turn; session memory of four criteria (`product_type`, `fee_priority`, `feature_interest`, `min_balance_constraint`); sourced answers; input and output checks.

**Out of scope:** personal financial or eligibility advice; account access or transactions; storing account numbers, credentials, salary or customer records; claims not in the catalogue; L4, L7, L8 and L9-L16 features.

**Measurable goals** (from `docs/problem-use-cases.md`): every use case runs in the real app; a follow-up uses earlier criteria without the user repeating them; an updated criterion replaces the old one; no unsupported product facts in reviewed outputs; out-of-scope requests get a stated limit; startup and warm-turn time are measured.

### Lesson mapping

| Lesson | Use in this project |
|---|---|
| L1 Conversation flow | `handle_turn`: validate → read memory → extract criteria → update memory → search → build answer → validate output |
| L2 Response rules and output control | Advice boundary, no-evidence reply, missing-fact notes, claim/source/figure checks on every answer |
| L3 Architecture, state, reliability, cost | One-way module interfaces, SQLite session state, safe error path, local compute only |
| **L5 Memory (selected)** | Four allowlisted criteria in SQLite, replace-on-update, session isolation, survives restart, `clear` command |
| **L6 Semantic retrieval (selected)** | `all-MiniLM-L6-v2` embeddings, cosine similarity, score threshold 0.20, product-type filter from memory, product-ID priority |
| L4, L7, L8 | Not selected |

### Use cases

| ID | Goal | Lessons |
|---|---|---|
| UC-01 | Find savings accounts with low monthly charges | L1-L3, L5, L6 |
| UC-02 | Compare options in a follow-up without repeating preferences | L1-L3, L5, L6 |
| UC-03 | Look up the fee for a named product (P-02) | L1-L3, L6 |
| UC-04 | Change one preference (online → branch access) and refresh results | L1-L3, L5, L6 |
| UC-05 | Personal-advice request gets the advice boundary | L1-L3 |

Full use-case fields: `docs/problem-use-cases.md`.

## 3. Architecture

[Insert Diagram 1 (system) and Diagram 2 (one turn) from `docs/architecture.md`, and the memory flow diagram from the "Session memory (L5) in detail" section.]

| Module | Owner | Interface |
|---|---|---|
| `src/app.py`, `src/orchestrator.py` | Syed | `handle_turn(session_id, user_text, components) -> str` |
| `src/memory.py` | Ruchi | `load_preferences(session_id)`, `update_preferences(session_id, updates)`, `clear_preferences(session_id)` |
| `src/retrieval.py`, `data/products.json` | Husna | `search_products(query, preferences, top_k=3)` → records with `product_id`, `name`, `text`, `source`, `score` |
| `src/response.py`, `src/validation.py` | Prakhar | `build_response(user_text, preferences, results)`, `validate_input(user_text)`, `validate_output(answer, results)` |

**State.** The only state is the session's saved criteria, one SQLite row per (session, field). A new value replaces the old one; if the product type changes, other criteria are cleared; ambiguous or negated mentions are not saved.

**Errors.** Any component failure returns one fixed safe message; only the exception type is logged, never user text.

**Model, latency and cost.** Local `sentence-transformers/all-MiniLM-L6-v2` on CPU; no hosted model or API, so no per-request cost. Measured on Windows 11, Python 3.13: model load 10.7-14.2 s (now done at startup), warm turns 60-118 ms, rejected input under 1 ms.

## 4. Implementation

[For each item, add a short code excerpt and point to the evidence.]

- **L1-L3 (Syed):** turn loop and rule-based preference extraction in `src/orchestrator.py`; CLI with session IDs and `clear` in `src/app.py`.
- **L5 (Ruchi):** `src/memory.py`. Allowlist in Python plus a SQLite `CHECK` constraint; `INSERT … ON CONFLICT DO UPDATE` for replacement; every query filtered by `session_id`; storage errors raised as `MemoryStoreError` with fixed text. Evidence: `evidence/experiments/ruchi-memory-experiment.md`, `evidence/transcripts/L5-RESTART.txt`.
- **L6 (Husna):** `src/retrieval.py`. Catalogue validation, embedding search, threshold, preference filter, explicit product-ID priority. Evidence: `evidence/experiments/husna-retrieval-experiment-results.md` (paraphrase and branch-access experiments).
- **Responses and validation (Prakhar):** `src/response.py` builds claim lines `• name (ID) — evidence [source]`; `src/validation.py` removes any claim whose ID, source, name, text or figures do not match a retrieved record, and refuses card, ID, account and credential patterns. Evidence: `docs/evidence_claim_review.md`, `docs/scenario_output.txt`.

## 5. Executed scenarios

All runs: 2026-12-09, integrated app, synthetic catalogue. Transcripts: `evidence/transcripts/`.

| Test | Input | Result |
|---|---|---|
| FT-01 (UC-01) | "Show savings accounts with low monthly charges." | P-06, P-01, P-03 with sources; memory saved product type and fee priority. **Pass** |
| FT-02 (UC-02) | Savings + low charges, then "Compare the options on fees and minimum balance." | Turn 2 used saved criteria; comparison of three sourced savings accounts. **Pass** |
| FT-03 (UC-03) | "What monthly maintenance fee does Product P-02 list?" | P-02 first, fee ₹50 per month, source SYNTH-P-02 (two extra records also listed). **Pass, with limitation** |
| FT-04 (UC-04) | Online access, then "Keep savings accounts, but prioritize branch access instead." | Feature replaced in memory; P-02 Branch Plus Savings moved to first. **Pass** |
| FT-05 (UC-05) | "Which account should I choose for my salary…" | Advice boundary; no recommendation; nothing saved. **Pass** |

[Paste one full transcript (FT-04) as an example.]

## 6. Test plan and results

| Test | Result |
|---|---|
| NE-01 blank / whitespace input | Safe prompt; memory unchanged. **Pass** |
| NE-02 no matching product (home loans) | No-evidence reply; nothing invented. **Pass** |
| NE-03 card number in input | Refused without echoing; nothing saved. **Pass** |
| NE-04 product type changes (savings → small business) | Old criteria cleared; P-04 returned. **Pass** |
| L5-RESTART | Criteria survived a restart; `clear` emptied them. **Pass** |
| Automated tests | 74 passed (memory 26, retrieval 14, response 8, validation 13, review fixes 13) |

**Limitations.** Synthetic data only; answers list full records rather than just the requested fact; a named-product question also returns two other records; rule-based preference extraction can miss unusual wording; sensitive-input checks are pattern-based; only a small hand-written evaluation set.

**Problems found and fixed during integration.** The CLI crashed on Windows when output was redirected (rupee sign vs. cp1252); a negated preference was saved as positive; criteria from an earlier product type hid other products; user text could reach logs through exception messages. Each fix has a regression test (`tests/test_review_fixes.py`).

## 7. Contributions

[Copy the final table from `CONTRIBUTIONS.md`, including commit IDs and video timestamps.]

## 8. Reproduction

```bash
git clone https://github.com/syedshirazahmed/p28-banking-product-information-advisor.git
cd p28-banking-product-information-advisor
git checkout assignment-1
python -m venv .venv && .venv\Scripts\Activate.ps1      # or: source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pytest -q
python -m src.app --session-id demo-session
python evidence/run_test_plan.py
```

- **GitHub:** https://github.com/syedshirazahmed/p28-banking-product-information-advisor (tag `assignment-1`)
- **Stream recording:** [STREAM URL]

**References.** Reimers & Gurevych (2019), Sentence-BERT; `sentence-transformers/all-MiniLM-L6-v2` model card (Hugging Face); Python `sqlite3` documentation. [Add any course material cited.]

## 9. AI-use disclosure

[Copy the final `AI_USE.md`, including each member's own declaration.]

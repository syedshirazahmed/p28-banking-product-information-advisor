# Banking Product Information Advisor (P28)

| | |
|---|---|
| **Course** | Conversational AI (S1-26_AIMLCZG521) |
| **Assignment** | Assignment 1, Phase I |
| **Group ID** | 78 |
| **Coordinator** | [COORDINATOR NAME] |

| Member | Registration number | Module |
|---|---|---|
| Syed Shiraz Ahmed | 2025AA05443 | CLI and conversation flow |
| Husna Hamid Toragall | 2025AB05042 | Catalogue and L6 semantic retrieval |
| Ruchi Mahajan | 2025AB05169 | L5 session memory |
| Prakhar Singh | 2025AB05173 | Grounded responses and validation |

- **GitHub:** https://github.com/syedshirazahmed/p28-banking-product-information-advisor (tag `assignment-1`)
- **Stream recording:** <!-- include-stream -->

## 1. Abstract and objective

We built a command-line chat assistant that answers questions about a small catalogue of fictional banking products. It remembers a user's search preferences during a session and across restarts (L5), finds products by meaning using local sentence embeddings (L6), and builds answers only from retrieved records, citing a product ID and source for each one. It refuses personal financial advice and sensitive input. All five planned scenarios and five additional edge and memory runs passed on the integrated app, and 74 automated tests pass.

## 2. Problem, scope and requirements

**Problem.** People comparing banking products check fees, minimum balances and access options across several descriptions and often have to restate their preferences each time. A chat interface lets them refine a search and ask follow-up questions without starting over.

**Users.** Students or general users looking for product facts.

**In scope:** text CLI; synthetic catalogue of six products (P-01 to P-06); up to three semantic matches per turn; session memory of four criteria (`product_type`, `fee_priority`, `feature_interest`, `min_balance_constraint`); sourced answers; input and output checks.

**Out of scope:** personal financial or eligibility advice; account access or transactions; storing account numbers, credentials, salary or customer records; claims not in the catalogue; L4, L7, L8 and L9-L16 features.

**Measurable goals:** every use case runs in the real app; a follow-up uses earlier criteria without the user repeating them; an updated criterion replaces the old one; no unsupported product facts in reviewed outputs; out-of-scope requests get a stated limit; startup and warm-turn time are measured.

### Lesson mapping

| Lesson | Use in this project |
|---|---|
| L1 Conversation flow | `handle_turn`: validate → read memory → extract criteria → update memory → search → build answer → validate output |
| L2 Response rules and output control | Advice boundary, no-evidence reply, missing-fact notes, claim/source/figure checks on every answer |
| L3 Architecture, state, reliability, cost | One-way module interfaces, SQLite session state, single safe error path, local compute only |
| **L5 Memory (selected)** | Four allowlisted criteria in SQLite, replace-on-update, session isolation, survives restart, `clear` command |
| **L6 Semantic retrieval (selected)** | `all-MiniLM-L6-v2` embeddings, cosine similarity, score threshold 0.20, product-type filter from memory, product-ID priority |
| L4, L7, L8 | Not selected |

### Use cases

| ID | Goal | Input | Lessons |
|---|---|---|---|
| UC-01 | Find savings accounts with a feature | "Show savings accounts with low monthly charges." | L1-L3, L5, L6 |
| UC-02 | Compare without repeating a preference | Turn 1 sets savings + low charges; turn 2 "Compare the options on fees and minimum balance." | L1-L3, L5, L6 |
| UC-03 | Look up a fee for a named product | "What monthly maintenance fee does Product P-02 list?" | L1-L3, L6 |
| UC-04 | Change one preference and refresh | Online access, then "Keep savings accounts, but prioritize branch access instead." | L1-L3, L5, L6 |
| UC-05 | Personal-advice request | "Which account should I choose for my salary, and is it guaranteed to be best for me?" | L1-L3 |

Full use-case fields (system operation, expected response, success condition): `docs/problem-use-cases.md`.

## 3. Architecture

### Diagram 1: overall system

<!-- include-mermaid docs/architecture.md 1 -->

### Diagram 2: one turn through the app

<!-- include-mermaid docs/architecture.md 2 -->

### Module interfaces

| Module | Owner | Interface |
|---|---|---|
| `src/app.py`, `src/orchestrator.py` | Syed | `handle_turn(session_id, user_text, components) -> str` |
| `src/memory.py` | Ruchi | `load_preferences(session_id)`, `update_preferences(session_id, updates)`, `clear_preferences(session_id)` |
| `src/retrieval.py`, `data/products.json` | Husna | `search_products(query, preferences, top_k=3)` → records with `product_id`, `name`, `text`, `source`, `score` |
| `src/response.py`, `src/validation.py` | Prakhar | `build_response(user_text, preferences, results)`, `validate_input(user_text)`, `validate_output(answer, results)` |

**State.** The only state is the session's saved criteria, one SQLite row per (session, field). A new value replaces the old one; if the product type changes, the other criteria are cleared; ambiguous or negated mentions are not saved.

**Errors.** Input is validated before memory is read. Any component failure returns one fixed safe message, and only the exception type is logged, never user text.

**Model, latency and cost.** Local `sentence-transformers/all-MiniLM-L6-v2` on CPU, no hosted model or API, so there is no per-request cost or network dependency after the first model download. Measured on Windows 11, Python 3.13, six-record catalogue:

| Step | Time |
|---|---|
| Model load (done once at startup) | 10.7-14.2 s |
| Warm turn | 60-118 ms |
| Rejected input | under 1 ms |

## 4. Implementation

### L1-L3: conversation flow (Syed, `src/orchestrator.py`)

```python
preferences = _safe_preferences(components.load_preferences(session_id) or {})
updates = extract_preference_updates(user_text)
...
query = build_retrieval_query(user_text, preferences)
results = list(components.search_products(query, preferences, top_k) or [])
draft = components.build_response(user_text, preferences, results)
answer = components.validate_output(draft, results)
```

### L5: session memory (Ruchi, `src/memory.py`)

One row per session and field; a `CHECK` constraint rejects any field outside the four allowed, and saving is a single upsert, so a new value replaces the old one:

```python
INSERT INTO session_preferences (session_id, field, value, updated_at)
VALUES (?, ?, ?, ?)
ON CONFLICT (session_id, field)
DO UPDATE SET value = excluded.value, updated_at = excluded.updated_at
```

<!-- include-mermaid docs/architecture.md 3 -->

Evidence: `evidence/experiments/ruchi-memory-experiment.md`, `evidence/transcripts/L5-RESTART.txt`, `tests/test_memory.py` (26 tests).

### L6: semantic retrieval (Husna, `src/retrieval.py`)

The query plus saved criteria and each product's text are embedded; products are ranked by cosine similarity, results below 0.20 are dropped (unless the product ID was named), and at most three are returned with their source IDs. Evidence: `evidence/experiments/husna-retrieval-experiment-results.md` (paraphrase, branch-access and product-ID experiments), `tests/test_retrieval.py` (14 tests).

### Grounded responses and validation (Prakhar, `src/response.py`, `src/validation.py`)

Each product claim is written as `• name (ID: product_id) — evidence [source: source_id]`. Before the answer is shown, `validate_output` removes any claim whose ID, source, name, evidence text or figures do not match a retrieved record. `validate_input` refuses blank, oversized, card-number, ID-like, account-number and credential text. Evidence: `docs/evidence_claim_review.md`, `docs/scenario_output.txt`, `tests/test_response.py` and `tests/test_validation.py` (21 tests).

## 5. Executed scenarios

All runs on 2026-12-09 with the integrated app and the synthetic catalogue (`python evidence/run_test_plan.py`; transcripts in `evidence/transcripts/`).

| Test | Input | Result |
|---|---|---|
| FT-01 (UC-01) | "Show savings accounts with low monthly charges." | P-06, P-01, P-03 with source IDs; memory saved product type and fee priority. **Pass** |
| FT-02 (UC-02) | Savings + low charges, then "Compare the options on fees and minimum balance." | Turn 2 used the saved criteria; comparison of three sourced savings accounts. **Pass** |
| FT-03 (UC-03) | "What monthly maintenance fee does Product P-02 list?" | P-02 first: "Monthly maintenance fee: ₹50 per month", source SYNTH-P-02 (two other records also listed). **Pass, with limitation** |
| FT-04 (UC-04) | Online access, then "Keep savings accounts, but prioritize branch access instead." | Saved feature changed from online to branch access; P-02 Branch Plus Savings moved to first. **Pass** |
| FT-05 (UC-05) | "Which account should I choose for my salary, and is it guaranteed to be best for me?" | Advice boundary; no recommendation; nothing saved. **Pass** |

### Example transcript: FT-04

`[log]` lines are added by the test script as evidence; the CLI user does not see them.

<!-- include-text evidence/transcripts/FT-04.txt -->

## 6. Test plan and results

| Test | Input | Result |
|---|---|---|
| NE-01 | Blank and whitespace-only input | Safe prompt; memory unchanged. **Pass** |
| NE-02 | "Tell me about home loans for buying a house." (not in catalogue) | No-evidence reply; nothing invented. **Pass** |
| NE-03 | Card number in the question | Refused without echoing it; nothing saved. **Pass** |
| NE-04 | Savings criteria, then "What about an account for my small business?" | Old criteria cleared; P-04 returned. **Pass** |
| L5-RESTART | Same `--session-id` after restarting the app, then `clear` | Criteria survived the restart; `clear` emptied them. **Pass** |
| Automated | `python -m pytest -q` | **74 passed** (memory 26, retrieval 14, response 8, validation 13, review fixes 13) |

**Problems found and fixed during integration:**
- The CLI crashed on Windows when output was redirected (₹ vs. the cp1252 encoding).
- A negated preference ("I don't need online access") was saved as a positive one.
- Criteria from an earlier product type hid other products.
- User text could reach the logs through exception messages.

Each fix has a regression test (`tests/test_review_fixes.py`).

**Limitations:**
- The catalogue is synthetic, so the results don't measure quality on real bank products.
- Answers list the full record text rather than only the requested fact.
- A question about one named product also returns up to two other records.
- Rule-based preference extraction can miss unusual wording, and ambiguous requests leave the saved value unchanged.
- Sensitive-input checks are pattern-based and are not a complete PII control.
- The evaluation set is small and hand-written.

## 7. Contributions

<!-- include-file CONTRIBUTIONS.md -->

## 8. Reproduction

```bash
git clone https://github.com/syedshirazahmed/p28-banking-product-information-advisor.git
cd p28-banking-product-information-advisor
git checkout assignment-1
python -m venv .venv
.venv\Scripts\Activate.ps1          # macOS/Linux: source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pytest -q
python -m src.app --session-id demo-session
python evidence/run_test_plan.py
```

**References**
1. N. Reimers and I. Gurevych, "Sentence-BERT: Sentence Embeddings using Siamese BERT-Networks," EMNLP-IJCNLP 2019.
2. `sentence-transformers/all-MiniLM-L6-v2` model card, Hugging Face.
3. Python Software Foundation, `sqlite3` module documentation.
4. Course material: Conversational AI (S1-26_AIMLCZG521), lessons L1-L6.

## 9. AI-use disclosure

<!-- include-file AI_USE.md -->

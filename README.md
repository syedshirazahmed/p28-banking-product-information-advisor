# Banking Product Information Advisor (P28)

A Python command-line chat app that answers questions about a small catalogue of **fictional** banking products. It remembers a few search preferences across turns (L5), finds products by meaning rather than exact words (L6), and gives the product ID and source for every product fact. It does not give personal financial advice, decide eligibility, access accounts, or make transactions. Do not enter credentials, account numbers, salary, balances, or other personal financial details.

**Repository:** https://github.com/syedshirazahmed/p28-banking-product-information-advisor

## Project and team

The assignment formula selects **P28**: 5443 + 5042 + 5169 + 5173 = 20,827; (20,827 mod 50) + 1 = 28.

| Member | Registration | Module |
|---|---|---|
| Syed Shiraz Ahmed | 2025AA05443 | CLI and conversation flow (`src/app.py`, `src/orchestrator.py`), problem definition, architecture |
| Husna Hamid Toragall | 2025AB05042 | Catalogue and L6 semantic retrieval (`data/`, `src/retrieval.py`) |
| Ruchi Mahajan | 2025AB05169 | L5 session memory (`src/memory.py`) |
| Prakhar Singh | 2025AB05173 | Grounded responses and validation (`src/response.py`, `src/validation.py`) |

**Group ID:** 78. Coordinator: PENDING (group to choose).

## Design and scope

- [Problem definition and use cases](docs/problem-use-cases.md)
- [Architecture and interfaces](docs/architecture.md), including the memory design
- [Data sources](data/SOURCES.md): six synthetic records, P-01 to P-06

Phase I covers L1-L3 (conversation flow, response rules, architecture), **L5** memory and **L6** semantic retrieval. No hosted model or API key is used.

## Set up

Python 3.10 or later (tested on 3.13). From the repository root:

```bash
python -m venv .venv
source .venv/bin/activate       # macOS/Linux
# Windows PowerShell: .venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

The first run downloads the `sentence-transformers/all-MiniLM-L6-v2` embedding model (about 90 MB) from Hugging Face; later runs use the local cache.

## Run

```bash
python -m src.app
```

The app loads the search model at startup (10-15 s on CPU), prints the session ID, and then answers in about 0.1 s per question. To reopen a session and its saved preferences after a restart:

```bash
python -m src.app --session-id demo-session
```

Commands: `clear` (or `reset`, `clear preferences`) erases the session's saved preferences; `quit` exits. Saved preferences are stored in `session_memory.sqlite3` in the repository root (ignored by git); set `P28_MEMORY_DB` to use another file.

## Example conversation (abridged from `evidence/transcripts/FT-04.txt`)

```text
You: Show savings accounts with online access.
Assistant: Product information from the catalogue:
• Basic Access Savings (ID: P-06) — ... [source: SYNTH-P-06]
• Everyday Saver (ID: P-01) — ... [source: SYNTH-P-01]
• Digital Start Account (ID: P-03) — ... [source: SYNTH-P-03]
You: Keep savings accounts, but prioritize branch access instead.
Assistant: Product information from the catalogue:
• Branch Plus Savings (ID: P-02) — ... Monthly maintenance fee: ₹50 per month ... [source: SYNTH-P-02]
...
```

## Tests and evidence

```bash
python -m pytest -q                  # 74 automated tests
python evidence/run_test_plan.py     # re-runs the scenarios and rewrites evidence/transcripts/
python demo/run_scenarios.py         # response/validation module on its own (Prakhar)
```

- [Test plan and results](docs/TEST_PLAN.md): five functional runs (one per use case), two required edge runs and three extra runs, all passing, with transcripts in `evidence/transcripts/`.
- Experiments and reviews: `evidence/experiments/` (memory experiment, retrieval experiment, orchestrator review, response/validation review) and `docs/evidence_claim_review.md`.

## Limitations

- The catalogue is synthetic, so results show the pipeline works but say nothing about real bank products.
- Answers list the full text of up to three records rather than only the requested fact, and a question about one named product may also list two others.
- Preferences are extracted with simple rules. Ambiguous requests ("online or branch") leave the saved value unchanged, and unusual wording may be missed.
- Input checks for sensitive data are pattern-based and are not a complete PII control.

See [docs/TEST_PLAN.md](docs/TEST_PLAN.md) for the full list.

## Before submission

Tag the Phase I snapshot `assignment-1` and keep the same repository for Phase II. Each member completes their row in `CONTRIBUTIONS.md` (including video timestamps) and their note in `AI_USE.md`.

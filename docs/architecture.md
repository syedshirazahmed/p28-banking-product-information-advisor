# Architecture and module interfaces

## Diagram 1: overall system

```mermaid
flowchart LR
    U[User] --> CLI[Python CLI]
    CLI --> PRE[Input validation and preprocessing]
    PRE --> ORCH[Conversation orchestrator and response rules]
    ORCH -->|read session criteria| MEM[(SQLite session memory)]
    MEM --> ORCH
    ORCH -->|query plus saved criteria| RET[Semantic retrieval]
    RET -->|results, source IDs and text| ORCH
    ORCH --> RESP[Grounded response builder]
    RESP --> OUT[Output validation]
    OUT --> CLI
    CLI --> U
    ORCH -->|save allowed criteria| MEM
    RET --> DATA[(Public or synthetic catalogue)]
```

## Diagram 2: one turn through the app

```mermaid
sequenceDiagram
    actor User
    participant CLI as src/app.py
    participant V as src/validation.py
    participant O as src/orchestrator.py
    participant M as src/memory.py (SQLite)
    participant R as src/retrieval.py
    participant A as src/response.py
    User->>CLI: Text question
    CLI->>O: handle_turn(session_id, text)
    O->>V: validate_input(text)
    V-->>O: valid or safe reason
    O->>M: load_preferences(session_id) [L5 read]
    M-->>O: allowed criteria
    O->>O: extract recognized criteria and prepare query
    O->>M: update_preferences(session_id, updates) [L5 write]
    M-->>O: saved criteria
    O->>R: search_products(query, preferences, top_k=3) [L6]
    R-->>O: records with product_id, text, source and score
    O->>A: build_response(text, preferences, records)
    A-->>O: draft answer tied to the records
    O->>V: validate_output(draft, records)
    V-->>O: checked answer
    O-->>CLI: answer or safe error
    CLI-->>User: Response with source IDs
```

The first diagram shows the whole app. The second shows where memory is read and updated and how retrieved source text reaches the response checks. This is one shared application, not four separate bots.

## Who owns each part

| Part | Owner | What it does | Interface |
|---|---|---|---|
| CLI and orchestrator | Syed | Reads turns, manages the session, updates recognized criteria, calls modules, handles clarification and errors | `handle_turn(session_id, user_text, components) -> str` |
| Memory | Ruchi | Creates the local SQLite store and reads, updates, or clears session criteria | `load_preferences(session_id) -> dict`; `update_preferences(session_id, updates) -> dict`; `clear_preferences(session_id) -> None` |
| Catalogue and search | Husna | Loads the documented data and returns up to three semantic matches | `search_products(query, preferences, top_k=3) -> list[dict]`; records contain `product_id`, `name`, `text`, `source`, and `score` |
| Responses and validation | Prakhar | Builds controlled, evidence-based answers and checks inputs and outputs | `build_response(user_text, preferences, results) -> str`; `validate_input(user_text) -> (bool, reason)`; `validate_output(answer, results) -> str` |

`ConversationComponents` in `src/orchestrator.py` connects these modules. If an interface changes, update this file and the README before merging. Keep imports one-way: component modules should not import the app or orchestrator.

## What happens on a turn

1. The CLI creates a session ID or accepts `--session-id` to reopen one. The `clear` command erases that session's saved criteria.
2. The app checks the input before reading memory or searching. Invalid input is not saved.
3. The orchestrator reads the saved criteria and recognizes only `product_type`, `fee_priority`, `feature_interest`, and `min_balance_constraint`.
4. The memory module stores only those fields. A new value replaces the old value for that field. If the product type changes, the other saved criteria are cleared first, because they were chosen for the previous product. A field mentioned with two values ("online or branch") or in a negated way ("I don't need online access") is left unchanged. Other wording remains in the current search but is not saved as a preference.
5. Retrieval receives the current question and saved criteria. It returns no more than three records with source IDs and evidence text.
6. The response builder uses those records. It must cite sources, avoid guessing missing fees or terms, and say when there is not enough evidence.
7. The output check reviews the draft against the records. If a component fails, the user gets a safe error; the full question should not be written to logs.

## Session memory (L5) in detail

`src/memory.py` (owner: Ruchi) saves the search criteria for a session so a follow-up such as "Compare them on fees" can use them. It uses only the Python standard library.

```mermaid
flowchart TD
    O[Orchestrator] -->|load_preferences session_id| L[Check session ID]
    L --> Q[SELECT rows for this session only]
    Q --> F1[Keep allowed fields] --> O
    O -->|update_preferences session_id, updates| U[Check session ID and that updates is a dict]
    U --> C[Drop unknown fields, non-text, empty or over 64 characters]
    C --> W[UPSERT one row per field in one transaction]
    W --> Q
    CLI[CLI 'clear' command] -->|clear_preferences session_id| D[DELETE rows for this session only]
    W & Q & D -.->|sqlite3 error| E[MemoryStoreError with fixed message] -.-> O
```

**Storage.** The criteria are kept in the local SQLite file `session_memory.sqlite3` at the repository root, so a session can be reopened with `--session-id` after a restart. `*.sqlite3` is in `.gitignore`. The environment variable `P28_MEMORY_DB` or the `db_path=` keyword sets another file; the tests use a temporary file for each test. A connection is opened and closed for each call, which is enough for a single-user CLI.

```sql
session_preferences(
    session_id TEXT,
    field      TEXT CHECK (field IN ('fee_priority', 'feature_interest',
                                     'min_balance_constraint', 'product_type')),
    value      TEXT,
    updated_at TEXT,           -- UTC timestamp, no user text
    PRIMARY KEY (session_id, field)
)
```

**Rules the module enforces itself**, without relying on the orchestrator:

| Rule | How |
|---|---|
| Store only the four criteria | Python allowlist drops other keys; the `CHECK` constraint rejects them even if the filter is bypassed. Values must be non-empty text of at most 64 characters. |
| A new value replaces the old one (UC-04) | One row per `(session_id, field)`; saving uses `INSERT ... ON CONFLICT DO UPDATE`. Fields not mentioned keep their value. |
| Sessions are separate | Every query has `WHERE session_id = ?` with a bound parameter, so the ID is never treated as SQL. |
| Bad session IDs are rejected | Empty, non-text, or longer than 128 characters raise `ValueError`. |
| Failures are safe | Any `sqlite3.Error` becomes `MemoryStoreError` with a fixed message that contains no user text; the orchestrator returns its safe error. |
| One-way imports | Imports only the standard library, so it keeps its own copy of the allowlist. |

**Known limitations.** See `evidence/experiments/ruchi-memory-experiment.md` and `ruchi-review-orchestrator.md`.

- One value per field: "online or branch access" cannot be stored, so the saved feature is left unchanged.
- Memory checks field names, not the exact allowed values; the orchestrator checks values in `_safe_preferences`. This is to avoid two copies of the value lists drifting apart. The 64-character limit stops free text being stored.
- Saved criteria have no expiry. Anyone who knows a session ID on the same machine can reopen it, and old sessions stay until `clear` is used or the file is deleted. This is acceptable for a local demo with synthetic preferences, not for real customers.
- When the product type changes, the orchestrator clears the session's other criteria (fixed after review; see NE-04). A user who wanted to keep, for example, a fee preference must say it again.

Tests: `python -m unittest discover -s tests -v` (`tests/test_memory.py`).

## Technology choices

| Area | Planned choice | Why and what to watch for |
|---|---|---|
| Language and interface | Python 3.10+ CLI | Small and easy to run; no web deployment is needed for the demo. |
| Conversation flow | Python functions written by the team | Keeps the action flow visible and easy to explain. |
| Memory | Local SQLite file | Comes with Python and survives restarts; isolate sessions and provide a clear command. |
| Semantic retrieval | `sentence-transformers` with `all-MiniLM-L6-v2` (384 dimensions), cosine similarity, minimum score 0.20, saved product type used as a filter | Search stays local. The model loads in 10-14 s on CPU at startup; later searches take about 60-120 ms. |
| Answer construction | Templates/rules based on retrieved records | Avoids making up facts and needs no API key, though replies may be less flexible than an LLM. |
| Data | Permitted public descriptions or clearly marked synthetic records | Easy to reproduce; never describe synthetic details as real bank offers. |
| Remote model/API | None planned for Phase I | No hosted inference charge or network dependency during normal use. |

Measured on Windows 11, Python 3.13, CPU only, six-record catalogue: model load 10.7-14.2 s, warm turns 60-118 ms (see `docs/TEST_PLAN.md`). Reliability depends on a reproducible index, bounded search, sourced answers, input/output checks, and clear error paths. The planned design uses local compute and has no hosted model fee.

## Privacy and failure cases

- The input validator should reject blank, oversized, or sensitive-looking text. Do not repeat sensitive input in responses or logs.
- Handle an empty catalogue, no good match, missing product facts, retrieval errors, and database failures with clear responses. Run and record relevant edge cases.
- Memory is for search preferences, not a customer profile. Do not save account IDs, credentials, salary, balances, or financial history.
- The catalogue may be incomplete or out of date. Show where facts came from and do not guess.
- The app does not recommend a product for a person or determine eligibility.
- Phase I does not include L4 tool calls or L7-L8 RAG/agentic retrieval features.

## Evidence to save

Saved evidence: scenario transcripts in `evidence/transcripts/` (multi-turn memory, restart, sourced answers, invalid and sensitive input, no-match), paraphrase retrieval results in `evidence/experiments/husna-retrieval-experiment-results.md`, claim-to-evidence checks in `docs/evidence_claim_review.md`, and memory results in `evidence/experiments/ruchi-memory-experiment.md`.

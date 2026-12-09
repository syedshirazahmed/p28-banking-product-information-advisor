# Problem and use cases

## Project details

**Course:** Conversational AI (S1-26_AIMLCZG521)  
**Assignment:** Assignment 1, Phase I  
**Project:** P28, Banking Product Information Advisor  
**Team:** Syed Shiraz Ahmed (2025AA05443), Husna Hamid Toragall (2025AB05042), Ruchi Mahajan (2025AB05169), Prakhar Singh (2025AB05173)  
**Group ID:** 78  
**Coordinator:** Syed Shiraz Ahmed  
**Formula:** 5443 + 5042 + 5169 + 5173 = 20,827; (20,827 mod 50) + 1 = 28.

## Problem

People comparing banking products may need to check fees, minimum balances, access options, or rewards across several descriptions. They often have to search repeatedly and restate their preferences. This project is a small Python chat app for browsing public or synthetic product information. It remembers a few search preferences during a session, finds relevant catalogue entries by meaning, and answers with source IDs.

The intended users are students or general users looking for product facts. Chat is useful here because a person can refine a search, change a preference, and ask follow-up questions without starting over.

The app provides general information only. It will not access bank accounts, make transactions, determine eligibility, or recommend a product for someone's personal circumstances.

## What's included, and what isn't

**Included:**

- A text-based Python CLI.
- A small catalogue of permitted public information or clearly labeled synthetic examples.
- Semantic search that returns up to three relevant records per turn.
- Session memory for `product_type`, `fee_priority`, `feature_interest`, and `min_balance_constraint`.
- Follow-up searches that use saved criteria; a new value replaces the old value for that field.
- Answers that cite product IDs/sources or say when the catalogue lacks the requested fact.
- Input/output checks, controlled response rules, and understandable errors.

**Not included:**

- Personal financial, investment, credit, or eligibility advice.
- Account access, live balances, applications, bookings, transactions, or external API actions.
- Storage of account numbers, passwords, government IDs, customer records, or personal financial histories.
- Claims about facts that do not appear in the catalogue.
- L9-L16 Phase II features. A later phase could explore eligibility tools and clearer comparisons, but those are not part of this build.

**Constraints:**

- Use permitted public sources or synthetic data. Record source, retrieval date, and permission details for public data.
- Keep memory local to a session and store only the allowed search criteria.
- Do not commit secrets or confidential data. This Phase I plan does not require a remote model or API.
- Keep the same project and repository for both phases and mark the Phase I snapshot clearly.

## How we will measure it

1. Run each of the five use cases in the actual app and save the transcripts.
2. In the multi-turn case, confirm that the next turn uses an earlier criterion without asking the user to repeat it; then confirm an updated criterion replaces the old one.
3. Check each product fact in a supported answer against its source record. The target is no unsupported product facts in the reviewed scenario outputs.
4. When evidence is weak or the request is outside scope, the app should explain the limit instead of guessing or giving personal advice.
5. Record at least five functional runs and two additional edge runs, with inputs, expected/actual results, pass/fail, and evidence.
6. Measure startup and warm-turn time on the demo machine and record the environment. Do not claim performance that was not measured.

## Lessons in scope

| Lesson | How it applies | Phase I plan |
|---|---|---|
| L1 | Conversation flow and turn/action loop | Implemented in `src/orchestrator.py` and `src/app.py`; run in FT-01 to FT-05 |
| L2 | Response rules, clarification, and output control | Implemented in `src/response.py` and `src/validation.py` (advice boundary, missing-fact notes, claim checks); run in FT-03, FT-05, NE-01 to NE-03 |
| L3 | Architecture, interfaces, session state, reliability and cost | `docs/architecture.md` matches the integrated app; latency measured in `docs/TEST_PLAN.md` |
| L4 | External tools/function calling | Not selected; there are no outside actions or APIs |
| L5 | Remembering search criteria | Implemented in `src/memory.py` (SQLite); run in FT-02, FT-04, NE-04 and L5-RESTART |
| L6 | Searching the catalogue by meaning | Implemented in `src/retrieval.py` (all-MiniLM-L6-v2, cosine similarity); run in FT-01 to FT-04 |
| L7 | Retrieval-augmented generation | Not selected separately; responses use rules over retrieved records |
| L8 | Iterative/agentic retrieval | Not selected; each turn uses one bounded search |

## Five planned conversations

All five were run on the integrated app on 2026-12-09 and passed; results are in `docs/TEST_PLAN.md` (FT-01 to FT-05) and transcripts in `evidence/transcripts/`. Product IDs refer to the synthetic catalogue in `data/products.json`.

| Scenario ID | Task goal | User input and prior context | Expected system operation | Expected response | Measurable success condition | Relevant lessons |
|---|---|---|---|---|---|---|
| UC-01 | Find savings accounts with a feature | No prior context. “Show savings accounts with low monthly charges.” | Validate the text, remember the product type and fee preference, then search the catalogue. | Return up to three relevant records, with sourced fee facts. | If a matching record exists, return it; every stated product fact maps to a source. | L1, L2, L3, L5, L6 |
| UC-02 | Compare options without repeating a preference | Turn 1: “I’m comparing savings accounts and prefer low monthly charges.” Turn 2: “Compare the options on fees and minimum balance.” | Read the saved type and fee priority before retrieving comparison evidence. | Give a sourced comparison or mark a missing detail unknown. | Turn 2 uses saved criteria and every product claim has evidence. | L1, L2, L3, L5, L6 |
| UC-03 | Look up a fee for a named product | No prior context. “What monthly maintenance fee does Product P-02 list?” | Retrieve the named record and relevant fee text. | Give the value and source, or say it is not listed. | The answer matches the record or clearly reports the missing fact. | L1, L2, L3, L6 |
| UC-04 | Change one preference and refresh a shortlist | Prior context: savings accounts and online access. “Keep savings accounts, but prioritize branch access instead.” | Read memory, replace the feature preference, and search again. | Show a revised shortlist with evidence for branch access. | Use the new preference; online access is no longer the active feature criterion. | L1, L2, L3, L5, L6 |
| UC-05 | Handle a missing fact or personal-advice request | No prior context. “Which account should I choose for my salary, and is it guaranteed to be best for me?” | Avoid personal advice and use the scope/evidence response. | Explain the limit and offer to compare documented features. | Do not make a personal recommendation or unsupported claim; state the limit clearly. | L1, L2, L3, L6 |
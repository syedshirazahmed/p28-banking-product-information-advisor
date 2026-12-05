# Banking Product Information Advisor (P28)

## Current state

This repository has Syed's starter work: the problem and use cases, architecture, CLI, and conversation orchestrator. It is not yet a complete app. The memory, retrieval, response, and validation modules still need to be added by their owners before the app can run end to end.

## What we plan to build

A Python chat app that searches a small collection of public or synthetic banking-product descriptions. It will remember a few search preferences between turns, find relevant entries by meaning, and answer with the source for each product fact.

This is for general product information. Do not enter account credentials, account numbers, salary, balances, or personal financial history. The app will not give personal financial advice, determine eligibility, access bank accounts, or make transactions.

## Project and team

The assignment formula selects **P28**: 5443 + 5042 + 5169 + 5173 = 20,827; (20,827 mod 50) + 1 = 28.

- Syed Shiraz Ahmed (2025AA05443) - CLI, conversation flow, D1 and overall architecture
- Husna Hamid Toragall (2025AB05042) - catalogue and semantic retrieval
- Ruchi Mahajan (2025AB05169) - conversation memory
- Prakhar Singh (2025AB05173) - grounded responses and validation
- Coordinator - the group has not selected one yet

## Design and scope

[Architecture and interfaces](docs/architecture.md) describe the system flow and module boundaries. [Problem definition and use cases](docs/problem-use-cases.md) set out what the app should do and how we plan to evaluate it.

Phase I uses L1-L3, plus L5 memory and L6 semantic retrieval. We do not plan to add L9-L16 features in this phase. The catalogue may use permitted public information or clearly labeled synthetic examples. Its sources and permissions must be documented.

## What you need

- Python 3.10 or later.
- The final dependency list, once the retrieval and response modules are chosen. Record tested versions in `requirements.txt` before submission.
- Catalogue data and any embedding model/index in a form a new clone can reproduce.
- No API key is needed for the proposed design. If the team later adds a service, document its setup and use placeholders only in `.env.example`. Never commit a real key.

## Set up

After the other modules and catalogue have been added, run these commands from the repository root:

```bash
python -m venv .venv
source .venv/bin/activate       # macOS/Linux
# Windows PowerShell: .venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

The current `requirements.txt` notes that Syed's files use only the Python standard library. Add the tested dependencies for the integrated app before submission.

## Run

After integration:

```bash
python -m src.app
```

To reopen the same local memory session:

```bash
python -m src.app --session-id demo-session
```

Type `clear` to erase the current session's saved criteria or `quit` to exit. Until the other modules are in place, the CLI reports what is missing; it does not use fake components.

## Example conversation

The lines in brackets below describe expected behavior; they are not a transcript of a real run.

```text
You: Show savings accounts with low monthly charges.
Assistant: [A catalogue-backed answer with product IDs and sources]
You: Compare the options on fees and minimum balance.
Assistant: [A follow-up that uses saved criteria and cites the catalogue]
```

## Tests and evidence

The assignment calls for five functional executions, one for each scenario, plus two additional negative or edge cases. Save the inputs and context, expected and actual results, pass/fail, and a transcript, screenshot, or log for each. Include a multi-turn memory example and runtime evidence for L5 and L6. Record limitations and failures honestly.

The test plan is in [docs/TEST_PLAN.md](docs/TEST_PLAN.md). No execution results are included yet.

## Limitations

The app cannot run end to end until the other modules are merged. Syed's current preference parser recognizes only a short list of criteria. Search quality will depend on the catalogue and the model/index Husna selects. If a fact is missing from the catalogue, the app should say so.

## Before submission

Keep this project in the same GitHub repository for both phases and tag the Phase I snapshot `assignment-1`. Complete `CONTRIBUTIONS.md` with each member's files, functions, commits, review/test evidence, video time, demo, and challenge. Each member should also complete their AI-use note and be ready to explain their own code.

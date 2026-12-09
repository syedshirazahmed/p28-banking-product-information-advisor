# Experiment: preference extractor accuracy

**Owner:** Syed Shiraz Ahmed (2025AA05443)
**Date run:** 2026-12-09
**Environment:** Windows 11, Python 3.13.14

## Question

How often does `extract_preference_updates` in `src/orchestrator.py` save the right preferences, and where does it go wrong?

## What I did

Ran `python evidence/experiments/extractor_experiment.py`. It checks the extractor on 25 synthetic messages (plain requests, synonyms, changed or negated preferences, two options at once, and messages that should save nothing) against the preferences a careful reader would save. Only the extractor is called; nothing is written to memory.

## Results

**22 of 25 messages** gave exactly the expected preferences.

| Category | Exact match |
|---|---|
| Plain requests | 7/7 |
| Synonyms and other wording | 5/7 |
| Changing or negating a preference | 3/4 |
| Two options at once | 2/2 |
| Should save nothing | 5/5 |

| Field | Correct value or correctly left empty |
|---|---|
| `product_type` | 25/25 |
| `fee_priority` | 24/25 |
| `feature_interest` | 23/25 |
| `min_balance_constraint` | 25/25 |

The extractor never saved a wrong value. All three misses were preferences it failed to pick up, so the search still ran on the user's words, just without that preference remembered.

## Misses

| Message | Expected | Got | Why |
|---|---|---|---|
| "Savings account with good mobile banking." | savings account, online access | savings account | The online-access pattern only knows `online`, `internet`, `mobile app` and `digital`; "mobile banking" isn't on the list. |
| "A credit card without an annual fee." | credit card, low or no fees | credit card | The fee rule allows only `monthly` or `account` between "without" and "fee", so "an annual" breaks the match. |
| "Forget branch access, I prefer internet banking." | online access | nothing | "Forget" isn't a negation word, so both branch and online access match. The rule that ignores two-option requests ("online or branch") then saves neither. |

## Limitation found

Fixed patterns can only recognise wording someone has thought of in advance. The first two misses are vocabulary gaps and are easy to fix by adding phrases. The third is harder: the safety rule for "X or Y" can't tell it apart from "not X, Y instead", so a clear change of preference is ignored. Adding phrases like "forget", "instead of" and "rather than" would cover the common cases. A more general fix would be a small trained classifier for the preference fields, with the current rules kept as a fallback, but that adds a model and training data the Phase I design avoids.

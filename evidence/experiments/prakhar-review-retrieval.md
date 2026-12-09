# Review: Husna's semantic retrieval module (`src/retrieval.py`)

**Reviewer:** Prakhar Singh (2025AB05173)
**Module author:** Husna Hamid Toragall (2025AB05042)
**Code reviewed:** `src/retrieval.py`, `data/products.json`, `tests/test_retrieval.py` on `playground` (commit `c708361`)

> **Status: draft, not yet signed off.** Ruchi prepared these notes during integration testing, with help from Claude Code, and ran the checks below. Prakhar needs to read the code himself, rerun anything he wants to confirm, change or remove points he doesn't agree with, add his own, and then fill in the sign-off at the bottom.

## What I checked

My response and validation code depends on the records this module returns, so I mainly looked at whether every record has `product_id`, `name`, `text`, `source` and `score`, whether the `text` field can be quoted back as evidence, and how the search behaves on the questions in our test plan. I ran `python -m pytest tests/test_retrieval.py -q` (14 passed) and tried the queries below against the real model.

| Query | Saved preferences | Results (ID, score) |
|---|---|---|
| "What monthly maintenance fee does Product P-02 list?" | none | P-02 0.230, P-04 0.335, P-05 0.313 |
| "What is the fee for p-02?" | none | P-02 0.215, P-04 0.316, P-05 0.280 |
| "Tell me about P-2" | none | no results |
| "Show credit cards with cashback" | product type: credit card | no results |
| "savings account" | product type: "Savings Account" | P-01, P-06, P-02 |
| "What is the weather today?" | none | no results |

## What works well

- Every record has the five fields we agreed on, and `text` is built from the catalogue fields in a fixed order. That's what lets `validate_output` check a claim line word for word against the record.
- The catalogue is checked properly when it loads: missing fields, duplicate IDs and malformed JSON all give a clear `CatalogueError`.
- Naming a product ID puts that product first, even if its similarity score is low. That's what makes FT-03 work.
- The 0.20 threshold does its job: the weather question returns nothing, so we get the "no evidence" answer instead of random products.
- Matching on product type ignores case, so "Savings Account" from memory still works.
- The tests use a fake embedding model, so they run in under a second and don't need a download.

## Things I'd raise

| # | Finding | Why it matters | Suggestion |
|---|---|---|---|
| 1 | When a product ID is named, the other two slots are still filled, and those products score higher than the named one (P-04 0.335 vs P-02 0.230). | The answer to "what does P-02 charge?" also lists a current account and a fixed deposit. It's grounded, but confusing, and it's the FT-03 limitation in our test plan. | If the query names a product ID, return only that product (or only products from the same type). |
| 2 | IDs must be typed exactly: "P-2" finds nothing, not even a near match. | Users don't always type the leading zero. | Normalise IDs (strip leading zeros) before matching, or fall back to normal search. |
| 3 | The orchestrator recognises credit cards and personal loans, but the catalogue has none, so the product-type filter leaves an empty list. | The user gets the generic "could you name the product" reply instead of "the catalogue has no credit cards". | Either say which product types the catalogue covers in the no-evidence reply, or add a record per type. |
| 4 | Every search reloads `products.json` and re-embeds all products. | With six products it's 60-120 ms a turn, so not a problem now, but it grows with the catalogue. | Cache the product embeddings and only rebuild them when the file changes. |
| 5 | Saved product type is a hard filter. | If memory says "savings account" and the user asks about something else without naming its type, the right product can be hidden. The orchestrator now clears memory when the type changes (NE-04), which covers the common case. | Keep as is for Phase I, but list it as a limitation. |

None of these block submission. 1 and 3 would make the demo answers clearer if Husna has time.

## Sign-off

- [ ] I have read `src/retrieval.py` and agree with the findings above (edited where needed).

Signed: ____________________ Date: __________

# L6 Retrieval Experiment Results — Husna

**Project:** P28 — Banking Product Information Advisor
**Component:** Product Catalogue and Semantic Retrieval (L6)
**Experiment date:** 7 December 2026
**Environment:** Windows / PowerShell, Python 3.12.10, NumPy 2.5.5, sentence-transformers 5.7.0
**Embedding model:** `sentence-transformers/all-MiniLM-L6-v2` (384-dimensional embeddings)

## 1. Test setup

The catalogue contains six synthetic product records (P-01 to P-06). The records are illustrative coursework data and are not real bank products or offers.

The retrieval unit tests use a deterministic fake embedding model so they can run quickly without downloading a model. The real-model experiments below were run separately using Sentence Transformers and `all-MiniLM-L6-v2`.

After the initial tests, an explicit product-ID priority rule was added: when a query contains a catalogue product ID such as `P-02`, that product is placed first; the remaining products retain cosine-similarity ordering. A dedicated regression test was added for this behaviour.

The retrieval logic was later updated to apply remembered product-type preferences as a catalogue filter before semantic ranking. An explicitly mentioned product ID takes priority over this filter.

## 2. Unit-test result

Command:

```powershell
python -m pytest tests/test_retrieval.py -v
```

**14 tests passed, with zero failures (latest retrieval test run).**

The suite covers catalogue loading, empty and malformed catalogues, required fields, result contract, top-k, paraphrase retrieval, preference context, product-type filtering, blank queries, invalid top-k values, explicit product-ID priority and unrelated queries.

## 3. Real-model retrieval experiments

Scores below are the similarity scores returned by the retrieval implementation. They are ranking signals, not calibrated probabilities or confidence values.

### Experiment A — Low monthly charges

**Query:** “I want a savings account with low monthly charges”
**Expected relevant products:** P-01, P-03, P-06 (low/zero-fee savings examples)

| Rank | Retrieved product | Score |
|---:|---|---:|
| 1 | P-01 Everyday Saver | 0.63431 |
| 2 | P-03 Digital Start Account | 0.625793 |
| 3 | P-06 Basic Access Savings | 0.611863 |

**Observation:** The three retrieved products matched the intended low-cost savings-account theme.

### Experiment B — Paraphrased low-cost query

**Query:** “Show me savings accounts that do not cost much to maintain”
**Expected relevant products:** P-01, P-03, P-06

| Rank | Retrieved product | Score |
|---:|---|---:|
| 1 | P-01 Everyday Saver | 0.5664 |
| 2 | P-06 Basic Access Savings | 0.5287 |
| 3 | P-02 Branch Plus Savings | 0.5022 |

**Observation:** P-01 remained first and P-06 remained in the top three. P-02 appeared instead of P-03, so the paraphrase produced a partially consistent ranking rather than an identical ranking. This indicates that paraphrase robustness is not perfect and should be evaluated with more queries.

### Experiment C — Preference for branch access

**Query:** “Keep savings accounts, but prioritize branch access instead”
**Preferences supplied:** `product_type=savings`, `feature_interest=branch access`
**Expected relevant products:** P-02 and P-06

| Rank | Retrieved product | Score |
|---:|---|---:|
| 1 | P-02 Branch Plus Savings | 0.6069 |
| 2 | P-06 Basic Access Savings | 0.5187 |
| 3 | P-01 Everyday Saver | 0.4653 |

**Observation:** P-02, which includes branch assistance and passbook features, ranked first for the branch-access query with the supplied preferences.

### Experiment D — Explicit product-ID lookup

**Query:** “What monthly maintenance fee does Product P-02 list?”
**Expected first result:** P-02

**Initial semantic-only ranking:** P-04 (0.3355), P-05 (0.3133), P-02 (0.2305). The explicitly requested product did not rank first.

An exact product-ID priority rule was then added. After the change, the ranking began with:

| Rank | Retrieved product | Score |
|---:|---|---:|
| 1 | P-02 Branch Plus Savings | 0.2305 |
| 2 | P-04 Small Business Current | 0.3355 |
| 3 | P-05 Flexi Fixed Deposit | 0.3133 |

**Observation:** The explicit-ID rule correctly puts P-02 first. The score remains the original cosine similarity; the rule changes ordering priority and does not change the score. The remaining results are still sorted by semantic similarity.

## 4. Limitations and next evaluation

- The catalogue is synthetic, so results do not establish performance on real bank product data.
- Only a small set of hand-written queries was tested. A larger evaluation set with expected relevant IDs is needed before making broad claims about retrieval quality.
- The paraphrased low-cost query changed the third result, showing that semantically similar wording can produce ranking differences.
- Cosine similarity scores are ranking signals, not probabilities or guarantees of relevance.
- Explicit product-ID priority is a deterministic lookup rule layered on top of semantic retrieval. It should be tested with IDs in different casing and with unrelated strings that merely contain an ID-like substring before being considered robust.
- The real-model tests were manual terminal experiments; the automated unit suite uses a fake deterministic encoder and does not measure the embedding model's semantic quality.

## 5. Reproduction commands

Run from the repository root with the project virtual environment activated:

```powershell
python -m pytest tests/test_retrieval.py -v
```

Real-model checks used `search_products(...)` with the four queries documented above. The model was loaded with:

```python
from sentence_transformers import SentenceTransformer
model = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")
```

## 6. Updated unit test results

After adding the unrelated-query test, the retrieval test suite was run again.

Command:
python -m pytest tests/test_retrieval.py -v

**Result: 14 tests passed, with zero failures.**

The additional test verifies that an unrelated weather query returns no banking product results.

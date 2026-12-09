# L6 – Product Catalogue and Semantic Retrieval

**Project:** P28 – Banking Product Information Advisor
**Contributor:** Husna Hamid Toragall (2025AB05042)
**Component:** L6 – Semantic Retrieval

## 1. Objective

The objective of L6 is to retrieve relevant banking product information based on a user's query, including queries expressed through different words or paraphrases.

The component uses a local product catalogue and semantic similarity to identify relevant records. Each result includes a stable product ID, product name, relevant product text, source ID and similarity score.

The component is informational only. It does not provide personalised financial advice or make product suitability decisions.

## 2. Product Catalogue and Data Provenance

The catalogue is maintained in `data/products.json` and contains six fictional banking product records, identified by P-01 to P-06.

The examples cover savings accounts, a current account and a fixed deposit. Each record contains:

- Product ID and product name
- Product type and description
- Monthly maintenance fee
- Minimum balance
- Features and conditions
- Stable source ID

All six records are synthetic examples created for this academic demonstration. They are not actual bank products or offers.

The file `data/SOURCES.md` documents the origin of the records, creation date, permissions and fields used. No external banking product pages or customer records were used.

## 3. Retrieval Architecture

The retrieval component is implemented in `src/retrieval.py`.

The main function follows the agreed interface:

`search_products(query, preferences, top_k=3)`

The retrieval process follows these steps:

1. Load and validate the product catalogue from the JSON file.
2. Prepare searchable text from each product's name, type, description, fees, minimum balance, features and conditions.
3. Combine the user's query with the supported preference context.
4. Generate embeddings for the query and product descriptions using Sentence Transformers.
5. Calculate cosine similarity between the query embedding and product embeddings.
6. Rank products by similarity and return up to the requested number of relevant results.

The component also handles blank queries, empty catalogues, malformed JSON, missing required fields and invalid top-k values.

An exact product ID lookup is also prioritised so that a direct question about a known product can retrieve that product first.
Remembered product-type preferences are used to filter the catalogue before semantic ranking. When a user explicitly mentions a product ID, that product ID takes priority over the remembered product-type filter.

## 4. Technology Choices

The implementation uses:

- **Sentence Transformers:** `sentence-transformers/all-MiniLM-L6-v2` to generate semantic embeddings locally.
- **NumPy:** To represent embedding vectors and calculate cosine similarity.
- **JSON:** To store the product catalogue in a simple, readable and reproducible format.
- **Python:** To implement the retrieval logic and validation.

The selected embedding model provides a lightweight local approach for comparing product descriptions with natural-language queries. It avoids requiring an external retrieval API.

The model is loaded lazily and cached during execution. The model name can be configured using `P28_EMBEDDING_MODEL`.

## 5. Interface and Output

The function accepts:

| Parameter | Description |
|---|---|
| `query` | User's natural-language question |
| `preferences` | Supported product preference criteria |
| `top_k` | Maximum number of results to return; defaults to 3 |

The supported preference fields include product type, fee priority, feature interest and minimum-balance constraint.

Each returned result contains:

| Field | Description |
|---|---|
| `product_id` | Stable catalogue identifier |
| `name` | Product name |
| `text` | Searchable product information |
| `source` | Product provenance/source ID |
| `score` | Cosine similarity score |

These fields allow the response component to use retrieved information and identify its source.

## 6. Testing and Experimental Evidence

The retrieval component was tested using the following command:

`python -m pytest tests/test_retrieval.py -v`

**Latest result: 14 tests passed, with zero failures.**

The tests cover catalogue loading, empty and malformed catalogues, missing fields, top-k output, source IDs, paraphrase retrieval, preference context, blank queries, invalid top-k values, explicit product ID priority and unrelated queries.

Real-model experiments were also performed using `all-MiniLM-L6-v2`.

The experiments included:
- A low-monthly-cost savings account query.
- A paraphrased savings-account query.
- A query prioritising branch access.
- A direct question about the monthly maintenance fee of Product P-02.

The actual query inputs, ranked results, similarity scores and observations are recorded in:

`evidence/experiments/husna-retrieval-experiment-results.md`

## 7. Limitations

The current catalogue contains only six synthetic product records. Consequently, retrieval performance on this small demonstration dataset does not establish performance across real banking products.

Semantic similarity scores are ranking signals and should not be interpreted as confidence values or guarantees of correctness.

The results depend on the embedding model and the information available in the catalogue. Missing or inaccurate product information cannot be recovered through semantic search.

The implementation therefore requires a larger, verified product catalogue and additional evaluation before it could be considered for real-world banking information use.

## 8. Reproducibility

The catalogue is stored as JSON and the embedding model is loaded locally through Sentence Transformers.

The retrieval tests use a deterministic test double so that the unit tests can run without downloading the embedding model.

The real-model experiments and their observations are recorded separately in the experiment evidence file.

The retrieval component can be tested independently using the command documented above.

---

**Files owned by this component:**

- `data/products.json`
- `data/SOURCES.md`
- `src/retrieval.py`
- `tests/test_retrieval.py`
- `evidence/experiments/husna-retrieval-experiment-results.md`


"""Unit tests for P28 catalogue loading and semantic retrieval mechanics.

The tests use a deterministic embedding model, so they do not download a
model or rely on network access. Real-model retrieval experiments are
recorded separately as evidence.
"""

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np

from src import retrieval


class FakeEmbeddingModel:
    """Small deterministic vectors used only to test retrieval wiring and ranking."""

    def encode(self, texts, normalize_embeddings=False):
        if isinstance(texts, str):
            texts = [texts]
            single = True
        else:
            single = False

        vectors = []
        for text in texts:
            value = str(text).casefold()
            vector = np.zeros(6, dtype=float)

            groups = {
                "savings": ("savings", "save", "saving", "deposit account"),
                "fee": ("fee", "charge", "cost", "maintenance"),
                "branch": ("branch", "in-person", "passbook"),
                "digital": ("digital", "online", "app", "mobile", "paperless"),
                "current": ("current account", "business", "payments"),
                "fixed": ("fixed deposit", "fixed-term", "deposit period"),
            }

            for position, words in enumerate(groups.values()):
                if any(word in value for word in words):
                    vector[position] = 1.0

            vectors.append(vector)

        array = np.asarray(vectors)
        return array[0] if single else array


class CatalogueLoadingTests(unittest.TestCase):
    def test_loads_six_catalogue_records(self):
        products = retrieval.load_catalogue()
        self.assertEqual(len(products), 6)
        self.assertEqual(products[1]["product_id"], "P-02")

    def test_empty_catalogue_is_valid(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "empty.json"
            path.write_text(json.dumps({"products": []}), encoding="utf-8")
            self.assertEqual(retrieval.load_catalogue(path), [])

    def test_malformed_json_raises_catalogue_error(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "bad.json"
            path.write_text("{not valid json", encoding="utf-8")
            with self.assertRaises(retrieval.CatalogueError):
                retrieval.load_catalogue(path)

    def test_missing_required_field_raises_catalogue_error(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "missing.json"
            path.write_text(
                json.dumps({"products": [{"product_id": "P-X"}]}),
                encoding="utf-8",
            )
            with self.assertRaises(retrieval.CatalogueError):
                retrieval.load_catalogue(path)


class SearchProductsTests(unittest.TestCase):
    def setUp(self):
        self.model_patch = patch.object(
            retrieval, "_get_model", return_value=FakeEmbeddingModel()
        )
        self.model_patch.start()
        self.addCleanup(self.model_patch.stop)

    def test_returns_top_k_with_required_contract_fields(self):
        results = retrieval.search_products(
            "savings account with low monthly fee", {}, top_k=3
        )
        self.assertLessEqual(len(results), 3)
        self.assertTrue(results)

        for item in results:
            self.assertEqual(
                set(item), {"product_id", "name", "text", "source", "score"}
            )
            self.assertIsInstance(item["score"], float)
            self.assertTrue(item["source"].startswith("SYNTH-"))

    def test_explicit_product_id_is_ranked_first(self):
        results = retrieval.search_products(
            "What monthly maintenance fee does Product P-02 list?",
            {},
            top_k=3,
        )
        self.assertTrue(results)
        self.assertEqual(results[0]["product_id"], "P-02")

    def test_paraphrase_query_finds_savings_products(self):
        results = retrieval.search_products(
            "accounts for putting money aside with small charges", {}, top_k=3
        )
        self.assertTrue(
            any(
                item["product_id"] in {"P-01", "P-02", "P-03", "P-06"}
                for item in results
            )
        )

    def test_preferences_are_included_in_search_context(self):
        results = retrieval.search_products(
            "show me accounts",
            {
                "product_type": "savings account",
                "feature_interest": "branch access",
                "private_note": "ignore",
            },
        )
        self.assertTrue(results)

    def test_remembered_product_type_filters_results(self):
        results = retrieval.search_products(
            "show me accounts",
            {"product_type": "current account"},
            top_k=3,
        )
        self.assertTrue(results)
        self.assertTrue(
            all(item["product_id"] == "P-04" for item in results)
        )

    def test_explicit_product_id_overrides_remembered_product_type(self):
        results = retrieval.search_products(
            "Tell me about product P-02",
            {"product_type": "current account"},
            top_k=3,
        )
        self.assertTrue(results)
        self.assertEqual(results[0]["product_id"], "P-02")

    def test_blank_query_returns_no_results(self):
        self.assertEqual(retrieval.search_products("   ", {}), [])

    def test_invalid_top_k_is_rejected(self):
        with self.assertRaises(ValueError):
            retrieval.search_products("savings", {}, top_k=0)

    def test_empty_catalogue_returns_no_results(self):
        with patch.object(retrieval, "load_catalogue", return_value=[]):
            self.assertEqual(retrieval.search_products("savings", {}), [])

    def test_unrelated_query_returns_no_relevant_products(self):
        results = retrieval.search_products(
            "What is the weather forecast for tomorrow?",
            {},
            top_k=3,
        )
        self.assertEqual(results, [])


if __name__ == "__main__":
    unittest.main()


"""Local semantic retrieval for the P28 fictional banking-product catalogue.

The module returns evidence records; it does not generate financial advice.
The embedding model is loaded lazily so importing this module does not trigger
model downloads. The first real search downloads the configured model if it
is not already cached locally.
"""

from __future__ import annotations

import json
import os
import re
from functools import lru_cache
from pathlib import Path
from typing import Any, Mapping

import numpy as np

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CATALOGUE = PROJECT_ROOT / "data" / "products.json"
MODEL_NAME = os.getenv(
    "P28_EMBEDDING_MODEL",
    "sentence-transformers/all-MiniLM-L6-v2",
)
MIN_RELEVANCE_SCORE = float(
    os.getenv("P28_MIN_RELEVANCE_SCORE", "0.20")
)

_ALLOWED_PREFERENCES = {
    "product_type",
    "fee_priority",
    "feature_interest",
    "min_balance_constraint",
}


class CatalogueError(ValueError):
    """Raised when the product catalogue cannot be read or validated."""


@lru_cache(maxsize=1)
def _get_model():
    """Load the local sentence-transformer model once per process."""
    try:
        from sentence_transformers import SentenceTransformer
    except ImportError as exc:
        raise RuntimeError(
            "Semantic retrieval needs sentence-transformers. Install the "
            "project dependencies with: "
            "python -m pip install -r requirements.txt"
        ) from exc

    return SentenceTransformer(MODEL_NAME)


def _product_search_text(product: Mapping[str, Any]) -> str:
    """Build the text representation used for embedding and evidence display."""
    features = ", ".join(
        str(item) for item in product.get("features", [])
    )
    conditions = "; ".join(
        str(item) for item in product.get("conditions", [])
    )

    return " ".join(
        part
        for part in [
            str(product.get("name", "")),
            str(product.get("product_type", "")),
            str(product.get("description", "")),
            (
                "Monthly maintenance fee: "
                f"{product.get('monthly_maintenance_fee', 'Not listed')}"
            ),
            (
                "Minimum balance: "
                f"{product.get('minimum_balance', 'Not listed')}"
            ),
            f"Features: {features}",
            f"Conditions: {conditions}",
        ]
        if part.strip()
    )


def load_catalogue(
    path: str | Path | None = None,
) -> list[dict[str, Any]]:
    """Load and validate the JSON catalogue."""
    catalogue_path = Path(path) if path is not None else DEFAULT_CATALOGUE

    try:
        with catalogue_path.open("r", encoding="utf-8") as handle:
            payload = json.load(handle)
    except FileNotFoundError as exc:
        raise CatalogueError(
            f"Catalogue file was not found: {catalogue_path}"
        ) from exc
    except json.JSONDecodeError as exc:
        raise CatalogueError("Catalogue JSON is malformed.") from exc
    except OSError as exc:
        raise CatalogueError(
            "Catalogue file could not be read."
        ) from exc

    if (
        not isinstance(payload, dict)
        or not isinstance(payload.get("products"), list)
    ):
        raise CatalogueError(
            "Catalogue must be an object containing a products list."
        )

    products: list[dict[str, Any]] = []
    seen_ids: set[str] = set()

    for index, item in enumerate(payload["products"]):
        if not isinstance(item, dict):
            raise CatalogueError(
                f"Product at position {index} must be an object."
            )

        required = (
            "product_id",
            "name",
            "product_type",
            "description",
            "source_id",
        )

        if any(
            not isinstance(item.get(field), str)
            or not item[field].strip()
            for field in required
        ):
            raise CatalogueError(
                f"Product at position {index} is missing a required text field."
            )

        product_id = item["product_id"].strip()

        if product_id in seen_ids:
            raise CatalogueError(f"Duplicate product ID: {product_id}")

        seen_ids.add(product_id)

        for list_field in ("features", "conditions"):
            if (
                list_field in item
                and not isinstance(item[list_field], list)
            ):
                raise CatalogueError(
                    f"{list_field} must be a list for product {product_id}."
                )

        products.append(dict(item))

    return products


def _preferences_text(
    preferences: Mapping[str, Any] | None,
) -> str:
    """Include only the four low-risk preference fields agreed by the team."""
    if not isinstance(preferences, Mapping):
        return ""

    values = []

    for key in sorted(_ALLOWED_PREFERENCES):
        value = preferences.get(key)

        if isinstance(value, str) and value.strip():
            values.append(
                f"{key.replace('_', ' ')}: {value.strip()}"
            )

    return " ".join(values)


def _cosine_scores(
    query_vector: np.ndarray,
    product_vectors: np.ndarray,
) -> np.ndarray:
    """Calculate cosine similarity, safely handling zero-length vectors."""
    query_norm = np.linalg.norm(query_vector)
    product_norms = np.linalg.norm(product_vectors, axis=1)

    if query_norm == 0:
        return np.zeros(len(product_vectors), dtype=float)

    denominator = product_norms * query_norm
    safe_denominator = np.where(
        denominator == 0,
        1.0,
        denominator,
    )

    return np.dot(product_vectors, query_vector) / safe_denominator


def _find_mentioned_product_id(
    query: str,
    products: list[dict[str, Any]],
) -> str | None:
    """Find an exact catalogue product ID mentioned in the query."""
    for product in products:
        product_id = product["product_id"]

        pattern = (
            r"(?<![A-Za-z0-9])"
            + re.escape(product_id)
            + r"(?![A-Za-z0-9])"
        )

        if re.search(pattern, query, flags=re.IGNORECASE):
            return product_id

    return None


def search_products(
    query: str,
    preferences: Mapping[str, Any] | None,
    top_k: int = 3,
) -> list[dict[str, Any]]:
    """Return up to top_k semantically relevant catalogue records.

    Each result contains product_id, name, text, source, and score.
    An explicitly requested product ID takes priority over remembered
    product-type preferences.
    """
    if not isinstance(query, str) or not query.strip():
        return []

    if (
        isinstance(top_k, bool)
        or not isinstance(top_k, int)
        or top_k < 1
    ):
        raise ValueError("top_k must be a positive integer")

    products = load_catalogue()

    if not products:
        return []

    # Detect an explicitly requested product before applying preferences.
    mentioned_product_id = _find_mentioned_product_id(
        query,
        products,
    )

    # Apply a remembered product category only when no specific product
    # was explicitly requested.
    requested_type = (
        preferences.get("product_type")
        if isinstance(preferences, Mapping)
        else None
    )

    if (
        mentioned_product_id is None
        and isinstance(requested_type, str)
        and requested_type.strip()
    ):
        normalized_type = requested_type.strip().casefold()

        products = [
            product
            for product in products
            if str(product.get("product_type", "")).strip().casefold()
            == normalized_type
        ]

    if not products:
        return []

    preference_text = _preferences_text(preferences)

    search_query = " ".join(
        part
        for part in (query.strip(), preference_text)
        if part
    )

    product_texts = [
        _product_search_text(product)
        for product in products
    ]

    model = _get_model()

    query_vector = np.asarray(
        model.encode(
            search_query,
            normalize_embeddings=False,
        ),
        dtype=float,
    )

    product_vectors = np.asarray(
        model.encode(
            product_texts,
            normalize_embeddings=False,
        ),
        dtype=float,
    )

    if (
        query_vector.ndim != 1
        or product_vectors.ndim != 2
        or product_vectors.shape[0] != len(products)
    ):
        raise RuntimeError(
            "The embedding model returned an unexpected vector shape."
        )

    scores = _cosine_scores(
        query_vector,
        product_vectors,
    )

    # An explicitly requested product is ranked first.
    ranked_indices = sorted(
        range(len(products)),
        key=lambda idx: (
            0
            if products[idx]["product_id"] == mentioned_product_id
            else 1,
            -float(scores[idx]),
            products[idx]["product_id"],
        ),
    )

    results: list[dict[str, Any]] = []

    for index in ranked_indices:
        score = float(scores[index])
        product = products[index]

        # Do not discard an explicitly requested product solely because
        # its semantic score is below the normal relevance threshold.
        is_explicit_match = (
            product["product_id"] == mentioned_product_id
        )

        if score < MIN_RELEVANCE_SCORE and not is_explicit_match:
            continue

        results.append(
            {
                "product_id": product["product_id"],
                "name": product["name"],
                "text": product_texts[index],
                "source": product["source_id"],
                "score": round(score, 6),
            }
        )

        if len(results) >= top_k:
            break

    return results

"""Experiment: how well does the orchestrator's preference extractor work?

Runs src.orchestrator.extract_preference_updates on 25 synthetic user
messages and compares each result with the preferences a careful reader
would save. Some phrases are deliberately harder (synonyms, negation,
two options, wording the rules do not cover), so a perfect score is not
expected; the misses are the interesting part.

Usage, from the repository root:

    python evidence/experiments/extractor_experiment.py

Nothing is saved to memory; only the extractor is called.
"""

from __future__ import annotations

import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from src.orchestrator import extract_preference_updates  # noqa: E402

FIELDS = ("product_type", "fee_priority", "feature_interest", "min_balance_constraint")

SAVINGS = "savings account"
CURRENT = "current account"
FD = "fixed deposit"
CARD = "credit card"
LOW_FEES = "low or no fees"
NO_MIN = "no minimum balance"

# (category, message, expected preferences)
CASES: list[tuple[str, str, dict[str, str]]] = [
    # Plain requests: the rules were written for these.
    ("plain", "Show savings accounts with low monthly charges.",
     {"product_type": SAVINGS, "fee_priority": LOW_FEES}),
    ("plain", "I want a current account with branch support.",
     {"product_type": CURRENT, "feature_interest": "branch access"}),
    ("plain", "List fixed deposits.", {"product_type": FD}),
    ("plain", "Credit cards with cashback please.",
     {"product_type": CARD, "feature_interest": "cashback"}),
    ("plain", "Savings account with no minimum balance.",
     {"product_type": SAVINGS, "min_balance_constraint": NO_MIN}),
    ("plain", "Which savings accounts have online access?",
     {"product_type": SAVINGS, "feature_interest": "online access"}),
    ("plain", "Show me personal loans.", {"product_type": "personal loan"}),
    # Synonyms and other wording.
    ("synonym", "I need a checking account without fees.",
     {"product_type": CURRENT, "fee_priority": LOW_FEES}),
    ("synonym", "Any term deposits?", {"product_type": FD}),
    ("synonym", "A zero balance savings account, please.",
     {"product_type": SAVINGS, "min_balance_constraint": NO_MIN}),
    ("synonym", "What about an account for my small business?", {"product_type": CURRENT}),
    ("synonym", "Savings account with good mobile banking.",
     {"product_type": SAVINGS, "feature_interest": "online access"}),
    ("synonym", "A credit card without an annual fee.",
     {"product_type": CARD, "fee_priority": LOW_FEES}),
    ("synonym", "I want a fee-free savings account.",
     {"product_type": SAVINGS, "fee_priority": LOW_FEES}),
    # Changing or negating a preference.
    ("change", "Keep savings accounts, but prioritize branch access instead.",
     {"product_type": SAVINGS, "feature_interest": "branch access"}),
    ("change", "I don't need online access.", {}),
    ("change", "Not interested in branch visits, show digital savings accounts.",
     {"product_type": SAVINGS, "feature_interest": "online access"}),
    ("change", "Forget branch access, I prefer internet banking.",
     {"feature_interest": "online access"}),
    # Two options: nothing should be saved for that field.
    ("ambiguous", "Show accounts with online or branch access.", {}),
    ("ambiguous", "Compare savings accounts or current accounts.", {}),
    # Messages that should save nothing.
    ("nothing", "What are the key points of P-02?", {}),
    ("nothing", "Which branch of the bank issues this?", {}),
    ("nothing", "Compare the options on fees and minimum balance.", {}),
    ("nothing", "Is it guaranteed to be best for me?", {}),
    ("nothing", "Tell me about home loans.", {}),
]


def main() -> int:
    field_total: Counter[str] = Counter()
    field_right: Counter[str] = Counter()
    category_total: Counter[str] = Counter()
    category_right: Counter[str] = Counter()
    misses = []

    for category, message, expected in CASES:
        got = extract_preference_updates(message)
        exact = got == expected
        category_total[category] += 1
        category_right[category] += exact
        for field in FIELDS:
            field_total[field] += 1
            field_right[field] += got.get(field) == expected.get(field)
        print(f"{'OK  ' if exact else 'MISS'} [{category}] {message}")
        if not exact:
            print(f"      expected {expected}\n      got      {got}")
            misses.append(message)

    exact_count = len(CASES) - len(misses)
    print(f"\nExact match: {exact_count}/{len(CASES)} messages")
    print("By category:")
    for category in category_total:
        print(f"  {category:<10} {category_right[category]}/{category_total[category]}")
    print("By field (correct value or correctly left empty):")
    for field in FIELDS:
        print(f"  {field:<23} {field_right[field]}/{field_total[field]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

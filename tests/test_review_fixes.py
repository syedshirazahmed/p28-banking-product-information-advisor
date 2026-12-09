"""Regression tests for the fixes made after the orchestrator review.

See evidence/experiments/ruchi-review-orchestrator.md. Each test names the
review finding it covers. All inputs are synthetic.
"""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from src import app
from src.memory import clear_preferences, load_preferences, update_preferences
from src.orchestrator import (
    ConversationComponents,
    extract_preference_updates,
    handle_turn,
)


class ExtractionFixTests(unittest.TestCase):
    def check(self, text: str, expected: dict) -> None:
        self.assertEqual(extract_preference_updates(text), expected, text)

    def test_finding1_two_features_leave_field_unchanged(self) -> None:
        self.check("Show accounts with online or branch access.", {})

    def test_finding2_two_product_types_leave_field_unchanged(self) -> None:
        self.check("Compare savings accounts or current accounts.", {})

    def test_finding3_negated_feature_is_not_saved(self) -> None:
        self.check("I don't need online access.", {})
        self.check("I don’t need online access, I want branch support.",
                   {"feature_interest": "branch access"})

    def test_finding3_negation_stays_in_its_clause(self) -> None:
        self.check(
            "Savings accounts with no fees and online access",
            {
                "product_type": "savings account",
                "fee_priority": "low or no fees",
                "feature_interest": "online access",
            },
        )

    def test_finding4_common_words_are_not_features(self) -> None:
        self.check("What are the key points of P-02?", {})
        self.check("Which branch of the bank issues this?", {})
        self.check("Credit cards with reward points",
                   {"product_type": "credit card", "feature_interest": "rewards"})

    def test_finding6_more_no_minimum_balance_phrasings(self) -> None:
        for text in ("Show a zero balance savings account.",
                     "Savings account without a minimum balance."):
            self.check(text, {"product_type": "savings account",
                              "min_balance_constraint": "no minimum balance"})

    def test_business_account_means_current_account(self) -> None:
        self.check("What about an account for my small business?",
                   {"product_type": "current account"})

    def test_test_plan_wording_still_works(self) -> None:
        self.check("Keep savings accounts, but prioritize branch access instead.",
                   {"product_type": "savings account", "feature_interest": "branch access"})
        self.check("Compare the options on fees and minimum balance.", {})


class TurnFixTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        db = Path(self._tmp.name) / "memory.sqlite3"
        self.seen: list[dict] = []

        def search(query, preferences, top_k):
            self.seen.append(dict(preferences))
            if "explode" in query:
                raise ValueError(f"lookup failed for query: {query}")
            return []

        self.db = db
        self.components = ConversationComponents(
            load_preferences=lambda s: load_preferences(s, db_path=db),
            update_preferences=lambda s, u: update_preferences(s, u, db_path=db),
            clear_preferences=lambda s: clear_preferences(s, db_path=db),
            search_products=search,
            build_response=lambda text, prefs, results: "stub answer",
            validate_input=lambda text: (bool(text.strip()), None),
            validate_output=lambda answer, results: answer,
        )

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_finding5_new_product_type_drops_old_criteria(self) -> None:
        handle_turn("s", "Savings account with no minimum balance and online access.",
                    self.components)
        handle_turn("s", "What about an account for my small business?", self.components)
        self.assertEqual(self.seen[-1], {"product_type": "current account"})
        self.assertEqual(load_preferences("s", db_path=self.db),
                         {"product_type": "current account"})

    def test_same_product_type_keeps_other_criteria(self) -> None:
        handle_turn("s", "Show savings accounts with low monthly charges.", self.components)
        handle_turn("s", "Keep savings accounts, but prioritize branch access instead.",
                    self.components)
        self.assertEqual(self.seen[-1], {"product_type": "savings account",
                                         "fee_priority": "low or no fees",
                                         "feature_interest": "branch access"})

    def test_finding7_user_text_is_not_logged(self) -> None:
        with self.assertLogs("src.orchestrator", level="ERROR") as logs:
            answer = handle_turn("s", "explode synthetic-secret-123", self.components)
        self.assertIn("could not complete", answer)
        self.assertNotIn("synthetic-secret-123", "\n".join(logs.output))


class AppFixTests(unittest.TestCase):
    def test_finding8_session_id_pattern(self) -> None:
        for good in ("demo-session", "ft_04", "a" * 64):
            self.assertTrue(app._SESSION_ID_PATTERN.fullmatch(good), good)
        for bad in ("", "a" * 65, "has space", "../x", "x;y"):
            self.assertIsNone(app._SESSION_ID_PATTERN.fullmatch(bad), bad)

    def test_finding9_clear_command_variants(self) -> None:
        for text in ("clear", "reset", "clear preferences", "Clear memory"):
            self.assertIn(text.casefold(), app.CLEAR_COMMANDS)


if __name__ == "__main__":
    unittest.main()

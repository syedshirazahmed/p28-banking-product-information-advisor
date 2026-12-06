"""Tests for src/memory.py (L5 session memory). Owner: Ruchi Mahajan.

Run from the repository root:

    python -m unittest discover -s tests -v

Every test uses its own temporary SQLite file, so the real demo database is
never touched. All preference values are synthetic.
"""

from __future__ import annotations

import os
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from unittest import mock

from src import memory
from src.memory import (
    MemoryStoreError,
    clear_preferences,
    load_preferences,
    update_preferences,
)

REPO_ROOT = Path(__file__).resolve().parent.parent


class MemoryTestCase(unittest.TestCase):
    """Gives each test a fresh database file in a temporary folder."""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.db = Path(self._tmp.name) / "test_memory.sqlite3"

    def tearDown(self) -> None:
        self._tmp.cleanup()


class EmptySessionTests(MemoryTestCase):
    def test_new_session_returns_empty_dict(self) -> None:
        self.assertEqual(load_preferences("new-session", db_path=self.db), {})

    def test_database_file_is_created_on_first_use(self) -> None:
        nested = Path(self._tmp.name) / "sub" / "dir" / "memory.sqlite3"
        load_preferences("s1", db_path=nested)
        self.assertTrue(nested.exists())

    def test_update_with_nothing_allowed_returns_current_criteria(self) -> None:
        self.assertEqual(update_preferences("s1", {}, db_path=self.db), {})


class PersistenceTests(MemoryTestCase):
    def test_saved_criteria_can_be_loaded_back(self) -> None:
        update_preferences(
            "s1",
            {"product_type": "savings account", "fee_priority": "low or no fees"},
            db_path=self.db,
        )
        self.assertEqual(
            load_preferences("s1", db_path=self.db),
            {"product_type": "savings account", "fee_priority": "low or no fees"},
        )

    def test_criteria_survive_a_process_restart(self) -> None:
        """Write in one Python process and read in another, like reopening the CLI."""
        write = (
            "from src.memory import update_preferences;"
            "update_preferences('demo-session', {'product_type': 'savings account'})"
        )
        read = (
            "from src.memory import load_preferences;"
            "print(load_preferences('demo-session'))"
        )
        env = {**os.environ, memory.DB_PATH_ENV_VAR: str(self.db)}
        subprocess.run([sys.executable, "-c", write], cwd=REPO_ROOT, env=env, check=True)
        result = subprocess.run(
            [sys.executable, "-c", read],
            cwd=REPO_ROOT,
            env=env,
            check=True,
            capture_output=True,
            text=True,
        )
        self.assertEqual(result.stdout.strip(), "{'product_type': 'savings account'}")

    def test_env_var_selects_the_database_file(self) -> None:
        with mock.patch.dict(os.environ, {memory.DB_PATH_ENV_VAR: str(self.db)}):
            update_preferences("s1", {"product_type": "credit card"})
        self.assertEqual(
            load_preferences("s1", db_path=self.db), {"product_type": "credit card"}
        )


class UpdateAndReplaceTests(MemoryTestCase):
    def test_new_value_replaces_old_value_uc04(self) -> None:
        update_preferences(
            "s1",
            {"product_type": "savings account", "feature_interest": "online access"},
            db_path=self.db,
        )
        saved = update_preferences(
            "s1", {"feature_interest": "branch access"}, db_path=self.db
        )
        self.assertEqual(saved["feature_interest"], "branch access")
        self.assertEqual(saved["product_type"], "savings account")

    def test_replacement_leaves_one_row_per_field(self) -> None:
        for value in ("online access", "branch access", "cashback"):
            update_preferences("s1", {"feature_interest": value}, db_path=self.db)
        with closing(sqlite3.connect(self.db)) as conn:
            count = conn.execute(
                "SELECT COUNT(*) FROM session_preferences WHERE field = 'feature_interest'"
            ).fetchone()[0]
        self.assertEqual(count, 1)

    def test_update_returns_all_saved_criteria_merged(self) -> None:
        update_preferences("s1", {"product_type": "savings account"}, db_path=self.db)
        saved = update_preferences(
            "s1", {"min_balance_constraint": "no minimum balance"}, db_path=self.db
        )
        self.assertEqual(
            saved,
            {
                "product_type": "savings account",
                "min_balance_constraint": "no minimum balance",
            },
        )

    def test_values_are_trimmed(self) -> None:
        saved = update_preferences(
            "s1", {"product_type": "  savings account  "}, db_path=self.db
        )
        self.assertEqual(saved, {"product_type": "savings account"})


class ClearTests(MemoryTestCase):
    def test_clear_removes_all_criteria_for_the_session(self) -> None:
        update_preferences(
            "s1",
            {"product_type": "savings account", "fee_priority": "low or no fees"},
            db_path=self.db,
        )
        clear_preferences("s1", db_path=self.db)
        self.assertEqual(load_preferences("s1", db_path=self.db), {})

    def test_clear_on_unknown_session_is_harmless(self) -> None:
        clear_preferences("never-used", db_path=self.db)
        self.assertEqual(load_preferences("never-used", db_path=self.db), {})


class SessionSeparationTests(MemoryTestCase):
    def test_sessions_do_not_see_each_other(self) -> None:
        update_preferences("alice", {"product_type": "savings account"}, db_path=self.db)
        update_preferences("bob", {"product_type": "credit card"}, db_path=self.db)
        self.assertEqual(
            load_preferences("alice", db_path=self.db), {"product_type": "savings account"}
        )
        self.assertEqual(
            load_preferences("bob", db_path=self.db), {"product_type": "credit card"}
        )

    def test_clear_affects_only_one_session(self) -> None:
        update_preferences("alice", {"product_type": "savings account"}, db_path=self.db)
        update_preferences("bob", {"product_type": "credit card"}, db_path=self.db)
        clear_preferences("alice", db_path=self.db)
        self.assertEqual(load_preferences("alice", db_path=self.db), {})
        self.assertEqual(
            load_preferences("bob", db_path=self.db), {"product_type": "credit card"}
        )

    def test_session_id_is_not_a_pattern(self) -> None:
        """A session ID containing SQL wildcards or quotes matches only itself."""
        update_preferences("abc", {"product_type": "credit card"}, db_path=self.db)
        self.assertEqual(load_preferences("%", db_path=self.db), {})
        self.assertEqual(load_preferences("' OR '1'='1", db_path=self.db), {})


class InvalidInputTests(MemoryTestCase):
    def test_unknown_fields_are_never_stored(self) -> None:
        saved = update_preferences(
            "s1",
            {
                "product_type": "savings account",
                "salary": "synthetic-50000",
                "account_number": "synthetic-0000",
                "free_text": "synthetic note",
            },
            db_path=self.db,
        )
        self.assertEqual(saved, {"product_type": "savings account"})
        with closing(sqlite3.connect(self.db)) as conn:
            stored = [row[0] for row in conn.execute("SELECT field FROM session_preferences")]
        self.assertEqual(stored, ["product_type"])

    def test_non_string_empty_and_overlong_values_are_dropped(self) -> None:
        saved = update_preferences(
            "s1",
            {
                "product_type": 123,
                "fee_priority": "   ",
                "feature_interest": None,
                "min_balance_constraint": "x" * (memory.MAX_VALUE_LENGTH + 1),
            },
            db_path=self.db,
        )
        self.assertEqual(saved, {})

    def test_bad_session_ids_are_rejected(self) -> None:
        for bad in ("", "   ", None, 42, "x" * (memory.MAX_SESSION_ID_LENGTH + 1)):
            with self.subTest(session_id=bad):
                with self.assertRaises(ValueError):
                    load_preferences(bad, db_path=self.db)  # type: ignore[arg-type]

    def test_updates_must_be_a_mapping(self) -> None:
        with self.assertRaises(TypeError):
            update_preferences("s1", ["product_type"], db_path=self.db)  # type: ignore[arg-type]

    def test_database_rejects_unknown_field_even_without_python_filter(self) -> None:
        """The CHECK constraint is a second line of defence inside SQLite."""
        load_preferences("s1", db_path=self.db)  # creates the table
        with closing(sqlite3.connect(self.db)) as conn:
            with self.assertRaises(sqlite3.IntegrityError):
                conn.execute(
                    "INSERT INTO session_preferences VALUES ('s1', 'salary', 'x', 'now')"
                )


class StorageErrorTests(MemoryTestCase):
    def test_corrupt_database_raises_memory_store_error(self) -> None:
        self.db.write_bytes(b"this is not a sqlite database" * 100)
        for call in (
            lambda: load_preferences("s1", db_path=self.db),
            lambda: update_preferences("s1", {"product_type": "credit card"}, db_path=self.db),
            lambda: clear_preferences("s1", db_path=self.db),
        ):
            with self.assertRaises(MemoryStoreError):
                call()

    def test_unopenable_path_raises_memory_store_error(self) -> None:
        # A directory cannot be opened as a database file.
        with self.assertRaises(MemoryStoreError):
            load_preferences("s1", db_path=self._tmp.name)

    def test_error_message_contains_no_user_text(self) -> None:
        self.db.write_bytes(b"not a database" * 100)
        with self.assertRaises(MemoryStoreError) as ctx:
            update_preferences(
                "secret-session", {"product_type": "synthetic-value"}, db_path=self.db
            )
        self.assertNotIn("secret-session", str(ctx.exception))
        self.assertNotIn("synthetic-value", str(ctx.exception))


class OrchestratorIntegrationTests(MemoryTestCase):
    """Runs the real orchestrator with real memory and stub search/response.

    This checks the memory side of FT-02 and FT-04 before the retrieval and
    response modules are finished. The stubs record what memory handed on.
    """

    def setUp(self) -> None:
        super().setUp()
        from src.orchestrator import ConversationComponents, handle_turn

        self.handle_turn = handle_turn
        self.seen_preferences: list[dict] = []
        db = self.db

        def search(query, preferences, top_k):
            self.seen_preferences.append(dict(preferences))
            return []

        self.components = ConversationComponents(
            load_preferences=lambda sid: load_preferences(sid, db_path=db),
            update_preferences=lambda sid, upd: update_preferences(sid, upd, db_path=db),
            clear_preferences=lambda sid: clear_preferences(sid, db_path=db),
            search_products=search,
            build_response=lambda text, prefs, results: "stub answer",
            validate_input=lambda text: (bool(text.strip()), None),
            validate_output=lambda answer, results: answer,
        )

    def test_ft02_follow_up_uses_saved_criteria(self) -> None:
        self.handle_turn(
            "ft02",
            "I'm comparing savings accounts and prefer low monthly charges.",
            self.components,
        )
        self.handle_turn(
            "ft02", "Compare the options on fees and minimum balance.", self.components
        )
        self.assertEqual(
            self.seen_preferences[-1],
            {"product_type": "savings account", "fee_priority": "low or no fees"},
        )

    def test_ft04_new_feature_replaces_old_feature(self) -> None:
        self.handle_turn(
            "ft04", "Show savings accounts with online access.", self.components
        )
        self.assertEqual(self.seen_preferences[-1]["feature_interest"], "online access")
        self.handle_turn(
            "ft04",
            "Keep savings accounts, but prioritize branch access instead.",
            self.components,
        )
        self.assertEqual(
            self.seen_preferences[-1],
            {"product_type": "savings account", "feature_interest": "branch access"},
        )

    def test_storage_failure_gives_safe_message(self) -> None:
        self.db.write_bytes(b"not a database" * 100)
        with self.assertLogs("src.orchestrator", level="ERROR"):
            answer = self.handle_turn("s1", "Show savings accounts.", self.components)
        self.assertIn("could not complete", answer)


if __name__ == "__main__":
    unittest.main()

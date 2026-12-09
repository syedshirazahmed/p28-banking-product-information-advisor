"""L5 session memory for project P28: saved search criteria in local SQLite.

Owner: Ruchi Mahajan (2025AB05169).

The orchestrator calls three functions (see docs/architecture.md):

    load_preferences(session_id)            -> dict  (saved criteria, or {})
    update_preferences(session_id, updates) -> dict  (merge, save, return all)
    clear_preferences(session_id)           -> None  (the CLI "clear" command)

Design rules this module enforces on its own (it must not trust its caller):

* Only four search criteria are ever stored: product_type, fee_priority,
  feature_interest and min_balance_constraint. Anything else (salary,
  account numbers, free text) is dropped before it reaches the database.
* A new value for a field replaces the old one (use case UC-04).
* Every query is filtered by session_id, so sessions never see each other.
* Data lives in a local SQLite file, so a session survives an app restart.
* Storage problems raise MemoryStoreError. Its message never contains user
  text; the orchestrator catches it and shows a safe message.

Imports stay one-way: this module uses only the standard library and does not
import the app or the orchestrator, so it keeps its own copy of the allowlist.
"""

from __future__ import annotations

import os
import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Mapping

# The only fields that may be stored. Kept in sync with the orchestrator's
# extractor by hand, because this module must not import the orchestrator.
ALLOWED_FIELDS = frozenset(
    {"product_type", "fee_priority", "feature_interest", "min_balance_constraint"}
)

# Stored values are short normalized labels such as "savings account".
# The cap stops a long piece of free text from being saved under a valid key.
MAX_VALUE_LENGTH = 64
MAX_SESSION_ID_LENGTH = 128

# Default database file at the repository root. *.sqlite3 is in .gitignore,
# so saved sessions are never committed. P28_MEMORY_DB overrides the location.
_DEFAULT_DB_PATH = Path(__file__).resolve().parent.parent / "session_memory.sqlite3"
DB_PATH_ENV_VAR = "P28_MEMORY_DB"

_FIELD_LIST_SQL = ", ".join(f"'{field}'" for field in sorted(ALLOWED_FIELDS))

# One row per (session, field). The PRIMARY KEY makes "replace the old value"
# a single upsert, and the CHECK stops any other field name being written even
# if someone bypasses the Python filtering below.
_SCHEMA_SQL = f"""
CREATE TABLE IF NOT EXISTS session_preferences (
    session_id TEXT NOT NULL,
    field      TEXT NOT NULL CHECK (field IN ({_FIELD_LIST_SQL})),
    value      TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    PRIMARY KEY (session_id, field)
)
"""


class MemoryStoreError(RuntimeError):
    """The session store could not be read or written.

    The message is fixed text, so it can be logged without leaking user input.
    """


def _db_path(db_path: str | os.PathLike[str] | None) -> Path:
    """Choose the database file: explicit argument, then env var, then default."""
    if db_path is not None:
        return Path(db_path)
    env_path = os.environ.get(DB_PATH_ENV_VAR)
    return Path(env_path) if env_path else _DEFAULT_DB_PATH


def _check_session_id(session_id: Any) -> str:
    """Reject a missing or malformed session ID before touching the database."""
    if not isinstance(session_id, str) or not session_id.strip():
        raise ValueError("session_id must be a non-empty string")
    if len(session_id) > MAX_SESSION_ID_LENGTH:
        raise ValueError("session_id is too long")
    return session_id


def _clean_updates(updates: Mapping[str, Any]) -> dict[str, str]:
    """Keep only allowed fields whose value is a short, non-empty string.

    Anything else is dropped silently rather than raising: an unexpected key
    should never break a conversation turn, and it must never be stored.
    """
    cleaned: dict[str, str] = {}
    for field, value in updates.items():
        if field not in ALLOWED_FIELDS or not isinstance(value, str):
            continue
        value = value.strip()
        if value and len(value) <= MAX_VALUE_LENGTH:
            cleaned[field] = value
    return cleaned


def _connect(path: Path) -> sqlite3.Connection:
    """Open the database (creating the file and table if needed)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path, timeout=5)
    try:
        conn.execute(_SCHEMA_SQL)
    except sqlite3.Error:
        # The caller's closing() has not wrapped conn yet, so close it here;
        # otherwise a corrupt file stays locked (seen on Windows in testing).
        conn.close()
        raise
    return conn


def _read_session(conn: sqlite3.Connection, session_id: str) -> dict[str, str]:
    """Return the saved criteria for one session, filtered by the allowlist."""
    rows = conn.execute(
        "SELECT field, value FROM session_preferences WHERE session_id = ?",
        (session_id,),
    ).fetchall()
    # Filter again on read in case the file was edited outside this module.
    return {field: value for field, value in rows if field in ALLOWED_FIELDS}


def load_preferences(
    session_id: str, *, db_path: str | os.PathLike[str] | None = None
) -> dict[str, str]:
    """Return the saved criteria for this session, or {} for a new session."""
    session_id = _check_session_id(session_id)
    try:
        with closing(_connect(_db_path(db_path))) as conn:
            return _read_session(conn, session_id)
    except sqlite3.Error as exc:
        raise MemoryStoreError("Could not read saved session criteria") from exc


def update_preferences(
    session_id: str,
    updates: Mapping[str, Any],
    *,
    db_path: str | os.PathLike[str] | None = None,
) -> dict[str, str]:
    """Merge allowed updates into this session and return all saved criteria.

    Fields not mentioned in ``updates`` keep their old value; a field that is
    mentioned gets the new value (it replaces, it does not accumulate).
    """
    session_id = _check_session_id(session_id)
    if not isinstance(updates, Mapping):
        raise TypeError("updates must be a mapping of field names to values")

    cleaned = _clean_updates(updates)
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    try:
        with closing(_connect(_db_path(db_path))) as conn:
            with conn:  # one transaction: all fields are saved, or none are
                conn.executemany(
                    """
                    INSERT INTO session_preferences (session_id, field, value, updated_at)
                    VALUES (?, ?, ?, ?)
                    ON CONFLICT (session_id, field)
                    DO UPDATE SET value = excluded.value, updated_at = excluded.updated_at
                    """,
                    [(session_id, field, value, now) for field, value in cleaned.items()],
                )
            return _read_session(conn, session_id)
    except sqlite3.Error as exc:
        raise MemoryStoreError("Could not save session criteria") from exc


def clear_preferences(
    session_id: str, *, db_path: str | os.PathLike[str] | None = None
) -> None:
    """Delete every saved criterion for this session only."""
    session_id = _check_session_id(session_id)
    try:
        with closing(_connect(_db_path(db_path))) as conn:
            with conn:
                conn.execute(
                    "DELETE FROM session_preferences WHERE session_id = ?",
                    (session_id,),
                )
    except sqlite3.Error as exc:
        raise MemoryStoreError("Could not clear session criteria") from exc

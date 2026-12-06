"""L5 memory experiment (Ruchi Mahajan). Synthetic inputs only.

Runs the real orchestrator preference extractor and the real SQLite memory
module, without retrieval or response modules, in two phases so the second
phase runs in a fresh Python process (a simulated app restart):

    python evidence/experiments/memory_experiment.py write <db-file>
    python evidence/experiments/memory_experiment.py read  <db-file>
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from src.memory import clear_preferences, load_preferences, update_preferences  # noqa: E402
from src.orchestrator import extract_preference_updates  # noqa: E402

SESSION = "demo-session"
OTHER = "other-session"

TURNS = [
    "I'm comparing savings accounts and prefer low monthly charges.",
    "I'd like online access and no minimum balance.",
    "Keep savings accounts, but prioritize branch access instead.",
    "My salary is 50000, which one is best?",  # nothing here should be saved
    "Show accounts with online or branch access.",  # two features in one turn
]


def write(db: str) -> None:
    clear_preferences(SESSION, db_path=db)
    clear_preferences(OTHER, db_path=db)
    for number, text in enumerate(TURNS, start=1):
        updates = extract_preference_updates(text)
        saved = update_preferences(SESSION, updates, db_path=db) if updates else load_preferences(SESSION, db_path=db)
        print(f"Turn {number}: {text}")
        print(f"  extracted: {updates}")
        print(f"  saved now: {saved}")
    update_preferences(OTHER, {"product_type": "credit card"}, db_path=db)
    print(f"\n{OTHER} saved: {load_preferences(OTHER, db_path=db)}")


def read(db: str) -> None:
    print(f"After restart, {SESSION}: {load_preferences(SESSION, db_path=db)}")
    print(f"After restart, {OTHER}: {load_preferences(OTHER, db_path=db)}")
    clear_preferences(SESSION, db_path=db)
    print(f"After 'clear', {SESSION}: {load_preferences(SESSION, db_path=db)}")
    print(f"After 'clear', {OTHER}: {load_preferences(OTHER, db_path=db)}")


if __name__ == "__main__":
    {"write": write, "read": read}[sys.argv[1]](sys.argv[2])

"""Run the docs/TEST_PLAN.md scenarios against the integrated app and save transcripts.

Each scenario runs in a fresh Python process using the same components and
turn handling as the CLI (src.app.build_components + src.orchestrator.handle_turn),
so the inputs can be written into the transcript next to the answers.
Lines starting with "[log]" are written by this script for evidence; the CLI
user does not see them.

Usage, from the repository root with the project virtual environment active:

    python evidence/run_test_plan.py            # all scenarios
    python evidence/run_test_plan.py FT-04      # one scenario

Memory for these runs goes to evidence/transcripts/test_plan_memory.sqlite3
(ignored by git), which is deleted at the start of a full run.
"""

from __future__ import annotations

import os
import platform
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))  # so "src" imports work when run as a script
OUT = ROOT / "evidence" / "transcripts"
DB = OUT / "test_plan_memory.sqlite3"

# id: (title, session id, [turns]). A turn of None marks an app restart:
# the remaining turns run in a new process with the same session ID.
SCENARIOS: dict[str, tuple[str, str, list[str | None]]] = {
    "FT-01": ("UC-01 find savings accounts with a feature", "ft-01",
              ["Show savings accounts with low monthly charges."]),
    "FT-02": ("UC-02 multi-turn comparison using saved criteria", "ft-02",
              ["I'm comparing savings accounts and prefer low monthly charges.",
               "Compare the options on fees and minimum balance."]),
    "FT-03": ("UC-03 fee for a named product", "ft-03",
              ["What monthly maintenance fee does Product P-02 list?"]),
    "FT-04": ("UC-04 change one preference", "ft-04",
              ["Show savings accounts with online access.",
               "Keep savings accounts, but prioritize branch access instead."]),
    "FT-05": ("UC-05 personal-advice request", "ft-05",
              ["Which account should I choose for my salary, and is it guaranteed to be best for me?"]),
    "NE-01": ("Blank and whitespace-only input", "ne-01", ["", "   "]),
    "NE-02": ("In-scope question with no matching catalogue entry", "ne-02",
              ["Tell me about home loans for buying a house."]),
    "NE-03": ("Sensitive-looking input is refused and not saved", "ne-03",
              ["My card is 4111 1111 1111 1111, show savings accounts with no fees."]),
    "NE-04": ("Product type changes, so old criteria are dropped", "ne-04",
              ["Show savings accounts with no minimum balance and online access.",
               "What about an account for my small business?"]),
    "L5-RESTART": ("Saved criteria survive an app restart; clear works", "l5-restart",
                   ["I'm comparing savings accounts and prefer low monthly charges.",
                    None,
                    "Compare them on fees.",
                    "clear",
                    "Compare them on fees."]),
}


def run_turns(session_id: str, turns: list[str]) -> None:
    """Child process: answer the turns exactly as the CLI loop would."""
    from src.app import CLEAR_COMMANDS, build_components
    from src.memory import load_preferences
    from src.orchestrator import handle_turn

    components = build_components()
    for text in turns:
        print(f"You: {text}")
        start = time.perf_counter()
        if text.casefold().rstrip(".!") in CLEAR_COMMANDS:
            components.clear_preferences(session_id)
            answer = "Your saved search criteria for this demo session have been cleared."
        else:
            answer = handle_turn(session_id, text.strip(), components)
        elapsed_ms = (time.perf_counter() - start) * 1000
        print(f"Assistant: {answer}")
        print(f"[log] saved criteria after this turn: {load_preferences(session_id)}")
        print(f"[log] turn time: {elapsed_ms:.0f} ms\n")


def run_scenario(scenario_id: str) -> tuple[Path, bool]:
    title, session_id, turns = SCENARIOS[scenario_id]
    env = {**os.environ, "P28_MEMORY_DB": str(DB), "PYTHONIOENCODING": "utf-8",
           "HF_HUB_DISABLE_PROGRESS_BARS": "1", "HF_HUB_VERBOSITY": "error",
           "TRANSFORMERS_VERBOSITY": "error"}

    # Split the turns into separate processes at each restart marker.
    groups: list[list[str]] = [[]]
    for turn in turns:
        if turn is None:
            groups.append([])
        else:
            groups[-1].append(turn)

    lines = [
        f"Scenario: {scenario_id} - {title}",
        f"Run at: {datetime.now().isoformat(timespec='seconds')}",
        f"Environment: {platform.system()} {platform.release()}, Python {platform.python_version()}",
        f"Session ID: {session_id}",
        "Command: python evidence/run_test_plan.py " + scenario_id,
        "",
    ]
    ok = True
    for number, group in enumerate(groups, start=1):
        if len(groups) > 1:
            lines.append(f"=== Process {number} (app {'started' if number == 1 else 'restarted'}) ===")
        child = subprocess.run(
            [sys.executable, __file__, "--child", session_id, *group],
            cwd=ROOT, env=env, capture_output=True, text=True, encoding="utf-8",
        )
        lines.append(child.stdout.rstrip())
        if child.returncode != 0:
            lines.append(f"[log] process exited with code {child.returncode}")
            lines.append(child.stderr.rstrip())
        lines.append("")
        ok = ok and child.returncode == 0

    path = OUT / f"{scenario_id}.txt"
    path.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")
    return path, ok


def main(argv: list[str]) -> int:
    if argv and argv[0] == "--child":
        run_turns(argv[1], argv[2:])
        return 0
    chosen = argv or list(SCENARIOS)
    if not argv and DB.exists():
        DB.unlink()
    failed = 0
    for scenario_id in chosen:
        path, ok = run_scenario(scenario_id)
        failed += not ok
        print(f"{'Saved' if ok else 'FAILED, see'} {path.relative_to(ROOT)}")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))

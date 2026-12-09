"""CLI entry point for the integrated P28 application.

The three member-owned modules are imported here only at startup. Add them to
``src`` when their owners' implementations are ready, keeping their interfaces
aligned with ``docs/architecture.md``.
"""

from __future__ import annotations

import argparse
import logging
import os
import re
import sys
from uuid import uuid4

from src.orchestrator import ConversationComponents, handle_turn

# Keep model-download progress bars and Hugging Face notices out of the chat.
for _name in ("HF_HUB_DISABLE_PROGRESS_BARS", "TRANSFORMERS_NO_ADVISORY_WARNINGS"):
    os.environ.setdefault(_name, "1")
for _name in ("HF_HUB_VERBOSITY", "TRANSFORMERS_VERBOSITY"):
    os.environ.setdefault(_name, "error")

CLEAR_COMMANDS = {"clear", "reset", "clear preferences", "clear memory"}
_SESSION_ID_PATTERN = re.compile(r"[A-Za-z0-9_-]{1,64}")


def _use_utf8_output() -> None:
    """Print catalogue text such as the rupee sign on any Windows console.

    Without this, redirecting output to a file on Windows uses cp1252 and the
    app crashes on the first answer that contains a rupee amount.
    """
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass


def _warm_up(components: ConversationComponents) -> None:
    """Load the embedding model once at startup so the first answer is not slow."""
    print("Loading the search model (the first run may download it)...")
    try:
        components.search_products("savings account", {}, 1)
    except Exception:
        # A real search will report a safe error later; do not stop the app here.
        logging.warning("Search model could not be preloaded")


def build_components() -> ConversationComponents:
    """Wire the member-owned modules into the conversation workflow."""
    try:
        from src.memory import load_preferences, update_preferences, clear_preferences
        from src.retrieval import search_products
        from src.response import build_response
        from src.validation import validate_input, validate_output
    except ImportError as exc:
        raise RuntimeError(
            "The integrated app is not ready yet. Add the member-owned modules "
            "src/memory.py, src/retrieval.py, src/response.py, and "
            "src/validation.py, then match their functions to "
            "docs/architecture.md."
        ) from exc

    return ConversationComponents(
        load_preferences=load_preferences,
        update_preferences=update_preferences,
        clear_preferences=clear_preferences,
        search_products=search_products,
        build_response=build_response,
        validate_input=validate_input,
        validate_output=validate_output,
    )


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Informational chat over a public or synthetic banking-product catalogue."
    )
    parser.add_argument(
        "--session-id",
        default=None,
        help="Reuse a local demo session ID to continue its saved criteria.",
    )
    args = parser.parse_args()
    if args.session_id is not None and not _SESSION_ID_PATTERN.fullmatch(args.session_id):
        parser.error("--session-id must be 1-64 letters, digits, '-' or '_'")

    _use_utf8_output()
    logging.basicConfig(level=logging.WARNING, format="%(levelname)s: %(message)s")
    try:
        components = build_components()
    except RuntimeError as exc:
        parser.exit(status=2, message=f"{exc}\n")

    session_id = args.session_id or uuid4().hex
    print("P28 Banking Product Information Advisor")
    print("Informational product descriptions only. Do not enter account or personal financial details.")
    print("All catalogue products are fictional examples, not real bank offers.")
    _warm_up(components)
    print(f"Session: {session_id}")
    print("Type 'quit' to end this session or 'clear' to clear its saved criteria.\n")

    while True:
        try:
            user_text = input("You: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nGoodbye.")
            return 0

        if user_text.casefold() in {"quit", "exit"}:
            print("Goodbye.")
            return 0
        if user_text.casefold().rstrip(".!") in CLEAR_COMMANDS:
            try:
                components.clear_preferences(session_id)
                print("Assistant: Your saved search criteria for this demo session have been cleared.\n")
            except Exception:
                logging.exception("Could not clear demo-session criteria")
                print("Assistant: I could not clear the saved criteria. Please restart and try again.\n")
            continue

        answer = handle_turn(session_id, user_text, components)
        print(f"Assistant: {answer}\n")


if __name__ == "__main__":
    raise SystemExit(main())

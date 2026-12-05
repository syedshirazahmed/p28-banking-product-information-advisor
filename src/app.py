"""CLI entry point for the integrated P28 application.

The three member-owned modules are imported here only at startup. Add them to
``src`` when their owners' implementations are ready, keeping their interfaces
aligned with ``docs/architecture.md``.
"""

from __future__ import annotations

import argparse
import logging
from uuid import uuid4

from src.orchestrator import ConversationComponents, handle_turn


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

    logging.basicConfig(level=logging.WARNING, format="%(levelname)s: %(message)s")
    try:
        components = build_components()
    except RuntimeError as exc:
        parser.exit(status=2, message=f"{exc}\n")

    session_id = args.session_id or uuid4().hex
    print("P28 Banking Product Information Advisor")
    print("Informational product descriptions only. Do not enter account or personal financial details.")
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
        if user_text.casefold() == "clear":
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

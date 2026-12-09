"""Conversation workflow and integration boundary for project P28.

This module owns the turn loop and a small, explicit preference extractor.
Persistence, retrieval, answer writing, and validation are supplied by the
other module owners through the agreed callable interfaces.
"""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass
from typing import Any, Callable, Mapping, Sequence

logger = logging.getLogger(__name__)

PreferenceMap = dict[str, Any]
ProductResult = Mapping[str, Any]


@dataclass(frozen=True)
class ConversationComponents:
    """Functions supplied by the memory, retrieval, response, and validation modules."""

    load_preferences: Callable[[str], PreferenceMap]
    update_preferences: Callable[[str, PreferenceMap], PreferenceMap | None]
    clear_preferences: Callable[[str], None]
    search_products: Callable[[str, PreferenceMap, int], Sequence[ProductResult]]
    build_response: Callable[[str, PreferenceMap, Sequence[ProductResult]], str]
    validate_input: Callable[[str], tuple[bool, str | None]]
    validate_output: Callable[[str, Sequence[ProductResult]], str]


_PRODUCT_TYPES = {
    "savings account": (r"\bsavings? accounts?\b", "savings account"),
    "current account": (
        r"\bcurrent accounts?\b|\bchecking accounts?\b|\bbusiness accounts?\b"
        r"|\baccounts? for (my |a )?(small )?business\b",
        "current account",
    ),
    "fixed deposit": (r"\bfixed deposits?\b|\bterm deposits?\b", "fixed deposit"),
    "credit card": (r"\bcredit cards?\b", "credit card"),
    "personal loan": (r"\bpersonal loans?\b", "personal loan"),
}

_FEATURES = {
    "branch access": (
        r"\b(branch (access|banking|support|service|assistance|visits?)"
        r"|visit(ing)? a branch|in.person|counter service)\b"
    ),
    "online access": r"\b(online|internet|mobile app|digital)\b",
    "cashback": r"\bcashback\b",
    "rewards": r"\b(rewards?|reward points|loyalty points)\b",
    "international use": r"\b(international|overseas|foreign transaction)\b",
    "interest rate": r"\b(high(er)?\s+interest|best\s+interest|interest\s+rate)\b",
}

_ALLOWED_VALUES = {
    "product_type": {value for _, value in _PRODUCT_TYPES.values()},
    "fee_priority": {"low or no fees"},
    "feature_interest": set(_FEATURES),
    "min_balance_constraint": {"no minimum balance", "low minimum balance"},
}


def _safe_preferences(values: Mapping[str, Any]) -> PreferenceMap:
    """Keep only known criteria; never pass arbitrary stored text onward."""
    safe: PreferenceMap = {}
    for key, allowed in _ALLOWED_VALUES.items():
        value = values.get(key)
        if isinstance(value, str) and value in allowed:
            safe[key] = value
    return safe


def extract_preference_updates(user_text: str) -> PreferenceMap:
    """Extract only a small allowlist of explicit catalogue search criteria.

    This rule-based parser is intentionally narrow and inspectable. It is not a
    general financial profile extractor. Unrecognized wording remains in the
    current query and is still available to the retrieval component.
    """
    text = user_text.casefold().replace("’", "'")
    updates: PreferenceMap = {}

    # If two different values are mentioned ("savings or current accounts",
    # "online or branch access"), the field is left unchanged rather than
    # guessing one of them. Negated mentions ("I don't need online access")
    # are never saved.
    product_types = {
        normalized
        for pattern, normalized in _PRODUCT_TYPES.values()
        if _positive_match(pattern, text)
    }
    if len(product_types) == 1:
        updates["product_type"] = product_types.pop()

    fee_terms = (
        r"\b(no|without|avoid|low)\s+(monthly\s+)?"
        r"(account\s+)?(fees?|charges?)\b|\bfee[- ]free\b"
    )
    if re.search(fee_terms, text):
        updates["fee_priority"] = "low or no fees"

    features = {label for label, pattern in _FEATURES.items() if _positive_match(pattern, text)}
    if len(features) == 1:
        updates["feature_interest"] = features.pop()

    no_minimum = (
        r"\b(no|zero)\s+(minimum\s+)?balance\b"
        r"|\bwithout\s+(a\s+|any\s+)?minimum\s+balance\b|\bzero[- ]balance\b"
    )
    if re.search(no_minimum, text):
        updates["min_balance_constraint"] = "no minimum balance"
    elif re.search(r"\blow\s+minimum\s+balance\b", text):
        updates["min_balance_constraint"] = "low minimum balance"

    return updates


# A negation word up to two words before a match, in the same clause:
# "don't need online", "not interested in branch", "no digital".
_NEGATION_BEFORE = re.compile(
    r"\b(not|no|don't|do not|doesn't|never|without|isn't)\b(\W+\w+){0,2}\W*$"
)
# Clause boundaries, so "no fees and online access" does not negate "online".
_CLAUSE_BREAK = re.compile(r"\b(?:and|but|or|while|instead)\b|[,;.]")


def _positive_match(pattern: str, text: str) -> bool:
    """True if the pattern occurs at least once without a negation just before it."""
    for match in re.finditer(pattern, text):
        clause = _CLAUSE_BREAK.split(text[: match.start()])[-1]
        if not _NEGATION_BEFORE.search(clause):
            return True
    return False


def build_retrieval_query(user_text: str, preferences: Mapping[str, Any]) -> str:
    """Combine the current request with retained criteria for semantic search."""
    retained = [
        str(value)
        for key, value in preferences.items()
        if value not in (None, "", [], {})
        and key in {
            "product_type",
            "fee_priority",
            "feature_interest",
            "min_balance_constraint",
        }
    ]
    if not retained:
        return user_text.strip()
    return f"{user_text.strip()} Relevant preferences: {', '.join(retained)}"


def _input_result(value: Any) -> tuple[bool, str | None]:
    """Normalize the agreed validator result and fail closed on bad contracts."""
    if not isinstance(value, tuple) or len(value) != 2 or not isinstance(value[0], bool):
        raise TypeError("validate_input must return (bool, reason_or_none)")
    return value[0], value[1]


def handle_turn(
    session_id: str,
    user_text: str,
    components: ConversationComponents,
    *,
    top_k: int = 3,
) -> str:
    """Run one validated, context-aware turn and return a checked response."""
    if not isinstance(session_id, str) or not session_id.strip():
        return "I could not start this conversation. Please restart the application."
    if not isinstance(user_text, str):
        return "Please enter your question as text."

    try:
        is_valid, _ = _input_result(components.validate_input(user_text))
        if not is_valid:
            # Do not echo a validator reason that might quote sensitive input.
            return "Please enter a short, non-sensitive question about catalogue information."

        # L5: read prior criteria before processing this turn.
        preferences = _safe_preferences(components.load_preferences(session_id) or {})

        # Update only recognized, low-risk search criteria. The memory module
        # owns persistence and must enforce the same allowlist.
        updates = extract_preference_updates(user_text)
        new_type = updates.get("product_type")
        if new_type and preferences.get("product_type") not in (None, new_type):
            # Criteria chosen for the previous product type (for example a
            # savings account's minimum balance) should not filter the new one.
            components.clear_preferences(session_id)
            preferences = {}
        if updates:
            saved = components.update_preferences(session_id, updates)
            preferences = _safe_preferences(saved) if saved is not None else _safe_preferences(
                components.load_preferences(session_id) or {}
            )

        # L6: search the current request together with remembered criteria.
        query = build_retrieval_query(user_text, preferences)
        results = list(components.search_products(query, preferences, top_k) or [])

        # The response component must handle empty/weak evidence without
        # inventing product facts. Output validation checks grounding/source use.
        draft = components.build_response(user_text, preferences, results)
        if not isinstance(draft, str):
            raise TypeError("build_response must return text")
        answer = components.validate_output(draft, results)
        if not isinstance(answer, str) or not answer.strip():
            raise TypeError("validate_output must return non-empty text")
        return answer
    except Exception as exc:
        # Keep user data out of logs: an exception message from a component
        # could quote the query, so log only the exception type.
        logger.error("Conversation turn failed (%s)", type(exc).__name__)
        return (
            "I could not complete that product search just now. "
            "Please try again, or ask about a feature listed in the product catalogue."
        )

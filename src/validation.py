"""Input and output validation for the P28 Banking Product Information Advisor.

Owner: Prakhar Singh (grounded response and output validation).

Scope: informational product catalogue only. These checks are simple
pattern rules for a demo. They are NOT a fraud, KYC or PII control, and
they will miss sensitive data written in unusual formats.
"""
import re

MAX_INPUT_CHARS = 1000

_CARD_CANDIDATE = re.compile(r"(?<!\d)(?:\d[ -]?){12,18}\d(?!\d)")
_AADHAAR_LIKE = re.compile(r"(?<!\d)\d{4}[ -]?\d{4}[ -]?\d{4}(?!\d)")
_PAN_LIKE = re.compile(r"\b[A-Z]{5}\d{4}[A-Z]\b")
_ACCOUNT_CONTEXT = re.compile(
    r"\b(account|a/c|acct)\s*(no\.?|number|#)?\s*:?\s*\d{8,18}\b", re.IGNORECASE
)
_CREDENTIAL_WORDS = re.compile(r"\b(password|passcode|otp|cvv|cvc)\b", re.IGNORECASE)

# Bullet claim convention used by response.py:
# • <name> (ID: <product_id>) — <evidence text> [source: <source>]
_CLAIM_LINE = re.compile(
    r"^• (?P<name>.+?) \(ID: (?P<pid>[^)]+)\) — (?P<snippet>.+) \[source: (?P<source>[^\]]+)\]$"
)
_FIGURE = re.compile(r"(?:₹|Rs\.?\s?)\s?\d[\d,]*(?:\.\d+)?|\d+(?:\.\d+)?\s?%")


def _luhn_ok(digits: str) -> bool:
    total = 0
    for i, ch in enumerate(reversed(digits)):
        d = int(ch)
        if i % 2 == 1:
            d *= 2
            if d > 9:
                d -= 9
        total += d
    return total % 10 == 0


def _norm(text: str) -> str:
    return re.sub(r"\s+", " ", str(text)).strip().lower()


def _figure_key(fig: str) -> str:
    return re.sub(r"[^\d.]", "", fig).rstrip(".")


def _figures(text: str) -> set:
    return {_figure_key(f) for f in _FIGURE.findall(str(text))}


def validate_input(user_text):
    """Return (ok, reason). Reasons never echo the sensitive text itself."""
    if not isinstance(user_text, str) or not user_text.strip():
        return False, "blank_input"
    if len(user_text) > MAX_INPUT_CHARS:
        return False, "input_too_long"
    for m in _CARD_CANDIDATE.finditer(user_text):
        digits = re.sub(r"\D", "", m.group(0))
        if 13 <= len(digits) <= 19 and _luhn_ok(digits):
            return False, "sensitive_data:card_number"
    if _AADHAAR_LIKE.search(user_text):
        return False, "sensitive_data:national_id_like"
    if _PAN_LIKE.search(user_text):
        return False, "sensitive_data:tax_id_like"
    if _ACCOUNT_CONTEXT.search(user_text):
        return False, "sensitive_data:account_number"
    if _CREDENTIAL_WORDS.search(user_text):
        return False, "sensitive_data:credential"
    return True, "ok"


def validate_output_detailed(answer: str, results: list):
    """Return (clean_answer, removed_reasons). Removes claims that cannot be
    matched to a retrieved record. Logs nothing that echoes answer text."""
    by_id = {str(r.get("product_id")): r for r in results}
    all_figures = set()
    for r in results:
        all_figures |= _figures(r.get("text", ""))

    kept, removed = [], []
    for line in str(answer).split("\n"):
        if not line.startswith("•"):
            fig_bad = any(_figure_key(f) not in all_figures for f in _FIGURE.findall(line))
            if fig_bad:
                removed.append("unsupported_figure_in_text")
            else:
                kept.append(line)
            continue

        m = _CLAIM_LINE.match(line)
        if not m:
            removed.append("malformed_claim_line")
            continue
        rec = by_id.get(m.group("pid"))
        if rec is None:
            removed.append("unknown_product_id")
            continue
        if m.group("source").strip() != str(rec.get("source", "")).strip():
            removed.append("source_mismatch")
            continue
        if m.group("name").strip() != str(rec.get("name", "")).strip():
            removed.append("name_mismatch")
            continue
        if _norm(m.group("snippet")) not in _norm(rec.get("text", "")):
            removed.append("evidence_not_in_record")
            continue
        rec_figs = _figures(rec.get("text", ""))
        if any(_figure_key(f) not in rec_figs for f in _FIGURE.findall(line)):
            removed.append("unsupported_figure")
            continue
        kept.append(line)

    text = "\n".join(kept).strip()
    has_claims = any(l.startswith("•") for l in kept)
    if not has_claims and any(l.startswith("•") for l in str(answer).split("\n")):
        text = (
            "I could not confirm the product details against the retrieved catalogue "
            "records, so I am not giving an answer. Please try a more specific question."
        )
    if removed:
        text += (
            f"\n\nNote: {len(removed)} claim line(s) were removed because they could not "
            "be matched to the retrieved catalogue evidence."
        )
    return text, removed


def validate_output(answer: str, results: list) -> str:
    """Contract wrapper: return the cleaned answer."""
    return validate_output_detailed(answer, results)[0]

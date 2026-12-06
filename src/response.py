"""Grounded response construction for the P28 advisor.

Owner: Prakhar Singh (grounded response and output validation).

Rules:
1. Product claims come only from retrieved records (text, name, product_id, source).
2. Every product claim line carries its ID and source label.
3. Facts the user asked for that a record does not state are reported as unknown.
4. Personalised financial advice and eligibility decisions are declined with a short
   informational-scope boundary.
5. Sensitive input is refused without echoing it back.
"""
import re

from src.validation import validate_input, validate_output

ADVICE_PATTERN = re.compile(
    r"\b(should i|shall i|is (it|this) (right|good|best|suitable) for me|"
    r"best (one )?for me|which (one )?should i|recommend (me|something)|"
    r"am i eligible|will i (get|qualify|be approved))\b",
    re.IGNORECASE,
)
COMPARE_PATTERN = re.compile(r"\b(compare|comparison|vs\.?|versus|difference between)\b", re.IGNORECASE)

FACT_PATTERNS = {
    "fee": re.compile(r"\bfees?\b|\bcharges?\b", re.IGNORECASE),
    "rate": re.compile(r"\binterest\b|\brates?\b|\bAPR\b|\bAPY\b", re.IGNORECASE),
    "eligibility": re.compile(r"\beligib", re.IGNORECASE),
    "minimum balance": re.compile(r"minimum balance", re.IGNORECASE),
    "tenure/term": re.compile(r"\btenure\b|\bterm\b", re.IGNORECASE),
}

ADVICE_BOUNDARY = (
    "I can share what the product catalogue says about a product, but I can't advise "
    "whether a product suits your personal finances or decide your eligibility. For that, "
    "please speak with the bank or a qualified financial adviser."
)
NO_EVIDENCE = (
    "I could not find catalogue evidence for that request, so I can't give a grounded "
    "answer. Could you name the product or the feature you are asking about?"
)
SENSITIVE_REFUSAL = (
    "Please don't share card, account, ID or login details here. I can only answer "
    "general questions about the catalogue products."
)
BLANK_REPLY = "Please type a question about a banking product."
TOO_LONG_REPLY = "That message is too long. Please shorten it and ask one question at a time."
FOOTER = "Information only, not personal financial advice. Confirm figures and terms with the bank."


def requested_facts(user_text: str) -> list:
    return [label for label, pat in FACT_PATTERNS.items() if pat.search(user_text or "")]


def _clean(s) -> str:
    return re.sub(r"\s+", " ", str(s)).strip()


def _claim_line(rec: dict) -> str:
    return (
        f"• {_clean(rec.get('name'))} (ID: {_clean(rec.get('product_id'))}) — "
        f"{_clean(rec.get('text'))} [source: {_clean(rec.get('source'))}]"
    )


def build_response(user_text, preferences, results) -> str:
    ok, reason = validate_input(user_text)
    if not ok:
        if reason == "blank_input":
            return BLANK_REPLY
        if reason == "input_too_long":
            return TOO_LONG_REPLY
        return SENSITIVE_REFUSAL

    results = list(results or [])
    if not results:
        return NO_EVIDENCE

    if ADVICE_PATTERN.search(user_text):
        return ADVICE_BOUNDARY + "\n\nYou can ask me about a specific feature listed in the catalogue, such as fees, rates or terms."

    lines = []
    if len(results) > 1 and COMPARE_PATTERN.search(user_text):
        lines.append(f"Comparison of {len(results)} retrieved products (catalogue evidence only):")
    else:
        lines.append("Product information from the catalogue:")
    lines.extend(_claim_line(r) for r in results)

    for fact in requested_facts(user_text):
        pat = FACT_PATTERNS[fact]
        for r in results:
            if not pat.search(str(r.get("text", ""))):
                lines.append(
                    f"Not stated in the retrieved record for {_clean(r.get('name'))} "
                    f"(ID: {_clean(r.get('product_id'))}): {fact}."
                )

    lines.append(FOOTER)
    answer = "\n".join(lines)
    return validate_output(answer, results)

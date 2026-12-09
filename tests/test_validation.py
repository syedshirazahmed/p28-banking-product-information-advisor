import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from src.validation import validate_input, validate_output, validate_output_detailed, MAX_INPUT_CHARS

REC = {"product_id": "SYN-002", "name": "Fixed Deposit 12M", "source": "synthetic_v1/fd",
       "text": "Fixed deposit with a 12-month tenure. Interest rate listed as 6.8% per year.",
       "score": 0.9}


def test_blank_input_rejected():
    assert validate_input("   ") == (False, "blank_input")
    assert validate_input(None) == (False, "blank_input")


def test_oversized_input_rejected():
    assert validate_input("a" * (MAX_INPUT_CHARS + 1)) == (False, "input_too_long")


def test_normal_question_passes():
    assert validate_input("What is the interest rate on the fixed deposit?") == (True, "ok")


def test_card_number_detected_and_not_echoed():
    ok, reason = validate_input("my card is 4111 1111 1111 1111")
    assert not ok and reason == "sensitive_data:card_number"
    assert "4111" not in reason


def test_non_luhn_digits_not_flagged_as_card():
    assert validate_input("reference 1234 5678 9012 3457")[1] != "sensitive_data:card_number"


def test_credential_word_detected():
    assert validate_input("my otp is coming, can you check it")[1] == "sensitive_data:credential"


def test_valid_claim_kept_unchanged():
    ans = "• Fixed Deposit 12M (ID: SYN-002) — Fixed deposit with a 12-month tenure. Interest rate listed as 6.8% per year. [source: synthetic_v1/fd]"
    clean, removed = validate_output_detailed(ans, [REC])
    assert removed == [] and clean == ans


def test_wrong_source_removed():
    ans = "• Fixed Deposit 12M (ID: SYN-002) — Interest rate listed as 6.8% per year. [source: made_up_site]"
    clean, removed = validate_output_detailed(ans, [REC])
    assert "source_mismatch" in removed


def test_unknown_product_id_removed():
    ans = "• Gold Loan (ID: SYN-999) — Interest rate listed as 6.8% per year. [source: synthetic_v1/fd]"
    _, removed = validate_output_detailed(ans, [REC])
    assert removed == ["unknown_product_id"]


def test_invented_percentage_in_claim_removed():
    # The evidence-substring check catches a changed figure inside a claim line.
    ans = "• Fixed Deposit 12M (ID: SYN-002) — Fixed deposit with a 12-month tenure. Interest rate listed as 9.9% per year. [source: synthetic_v1/fd]"
    _, removed = validate_output_detailed(ans, [REC])
    assert removed == ["evidence_not_in_record"]


def test_invented_percentage_in_prose_removed():
    ans = "Fixed Deposit 12M pays 9.9% per year.\n• Fixed Deposit 12M (ID: SYN-002) — Fixed deposit with a 12-month tenure. Interest rate listed as 6.8% per year. [source: synthetic_v1/fd]"
    clean, removed = validate_output_detailed(ans, [REC])
    assert removed == ["unsupported_figure_in_text"]
    assert "9.9%" not in clean


def test_all_claims_removed_gives_safe_message():
    ans = "• Gold Loan (ID: SYN-999) — invented text [source: nowhere]"
    clean, _ = validate_output_detailed(ans, [REC])
    assert "could not confirm" in clean


def test_validate_output_contract_returns_str():
    assert isinstance(validate_output("plain text", [REC]), str)

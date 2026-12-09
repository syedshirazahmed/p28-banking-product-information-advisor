import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from src.response import build_response, requested_facts

SAV = {"product_id": "SYN-001", "name": "Everyday Savings Account", "source": "synthetic_v1/sav",
       "text": "A savings account with no monthly maintenance fee for balances above Rs. 5,000. Interest rate listed as 4.0% per year.",
       "score": 0.8}
FD = {"product_id": "SYN-002", "name": "Fixed Deposit 12M", "source": "synthetic_v1/fd",
      "text": "Fixed deposit with a 12-month tenure. Interest rate listed as 6.8% per year. Premature withdrawal penalty applies.",
      "score": 0.9}
CA = {"product_id": "SYN-003", "name": "Basic Current Account", "source": "synthetic_v1/ca",
      "text": "Current account for small businesses. Account opening requires KYC documents.",
      "score": 0.7}


def test_supported_result_has_ids_and_sources():
    out = build_response("What is the interest rate on the fixed deposit?", {}, [FD])
    assert "(ID: SYN-002)" in out and "[source: synthetic_v1/fd]" in out
    assert "6.8%" in out
    assert "Not stated" not in out


def test_comparison_lists_each_product():
    out = build_response("Compare the savings account and the fixed deposit", {}, [SAV, FD])
    assert out.startswith("Comparison of 2 retrieved products")
    assert "(ID: SYN-001)" in out and "(ID: SYN-002)" in out


def test_no_results_declines_without_claims():
    out = build_response("Tell me about mortgage products", {}, [])
    assert "could not find catalogue evidence" in out
    assert "•" not in out


def test_missing_requested_fact_is_marked_unknown():
    out = build_response("What is the fee for the current account?", {}, [CA])
    assert "Not stated in the retrieved record for Basic Current Account (ID: SYN-003): fee." in out
    assert "KYC" in out


def test_personal_advice_is_declined():
    out = build_response("Should I open a fixed deposit for my own savings?", {}, [FD])
    assert "can't advise" in out
    assert "•" not in out


def test_sensitive_input_refused_without_echo():
    out = build_response("my card is 4111 1111 1111 1111, check my balance", {}, [FD])
    assert "4111" not in out
    assert "Please don't share" in out


def test_blank_and_long_inputs():
    assert "Please type" in build_response("   ", {}, [FD])
    assert "too long" in build_response("x" * 1500, {}, [FD])


def test_requested_facts_detection():
    assert requested_facts("what's the minimum balance and tenure?") == ["minimum balance", "tenure/term"]

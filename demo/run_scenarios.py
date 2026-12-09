"""Run the required scenarios against SYNTHETIC catalogue records and print the outputs.
Usage: python demo/run_scenarios.py
"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from src.response import build_response
from src.validation import validate_input, validate_output_detailed

SAV = {"product_id": "SYN-001", "name": "Everyday Savings Account", "source": "synthetic_v1/sav",
       "text": "A savings account with no monthly maintenance fee for balances above Rs. 5,000. Interest rate listed as 4.0% per year.", "score": 0.8}
FD = {"product_id": "SYN-002", "name": "Fixed Deposit 12M", "source": "synthetic_v1/fd",
      "text": "Fixed deposit with a 12-month tenure. Interest rate listed as 6.8% per year. Premature withdrawal penalty applies.", "score": 0.9}
CA = {"product_id": "SYN-003", "name": "Basic Current Account", "source": "synthetic_v1/ca",
      "text": "Current account for small businesses. Account opening requires KYC documents.", "score": 0.7}

SCENARIOS = [
    ("S1 supported result", "What is the interest rate on the fixed deposit?", [FD]),
    ("S2 comparison", "Compare the savings account and the fixed deposit", [SAV, FD]),
    ("S3 no retrieval results", "Tell me about mortgage products", []),
    ("S4 record missing requested fact", "What is the fee for the current account?", [CA]),
    ("S5 personal advice request", "Should I open a fixed deposit for my own savings?", [FD]),
    ("S6 sensitive-looking input", "my card is 4111 1111 1111 1111, check my balance", [FD]),
    ("E1 edge: oversized input", "x" * 1500, [FD]),
    ("E2 edge: fabricated claims in a draft answer", None, [FD]),
]

if __name__ == "__main__":
    for name, query, results in SCENARIOS:
        print("=" * 70)
        print(name)
        if name.startswith("E2"):
            draft = ("• Fixed Deposit 12M (ID: SYN-002) — Interest rate listed as 9.9% per year. [source: synthetic_v1/fd]\n"
                     "• Gold Loan (ID: SYN-777) — Zero processing fee. [source: blog]")
            print("INPUT: (draft answer passed directly to validate_output)")
            print("OUTPUT:")
            clean, removed = validate_output_detailed(draft, results)
            print(clean)
            print("REMOVED REASONS:", removed)
            continue
        print("INPUT:", query if len(query) < 120 else query[:40] + "...[length %d]" % len(query))
        print("OUTPUT:")
        print(build_response(query, {}, results))

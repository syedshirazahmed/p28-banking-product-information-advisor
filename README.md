# P28 Banking Product Information Advisor: grounded response and validation (Prakhar Singh)

Owned files: src/response.py, src/validation.py, tests/test_response.py, tests/test_validation.py

Setup: Python 3.9+; `pip install pytest` (only dependency). No network access or external services needed.

Run tests (from the project root):
    python -m pytest tests/test_validation.py tests/test_response.py -v

Run the scenario demo (synthetic records only):
    python demo/run_scenarios.py

Limits: validation is pattern-based. It is not a PII or fraud control. Card detection only catches
Luhn-valid numbers. Figure checks compare digits, not meaning. Fact detection uses keywords, so a
record that states a fee in unusual wording may be reported as "not stated".

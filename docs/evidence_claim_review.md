# Evidence-to-claim review (synthetic catalogue, scenarios from docs/scenario_output.txt)

| Scenario | Answer claim | Product ID / source | Status |
|---|---|---|---|
| S1 | "Fixed deposit with a 12-month tenure. Interest rate listed as 6.8% per year." | SYN-002 / synthetic_v1/fd | Supported (substring match) |
| S1 | "Premature withdrawal penalty applies." | SYN-002 / synthetic_v1/fd | Supported |
| S2 | Savings account 4.0% and no maintenance fee above Rs. 5,000 | SYN-001 / synthetic_v1/sav | Supported |
| S2 | Fixed deposit 6.8% | SYN-002 / synthetic_v1/fd | Supported |
| S4 | "Not stated ... fee" for Basic Current Account | SYN-003 / synthetic_v1/ca | Unknown, explicitly marked |
| S4 | "Account opening requires KYC documents." | SYN-003 / synthetic_v1/ca | Supported |
| S5 | No product claims; boundary text only | n/a | No claim made |
| S6 | No product claims; input refused | n/a | No claim made |
| E2 | Draft line with 9.9% rate for SYN-002 | SYN-002 | Removed: evidence_not_in_record |
| E2 | Draft line "Zero processing fee" for SYN-777 | unknown ID | Removed: unknown_product_id |

## Known false positives and limits
- Keyword fact detection: "rate" also matches "interest rate" wording in unrelated sentences; a fee stated as "no charges" would be matched by the fee pattern, which is correct, but a fee stated as "waived" would be marked not stated (false negative).
- Figure check compares digits only, so "4%" and "4 per cent" are treated differently; written-out numbers are not checked.
- Substring evidence check requires exact (whitespace-normalised) wording, so a legitimate paraphrase is removed (false positive), which is safe but may over-remove.
- Card detection only catches Luhn-valid 13–19 digit numbers; Aadhaar-like check flags any 12-digit grouping, including harmless reference numbers.
- Advice detection is phrase-based; paraphrased personal requests ("what would you do with Rs. 2 lakh?") may pass as ordinary questions.

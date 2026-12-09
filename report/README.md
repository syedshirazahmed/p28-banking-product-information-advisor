# Report checklist

The coordinator will assemble one PDF in this order:

1. Cover: course, assignment title, group ID, and all four names and registration numbers.
2. Abstract and objective.
3. Problem, scope, L1-L8 mapping, two chosen capabilities, requirements, and five use cases.
4. Architecture, action loop, state, component flow, and model/latency/cost choices.
5. L1-L3 and both selected capabilities, with code and evidence.
6. Five executed scenarios with actual prompts/rules, actions, outputs, and citations/logs.
7. Test plan/results: five functional runs, two extra edge runs, and limitations.
8. Contribution matrix with files/functions, commits, and video timestamps.
9. Reproduction steps, GitHub URL, Stream URL, and references.
10. AI-use disclosure, including each person's own declaration.

Use `Group_[ID]_A1_PhaseI_Report.pdf` as the filename. Build the report from verified code and actual runs; this checklist is not evidence by itself.

## Building the PDF

The report source is `Group_78_A1_PhaseI_Report.md`. It pulls in `CONTRIBUTIONS.md`, `AI_USE.md`, `STREAM_LINK.txt`, the architecture diagrams and the FT-04 transcript when built, so update those files rather than copying text into the report.

```bash
python -m pip install markdown     # one-time; not needed to run the app
python report/build_report.py      # writes report/Group_78_A1_PhaseI_Report.pdf
```

The build needs Google Chrome (or Microsoft Edge) and internet access for drawing the diagrams. It prints how many placeholders or PENDING values remain; that number should be 0 for the final PDF.

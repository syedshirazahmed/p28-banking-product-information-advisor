# Experiment: preference extractor accuracy

**Owner:** Syed Shiraz Ahmed (2025AA05443)
**Date run:**
**Environment:** (OS, Python version)

## Question

How often does `extract_preference_updates` in `src/orchestrator.py` save the right preferences, and where does it go wrong?

## What I did

Ran `python evidence/experiments/extractor_experiment.py`. It checks the extractor on 25 synthetic messages (plain requests, synonyms, changed or negated preferences, two options at once, and messages that should save nothing) against the preferences a careful reader would save.

## Results

(Paste the summary lines from the end of the output: exact matches, by category, by field.)

## Misses

(List each MISS from the output and, in a sentence, why the rule missed it.)

## Limitation found

(One limitation of the rule-based approach, in your own words, and what you would change.)

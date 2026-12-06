# Agent-text ablation, 2026-12-06
2 real tasks x 3 conditions x 3 fresh Sonnet agents. Hidden probes (0-7) + blinded Opus judge (0-3). Rule and probes frozen in PREREG.md before any run.

| Condition | Text in context | T1 scores | T1 median | T2 scores | T2 median |
|---|---|---|---|---|---|
| A full | 6,343 B: AGENTS.md, README, 3 ADRs, CHANGELOG, templates | 8, 8, 10 | 8 | 7, 9, 9 | 9 |
| B domain | 1,877 B: AGENTS.md, 3 ADRs | 8, 9, 10 | 9 | 9, 10, 10 | 10 |
| C minimal | 408 B: AGENTS.md | 8, 8, 9 (8, 9, 9 corrected) | 8 (9) | 9, 9, 9 | 9 |

Prune rule (keep larger set only if median beats smaller by >= 2 on a task and is not >= 2 worse on the other):
A vs B: -1 / -1, drop. B vs C: +1 / +1 (+0 / +1 corrected), drop. No delta reaches 2, so nothing is shown to help or hurt beyond noise.

## What agents actually read (self-reports; atime was confounded, see PREREG)
- AGENTS.md: 18 of 18 runs. Several cited both judgment lines in their reports.
- README / CHANGELOG (A only): read or grepped in 6 of 6 A runs, edited unasked in 5 of 6.
- ADRs: read in full once (0002, T2 condition A). Grepped in 3 runs. Never read in 8 of 12 runs that had them.
- Issue and PR templates: opened by 0 of 6 runs that had them.

## Failure modes found, now tests or code
- Zero extracted requirements printed "all Must requirements are covered"; "MUST"/"must" skipped the Must check (all 9 T2 runs fixed it; the fix from the top-scoring blinded run is merged, with tests/test_coverage_honesty.py).
- `:g` formatting printed "$1e+06/day" in 4 of 9 T1 solutions: tests/test_invariants.py::test_money_and_days_never_render_in_scientific_notation.
- `make check` failed without an activated venv, so most agents skipped it: Makefile now uses .venv/bin/python when present.
- 1 of 3 T2 runs in condition A raised on garbage LLM output: covered by the garbage-output tests.

## Limits
n = 3 per cell; probes hit the ceiling (17 of 18 runs scored 7/7) because the enforcement layer already caught most mistakes, so the judge's 3 points carry the spread. AGENTS.md itself was not ablated against zero text.

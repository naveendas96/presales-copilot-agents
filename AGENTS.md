# AGENTS.md
Run `make check` before you finish. It runs the lint, tests and README/sample drift checks that CI runs.

Judgment the checks cannot make:
- Day rates, KB effort days, PM % and contingency are commercial assumptions. Change them only when the task asks, and name the change in the PR.
- Do not route any number (days, %, $) through LLM output, even through a new path the tests do not cover yet.

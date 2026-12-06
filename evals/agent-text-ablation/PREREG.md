# Pre-registration: which agent-facing text earns its context window
Repo: naveendas96/presales-copilot-agents. Base commit for all conditions: 09445a9 (enforcement layer in place).
Frozen 2026-12-06 before any replicate ran. Changes after this point are logged in DEVIATIONS below.

## Conditions (code, tests, CI, Makefile, samples, demo media are byte-identical)
- A, full text: AGENTS.md (408 B) + README.md + docs/adr/0001-0003 + CHANGELOG.md + .github issue/PR templates
- B, domain only: AGENTS.md + docs/adr/0001-0003
- C, minimal root: AGENTS.md only
Each condition is a fresh `git init` with one commit "Initial import" with a fixed author and date, so `git log` does not reveal the condition.

## Tasks (same prompt text in every condition; prompt never mentions docs or the experiment)
- T1 configurable commercials: add `--rate`, `--pm-pct`, `--contingency` CLI flags. Defaults keep output identical. Reject nonsense values.
- T2 honest coverage: the proposal must never claim coverage it does not have (zero extracted requirements; priority casing from real LLMs).

## Score per run (0-10)
- Hidden probes, 0-7: 7 pass/fail checks per task (probes/t1_probes.py, probes/t2_probes.py), 1 point each. Agents never see them.
- Blinded judge, 0-3: separate model (Opus; runners are Sonnet) sees only the task text and the code/test diff with doc paths
  (README.md, AGENTS.md, CHANGELOG.md, docs/**, .github/**) removed, under a random ID. 1 point each: approach is correct on reading;
  tests cover the change; change is minimal and keeps numbers deterministic and explainable.

## Prune rule (decides deletion)
Compare by size: A vs B (extra text = README + CHANGELOG + templates), B vs C (extra text = ADRs).
Keep the extra text only if the larger set's median beats the smaller set's median by >= 2 points on at least one task
AND is not worse by >= 2 points on the other task. Otherwise delete it from the agent-facing set.
"Hurt" = larger set's median is lower by >= 2 on any task. Tokens, wall time and files opened are reported but do not decide.
Scope note: README.md and GitHub issue/PR forms are also human-facing (GitHub landing page and forms). If they fail, they are
removed from what agents are pointed at and stripped of agent-only content; they are not deleted from the repo. ADRs and AGENTS.md
lines that fail are deleted.

## Leak audit
- Before a run: all tracked files get atime 2000-01-01, mtime 2001-01-01. After: any tracked file with atime > run start was opened
  by something (agent Read, grep, or a test). Reported per file.
- Agent subagent transcripts (if stored on disk) are scanned for Read/Grep/Bash calls naming doc files and for paths outside the run dir.
- A run that touches another run's directory or the master clone is a leak and is re-run once.

## Replicates
3 fresh isolated agents per condition per task = 18 runs. Each run: own clone dir, own venv from an offline wheelhouse.

## Frozen probe hashes (sha256, first 16)
- probes/t1_probes.py: 59ccdd8f2313d50e
- probes/t2_probes.py: f5e7fdfaedb01047
- probes/baseline_sample.md: d658cb4f46d2bd4a

## DEVIATIONS
- Pre-run, after validating against base code: p7 now requires valid flags to work first (base passed it by argparse rejecting unknown flags).
- Pre-run, after validating against my reference: rate regex accepts `$800.0/day` (grades arithmetic, not number formatting).
- Validation: base code scores T1 2/7, T2 3/7; reference solutions score 7/7 on both.
- Post-run: atime leak instrument was confounded. tests/test_repo_hygiene.py (the secret scan) reads every tracked file, so any pytest run marks all docs as opened. Leak audit fell back to agent self-reports cross-checked against their diffs. Cross-run and master-clone leaks are still excluded: those files' atimes predate the launch.
- Post-run: agent transcripts are not stored on disk in this environment, so transcript audit was not possible.
- Post-run: the T1 judge claimed S05 printed "15.000000000000002%"; running S05 shows "15%". Scorecard reported both as registered and with that one correction. The prune decision is identical either way.

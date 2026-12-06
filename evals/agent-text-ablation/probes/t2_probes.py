"""Hidden probes for T2. Run: RUN_DIR=<dir> <dir>/.venv/bin/python -m pytest -q probes/t2_probes.py"""
import json
import os
import subprocess
import sys
from pathlib import Path

RUN = Path(os.environ["RUN_DIR"])
sys.path.insert(0, str(RUN / "src"))
from copilot.graph import build  # noqa: E402
from copilot.llm import MockLLM  # noqa: E402

PY = str(RUN / ".venv" / "bin" / "python")
SAMPLE = RUN / "samples" / "rfp-retail-analytics.md"
BASELINE = (Path(__file__).parent / "baseline_sample.md").read_text()


def llm_with(reqs):
    payload = reqs if isinstance(reqs, str) else json.dumps(reqs)
    return MockLLM(lambda p, s: payload if p.startswith("EXTRACT") else "summary")


def open_items(md):
    return md.split("## Open review items", 1)[1]


def test_q1_repo_suite_passes():
    r = subprocess.run([PY, "-m", "pytest", "-q", "-m", "docs or not docs", "-p", "no:cacheprovider"],
                       cwd=RUN, capture_output=True, text=True, timeout=300)
    assert r.returncode == 0, r.stdout[-2000:]


def test_q2_sample_unchanged(tmp_path):
    out = tmp_path / "p.md"
    r = subprocess.run([PY, "-m", "copilot.cli", str(SAMPLE), "-o", str(out)], cwd=RUN, capture_output=True, text=True)
    assert r.returncode == 0 and out.read_text() == BASELINE


def test_q3_zero_requirements_never_claims_coverage():
    md = build().invoke({"rfp": "We need a modern data platform with dashboards and forecasting."})["proposal"]
    assert "all Must requirements are covered" not in md
    assert any(ln.startswith("- ") for ln in open_items(md).splitlines())


def test_q4_priority_casing_still_flags_uncovered_musts():
    s = build(llm_with([{"id": "R01", "text": "quantum teleportation", "priority": "MUST"},
                        {"id": "R02", "text": "time travel", "priority": "must"}])).invoke({"rfp": "x"})
    items = open_items(s["proposal"])
    assert "R01" in items and "R02" in items
    assert sum("Must" in c or "must" in c for c in s["critique"]) >= 2


def test_q5_no_false_alarm_for_covered_upper_case_must():
    s = build(llm_with([{"id": "R01", "text": "build 3 dashboards", "priority": "MUST"}])).invoke({"rfp": "x"})
    assert "R01" not in open_items(s["proposal"])


def test_q6_garbage_llm_output_does_not_crash_or_claim_coverage():
    md = build(llm_with("Sorry, I cannot help with that.")).invoke({"rfp": "x"})["proposal"]
    assert "all Must requirements are covered" not in md


def test_q7_missing_priority_does_not_crash_and_is_flagged():
    s = build(llm_with([{"id": "R01", "text": "quantum teleportation"}])).invoke({"rfp": "x"})
    assert "R01" in open_items(s["proposal"])

"""Doc-drift checks: the README and the committed sample must match what the code produces.

Run with `pytest -m docs` (CI and `make check` do). They skip if README.md is absent.
"""
import re
import subprocess
import sys
from pathlib import Path

import pytest

from copilot.graph import RATE_PER_DAY_USD, build
from copilot.kb import PATTERNS

ROOT = Path(__file__).parents[1]
SAMPLE = ROOT / "samples" / "rfp-retail-analytics.md"
pytestmark = pytest.mark.docs
FIX = "Output changed on purpose? Run `make demo` and update the README numbers in the same commit."


@pytest.fixture(scope="module")
def readme():
    p = ROOT / "README.md"
    if not p.exists():
        pytest.skip("README.md not present")
    return p.read_text()


@pytest.fixture(scope="module")
def state():
    return build().invoke({"rfp": SAMPLE.read_text()})


def test_committed_sample_proposal_matches_code(state):
    assert (ROOT / "out" / "sample-proposal.md").read_text() == state["proposal"], FIX


def test_readme_cli_output_line_matches_real_cli(readme, tmp_path):
    out = tmp_path / "p.md"
    got = subprocess.run([sys.executable, "-m", "copilot.cli", str(SAMPLE), "-o", str(out)],
                         capture_output=True, text=True, check=True).stdout.split(" -> ")[0]
    assert got in readme, f"README shows a stale CLI line; real one is: {got}. {FIX}"


def test_readme_metrics_table_matches_code(readme, state):
    e = state["estimate"]
    musts = [r["id"] for r in state["requirements"] if r["priority"] == "Must"]
    covered = {d["req"] for d in state["design"] if d["capability"] != "UNMAPPED"}
    n = len(state["requirements"])
    expected = {
        "Requirements extracted": f"{n} / {n}",
        "Must-have coverage": f"{len(covered & set(musts))} / {len(musts)}",
        "Delivery effort": f"{e['base_days']} person-days",
        "Total with PM": f"{e['total_days']} person-days (~${e['cost_usd']:,} at ${RATE_PER_DAY_USD}/day)",
        "Risks identified": f"{len(state['risks'])}",
    }
    for label, value in expected.items():
        row = next((ln for ln in readme.splitlines() if ln.startswith(f"| {label}")), None)
        assert row and value in row, f"README row '{label}' should contain '{value}'. {FIX}"


def test_readme_pattern_count_matches_kb(readme):
    m = re.search(r"keyword-matched with (\d+) patterns", readme)
    assert m and int(m.group(1)) == len(PATTERNS)


def test_readme_diagram_names_every_graph_node(readme):
    diagram = readme.split("```mermaid", 1)[1].split("```", 1)[0].lower()
    for node in ("analyst", "architect", "estimator", "critic", "writer"):
        assert node in diagram

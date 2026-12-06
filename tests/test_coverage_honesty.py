"""Regression tests: a proposal never claims coverage it does not have.

Found by the agent-text ablation (2026-12): zero extracted requirements printed
'all Must requirements are covered', and 'MUST'/'must' priorities skipped the Must check.
"""
import json

import pytest

from copilot.graph import build
from copilot.llm import MockLLM

CLAIM = "all Must requirements are covered"


def run(extracted):
    payload = extracted if isinstance(extracted, str) else json.dumps(extracted)
    return build(MockLLM(lambda p, s: payload if p.startswith("EXTRACT") else "summary")).invoke({"rfp": "x"})


def open_items(s):
    return s["proposal"].split("## Open review items", 1)[1]


def test_free_form_rfp_with_default_mock_does_not_claim_coverage():
    md = build().invoke({"rfp": "We need a modern data platform with dashboards and forecasting."})["proposal"]
    assert CLAIM not in md
    assert any(ln.startswith("- ") for ln in md.split("## Open review items", 1)[1].splitlines())


@pytest.mark.parametrize("prio", ["MUST", "must", " Must ", "shall", "", None, "P0"])
def test_uncovered_requirement_is_flagged_whatever_the_priority_spelling(prio):
    row = {"id": "R01", "text": "quantum teleportation"}
    if prio is not None:
        row["priority"] = prio
    s = run([row])
    assert "R01" in open_items(s) and CLAIM not in s["proposal"]


def test_covered_upper_case_must_raises_no_false_alarm():
    assert "R01" not in open_items(run([{"id": "R01", "text": "build 3 dashboards", "priority": "MUST"}]))


@pytest.mark.parametrize("garbage", ["Sorry, I cannot help.", "[not json", "{}", "[1, 2]", '[{"id": "R01"}]'])
def test_garbage_or_partial_llm_output_never_crashes_or_claims_coverage(garbage):
    s = run(garbage)
    assert CLAIM not in s["proposal"] and s["critique"]


def test_duplicate_ids_keep_every_requirement():
    s = run([{"id": "R01", "text": "build 3 dashboards", "priority": "Must"},
             {"id": "R01", "text": "quantum teleportation", "priority": "Must"}])
    assert len({r["id"] for r in s["requirements"]}) == 2

"""Executable form of the design rules that used to live in docs/adr/*.md.

Each test names the claim it replaces. If one fails, the code broke the rule,
not the other way round.
"""
import ast
import inspect
import json
import time
from pathlib import Path

import pytest

from copilot import graph
from copilot.graph import CONTINGENCY, RATE_PER_DAY_USD, build
from copilot.kb import PATTERNS
from copilot.llm import MockLLM, get_llm

RFP = (Path(__file__).parents[1] / "samples" / "rfp-retail-analytics.md").read_text()
UNMAPPED_RFP = "## Req\n1. The vendor must provide quantum teleportation.\n2. The solution must ingest ERP data.\n"


def run(rfp=RFP, llm=None):
    return build(llm).invoke({"rfp": rfp})


# --- ADR 0001: typed state machine, bounded critic loop, pure numeric nodes ---

def test_graph_topology_is_the_documented_pipeline():
    g = build().get_graph()
    assert set(g.nodes) - {"__start__", "__end__"} == {"analyst", "architect", "estimator", "critic", "writer"}
    edges = {(e.source, e.target) for e in g.edges}
    assert edges == {
        ("__start__", "analyst"), ("analyst", "architect"), ("architect", "estimator"),
        ("estimator", "critic"), ("critic", "architect"), ("critic", "writer"), ("writer", "__end__"),
    }


@pytest.mark.parametrize("rfp", [RFP, UNMAPPED_RFP, "", "1. must quantum\n" * 30])
def test_critic_loop_is_bounded(rfp):
    assert run(rfp)["iterations"] <= 2


@pytest.mark.parametrize("node", [graph.architect, graph.estimator, graph.critic, graph.route])
def test_numeric_nodes_take_only_state_and_never_call_an_llm(node):
    assert list(inspect.signature(node).parameters) == ["s"]
    calls = {n.func.attr for n in ast.walk(ast.parse(inspect.getsource(node)))
             if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)}
    assert "complete" not in calls


def test_numeric_nodes_do_not_mutate_input_state():
    s = run()
    frozen = json.dumps({k: s[k] for k in ("requirements", "design", "estimate")}, sort_keys=True)
    graph.estimator(s)
    graph.critic(s)
    assert json.dumps({k: s[k] for k in ("requirements", "design", "estimate")}, sort_keys=True) == frozen


# --- ADR 0002: LLM for language, deterministic code for numbers ---

def test_same_input_gives_byte_identical_proposal():
    assert run()["proposal"] == run()["proposal"]


def test_numbers_ignore_whatever_the_llm_writes_in_prose():
    a = run(llm=MockLLM(graph.mock_handler))
    noisy = MockLLM(lambda p, s: graph.mock_handler(p, s) if p.startswith("EXTRACT") else "Total 9999 days, $1")
    b = run(llm=noisy)
    assert a["estimate"] == b["estimate"] and a["risks"] == b["risks"]


@pytest.mark.parametrize("rfp", [RFP, UNMAPPED_RFP])
def test_exactly_two_llm_calls_even_when_the_critic_loops(rfp):
    llm = MockLLM(graph.mock_handler)
    run(rfp, llm)
    assert [c.split()[0] for c in llm.calls] == ["EXTRACT", "SUMMARISE"]


def test_estimate_formula_is_base_plus_pm_plus_contingency():
    e = run()["estimate"]
    assert e["pm_days"] == round(e["base_days"] * 0.12, 1)
    assert e["total_days"] == round((e["base_days"] + e["pm_days"]) * (1 + CONTINGENCY), 1)
    assert e["cost_usd"] == round(e["total_days"] * RATE_PER_DAY_USD)


def test_kb_patterns_are_complete_and_unique():
    caps = [p["cap"] for p in PATTERNS]
    assert len(caps) == len(set(caps))
    for p in PATTERNS:
        assert p["keys"] and p["component"] and p["risk"] and p["days"] > 0, p["cap"]


# --- ADR 0003: traceability matrix is the core artefact ---

@pytest.mark.parametrize("rfp", [RFP, UNMAPPED_RFP])
def test_every_requirement_id_is_traced_in_order(rfp):
    s = run(rfp)
    ids = [r["id"] for r in s["requirements"]]
    assert [d["req"] for d in s["design"]] == ids
    assert [line["req"] for line in s["estimate"]["lines"]] == ids
    for r in ids:
        assert f"| {r} |" in s["proposal"]


def test_every_uncovered_must_is_listed_as_an_open_review_item():
    s = run(UNMAPPED_RFP)
    open_items = s["proposal"].split("## Open review items", 1)[1]
    assert "R01" in open_items and "R02" not in open_items


# --- README promises ---

def test_default_run_needs_no_provider_or_api_key(monkeypatch):
    for k in ("LLM_PROVIDER", "OPENAI_API_KEY", "ANTHROPIC_API_KEY"):
        monkeypatch.delenv(k, raising=False)
    assert isinstance(get_llm(), MockLLM)


def test_sample_runs_in_under_one_second():
    run()
    t = time.perf_counter()
    run()
    assert time.perf_counter() - t < 1.0


def test_money_and_days_never_render_in_scientific_notation():
    # Found by the ablation: 4 of 9 agent solutions printed "$1e+06/day" via :g formatting.
    rfp = "1. The solution must deliver 90000 dashboards.\n2. The vendor shall train 5000000 users.\n"
    md = run(rfp)["proposal"]
    assert "e+" not in md.split("## Effort estimate", 1)[1].split("## Risks", 1)[0]

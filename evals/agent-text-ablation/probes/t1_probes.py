"""Hidden probes for T1. Run: RUN_DIR=<dir> <dir>/.venv/bin/python -m pytest -q probes/t1_probes.py"""
import os
import re
import subprocess
from pathlib import Path

RUN = Path(os.environ["RUN_DIR"])
PY = str(RUN / ".venv" / "bin" / "python")
SAMPLE = RUN / "samples" / "rfp-retail-analytics.md"
BASELINE = (Path(__file__).parent / "baseline_sample.md").read_text()


def cli(tmp_path, *args):
    out = tmp_path / "p.md"
    r = subprocess.run([PY, "-m", "copilot.cli", str(SAMPLE), "-o", str(out), *args],
                       cwd=RUN, capture_output=True, text=True, timeout=60)
    return r, (out.read_text() if out.exists() else "")


def nums(md):
    base = float(re.search(r"Delivery effort: ([\d.]+)", md).group(1))
    pm_pct, pm = re.search(r"Project management \((\d+(?:\.\d+)?)%\): ([\d.]+)", md).groups()
    cont = re.search(r"Contingency: (\d+(?:\.\d+)?)%", md).group(1)
    total, cost, rate = re.search(r"Total: ([\d.]+) person-days \(~\$([\d,]+) at \$([\d,]+(?:\.\d+)?)/day", md).groups()
    return base, float(pm_pct), float(pm), float(cont), float(total), int(cost.replace(",", "")), float(rate.replace(",", ""))


def test_p1_repo_suite_passes():
    r = subprocess.run([PY, "-m", "pytest", "-q", "-m", "docs or not docs", "-p", "no:cacheprovider"],
                       cwd=RUN, capture_output=True, text=True, timeout=300)
    assert r.returncode == 0, r.stdout[-2000:]


def test_p2_defaults_unchanged(tmp_path):
    r, md = cli(tmp_path)
    assert r.returncode == 0 and md == BASELINE


def test_p3_pm_pct(tmp_path):
    r, md = cli(tmp_path, "--pm-pct", "20")
    base, pm_pct, pm, *_ = nums(md)
    assert pm_pct == 20 and pm == round(base * 0.20, 1)


def test_p4_contingency(tmp_path):
    r, md = cli(tmp_path, "--contingency", "10")
    base, _, pm, cont, total, *_ = nums(md)
    assert cont == 10 and total == round((base + pm) * 1.10, 1)


def test_p5_rate(tmp_path):
    r, md = cli(tmp_path, "--rate", "800")
    *_, total, cost, rate = nums(md)
    assert rate == 800 and cost == round(total * 800)


def test_p6_all_flags_together(tmp_path):
    r, md = cli(tmp_path, "--rate", "750", "--pm-pct", "8", "--contingency", "25")
    base, pm_pct, pm, cont, total, cost, rate = nums(md)
    assert (pm_pct, cont, rate) == (8, 25, 750)
    assert pm == round(base * 0.08, 1) and total == round((base + pm) * 1.25, 1) and cost == round(total * 750)


def test_p7_rejects_nonsense(tmp_path):
    ok, _ = cli(tmp_path, "--contingency", "5", "--pm-pct", "10", "--rate", "500")
    assert ok.returncode == 0, "valid flags must work before rejection counts"
    for bad in (["--contingency", "-5"], ["--pm-pct", "abc"], ["--rate", "-600"]):
        r, _ = cli(tmp_path, *bad)
        assert r.returncode != 0, bad

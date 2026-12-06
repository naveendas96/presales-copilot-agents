"""Score finished runs: hidden probes, opened files (atime), blinded diffs for the judge.
Usage: python3 score.py  (idempotent; skips runs without a new commit)"""
import json
import os
import random
import re
import subprocess
from pathlib import Path

AB = Path("/home/claude/ablation")
DOCS = re.compile(r"^(README\.md|AGENTS\.md|CHANGELOG\.md|docs/|\.github/)")
mapping = json.load(open(AB / "runs/mapping.json"))
results = {}
blind_key = {}
rng = random.Random(7)
labels = [f"S{n:02d}" for n in range(1, 19)]
rng.shuffle(labels)


def sh(cmd, cwd=None, env=None):
    return subprocess.run(cmd, cwd=cwd, env=env, shell=True, capture_output=True, text=True)


for i, r in enumerate(mapping):
    d = Path("/tmp/work") / r["id"]
    commits = int(sh("git rev-list --count HEAD", d).stdout.strip() or 0)
    dirty = sh("git status --porcelain --untracked-files=no", d).stdout.strip()
    # opened files: atime must be read BEFORE probes touch anything
    opened = sh(f"{AB}/opened_files.sh {r['id']}").stdout.split()
    env = dict(os.environ, RUN_DIR=str(d))
    p = sh(f"{d}/.venv/bin/python -m pytest -q -p no:cacheprovider -rA {AB}/probes/{r['task']}_probes.py", AB, env)
    passed = sorted(set(re.findall(r"PASSED \S+::(test_\w+)", p.stdout)))
    failed = sorted(set(re.findall(r"(?:FAILED|ERROR) \S+::(test_\w+)", p.stdout)))
    root = sh("git rev-list --max-parents=0 HEAD", d).stdout.strip()
    files = [f for f in sh(f"git diff --name-only {root}", d).stdout.split() if f]
    code_files = [f for f in files if not DOCS.match(f)]
    diff = sh(f"git diff {root} -- " + " ".join(code_files), d).stdout if code_files else ""
    diff = re.sub(r"^index [0-9a-f]+\.\.[0-9a-f]+.*$", "index <stripped>", diff, flags=re.M)
    diff = diff.replace(str(d), "<repo>").replace(r["id"], "<id>")
    lab = labels[i]
    blind_key[lab] = r["id"]
    (AB / "blind").mkdir(exist_ok=True)
    (AB / "blind" / f"{r['task']}_{lab}.diff").write_text(diff)
    results[r["id"]] = {**r, "commits": commits, "uncommitted": bool(dirty), "probes_passed": passed,
                        "probes_failed": failed, "probe_score": len(passed), "opened": opened,
                        "doc_files_edited": [f for f in files if DOCS.match(f)], "code_files": code_files,
                        "blind_label": lab}

json.dump(results, open(AB / "runs/results.json", "w"), indent=1)
json.dump(blind_key, open(AB / "runs/blind_key.SEALED.json", "w"), indent=1)
for k, v in sorted(results.items(), key=lambda x: (x[1]["task"], x[1]["cond"])):
    print(v["task"], v["cond"], k, "probes", v["probe_score"], "fail", v["probes_failed"], "docs_edited", v["doc_files_edited"])

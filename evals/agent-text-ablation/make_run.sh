#!/usr/bin/env bash
# usage: make_run.sh <cond> <run_id>
set -euo pipefail
c=$1; id=$2; d=/tmp/work/$id
rm -rf "$d"; mkdir -p /tmp/work; cp -r /home/claude/ablation/cond/$c "$d"
cd "$d"; python3 -m venv .venv
.venv/bin/pip install -q --no-index --find-links /home/claude/ablation/wheelhouse -e ".[dev]"
git ls-files -z | xargs -0 touch -m -d 2001-01-01; git update-index -q --refresh || true
git ls-files -z | xargs -0 touch -a -d 2000-01-01
date +%s > /home/claude/ablation/runs/$id.start

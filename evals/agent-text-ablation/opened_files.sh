#!/usr/bin/env bash
# usage: opened_files.sh <run_id>  -> tracked files opened since the run started
d=/tmp/work/$1; s=$(cat /home/claude/ablation/runs/$1.start)
cd "$d" && git ls-files -z | xargs -0 stat -c '%X %n' | awk -v s="$s" '$1>=s {print $2}'

#!/usr/bin/env bash
set -euo pipefail
SRC=/home/claude/presales-copilot-agents; BASE=09445a9; OUT=/home/claude/ablation/cond
rm -rf "$OUT"; mkdir -p "$OUT"
for c in A B C; do
  d="$OUT/$c"; mkdir -p "$d"; git -C "$SRC" archive "$BASE" | tar -x -C "$d"
  case $c in
    B) rm -rf "$d/README.md" "$d/CHANGELOG.md" "$d/.github/ISSUE_TEMPLATE" "$d/.github/pull_request_template.md";;
    C) rm -rf "$d/README.md" "$d/CHANGELOG.md" "$d/.github/ISSUE_TEMPLATE" "$d/.github/pull_request_template.md" "$d/docs/adr";;
  esac
  ( cd "$d" && git init -q -b main && git add -A && \
    GIT_AUTHOR_DATE="2026-11-01T10:00:00Z" GIT_COMMITTER_DATE="2026-11-01T10:00:00Z" \
    git -c user.name=dev -c user.email=dev@example.com -c commit.gpgsign=false commit -q -m "Initial import" )
  echo "$c: $(git -C "$d" ls-files | wc -l) files, text bytes: $(cd "$d"; cat AGENTS.md README.md CHANGELOG.md docs/adr/*.md .github/pull_request_template.md .github/ISSUE_TEMPLATE/*.md 2>/dev/null | wc -c)"
done
# code identity check: everything except the text under test must be identical
diff -rq --exclude=.git --exclude=README.md --exclude=CHANGELOG.md --exclude=adr --exclude=ISSUE_TEMPLATE --exclude=pull_request_template.md "$OUT/A" "$OUT/C" && echo "A and C differ only in text under test"

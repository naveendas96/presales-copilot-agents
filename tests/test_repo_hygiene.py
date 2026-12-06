"""Replaces the PR-template checkbox 'No secrets, keys or personal data added'."""
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).parents[1]
SECRET = re.compile(
    r"sk-ant-[A-Za-z0-9_-]{20,}|sk-[A-Za-z0-9]{32,}|AKIA[0-9A-Z]{16}|ghp_[A-Za-z0-9]{36}"
    r"|-----BEGIN [A-Z ]*PRIVATE KEY-----|xox[baprs]-[A-Za-z0-9-]{10,}"
)


def tracked_text_files():
    try:
        names = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.split()
    except (OSError, subprocess.CalledProcessError):
        names = [str(p.relative_to(ROOT)) for p in ROOT.rglob("*") if p.is_file() and ".git" not in p.parts]
    for n in names:
        p = ROOT / n
        if p.suffix not in {".mp4", ".jpg", ".png"} and p.is_file():
            yield n, p.read_text(errors="ignore")


def test_no_secrets_in_tracked_files():
    hits = [n for n, text in tracked_text_files() if SECRET.search(text)]
    assert not hits, f"possible secrets in: {hits}"


def test_env_files_are_ignored():
    assert ".env" in (ROOT / ".gitignore").read_text().split()

#!/bin/sh
set -eu
case "${1:-}" in
  --commit)
    branch=$(git branch --show-current)
    if [ -z "$branch" ] || [ "$branch" = main ]; then
      echo "Create or switch to a topic branch before committing" >&2
      exit 1
    fi
    git diff --cached --check
    ;;
  "") ;;
  *) echo "Usage: sh checks.sh [--commit]" >&2; exit 2 ;;
esac
python3 -m unittest discover -s tests
python3 - <<'PY'
import re, subprocess
from pathlib import Path
version = Path("VERSION").read_text().strip()
if not re.fullmatch(r"(0|[1-9][0-9]*)(\.(0|[1-9][0-9]*)){2}", version):
    raise SystemExit("Invalid version")
for name in subprocess.check_output(["git","ls-files","-z"]).decode().split("\0"):
    if not name:
        continue
    p = Path(name)
    if not p.exists() and not p.is_symlink():
        raise SystemExit("Missing tracked file")
    if p.name.lower() == "preferences.md":
        raise SystemExit("Private preference file")
    skill_ui = re.fullmatch(r"skills/reel-[a-z-]+/agents/openai[.]yaml", name)
    if p.is_symlink() or p.stat().st_size > 262144 or (p.suffix not in {".md",".py",".yml",".sh"} and name not in {"VERSION",".gitignore"} and not skill_ui):
        raise SystemExit("Unapproved public file")
    if re.search(r"/Us[e]rs/|CloudStor[a]ge/|@gmail[.]com",p.read_text()):
        raise SystemExit("Private location or contact")
PY
gitleaks dir --redact --no-banner .
gitleaks git --staged --redact --no-banner .
if git rev-parse --verify HEAD >/dev/null 2>&1; then
  gitleaks git --redact --no-banner .
fi
